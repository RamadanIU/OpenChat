# -*- coding: utf-8 -*-
"""pipeline.py - сборка шортса целиком: озвучка -> тайминг по РЕАЛЬНЫМ WAV -> кадры (2 процесса) -> ffmpeg -> звук -> проверки.

Минимальный скрипт шортса (см. README.md, там полный шаблон):

    import sys; sys.path.insert(0, '/home/user/OpenChat')
    from shorts.common import pipeline as pl, chars, sets, paper as pp

    def hook(c):                                   # c = Ctx: c.cv холст, c.t время в бите, c.cam камера, c.dur длина бита
        c.back(sets.ROOM)                          # задние слои комнаты
        with c.world():                            # плоскость героев (камера применена)
            chars.YUSUF.draw(c.cv, 540, 1480, 1.0, chars.idle(c.t), c.t)
        c.front(sets.ROOM)                         # размытый передний план

    SHORT = pl.Short('s01_demo', plaque='Родителям: учим делиться',
                     beats=[pl.Beat('hook', hook, window=2.0, lines=[pl.Line('narrator', 'Юсуф нашёл финик.')],
                                    sfx=[(0.3, 'rustle_paper')])])
    if __name__ == '__main__':
        pl.main(SHORT)            # python3 s01.py --preview | --dry | --still 3.5 | (без флагов - полная сборка 1080x1920)

Время: бит длится max(window, lead + голос + паузы). Дальше всё сдвигается. Итог 30-40 с.
Стандартная концовка (4 с: Юсуф и Финик машут, плашка про Telegram, голос рассказчика) добавляется САМА.
"""
import argparse
import contextlib
import json
import math
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
import time
import traceback
from dataclasses import dataclass, field

import numpy as np
import skia

from . import paper as pp
from . import sets, chars, sfx as sfxmod
from .paper import clamp01, lerp

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
FPS = 30
SAFE_TOP, SAFE_BOTTOM = 430, 1560            # действие - между этими y; нижние 15% (y>1632) спокойные
PLAQUE_Y0, PLAQUE_Y1 = 190, 420              # плашка для родителей
PLAQUE_CY = (PLAQUE_Y0 + PLAQUE_Y1) / 2
END_PLAQUE = 'Полная серия — в Telegram, ссылка в профиле'
END_VOICE = 'Полную историю смотрите в нашем Telegram-канале.'
END_DUR = 4.0
CHUNK_SEC = 2.0


# ====================================================================== описание шортса
@dataclass
class Line:
    """Реплика: char из tts_service.CAST ('narrator', 'yusuf', 'maryam', 'hasan', 'neighbor', 'friend1..3', 'mom')."""
    char: str
    text: str
    style: str = ''          # дополнительная интонация (по-английски), напр. 'whispering, scared'
    gap: float = -1.0        # пауза перед репликой (с); -1 = по умолчанию (0.25)


@dataclass
class Beat:
    """Бит = один кадр-сцена. draw(ctx) рисует кадр; window - минимальная длина (с); lines - голос; sfx - звуки.
    sfx: список (t, name[, gain[, kwargs]]) с t от начала бита, либо функция beat -> такой список (там доступны
    beat.line_t[i] - начало i-й реплики и beat.line_end[i] - конец (от начала бита), beat.dur).
    cam: None | список [(t, sets.Camera(...)), ...] | функция t -> Camera.  trans: 'cut'|'slide'|'up'|'fade'|'hole'."""
    name: str
    draw: object
    window: float = 2.0
    lines: tuple = ()
    lead: float = 0.3
    pause: float = 0.5
    sfx: object = ()
    cam: object = None
    trans: str = 'cut'
    trans_dur: float = 0.45
    tilt: bool = True
    # заполняется при планировании:
    t0: float = 0.0
    dur: float = 0.0
    line_t: list = field(default_factory=list)
    line_end: list = field(default_factory=list)
    line_wav: list = field(default_factory=list)


class Short:
    def __init__(self, name, plaque, beats, out_dir=None, fps=FPS, end_card=True, expect_len=(30.0, 40.0)):
        self.name, self.plaque, self.fps, self.expect_len = name, plaque, fps, expect_len
        self.out_dir = out_dir or os.path.join(os.path.dirname(HERE), name, 'out')
        self.beats = list(beats)
        if end_card:
            self.beats.append(end_card_beat())


class Timeline:
    def __init__(self, short, beats, total, voice_events, sfx_events, lines):
        self.short, self.beats, self.total = short, beats, total
        self.voice_events, self.sfx_events = voice_events, sfx_events
        self.lines = lines                    # [(char, t0, t1, env@fps)]
        self.frames = int(round(total * short.fps))

    def locate(self, T):
        for i, b in enumerate(self.beats):
            if T < b.t0 + b.dur - 1e-9:
                return i, max(0.0, T - b.t0)
        return len(self.beats) - 1, self.beats[-1].dur

    def amp(self, char, T):
        """Громкость голоса персонажа в момент T (0..1) - для кивка/покачивания говорящего (лиц нет, говорит тело)."""
        for ch, a, b, env in self.lines:
            if ch == char and a <= T < b:
                i = int((T - a) * self.short.fps)
                return float(env[min(i, len(env) - 1)])
        return 0.0


