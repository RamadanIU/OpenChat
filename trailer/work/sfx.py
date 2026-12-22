# -*- coding: utf-8 -*-
"""motionkit.sfx: естественные НЕМУЗЫКАЛЬНЫЕ звуки действия из отфильтрованного шума.
Никаких тонов, мелодий, звона и ритмичных повторов: только шум с огибающей (шаги, шлёп, плюх,
шорох, стук, порыв ветра). Это соответствует правилу скилла «без музыки».

    from motionkit import sfx
    tr = sfx.Track(duration=42.0)
    tr.add('step', 1.20); tr.add('step', 1.75, gain=.8)
    tr.add('thump', 3.63)          # падение
    tr.add('whoosh', 3.30)         # взмах/полёт
    tr.steps(t0=5.0, t1=8.0, every=.53)   # шаги на отрезке
    tr.save('work/sfx.wav')
    sfx.mix_voice('work/voice.wav', 'work/sfx.wav', 'work/mix.wav')   # голос + звуки, громкость голоса главная

Звуки: step, step_soft, thump, plop, splash, whoosh, rustle, knock, pat, scrape, slide, wind, crunch, drip_soft,
door, sand_step, pour.
"""
import math
import subprocess
import wave
import numpy as np

SR = 24000


def _noise(n, seed):
    return np.random.default_rng(seed).standard_normal(n).astype(np.float32)


def _band(x, lo, hi, tilt=0.0):
    """Полосовой фильтр в частотной области (мягкие края). tilt>0 — больше низов."""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    m = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) * 1 / (1 + (f / hi) ** 4)
    if tilt: m = m * (np.maximum(f, 20) / 1000.0) ** (-tilt)
    return np.fft.irfft(X * m, len(x)).astype(np.float32)


def _env(n, attack=.004, decay=.12, sustain=0.0, hold=0.0):
    t = np.arange(n) / SR
    e = np.where(t < attack, t / max(attack, 1e-4), 1.0)
    e = e * np.where(t < attack + hold, 1.0, np.exp(-(t - attack - hold) / max(decay, 1e-4)) * (1 - sustain) + sustain)
    return e.astype(np.float32)


def _norm(x, peak=.9):
    m = np.max(np.abs(x)) or 1; return (x / m * peak).astype(np.float32)


def make(name, seed=0, length=None):
    rnd = np.random.default_rng(seed)
    if name in ('step', 'sand_step', 'step_soft'):
        n = int(.16 * SR); x = _band(_noise(n, seed), 90, 1800 if name != 'sand_step' else 4500, .3) * _env(n, .003, .035)
        if name == 'sand_step': x += _band(_noise(n, seed + 1), 1500, 7000) * _env(n, .01, .06) * .5
        return _norm(x, .5 if name == 'step_soft' else .75)
    if name == 'thump':           # падение тела/мешка
        n = int(.45 * SR); x = _band(_noise(n, seed), 35, 400, .8) * _env(n, .004, .09)
        x += _band(_noise(n, seed + 2), 300, 2500) * _env(n, .002, .03) * .4
        return _norm(x, .95)
    if name == 'plop':            # мягкий «плюх»
        n = int(.3 * SR); x = _band(_noise(n, seed), 120, 900, .4) * _env(n, .01, .06); return _norm(x, .7)
    if name == 'splash':
        n = int(.9 * SR); x = _band(_noise(n, seed), 600, 9000) * _env(n, .01, .22)
        x += _band(_noise(n, seed + 3), 80, 600) * _env(n, .003, .07) * .7; return _norm(x, .8)
    if name == 'whoosh':          # взмах / пролёт
        n = int(.5 * SR); t = np.arange(n) / SR; e = np.sin(np.pi * t / t[-1]) ** 2
        x = _band(_noise(n, seed), 250, 3000) * e; return _norm(x, .45)
    if name == 'rustle':          # шорох ткани/листьев
        n = int(.7 * SR); g = np.abs(_band(_noise(n, seed + 9), 2, 25)); g /= g.max() or 1
        x = _band(_noise(n, seed), 1500, 8000) * g * _env(n, .05, .4, hold=.2); return _norm(x, .35)
    if name == 'knock':           # стук костяшкой по дереву (один удар; три удара — tr.add трижды)
        n = int(.18 * SR); x = _band(_noise(n, seed), 150, 1400, .2) * _env(n, .001, .025); return _norm(x, .8)
    if name == 'door':            # дверь закрылась/открылась (глухо)
        n = int(.5 * SR); x = _band(_noise(n, seed), 60, 700, .6) * _env(n, .005, .08)
        x += _band(_noise(n, seed + 1), 800, 3000) * _env(n, .02, .2, hold=.05) * .15; return _norm(x, .8)
    if name == 'pat':             # похлопывание/отряхивание
        n = int(.1 * SR); x = _band(_noise(n, seed), 400, 4000) * _env(n, .001, .015); return _norm(x, .5)
    if name in ('scrape', 'slide'):
        n = int((.6 if name == 'scrape' else .9) * SR); t = np.arange(n) / SR
        x = _band(_noise(n, seed), 500, 5000) * np.clip(np.sin(np.pi * t / t[-1]), 0, 1) ** .7; return _norm(np.nan_to_num(x), .35)
    if name == 'wind':            # порыв ветра (length — длительность)
        L = length or 3.0; n = int(L * SR); t = np.arange(n) / SR
        g = .5 + .5 * np.abs(_band(_noise(n, seed + 5), .5, 3)); g /= g.max() or 1
        x = _band(_noise(n, seed), 120, 1800, .5) * g * np.clip(np.sin(np.pi * t / t[-1]), 0, 1) ** .8; return _norm(np.nan_to_num(x), .35)
    if name == 'crunch':
        n = int(.25 * SR); x = np.zeros(n, np.float32)
        for k in range(6):
            p = int(rnd.uniform(0, .18) * SR); m = int(.03 * SR)
            x[p:p + m] += _band(_noise(m, seed + k), 1000, 6000) * _env(m, .001, .008)
        return _norm(x, .5)
    if name == 'drip_soft':       # мягкая капля (широкополосная, без тона)
        n = int(.12 * SR); x = _band(_noise(n, seed), 600, 3000) * _env(n, .001, .02); return _norm(x, .3)
    if name == 'pour':            # льётся вода (length)
        L = length or 1.5; n = int(L * SR); t = np.arange(n) / SR
        g = .6 + .4 * np.abs(_band(_noise(n, seed + 7), 3, 30)); x = _band(_noise(n, seed), 400, 6000) * g * np.minimum(1, t / .1) * np.minimum(1, (t[-1] - t) / .2)
        return _norm(x, .35)
    raise KeyError(name)


