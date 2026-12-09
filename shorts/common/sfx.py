# -*- coding: utf-8 -*-
"""sfx.py - процедурные ЕСТЕСТВЕННЫЕ звуки (шаги, шорох, плеск, стук, ветер, дождь, мяу, мурчание...) и сведение дорожки.

Никакой музыки: все звуки делаются из шума и огибающих (нет устойчивых тонов). Единственные звуки с высотой - короткие
«мяу» (0.3-0.6 с, формантный глайд с лёгким вибрато), как и положено коту. Мурчание = низкий шум с амплитудной
модуляцией ~25 Гц.

ЧЕСТНАЯ ЗАМЕТКА про «мягкий звон» из сценариев: настоящий звон - это тон, а музыкальных и звенящих тонов у нас
нет по правилам. Поэтому «мягкий звон» заменён на «shimmer» / «pshik»: мягкий воздушный нетональный шелест
(фильтрованный шум с медленным нарастанием и редкими искорками-щелчками). Он работает как «озарение» без высоты тона.
Так же «звон посуды/чашек/ложки» - это короткие шумовые щелчки (clink, cups, spoon), без звенящего тона.

Использование:
    from shorts.common import sfx
    x = sfx.render('step_stone', seed=3)                 # numpy float32, 24 кГц mono, пик ~ level
    track = sfx.mix_track(36.0,
        voice_events=[(1.2, '/path/narr.wav'), (6.0, '/path/yusuf.wav', 1.0)],
        sfx_events=[(0.3, 'step_stone'), (0.8, 'step_stone', 0.8), (2.0, 'rustle_paper', 1.0, {'dur': 0.6}),
                    (9.0, 'meow')],
        out='/tmp/track.wav')                            # out=None - только массив
    sfx.names()                                          # список имён

Событие SFX: (t, name[, gain[, kwargs]]) или dict(t=, name=, gain=, kw={}); name может быть и готовым numpy-массивом.
Событие голоса: (t, wav_path[, gain]).
"""
import json
import math
import os
import subprocess
import tempfile
import wave
import zlib

import numpy as np

SR = 24000
SFX_REF = 0.5             # множитель к пику звука из реестра (level 0.35-0.8 -> пик ~ -15..-8 dBFS): тише голоса
_REG = {}


# ---------------------------------------------------------------- низкий уровень
def _rng(seed):
    return np.random.default_rng(int(seed) & 0xFFFFFFFF)


def _noise(n, rng):
    return rng.standard_normal(int(n)).astype(np.float32)


def _filt(x, lo=None, hi=None, order=2):
    """Нуль-фазовый полосовой/ФНЧ/ФВЧ фильтр через FFT (без scipy). lo - срез ФВЧ, hi - срез ФНЧ (Гц)."""
    n = len(x)
    m = 1 << int(math.ceil(math.log2(max(16, n))))
    X = np.fft.rfft(x, m)
    f = np.fft.rfftfreq(m, 1.0 / SR)
    f[0] = 1e-3
    H = np.ones_like(f)
    if hi:
        H = H / np.sqrt(1 + (f / hi) ** (2 * order))
    if lo:
        H = H / np.sqrt(1 + (lo / f) ** (2 * order))
    return np.fft.irfft(X * H, m)[:n].astype(np.float32)


def _env(n, att=0.004, tau=0.05, hold=0.0):
    """Огибающая: линейная атака att, затем экспоненциальный спад с постоянной tau (с)."""
    t = np.arange(int(n)) / SR
    a = np.clip(t / max(att, 1e-4), 0, 1)
    d = np.exp(-np.clip(t - att - hold, 0, None) / max(tau, 1e-4))
    return (a * d).astype(np.float32)


def _bump(n, att=0.05, rel=0.1):
    """Плавный «холм»: нарастание att, спад rel (с) - для шорохов и выдохов."""
    t = np.arange(int(n)) / SR
    T = n / SR
    a = np.clip(t / max(att, 1e-3), 0, 1) ** 2 * (3 - 2 * np.clip(t / max(att, 1e-3), 0, 1))
    b = np.clip((T - t) / max(rel, 1e-3), 0, 1)
    b = b ** 2 * (3 - 2 * b)
    return (a * b).astype(np.float32)