def _wav_env(path, fps):
    import wave
    with wave.open(path, 'rb') as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768.0
    k = int(sr / fps)
    n = max(1, len(x) // k)
    r = np.sqrt(np.mean(x[:n * k].reshape(n, k) ** 2, axis=1)) if len(x) >= k else np.array([0.0])
    r = r / (np.percentile(r, 95) + 1e-6)
    r = np.convolve(np.clip(r, 0, 1), [0.25, 0.5, 0.25], 'same')
    return r.astype(np.float32)


def plan(short, dry=False, tighten=1.0, verbose=True):
    """Озвучить все реплики (из кэша или через очередь TTS), посчитать тайминг по реальным длительностям."""
    from . import tts_service as tts
    t, lines_env, voice_events, sfx_events = 0.0, [], [], []
    beats = short.beats
    for b in beats:
        b.t0 = t
        tt = b.lead * tighten
        b.line_t, b.line_end, b.line_wav = [], [], []
        for ln in b.lines:
            gap = (0.25 if ln.gap < 0 else ln.gap) * tighten if b.line_t else 0.0
            tt += gap
            if dry:
                d, wav = max(0.8, len(ln.text) / 13.0), None
            else:
                wav = tts.say(ln.char, ln.text, ln.style)
                d = tts.duration(wav)
            b.line_t.append(tt)              # от начала бита
            b.line_end.append(tt + d)
            b.line_wav.append(wav)
            tt += d
        b.dur = max(b.window, tt + b.pause * tighten)
        t += b.dur
    total = math.ceil(t * short.fps) / short.fps
    for b in beats:
        for ln, a, e, wav in zip(b.lines, b.line_t, b.line_end, b.line_wav):
            a, e = b.t0 + a, b.t0 + e
            if wav:
                voice_events.append((a, wav))
                lines_env.append((ln.char, a, e, _wav_env(wav, short.fps)))
            else:
                lines_env.append((ln.char, a, e, np.full(int((e - a) * short.fps) + 2, 0.5, np.float32)))
        # sfx: t от начала бита; callable получает бит (line_t/line_end/dur - от начала бита)
        items = b.sfx(b) if callable(b.sfx) else b.sfx
        for ev in items:
            ev = list(ev)
            ev[0] = b.t0 + ev[0]
            sfx_events.append(tuple(ev))
    tl = Timeline(short, beats, total, voice_events, sfx_events, lines_env)
    if verbose:
        print('тайминг: %d битов, итого %.2f с (%d кадров @%d fps)' % (len(beats), total, tl.frames, short.fps))
        for b in beats:
            print('  %-14s %6.2f .. %6.2f  (%.2f с)%s' % (b.name, b.t0, b.t0 + b.dur, b.dur, '  голос: %d' % len(b.lines) if b.lines else ''))
        if not dry and short.expect_len and not short.expect_len[0] <= total <= short.expect_len[1]:
            print('  ВНИМАНИЕ: длина %.1f с вне 30-40 с. %s' % (total, 'Сократите паузы/окна, добавьте Line.style="a bit faster" или сожмите текст.' if total > 40 else 'Добавьте бит/паузу/реплику.'))
    return tl


def plan_fit(short, dry=False, verbose=True):
    """plan() + автоподжатие пауз, если вышло > 40 с (0.8, 0.6, 0.45, 0.3 от пауз)."""
    for f in (1.0, 0.8, 0.6, 0.45, 0.3):
        tl = plan(short, dry, f, verbose=(verbose and f == 1.0))
        if tl.total <= 40.0 or dry or not short.expect_len:
            if f != 1.0 and verbose:
                print('  паузы сжаты до %.0f%% -> %.2f с' % (f * 100, tl.total))
            return tl
    return tl


# ====================================================================== контекст кадра
class Ctx:
    """Что получает draw(ctx): cv - холст (логические координаты 1080x1920), t - время в бите (с), T - общее время,
    u - прогресс бита 0..1, dur - длина бита, cam - камера на этот момент, beat, tl, fps."""

    def __init__(self, cv, arr, beat, bi, t, T, tl, cam):
        self.cv, self.arr, self.beat, self.bi, self.t, self.T, self.tl, self.cam = cv, arr, beat, bi, t, T, tl, cam
        self.dur, self.u, self.fps = beat.dur, clamp01(t / max(beat.dur, 1e-6)), tl.short.fps
        self._sharp = []

    @contextlib.contextmanager
    def world(self, depth=1.0):
        """with c.world(): ... - рисовать в плоскости героев (камера применена; depth<1 дальше, >1 ближе)."""
        self.cv.save()
        self.cam.apply(self.cv, depth)
        try:
            yield
        finally:
            self.cv.restore()

    def back(self, setobj, mood=None, amount=0.0, **kw):
        """Задние слои набора (sets.ROOM / sets.YARD): mood 'anger'|'calm'|'heavy'|'warm', amount 0..1."""
        setobj.draw_back(self.cv, self.t, self.cam, mood, amount, **kw)

    def front(self, setobj):
        setobj.draw_fg(self.cv, self.t, self.cam)

    def sharp(self, fn):
        """fn(canvas) выполнится ПОСЛЕ tilt-shift (текст, плашки, значки должны остаться резкими)."""
        self._sharp.append(fn)

    def talk(self, char):
        """0..1 - громкость голоса персонажа сейчас. Лиц нет: «говорит» тело - кивок/подъём/наклон головы по этому числу."""
        return self.tl.amp(char, self.T)

    def line_active(self, i=0):
        b = self.beat
        return i < len(b.line_t) and b.line_t[i] <= self.t < b.line_end[i]

    def since(self, i=0):
        """Секунд от начала i-й реплики бита (отриц. - ещё не началась)."""
        return self.t - self.beat.line_t[i] if i < len(self.beat.line_t) else -1.0


def _beat_cam(b, t):
    c = b.cam
    if c is None:
        return sets.Camera(t=t)
    if callable(c):
        cam = c(t)
        cam.t = t
        return cam
    return sets.cam_keys(t, c)


# ====================================================================== стандартные элементы: плашка родителям и концовка
def plaque_lines(text):
    # ширина 920 и запас по кеглю до 48: длинные плашки (~55 знаков) не должны молча терять последние слова
    return pp.fit_lines(text, 920, sizes=(76, 72, 68, 64, 60, 56, 54, 52, 50, 48), max_lines=2)


def _plaque_sprite(text):
    size, lines = plaque_lines(text)
    wmax = max(pp.text_width(l, size) for l in lines)
    wdt = wmax + 92
    hgt = size * 1.18 * (len(lines) - 1) + size * 0.95 + 68

    def fn(cv):
        pp.label_card(cv, lines, 0, 0, size=size, color='cream', seed=5, lift=10)
    return pp.bake(('PLAQUE', text, size), fn, (-wdt / 2 - 6, -hgt / 2 - 6, wdt / 2 + 6, hgt / 2 + 6))


def draw_plaque(cv, text, T):
    """Плашка для родителей: 2 строки 64-76 px на бумажной карточке, y 190-420, весь ролик. Въезжает сверху с пружинкой."""
    sp = _plaque_sprite(text)
    k = clamp01(T / 0.9)
    dy = -(1 - pp.ease_out_back(k)) * 460 if k < 1 else 0.0
    rot = 2.5 * pp.damped(T, 1.0, 3.0, 3.0) if T < 2.5 else 0.0
    sp.draw(cv, W / 2, PLAQUE_CY + dy, rot, 1, 1, shadow=1.0)


def _end_bg(cv):
    sky = skia.Paint()
    sky.setShader(skia.GradientShader.MakeLinear([(0, -100), (0, 1300)], [skia.Color(*pp.C('sky')), skia.Color(*pp.C('cream'))]))
    cv.drawRect(skia.Rect(-100, -100, W + 100, H + 100), sky)
    pp.sheet(cv, pp.ellipse(830, 560, 120, 120, seed=3), 'glow', seed=3, lift=0, shadow=False, line_w=2.4)
    for i, (x, y, w) in enumerate(((220, 650, 300), (760, 760, 260))):
        pp.sheet(cv, pp.cloud(x, y, w, w * 0.45, seed=i + 2), 'cream', seed=i + 20, lift=2, line_w=2.4)
    for i, (yb, col, amp, ph) in enumerate(((1240, 'sand', 34, 0.6), (1360, 'olive', 44, 2.0), (1500, pp.mix('olive', 'sand', 0.5), 30, 4.0))):
        pts = [(x, yb + amp * math.sin(x / 190.0 + ph) + amp * 0.4 * math.sin(x / 71.0 + ph)) for x in range(-120, W + 140, 24)]
        pts += [(W + 140, H + 140), (-120, H + 140)]
        pp.sheet(cv, pp.outline(np.array(pts), 0.0015, seed=30 + i, step=6), col, seed=30 + i, lift=6 + 2 * i, line_w=2.8)


_END_BG = None
END_LINES_TXT = ('Полная серия — в Telegram,', 'ссылка в профиле')
END_LINES = (next(sz for sz in (72, 68, 64, 60, 56, 52) if max(pp.text_width(l, sz) for l in END_LINES_TXT) <= 920), list(END_LINES_TXT))


def _paper_plane(cv, x, y, rot, s=1.0):
    cv.save()
    cv.translate(x, y)
    cv.rotate(rot)
    cv.scale(s, s)
    pp.sheet(cv, pp.poly(((-70, 6), (74, -34), (6, 40)), r=(4, 4, 4), seed=61), 'cream', seed=61, lift=5, line_w=2.6)
    pp.part(cv, pp.poly(((-70, 6), (74, -34), (-10, 14)), r=(3, 3, 3), seed=62), 'calm', seed=62, lift=2.2, line_w=2.2)
    pp.part(cv, pp.poly(((-10, 14), (74, -34), (6, 40)), r=(3, 3, 3), seed=63), 'sky', seed=63, lift=1.5, line_w=2.2)
    cv.restore()


def draw_end_card(c):
    """Одинаковая для всех роликов концовка: Юсуф машет рукой, Финик - лапой, плашка про Telegram."""
    global _END_BG
    cv, t = c.cv, c.t
    if _END_BG is None:
        _END_BG = sets.Layer(('endcard', 'bg'), _end_bg, 0.6, bbox=(-140, -140, W + 140, H + 140), opaque=True)
    _END_BG.draw(cv, sets.Camera(t=t))
    with c.world():
        s = 1 + 0.012 * math.sin(t * 1.4)
        chars.YUSUF.draw(cv, 300, 1470, 1.2, chars.wave(t / 0.85, facing=-1).with_(head_tilt=-3 + 2 * math.sin(t * 2)), t)
        cp = chars.CatPose(facing=1, pitch=0.0, paw=1.0 + 0.38 * math.sin(2 * math.pi * t / 0.8), head_tilt=4 * math.sin(t * 2.2),
                           tail_wag=18, tail_freq=1.4, ears=-0.2)
        chars.CAT.draw(cv, 790, 1480, 1.3 * s, cp, t)
    # плашка: пружинка при появлении, потом лёгкое парение
    k = pp.spring(clamp01((t - 0.15) / 0.55) * 1.9, 1.0, 0.34) if t > 0.15 else 0.0
    fl = 5 * math.sin(t * 1.6)
    size, lines = END_LINES

    def card(cv2):
        if k <= 0.01:
            return
        cv2.save()
        cv2.translate(W / 2, 820 + fl)
        cv2.scale(0.6 + 0.4 * k, 0.6 + 0.4 * k)
        cv2.rotate(-1.2 + 1.2 * math.sin(t * 0.9))
        pp.label_card(cv2, lines, 0, 0, size=size, color='cream', seed=9, lift=12)
        cv2.restore()
    c.sharp(card)
    pk = clamp01((t - 0.5) / 0.6)
    c.sharp(lambda cv2: _paper_plane(cv2, 880 - 40 * (1 - pp.ease_out(pk)), 1010 + 8 * math.sin(t * 2.0) - 60 * (1 - pp.ease_out(pk)), -14 + 5 * math.sin(t * 1.7), 0.9 * pp.ease_out(pk)) if pk > 0 else None)


def end_card_beat():
    return Beat('endcard', draw_end_card, window=END_DUR, lines=(Line('narrator', END_VOICE),), lead=0.3, pause=0.15,
                sfx=[(0.12, 'pshik', 0.7)], trans='slide', trans_dur=0.5)


# ====================================================================== переходы между битами (бумажные листы)
def _blit_old(cv, img, dx=0.0, dy=0.0, paint=None):
    cv.save()
    cv.translate(dx, dy)
    cv.scale(W / img.width(), H / img.height())      # картинка в физических пикселях (preview 540x960) -> логические 1080x1920
    cv.drawImage(img, 0, 0, skia.SamplingOptions(skia.FilterMode.kLinear), paint)
    cv.restore()


def _transition(c, old_img, bi):
    b = c.beat
    if b.trans == 'cut' or bi == 0 or old_img is None or c.t >= b.trans_dur:
        return
    k = pp.ease_in_out(clamp01(c.t / b.trans_dur))
    cv = c.cv
    cv.save()
    if b.trans in ('slide', 'up'):
        dx, dy = (-W * 1.04 * k, 0) if b.trans == 'slide' else (0, -H * 1.04 * k)
        # тень листа на новый кадр
        sp = skia.Paint(AntiAlias=True)
        sp.setColor(skia.Color(*pp.WORLD.shadow, 255))
        sp.setAlphaf(0.40 * (1 - 0.4 * k))
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 16))
        cv.drawRect(skia.Rect(dx + 12, dy + 12, dx + W + 22 + 14, dy + H + 22 + 14), sp)
        _blit_old(cv, old_img, dx, dy)
        rim = pp.P('cream', 0.7, w=3)
        if b.trans == 'slide':
            cv.drawLine(dx + W, 0, dx + W, H, rim)
        else:
            cv.drawLine(0, dy + H, W, dy + H, rim)
    elif b.trans == 'fade':
        p = skia.Paint()
        p.setAlphaf(1 - k)
        _blit_old(cv, old_img, 0, 0, p)
    elif b.trans == 'hole':      # бумажная дырка: старый лист с растущим круглым вырезом
        r = (1 + 1.25 * k) * math.hypot(W, H) / 2 * k + 1
        path = skia.Path()
        path.addRect(skia.Rect(0, 0, W, H))
        path.addCircle(W / 2, H / 2, r)
        path.setFillType(skia.PathFillType.kEvenOdd)
        sp = skia.Paint(AntiAlias=True)
        sp.setColor(skia.Color(*pp.WORLD.shadow, 255))
        sp.setAlphaf(0.35)
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
        cv.save()
        cv.translate(8, 10)
        cv.clipPath(path, skia.ClipOp.kIntersect, True)
        cv.drawPaint(sp)
        cv.restore()
        cv.save()
        cv.clipPath(path, skia.ClipOp.kIntersect, True)
        _blit_old(cv, old_img)
        cv.restore()
        cv.drawCircle(W / 2, H / 2, r, pp.P('cream', 0.8, w=3))
    cv.restore()