class Track:
    def __init__(self, duration):
        self.buf = np.zeros(int(duration * SR) + SR, np.float32)

    def add(self, name, t, gain=1.0, seed=None, length=None):
        s = make(name, seed if seed is not None else int(t * 1000) % 9973, length)
        i = int(t * SR); j = min(len(self.buf), i + len(s))
        if i < len(self.buf): self.buf[i:j] += s[:j - i] * gain
        return self

    def steps(self, t0, t1, every=.5, name='step', gain=.6, jitter=.03):
        """Шаги на отрезке (every — интервал шага; для walk с cad=c: every = 0.5/c)."""
        k = 0; t = t0
        while t < t1:
            self.add(name, t + jitter * math.sin(k * 2.3), gain * (.85 + .15 * math.sin(k * 1.7)), seed=k + 11)
            t += every; k += 1
        return self

    def save(self, path, peak=.6):
        x = self.buf; m = np.max(np.abs(x))
        if m > peak: x = x / m * peak
        pcm = (np.clip(x, -1, 1) * 32767).astype('<i2')
        with wave.open(path, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
        return path


def mix_voice(voice_wav, sfx_wav, out, sfx_gain=.45):
    """Голос + звуки (звуки заметно тише), затем нормализация громкости."""
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', voice_wav, '-i', sfx_wav, '-filter_complex',
                    '[1:a]volume=%.2f[s];[0:a][s]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-18:TP=-2' % sfx_gain,
                    '-ar', '48000', out], check=True)
    return out


SOUNDS = ['step', 'step_soft', 'sand_step', 'thump', 'plop', 'splash', 'whoosh', 'rustle', 'knock', 'door', 'pat',
          'scrape', 'slide', 'wind', 'crunch', 'drip_soft', 'pour']


def tonal_check(wav_path, win=.25, ratio=60.0):
    """Грубая проверка дорожки звуков на устойчивые тоны (признак музыки/звона).
    Возвращает список подозрительных моментов (сек). Проверяй дорожку ЗВУКОВ (не голос)."""
    with wave.open(wav_path) as w:
        sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32)
        if w.getnchannels() > 1: x = x.reshape(-1, w.getnchannels()).mean(1)
    n = int(win * sr); bad = []
    for i in range(0, len(x) - n, n):
        seg = x[i:i + n]
        if np.sqrt(np.mean(seg ** 2)) < 200: continue
        X = np.abs(np.fft.rfft(seg * np.hanning(n))) ** 2
        sm = np.convolve(X, np.ones(41) / 41, 'same') + 1e-9
        if (X / sm).max() > ratio: bad.append(round(i / sr, 2))
    return bad