def _slow(n, rng, fc, depth=1.0):
    """Медленный случайный множитель 1-depth..1 (ФНЧ-шум), нормирован в [0,1]."""
    x = _filt(_noise(n, rng), hi=fc, order=2)
    x = (x - x.min()) / (np.ptp(x) + 1e-9)
    return (1 - depth + depth * x).astype(np.float32)


def _place(buf, x, t, gain=1.0):
    i = int(round(t * SR))
    if i >= len(buf) or i + len(x) <= 0:
        return
    a, b = max(0, -i), min(len(x), len(buf) - i)
    buf[i + a:i + b] += x[a:b] * gain


def _norm(x, peak=1.0):
    m = float(np.max(np.abs(x))) + 1e-9
    return (x * (peak / m)).astype(np.float32)


def _fade(x, ms=6.0):
    k = min(len(x) // 2, int(SR * ms / 1000))
    if k > 1:
        r = np.linspace(0, 1, k, dtype=np.float32)
        x[:k] *= r
        x[-k:] *= r[::-1]
    return x


def sfx(name, level=0.6, aliases=()):
    def deco(fn):
        _REG[name] = (fn, level)
        for a in aliases:
            _REG[a] = (fn, level)
        return fn
    return deco


def names():
    return sorted(_REG)


def render(name, seed=None, **kw):
    """Сгенерировать звук (float32, 24 кГц, пик = level * 1.0). seed - для воспроизводимости (иначе по имени)."""
    fn, level = _REG[name]
    if seed is None:
        seed = zlib.crc32(name.encode())
    x = fn(_rng(seed), **kw)
    return _fade(_norm(x, level))


# ---------------------------------------------------------------- шаги и удары
@sfx('step_carpet', 0.50)
def _step_carpet(r, dur=0.14):
    n = int(dur * SR)
    return _filt(_noise(n, r), hi=520) * _env(n, 0.006, 0.035) + 0.6 * _filt(_noise(n, r), hi=150) * _env(n, 0.004, 0.05)


@sfx('step_stone', 0.62, aliases=('step',))
def _step_stone(r, dur=0.16):
    n = int(dur * SR)
    click = _filt(_noise(n, r), 700, 3800) * _env(n, 0.0008, 0.018)
    body = _filt(_noise(n, r), hi=260) * _env(n, 0.002, 0.05)
    return click * 0.9 + body * 0.9


@sfx('step_sand', 0.50)
def _step_sand(r, dur=0.24):
    n = int(dur * SR)
    grit = _filt(_noise(n, r), 1200, 6500)
    grain = np.abs(_filt(_noise(n, r), hi=140)) * 4
    return grit * _env(n, 0.012, 0.06) * (0.4 + 0.6 * np.clip(grain, 0, 1)) + 0.4 * _filt(_noise(n, r), hi=220) * _env(n, 0.004, 0.05)


@sfx('step_wood', 0.60)
def _step_wood(r, dur=0.16):
    n = int(dur * SR)
    return (_filt(_noise(n, r), 250, 1600) * _env(n, 0.001, 0.03) + 0.5 * _filt(_noise(n, r), 1500, 4500) * _env(n, 0.0005, 0.008))


@sfx('hop', 0.55)
def _hop(r, dur=0.24):
    n = int(dur * SR)
    return _step_carpet(r, dur) + 0.4 * _filt(_noise(n, r), 400, 3000) * _bump(n, 0.03, 0.12) * 0.5


@sfx('thump', 0.80, aliases=('bump',))
def _thump(r, dur=0.32):
    n = int(dur * SR)
    return _filt(_noise(n, r), hi=190) * _env(n, 0.003, 0.06) * 1.0 + _filt(_noise(n, r), hi=90) * _env(n, 0.004, 0.09) * 1.1


@sfx('slap', 0.75, aliases=('forehead_slap',))
def _slap(r, dur=0.26):
    n = int(dur * SR)
    return _filt(_noise(n, r), 1500, 7000) * _env(n, 0.0005, 0.008) + 0.8 * _filt(_noise(n, r), 300, 1500) * _env(n, 0.001, 0.03)


@sfx('clap', 0.70)
def _clap(r, dur=0.28):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    _place(x, _filt(_noise(n, r), 900, 7500) * _env(n, 0.0005, 0.014), 0.0)
    _place(x, _filt(_noise(n, r), 900, 6500) * _env(n, 0.0005, 0.02), 0.018, 0.8)
    return x


@sfx('knock', 0.70, aliases=('jar_clunk',))
def _knock(r, dur=0.34):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for t, g in ((0.0, 1.0), (0.17, 0.85)):
        k = int(0.15 * SR)
        _place(x, (_filt(_noise(k, r), 150, 900) * _env(k, 0.001, 0.03) + 0.4 * _filt(_noise(k, r), 1200, 4000) * _env(k, 0.0005, 0.008)), t, g)
    return x


@sfx('cubes', 0.60, aliases=('cubes_clack',))
def _cubes(r, dur=0.55):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for t in np.sort(r.uniform(0, dur * 0.65, 6)):
        k = int(0.06 * SR)
        _place(x, _filt(_noise(k, r), 1200, 6000) * _env(k, 0.0005, 0.012) + 0.5 * _filt(_noise(k, r), hi=700) * _env(k, 0.001, 0.02), t, r.uniform(0.5, 1.0))
    return x


@sfx('ball_bounce', 0.75)
def _ball_bounce(r, dur=0.8):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    t, g = 0.0, 1.0
    for dt in (0.0, 0.26, 0.2, 0.15):
        t += dt
        k = int(0.12 * SR)
        _place(x, _filt(_noise(k, r), hi=330) * _env(k, 0.002, 0.035) + 0.2 * _filt(_noise(k, r), 300, 1800) * _env(k, 0.001, 0.01), t, g)
        g *= 0.6
    return x


@sfx('sack_drop', 0.80, aliases=('bags_drop',))
def _sack_drop(r, dur=0.6):
    n = int(dur * SR)
    x = _thump(r, dur)
    _place(x, _rustle(r, 0.4, 800, 6000, 40, 0.008), 0.03, 0.5)
    return x


# ---------------------------------------------------------------- шорохи
def _rustle(r, dur, lo, hi, rate, kern):
    n = int(dur * SR)
    ev = (r.random(n) < rate / SR) * r.random(n) ** 2
    k = np.exp(-np.arange(int(kern * 6 * SR)) / (kern * SR)).astype(np.float32)
    crinkle = _filt(np.convolve(ev, k)[:n].astype(np.float32) * _noise(n, r), lo, hi)
    bed = _filt(_noise(n, r), lo, hi) * 0.12 * _slow(n, r, 12)
    return (crinkle * 5.0 + bed) * _bump(n, 0.04, 0.12)


@sfx('rustle_paper', 0.55, aliases=('rustle',))
def _rustle_paper(r, dur=0.5):
    return _rustle(r, dur, 1500, 9000, 75, 0.004)


@sfx('rustle_bags', 0.60)
def _rustle_bags(r, dur=0.7):
    return _rustle(r, dur, 700, 6000, 45, 0.008)


@sfx('rustle_cloth', 0.40, aliases=('cloth', 'swish'))
def _rustle_cloth(r, dur=0.45):
    n = int(dur * SR)
    return _filt(_noise(n, r), 300, 3200) * _bump(n, dur * 0.35, dur * 0.45) * (0.6 + 0.4 * _slow(n, r, 8))


@sfx('whoosh', 0.55)
def _whoosh(r, dur=0.42, f0=300, f1=3000):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    cs = np.geomspace(f0, f1, 7)
    for i, c in enumerate(cs):
        ti = 0.06 + (dur - 0.12) * i / (len(cs) - 1)
        w = np.exp(-((t - ti) / (dur * 0.17)) ** 2).astype(np.float32)
        x += _filt(_noise(n, r), c / 1.6, c * 1.6) * w
    return x * _bump(n, 0.05, 0.12)


@sfx('whistle_ball', 0.55)
def _whistle_ball(r, dur=0.5):
    """«Свист мяча»: быстрый шумовой пролёт (без свиста-тона)."""
    return _whoosh(r, dur, 700, 6500)


# ---------------------------------------------------------------- посуда, еда, вода
@sfx('clink', 0.55, aliases=('dish',))
def _clink(r, dur=0.35):
    """Посуда: короткие шумовые щелчки (НЕ звон-тон)."""
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for t, g in ((0.0, 1.0), (0.05, 0.7), (0.12, 0.5)):
        k = int(0.08 * SR)
        _place(x, _filt(_noise(k, r), 2400, 10000) * _env(k, 0.0004, 0.011) + 0.3 * _filt(_noise(k, r), 900, 3000) * _env(k, 0.0005, 0.02), t, g * r.uniform(0.8, 1.0))
    return x


@sfx('cups', 0.50, aliases=('cup_clink',))
def _cups(r, dur=0.4):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for t, g in ((0.0, 1.0), (0.07, 0.6)):
        k = int(0.1 * SR)
        _place(x, _filt(_noise(k, r), 1800, 7500) * _env(k, 0.0005, 0.02) + 0.4 * _filt(_noise(k, r), 700, 2200) * _env(k, 0.0006, 0.03), t, g)
    return x


@sfx('spoon', 0.45)
def _spoon(r, dur=0.8):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    t = 0.0
    while t < dur - 0.1:
        k = int(0.07 * SR)
        _place(x, _filt(_noise(k, r), 2000, 8500) * _env(k, 0.0004, 0.009) * r.uniform(0.5, 1.0), t)
        t += 0.14 + r.uniform(-0.03, 0.03)
    return x


@sfx('shard', 0.60, aliases=('shards', 'vase_break'))
def _shards(r, dur=0.9):
    """Осколки: россыпь шумовых щелчков, падающая по частоте и громкости."""
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    _place(x, _filt(_noise(int(0.2 * SR), r), 500, 9000) * _env(int(0.2 * SR), 0.0006, 0.04), 0.0, 1.0)
    t, g = 0.06, 0.8
    while t < dur - 0.1:
        k = int(0.05 * SR)
        _place(x, _filt(_noise(k, r), 1500, 8500) * _env(k, 0.0004, 0.007), t, g * r.uniform(0.4, 1.0))
        t += r.exponential(0.07) + 0.02
        g *= 0.93
    return x


@sfx('chew', 0.45, aliases=('munch',))
def _chew(r, dur=1.4, rate=3.6):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    t = 0.05
    while t < dur - 0.15:
        k = int(0.14 * SR)
        _place(x, _filt(_noise(k, r), 200, 1800) * _env(k, 0.01, 0.045) + 0.4 * _filt(_noise(k, r), 1500, 4500) * _env(k, 0.0008, 0.01), t, r.uniform(0.6, 1.0))
        t += 1.0 / rate + r.uniform(-0.04, 0.04)
    return x


@sfx('splash', 0.70)
def _splash(r, dur=0.8):
    n = int(dur * SR)
    base = _filt(_noise(n, r), 500, 9000) * _env(n, 0.01, 0.2) * (0.55 + 0.45 * _slow(n, r, 35))
    x = base.copy()
    for t in r.uniform(0.03, dur * 0.7, 9):
        k = int(0.06 * SR)
        _place(x, _filt(_noise(k, r), 900, 4200) * _env(k, 0.0006, 0.014), t, r.uniform(0.2, 0.7))
    return x


@sfx('water_stream', 0.45, aliases=('water',))
def _water_stream(r, dur=2.0):
    n = int(dur * SR)
    return _filt(_noise(n, r), 700, 7000) * (0.7 + 0.3 * _slow(n, r, 45)) * _bump(n, 0.15, 0.2)


@sfx('drop', 0.40)
def _drop(r, dur=0.22):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    _place(x, _filt(_noise(int(0.08 * SR), r), 900, 3200) * _env(int(0.08 * SR), 0.0006, 0.018), 0.0)
    _place(x, _filt(_noise(int(0.08 * SR), r), 1200, 3800) * _env(int(0.08 * SR), 0.0006, 0.012), 0.085, 0.4)
    return x


@sfx('squeak', 0.40, aliases=('tap_squeak',))
def _squeak(r, dur=0.3):
    """Скрип крана: шум с «залипанием» (stick-slip), без чистого тона."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    am = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * np.cumsum(r.uniform(80, 150, n)) / SR))
    am = _filt(am.astype(np.float32), hi=900)
    return _filt(_noise(n, r), 1100, 2600) * am * _bump(n, 0.06, 0.1)


# ---------------------------------------------------------------- погода и фон
@sfx('rain', 0.40)
def _rain(r, dur=3.0):
    n = int(dur * SR)
    x = _filt(_noise(n, r), 1800, 9500) * 0.5 * (0.85 + 0.15 * _slow(n, r, 3))
    ev = (r.random(n) < 260 / SR) * r.random(n)
    k = np.exp(-np.arange(int(0.012 * SR)) / (0.002 * SR)).astype(np.float32)
    x += _filt(np.convolve(ev, k)[:n].astype(np.float32) * _noise(n, r), 2500, 11000) * 3.0
    return x * _bump(n, 0.4, 0.5)


@sfx('wind', 0.35)
def _wind(r, dur=3.0):
    n = int(dur * SR)
    x = _filt(_noise(n, r), 120, 1100, order=3)
    return x * (0.4 + 0.6 * _slow(n, r, 0.7)) * _bump(n, 0.5, 0.6)


@sfx('knife_board', 0.55, aliases=('knife',))
def _knife(r, dur=1.2, rate=5.0):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    t = 0.05
    while t < dur - 0.12:
        k = int(0.1 * SR)
        _place(x, _filt(_noise(k, r), 500, 3500) * _env(k, 0.0006, 0.02) + 0.4 * _filt(_noise(k, r), hi=400) * _env(k, 0.001, 0.03), t, r.uniform(0.7, 1.0))
        t += 1.0 / rate + r.uniform(-0.03, 0.03)
    return x


# ---------------------------------------------------------------- «озарение» вместо звона, дыхание
@sfx('shimmer', 0.45, aliases=('glow', 'idea'))
def _shimmer(r, dur=1.15):
    """Замена «мягкого звона»: воздушный нетональный шелест с искорками. НЕ тон."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    body = _filt(_noise(n, r), 3500, 10500) * _env(n, 0.14, 0.34)
    body2 = _filt(_noise(n, r), 1800, 6000) * _env(n, 0.20, 0.30) * 0.5
    ev = (r.random(n) < 55 / SR) * r.random(n)
    k = np.exp(-np.arange(int(0.01 * SR)) / (0.0018 * SR)).astype(np.float32)
    spark = _filt(np.convolve(ev, k)[:n].astype(np.float32) * _noise(n, r), 5500, 11500) * 4.0 * _env(n, 0.12, 0.45)
    return body + body2 + spark


@sfx('pshik', 0.45)
def _pshik(r, dur=0.4):
    n = int(dur * SR)
    return _filt(_noise(n, r), 2500, 11000) * _env(n, 0.03, 0.09)


@sfx('exhale', 0.40, aliases=('sigh',))
def _exhale(r, dur=1.0):
    n = int(dur * SR)
    return _filt(_noise(n, r), 250, 3500) * _env(n, 0.18, 0.34) * (0.7 + 0.3 * _slow(n, r, 6))


@sfx('sniff', 0.35)
def _sniff(r, dur=0.3):
    n = int(dur * SR)
    return _filt(_noise(n, r), 600, 5000) * _bump(n, 0.08, 0.15)


# ---------------------------------------------------------------- кот
def _meow(r, dur=0.45, f0=520.0, rise=0.35, vib=5.5, vdepth=0.025, formants=((420, 2600), (950, 1700)), bright=1.0):
    """Мяу: гармонический источник с глайдом f0 (подъём-спад) и вибрато, формантная окраска меняется
    от «и» к «а». Длительность 0.3-0.6 с (короче и не должно быть, и дольше - это единственный тон в треке)."""
    dur = float(np.clip(dur, 0.3, 0.6))
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = t / dur
    f = f0 * (1 + rise * np.sin(np.pi * u ** 0.8) - 0.12 * u) * (1 + vdepth * np.sin(2 * np.pi * vib * t + r.uniform(0, 6)))
    ph = 2 * np.pi * np.cumsum(f) / SR
    src = np.zeros(n)
    for h in range(1, 22):
        fh = f * h
        amp = (1.0 / h ** (1.15 / bright)) * (fh < SR * 0.45)
        src += amp * np.sin(h * ph + h * 0.3)
    src = src.astype(np.float32) + 0.05 * _filt(_noise(n, r), 800, 5000)

    def formant(x, f1, f2):
        m = 1 << int(math.ceil(math.log2(n)))
        X = np.fft.rfft(x, m)
        fr = np.fft.rfftfreq(m, 1.0 / SR)
        H = 0.08 + np.exp(-0.5 * (np.log2(np.maximum(fr, 1) / f1) / 0.32) ** 2) + 0.7 * np.exp(-0.5 * (np.log2(np.maximum(fr, 1) / f2) / 0.30) ** 2) \
            + 0.25 * np.exp(-0.5 * (np.log2(np.maximum(fr, 1) / 3500) / 0.4) ** 2)
        return np.fft.irfft(X * H, m)[:n].astype(np.float32)

    a = formant(src, *formants[0])
    b = formant(src, *formants[1])
    w = np.clip((u - 0.25) / 0.5, 0, 1).astype(np.float32)
    y = a * (1 - w) + b * w
    env = _bump(n, 0.05, 0.14) * (0.75 + 0.25 * np.sin(np.pi * u))
    return y * env


@sfx('meow', 0.60)
def _meow_n(r, dur=0.46):
    return _meow(r, dur, f0=r.uniform(480, 560))


@sfx('meow_short', 0.55)
def _meow_s(r, dur=0.32):
    return _meow(r, dur, f0=r.uniform(560, 640), rise=0.25)


@sfx('meow_scared', 0.65)
def _meow_scared(r, dur=0.34):
    """Испуганное: выше, резче, быстрый подъём."""
    return _meow(r, dur, f0=r.uniform(720, 800), rise=0.5, vib=7.5, vdepth=0.04, bright=1.4)


@sfx('meow_grumpy', 0.60)
def _meow_grumpy(r, dur=0.58):
    """Недовольное/возмущённое: ниже, длиннее, глайд вниз."""
    return _meow(r, dur, f0=r.uniform(380, 430), rise=0.12, vib=4.5, vdepth=0.03, formants=((700, 1500), (500, 1100)), bright=0.8)


@sfx('purr', 0.35, aliases=('purring',))
def _purr(r, dur=2.0):
    """Мурчание: низкий шум, амплитудная модуляция ~25 Гц (без устойчивого тона)."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    carrier = _filt(_noise(n, r), 35, 420, order=2)
    jit = np.cumsum(r.normal(0, 0.15, n)) / SR * 0.5
    am = (0.5 + 0.5 * np.sin(2 * np.pi * (25 * t + jit))) ** 1.4
    breath = 0.8 + 0.2 * np.sin(2 * np.pi * 0.45 * t)
    return carrier * (0.35 + 0.65 * am) * breath * _bump(n, 0.3, 0.4)


# ---------------------------------------------------------------- сведение дорожки
def _read_wav(path):
    with wave.open(path, 'rb') as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw != 2:
        raise ValueError('ожидается 16-бит WAV: %s' % path)
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    if sr != SR:
        raise ValueError('ожидается %d Гц, а у %s - %d (голос должен быть 24 кГц)' % (SR, path, sr))
    return x


def write_wav(path, x, sr=SR):
    y = np.clip(x, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((y * 32767).astype(np.int16).tobytes())


def _voice_env(v, win=0.05):
    k = int(win * SR)
    e = np.sqrt(np.convolve(v * v, np.ones(k) / k, 'same'))
    return np.clip(e / 0.12, 0, 1)


def _norm_event(ev, kind):
    if isinstance(ev, dict):
        return ev
    if kind == 'voice':
        return {'t': ev[0], 'wav': ev[1], 'gain': ev[2] if len(ev) > 2 else 1.0}
    return {'t': ev[0], 'name': ev[1], 'gain': ev[2] if len(ev) > 2 else 1.0, 'kw': ev[3] if len(ev) > 3 else {}}


def mix_track(duration, voice_events=(), sfx_events=(), out=None, loudness=-18.0, duck=0.35, seed=0):
    """Свести дорожку длиной duration секунд. Голос громче sfx; под голосом sfx притушаются на `duck` (0..1).
    out: путь к WAV - запишет и нормализует по громкости (ffmpeg loudnorm, 2 прохода, I=loudness LUFS).
    Возвращает numpy float32 (24 кГц mono) - до loudnorm."""
    n = int(round(duration * SR))
    voice = np.zeros(n, np.float32)
    for ev in voice_events:
        e = _norm_event(ev, 'voice')
        _place(voice, _read_wav(e['wav']), e['t'], e.get('gain', 1.0))
    fx = np.zeros(n, np.float32)
    for i, ev in enumerate(sfx_events):
        e = _norm_event(ev, 'sfx')
        nm = e['name']
        if isinstance(nm, np.ndarray):
            x = nm.astype(np.float32)
        else:
            x = render(nm, seed=e.get('seed', zlib.crc32(nm.encode()) + seed + i * 7919), **e.get('kw', {}))
        _place(fx, x * SFX_REF, e['t'], e.get('gain', 1.0))
    if duck > 0 and np.any(voice):
        env = _voice_env(voice)
        fx *= (1 - duck * env).astype(np.float32)
    mix = voice + fx
    pk = float(np.max(np.abs(mix))) if n else 0.0
    if pk > 0.97:
        mix = np.tanh(mix * 1.0 / pk * 1.2) / np.tanh(1.2) * 0.97
    fin = min(n, int(0.02 * SR))
    if fin > 1:
        mix[:fin] *= np.linspace(0, 1, fin)
        mix[-fin:] *= np.linspace(1, 0, fin)
    mix = mix.astype(np.float32)
    if out:
        _write_normalized(out, mix, loudness)
    return mix


def _write_normalized(out, mix, loudness):
    tmp = tempfile.mkdtemp(prefix='sfxmix_')
    raw = os.path.join(tmp, 'raw.wav')
    write_wav(raw, mix)
    try:
        flt = 'loudnorm=I=%g:TP=-1.5:LRA=11:print_format=json' % loudness
        p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', raw, '-af', flt, '-f', 'null', '-'], capture_output=True, text=True)
        txt = p.stderr
        j = json.loads(txt[txt.rindex('{'):txt.rindex('}') + 1])
        flt2 = ('loudnorm=I=%g:TP=-1.5:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true'
                % (loudness, j['input_i'], j['input_tp'], j['input_lra'], j['input_thresh'], j['target_offset']))
        subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-i', raw, '-af', flt2, '-ar', str(SR), '-ac', '1', '-c:a', 'pcm_s16le', out], check=True)
    except Exception:
        os.replace(raw, out)      # без нормализации (тишина/ошибка ffmpeg)
    finally:
        for f in os.listdir(tmp):
            try:
                os.remove(os.path.join(tmp, f))
            except OSError:
                pass
        try:
            os.rmdir(tmp)
        except OSError:
            pass


def demo(path):
    """Все звуки подряд (для проверки на музыку/тоны и на слух)."""
    ev, t = [], 0.3
    for nm in names():
        ev.append((t, nm))
        t += {'rain': 3.2, 'wind': 3.2, 'water_stream': 2.2, 'purr': 2.2, 'chew': 1.6, 'knife_board': 1.4}.get(nm, 1.2)
    mix_track(t + 0.5, [], ev, out=path)
    return t + 0.5


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == 'demo':
        print('длина', demo(sys.argv[2] if len(sys.argv) > 2 else '/tmp/sfx_demo.wav'), 'с;', len(names()), 'звуков')
    else:
        print('\n'.join(names()))