# ====================================================================== рендер кадра
_PROC = {}


def _surface(scale):
    if _PROC.get('scale') != scale:
        pp.set_render_scale(scale)
        surf, cv, arr = pp.make_surface(W, H, scale)
        _PROC.update(scale=scale, surf=surf, cv=cv, arr=arr, tilt=pp.TiltShift(arr.shape[1], arr.shape[0], scale=scale), old={})
    return _PROC['cv'], _PROC['arr']


def _draw_beat(tl, bi, t, T, cv, arr):
    b = tl.beats[bi]
    cv.save()
    cv.clear(skia.Color(*pp.C('cream')))
    ctx = Ctx(cv, arr, b, bi, t, T, tl, _beat_cam(b, t))
    b.draw(ctx)
    cv.restore()
    return ctx


def _old_still(tl, bi, cv, arr):
    """Последний кадр предыдущего бита (до пост-обработки) как картинка - для перехода."""
    cache = _PROC['old']
    if bi not in cache:
        pb = tl.beats[bi - 1]
        tt = max(0.0, pb.dur - 1.0 / tl.short.fps)
        _draw_beat(tl, bi - 1, tt, pb.t0 + tt, cv, arr)
        cache[bi] = skia.Image.fromarray(arr.copy(), colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kOpaque_AlphaType)
    return cache[bi]


def render_frame(tl, T, scale=1.0):
    """Один готовый кадр (RGBA uint8, без зерна/виньетки - их добавляет ffmpeg). Возвращает массив (используется повторно!)."""
    cv, arr = _surface(scale)
    bi, t = tl.locate(T)
    b = tl.beats[bi]
    old = None
    if bi > 0 and b.trans != 'cut' and t < b.trans_dur:
        old = _old_still(tl, bi, cv, arr)
    ctx = _draw_beat(tl, bi, t, T, cv, arr)
    if old is not None:
        _transition(ctx, old, bi)
    if b.tilt:
        _PROC['tilt'](arr)
    for fn in ctx._sharp:
        cv.save()
        fn(cv)
        cv.restore()
    draw_plaque(cv, tl.short.plaque, T)
    return arr


def texture_path(out_dir, scale):
    p = os.path.join(out_dir, 'work', 'texture_%d.png' % int(scale * 1000))
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        import PIL.Image
        PIL.Image.fromarray(pp.paper_texture(int(round(W * scale)), int(round(H * scale)))[..., :3]).save(p)
    return p


def _ffmpeg_chunk_cmd(out, w, h, fps, tex, nframes, threads=2):
    fc = '[0:v]format=gbrp[a];[1:v]format=gbrp[b];[a][b]blend=all_mode=multiply:shortest=1,format=yuv420p[v]'
    return ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-nostats',
            '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '%dx%d' % (w, h), '-r', str(fps), '-i', '-',
            '-loop', '1', '-framerate', str(fps), '-i', tex,
            '-filter_complex', fc, '-map', '[v]', '-frames:v', str(nframes),
            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-g', str(fps), '-keyint_min', str(fps), '-sc_threshold', '0',
            '-pix_fmt', 'yuv420p', '-threads', str(threads), '-movflags', '+faststart', out]


_G = {}


def _worker(job):
    idx, f0, f1, out = job
    tl, scale, fps, tex = _G['tl'], _G['scale'], _G['fps'], _G['tex']
    t_draw = t_wr = 0.0
    try:
        w, h = int(round(W * scale)), int(round(H * scale))
        proc = subprocess.Popen(_ffmpeg_chunk_cmd(out, w, h, fps, tex, f1 - f0), stdin=subprocess.PIPE)
        for f in range(f0, f1):
            t1 = time.time()
            arr = render_frame(tl, f / fps, scale)
            t2 = time.time()
            proc.stdin.write(arr.data)
            t_draw += t2 - t1
            t_wr += time.time() - t2
        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError('ffmpeg rc=%d' % rc)
        return idx, f1 - f0, t_draw, t_wr, None
    except Exception:
        return idx, 0, t_draw, t_wr, traceback.format_exc()


def warm_up(tl, scale=1.0, verbose=True):
    """Один раз в родителе нарисовать по кадру из каждого бита (и переход): спрайты запекаются ОДИН раз, процессы пула
    получают их по fork без пересчёта (вдвое меньше CPU на общей машине)."""
    t0 = time.time()
    for bi, b in enumerate(tl.beats):
        for t in (min(b.dur * 0.5, b.dur - 0.05), min(0.1, b.dur / 2)):
            render_frame(tl, b.t0 + t, scale)
    if verbose:
        print('  прогрев кэша спрайтов: %.1f с' % (time.time() - t0))


def render_video(tl, out_dir, scale=1.0, jobs=2, frames=None, verbose=True):
    """Параллельный рендер кусками по CHUNK_SEC с, ffmpeg на каждом куске, затем конкатенация без перекодирования.
    Возвращает (путь к video_only.mp4, статистика)."""
    fps = tl.short.fps
    f_all = tl.frames if frames is None else frames[1]
    f_beg = 0 if frames is None else frames[0]
    step = int(CHUNK_SEC * fps)
    wdir = os.path.join(out_dir, 'work', 'chunks')
    shutil.rmtree(wdir, ignore_errors=True)
    os.makedirs(wdir)
    jobs_l = []
    for i, f0 in enumerate(range(f_beg, f_all, step)):
        jobs_l.append((i, f0, min(f_all, f0 + step), os.path.join(wdir, 'c%04d.mp4' % i)))
    _G.update(tl=tl, scale=scale, fps=fps, tex=texture_path(out_dir, scale))
    warm_up(tl, scale, verbose)
    t0 = time.time()
    done, tot_draw, tot_wr, nfr = 0, 0.0, 0.0, 0
    ctx_mp = mp.get_context('fork')
    with ctx_mp.Pool(min(jobs, 2)) as pool:
        for idx, n, td, tw, err in pool.imap_unordered(_worker, jobs_l):
            if err:
                pool.terminate()
                raise RuntimeError('ошибка рендера куска %d:\n%s' % (idx, err))
            done += 1
            tot_draw += td
            tot_wr += tw
            nfr += n
            if verbose:
                print('  кусок %d/%d: %d кадров, %.3f с/кадр (рисование) + %.3f (запись)' % (done, len(jobs_l), n, td / max(n, 1), tw / max(n, 1)), flush=True)
    wall = time.time() - t0
    lst = os.path.join(wdir, 'list.txt')
    with open(lst, 'w') as f:
        for j in jobs_l:
            f.write("file '%s'\n" % j[3])
    vid = os.path.join(out_dir, 'work', 'video_only.mp4')
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', vid], check=True)
    stats = {'frames': nfr, 'wall_s': round(wall, 1), 's_per_frame_wall': round(wall / max(nfr, 1), 3),
             's_per_frame_cpu': round((tot_draw + tot_wr) / max(nfr, 1), 3), 'draw_s_per_frame': round(tot_draw / max(nfr, 1), 3)}
    if verbose:
        print('рендер: %(frames)d кадров за %(wall_s)s с = %(s_per_frame_wall)s с/кадр (Pool(2), стена); на процесс %(s_per_frame_cpu)s с/кадр' % stats)
    return vid, stats


# ====================================================================== звук и сборка
def build_audio(tl, out_dir):
    wav = os.path.join(out_dir, 'work', 'track.wav')
    os.makedirs(os.path.dirname(wav), exist_ok=True)
    sfxmod.mix_track(tl.total, tl.voice_events, tl.sfx_events, out=wav)
    return wav


def mux(video_only, track_wav, out_mp4):
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-i', video_only, '-i', track_wav, '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-shortest', '-movflags', '+faststart', out_mp4], check=True)
    return out_mp4


def build(short, preview=False, dry=False, jobs=2, frames=None, do_verify=True, sheet=True, verbose=True):
    """Полная сборка: out_dir/<name>[_preview].mp4. preview: 540x960 @15 fps."""
    out_dir = short.out_dir
    os.makedirs(os.path.join(out_dir, 'work'), exist_ok=True)
    scale = 0.5 if preview else 1.0
    if preview:
        short.fps = 15
    tl = plan_fit(short, dry=dry, verbose=verbose)
    track = build_audio(tl, out_dir)
    vid, stats = render_video(tl, out_dir, scale, jobs, frames, verbose)
    out = os.path.join(out_dir, '%s%s.mp4' % (short.name, '_preview' if preview else ''))
    mux(vid, track, out)
    res = {'mp4': out, 'stats': stats, 'duration': tl.total}
    if do_verify:
        res['verify'] = verify(out, preview=preview, expect_len=None if dry else short.expect_len)
    if sheet:
        res['sheet'] = contact_sheet(out, [min(tl.total - 0.1, x) for x in np.arange(0.4, tl.total, max(1.5, tl.total / 14))][:15])
    if verbose:
        print('готово:', out)
    return res


# ====================================================================== проверки и контрольные листы
def _probe(path):
    p = subprocess.run(['ffprobe', '-v', 'error', '-print_format', 'json', '-show_streams', '-show_format', path], capture_output=True, text=True)
    return json.loads(p.stdout)


def stillness(path, window=3.0, thr=0.35):
    """Ищет «мёртвые» отрезки: где кадр почти не меняется дольше window секунд (нужна смена кадра/движение каждые 2-3 с)."""
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-an', '-vf', 'fps=4,scale=108:192,format=gray', '-f', 'rawvideo', '-'], capture_output=True)
    x = np.frombuffer(p.stdout, np.uint8).reshape(-1, 192, 108).astype(np.float32)
    if len(x) < 3:
        return []
    d = np.abs(np.diff(x, axis=0)).mean(axis=(1, 2))
    still, out, i = d < thr, [], 0
    while i < len(still):
        if still[i]:
            j = i
            while j < len(still) and still[j]:
                j += 1
            if (j - i) / 4.0 >= window:
                out.append((round(i / 4.0, 2), round(j / 4.0, 2)))
            i = j
        else:
            i += 1
    return out


def verify(mp4, preview=False, expect_len=(30.0, 40.0)):
    """ffprobe (длительность, кадры, 1080x1920, звук) + lint_faces + check_audio_no_music + «мёртвые» отрезки. Печатает итог."""
    from . import lint_faces, check_audio_no_music as cam
    info = _probe(mp4)
    v = next(s for s in info['streams'] if s['codec_type'] == 'video')
    a = [s for s in info['streams'] if s['codec_type'] == 'audio']
    dur = float(info['format']['duration'])
    w, h = int(v['width']), int(v['height'])
    res = {'duration': round(dur, 2), 'size': '%dx%d' % (w, h), 'fps': v.get('r_frame_rate'), 'frames': v.get('nb_frames'), 'problems': [], 'warnings': []}
    exp = (540, 960) if preview else (1080, 1920)
    if (w, h) != exp:
        res['problems'].append('размер %dx%d, нужен %dx%d' % (w, h, *exp))
    if not a:
        res['problems'].append('нет аудиодорожки')
    elif a[0].get('codec_name') != 'aac':
        res['problems'].append('аудио не aac')
    if v.get('pix_fmt') != 'yuv420p':
        res['problems'].append('pix_fmt %s' % v.get('pix_fmt'))
    if expect_len and not expect_len[0] <= dur <= expect_len[1]:
        res['warnings'].append('длительность %.1f с вне %.0f-%.0f с' % (dur, *expect_len))
    nb = v.get('nb_frames')
    num, den = (v['r_frame_rate'].split('/') + ['1'])[:2]
    if nb and abs(int(nb) / (float(num) / float(den)) - dur) > 0.35:
        res['warnings'].append('кадры (%s) и длительность (%.2f) расходятся' % (nb, dur))
    ok_face, face_p = lint_faces.run(quiet=True)
    res['face_lint'] = 'ok' if ok_face else face_p[:5]
    if not ok_face:
        res['problems'].append('lint_faces: %d нарушений' % len(face_p))
    am = cam.analyze(mp4)
    res['music_check'] = 'ok' if am['ok'] else am['reasons']
    if not am['ok']:
        res['problems'].append('в звуке найден тон/мелодия: %s' % am['reasons'])
    st = stillness(mp4)
    res['still_segments'] = st
    if st:
        res['warnings'].append('«мёртвые» отрезки без движения >= 3 с: %s' % st)
    res['ok'] = not res['problems']
    print('verify %s: %s | %s | %s fps | кадров %s | face_lint %s | музыки %s' % (
        os.path.basename(mp4), res['size'], '%.2f с' % dur, res['fps'], res['frames'], res['face_lint'] if not ok_face else 'ok', 'нет' if am['ok'] else 'НАЙДЕНА'))
    for p_ in res['problems']:
        print('  ПРОБЛЕМА:', p_)
    for w_ in res['warnings']:
        print('  предупреждение:', w_)
    print('  ИТОГ:', 'OK' if res['ok'] else 'ЕСТЬ ПРОБЛЕМЫ')
    return res


def contact_sheet(mp4, times, out=None, cols=5, tile_w=360):
    """Контрольный лист: кадры ролика в моменты times (с) сеткой с подписями. Возвращает путь к PNG."""
    import PIL.Image
    import PIL.ImageDraw
    import PIL.ImageFont
    tmp = os.path.join(os.path.dirname(mp4), 'work', 'sheet_tmp')
    os.makedirs(tmp, exist_ok=True)
    ims = []
    for i, t in enumerate(times):
        f = os.path.join(tmp, 'f%02d.png' % i)
        subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-ss', '%.3f' % t, '-i', mp4, '-frames:v', '1', '-vf', 'scale=%d:-2' % tile_w, f], check=True)
        ims.append((t, PIL.Image.open(f).convert('RGB')))
    th = ims[0][1].height
    rows = (len(ims) + cols - 1) // cols
    sheet = PIL.Image.new('RGB', (cols * (tile_w + 6) + 6, rows * (th + 34) + 6), (40, 32, 28))
    d = PIL.ImageDraw.Draw(sheet)
    try:
        fnt = PIL.ImageFont.truetype(pp.FONT_BOLD, 20)
    except Exception:
        fnt = None
    for i, (t, im) in enumerate(ims):
        r, c = divmod(i, cols)
        x, y = 6 + c * (tile_w + 6), 6 + r * (th + 34)
        sheet.paste(im, (x, y + 28))
        d.text((x + 4, y + 2), 't=%.1f c' % t, fill=(255, 230, 190), font=fnt)
    out = out or os.path.splitext(mp4)[0] + '_sheet.png'
    sheet.save(out)
    shutil.rmtree(tmp, ignore_errors=True)
    return out


def still(short, T, path, scale=1.0, dry=True):
    """Один кадр в PNG (с tilt-shift и зерном/виньеткой, как в видео): быстрый просмотр без сборки."""
    import PIL.Image
    tl = plan_fit(short, dry=dry, verbose=False)
    arr = render_frame(tl, T, scale)
    out = pp.finish_still(arr[..., :3].copy(), tilt=False, vignette=True)
    PIL.Image.fromarray(out).save(path)
    return path


def bench(short, n=40, dry=True, scale=1.0):
    """Замер: n кадров (равномерно по ролику) в Pool(2) с ffmpeg. Печатает с/кадр (стена)."""
    tl = plan_fit(short, dry=dry, verbose=False)
    out_dir = os.path.join(short.out_dir, 'work', 'bench')
    os.makedirs(out_dir, exist_ok=True)
    step = max(1, tl.frames // n)
    _G.update(tl=tl, scale=scale, fps=short.fps, tex=texture_path(short.out_dir, scale))
    warm_up(tl, scale, True)
    t0 = time.time()
    fr = list(range(0, tl.frames, step))[:n]
    half = len(fr) // 2
    res = []
    ctx_mp = mp.get_context('fork')
    with ctx_mp.Pool(2) as pool:
        for r in pool.imap_unordered(_bench_worker, [(0, fr[:half]), (1, fr[half:])]):
            res.append(r)
    wall = time.time() - t0
    nfr = sum(r[1] for r in res)
    print('bench: %d кадров, стена %.1f с => %.3f с/кадр при Pool(2); рисование на процесс: %.3f с/кадр' % (nfr, wall, wall / nfr, sum(r[2] for r in res) / nfr))
    return wall / nfr


def _bench_worker(job):
    idx, frs = job
    tl, scale, fps = _G['tl'], _G['scale'], _G['fps']
    w, h = int(round(W * scale)), int(round(H * scale))
    proc = subprocess.Popen(_ffmpeg_chunk_cmd('/dev/null', w, h, fps, _G['tex'], len(frs)).copy()[:-1] + ['-f', 'null', '/dev/null'], stdin=subprocess.PIPE)
    td = 0.0
    for f in frs:
        t1 = time.time()
        arr = render_frame(tl, f / fps, scale)
        td += time.time() - t1
        proc.stdin.write(arr.data)
    proc.stdin.close()
    proc.wait()
    return idx, len(frs), td


# ====================================================================== CLI
def main(short, argv=None):
    ap = argparse.ArgumentParser(description='Сборка шортса %s' % short.name)
    ap.add_argument('--preview', action='store_true', help='540x960 @15 fps (быстро)')
    ap.add_argument('--dry', action='store_true', help='без TTS (тайминг по длине текста, голос - тишина)')
    ap.add_argument('--still', type=float, default=None, help='один кадр в t секунд -> out/still.png')
    ap.add_argument('--bench', type=int, default=None, help='замер с/кадр на N кадрах')
    ap.add_argument('--no-verify', action='store_true')
    ap.add_argument('--no-sheet', action='store_true')
    ap.add_argument('--jobs', type=int, default=2)
    a = ap.parse_args(argv)
    try:
        os.nice(10)
    except Exception:
        pass
    os.makedirs(short.out_dir, exist_ok=True)
    if a.still is not None:
        p = still(short, a.still, os.path.join(short.out_dir, 'still.png'), 0.5 if a.preview else 1.0, dry=a.dry)
        print('кадр:', p)
        return 0
    if a.bench:
        bench(short, a.bench, dry=True, scale=0.5 if a.preview else 1.0)
        return 0
    r = build(short, preview=a.preview, dry=a.dry, jobs=a.jobs, do_verify=not a.no_verify, sheet=not a.no_sheet)
    return 0 if (a.no_verify or r['verify']['ok']) else 1
