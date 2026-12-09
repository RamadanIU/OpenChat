# -*- coding: utf-8 -*-
"""sets.py - вертикальные декорации в бумажном стиле (комната дома, двор) + реквизит.

    from shorts.common import sets
    sets.ROOM.draw(canvas, t, cam)          # задние слои комнаты (стена, окно, диван, ковёр, пол)
    ... герои ...
    sets.ROOM.draw_fg(canvas, t, cam)       # передний план (размытые крупные карточки по нижнему краю)

    sets.draw_prop(canvas, 'plate:5', x, y, rot=0, scale=1.0, t=0)   # реквизит (спрайт); (x,y) - точка хвата/основания
    sets.prop_sprite('date')                                          # сам спрайт (Sprite.draw(...))

Камера: Camera(cx, cy, zoom). Слои сдвигаются с параллаксом: depth 1.0 - плоскость героев, <1 - дальше (стена),
>1 - ближе (передний план). Герои рисуются с cam.apply(canvas, 1.0).
"""
import math

import numpy as np
import skia

from . import paper as pp
from .paper import T, R, Sc, skm, clamp, clamp01, lerp, mix, shade, tint, PAL, C

W, H = pp.W, pp.H


# ====================================================================== камера
class Camera:
    """Камера 2D: (cx, cy) - мировая точка в центре кадра, zoom - увеличение, rot - наклон (градусы), shake - дрожь px.
    apply(canvas, depth): ставит матрицу слоя глубины depth (1.0 - плоскость героев)."""

    def __init__(self, cx=W / 2, cy=H / 2, zoom=1.0, rot=0.0, shake=0.0, t=0.0):
        self.cx, self.cy, self.zoom, self.rot, self.shake, self.t = cx, cy, zoom, rot, shake, t

    def matrix(self, depth=1.0):
        z = 1 + (self.zoom - 1) * depth
        # для слоя глубины d сдвиг камеры ослаблен: далёкие слои двигаются меньше
        ox = (self.cx - W / 2) * depth
        oy = (self.cy - H / 2) * depth
        sx = self.shake * math.sin(self.t * 71.0) * depth
        sy = self.shake * math.sin(self.t * 53.0 + 1.0) * depth
        M = T(W / 2 + sx, H / 2 + sy) @ R(self.rot) @ Sc(z) @ T(-(W / 2 + ox), -(H / 2 + oy))
        return M

    def apply(self, canvas, depth=1.0):
        canvas.concat(skm(self.matrix(depth)))

    def to_screen(self, x, y, depth=1.0):
        return pp.apply_m(self.matrix(depth), x, y)


def cam_keys(t, kf, ease=pp.ease_in_out):
    """Камера по ключам: cam_keys(t, [(0, Camera(540,960,1)), (2, Camera(500,1000,1.3))])."""
    def mk(a, b, k):
        return Camera(lerp(a.cx, b.cx, k), lerp(a.cy, b.cy, k), lerp(a.zoom, b.zoom, k), lerp(a.rot, b.rot, k), lerp(a.shake, b.shake, k), t)
    if t <= kf[0][0]:
        c = kf[0][1]
        return Camera(c.cx, c.cy, c.zoom, c.rot, c.shake, t)
    for (t0, a), (t1, b) in zip(kf, kf[1:]):
        if t < t1:
            return mk(a, b, ease((t - t0) / (t1 - t0)))
    c = kf[-1][1]
    return Camera(c.cx, c.cy, c.zoom, c.rot, c.shake, t)


# ====================================================================== реквизит
_PROPS = {}
_PSP = {}


def prop(name):
    def deco(fn):
        _PROPS[name] = fn
        return fn
    return deco


def _parse(name):
    if ':' in name:
        a, b = name.split(':', 1)
        return a, b
    return name, None


def prop_sprite(name):
    """Запечённый спрайт реквизита. name: 'plate:5', 'cube:terra', 'date' ... Начало координат = точка хвата/основания."""
    sp = _PSP.get(name)
    if sp is None or sp.res != pp.bake_res():
        base, arg = _parse(name)
        fn, bbox = _PROPS[base](arg)
        sp = pp.bake(('PROP', name), fn, bbox)
        _PSP[name] = sp
    return sp


def draw_prop(canvas, name, x, y, rot=0.0, scale=1.0, alpha=1.0, shadow=1.0, flip=False):
    prop_sprite(name).draw(canvas, x, y, rot, scale, scale, alpha=alpha, shadow=shadow, flip=flip)


def prop_names():
    return sorted(_PROPS.keys())


DATE = '#7A4A2B'


@prop('finger')
def _finger(arg):
    def fn(cv):
        pp.sheet(cv, pp.capsule(0, -6, 0, 26, 5.6, 4.8, seed=1), 'caramel', seed=1, lift=0, shadow=False, line_w=2.0)
    return fn, (-10, -14, 10, 34)


_PROPS['finger_up'] = _PROPS['finger']


@prop('beads')
def _beads(arg):
    def fn(cv):
        pts = []
        for i in range(15):
            a = math.pi * (i / 14.0)
            pts.append((-24 * math.cos(a), 6 + 62 * math.sin(a) * 1.0))
        cv.drawPath(pp.smooth_curve(pts), pp.P(PAL['ink'], 0.7, w=2.0))
        for i, (x, y) in enumerate(pts):
            pp.sheet(cv, pp.ellipse(x, y, 7.5, 7.5, seed=10 + i, wob=0.0), 'beads' if i % 5 else 'sandal', seed=10 + i, lift=0.8, line_w=1.5, rim_w=1.4)
        pp.sheet(cv, pp.capsule(0, 70, 0, 92, 4.5, 3.0, seed=40), 'terra', seed=40, lift=0.6, line_w=1.4)
        pp.sheet(cv, pp.ellipse(0, 70, 7.5, 7.5, seed=41, wob=0.0), 'sandal', seed=41, lift=0.8, line_w=1.5)
    return fn, (-36, -8, 36, 100)


@prop('date')
def _date(arg):
    def fn(cv):
        pp.sheet(cv, pp.ellipse(0, 0, 19, 11.5, seed=51, rot=-0.35), DATE, seed=51, lift=1.5, line_w=2.0, rim_w=1.8)
        pp.ink(cv, pp.smooth_curve([(-8, -2), (0, 0), (9, -1)]), w=1.6, color=tint(DATE, 0.45), a=0.55)
        pp.part(cv, pp.ellipse(-6, -4, 6, 2.6, seed=52, wob=0.0, rot=-0.4), tint(DATE, 0.5), seed=52, lift=0, edge=False, rim=False)
    return fn, (-24, -18, 24, 18)


@prop('date_half')
def _date_half(arg):
    def fn(cv):
        pp.sheet(cv, pp.ellipse(0, 0, 14, 11, seed=53, rot=-0.2), DATE, seed=53, lift=1.5, line_w=2.0, rim_w=1.8)
        pp.part(cv, pp.ellipse(3, 0, 7, 8, seed=54, wob=0.0), mix('sand', 'terra', 0.35), seed=54, lift=0.6, line_w=1.4)
        pp.part(cv, pp.ellipse(3, 0, 3.5, 5, seed=55, wob=0.0), shade('sand2', 0.3), seed=55, lift=0.0, line_w=1.2, rim=False)
    return fn, (-18, -16, 18, 16)


@prop('plate')
def _plate(arg):
    n = int(arg) if arg else 0

    def fn(cv):
        pp.sheet(cv, pp.ellipse(0, -10, 74, 20, seed=60), 'cream', seed=60, lift=3.0, line_w=2.6)
        pp.part(cv, pp.ellipse(0, -11, 56, 13, seed=61), mix('sky', 'cream', 0.4), seed=61, lift=0.0, line_w=1.6)
        pp.ink(cv, pp.ellipse(0, -10, 66, 17, wob=0.0, seed=62), w=1.8, color='terra', a=0.7, dash=(7, 6))
        rng = np.random.RandomState(7)
        for i in range(n):
            a = 2 * math.pi * i / max(n, 1) + 0.5
            x, y = 30 * math.cos(a) * (0.5 if n > 6 else 0.9) + (0 if n > 6 else 0), -13 + 6 * math.sin(a) * (0.5 if n > 6 else 0.9)
            if n > 4 and i >= 4:
                x, y = rng.uniform(-18, 18), -15 + rng.uniform(-3, 2)
            pp.sheet(cv, pp.ellipse(x, y, 16, 9, seed=70 + i, rot=a), DATE, seed=70 + i, lift=1.2, line_w=1.7, rim_w=1.4)
    return fn, (-80, -34, 80, 14)


@prop('ball')
def _ball(arg):
    def fn(cv):
        pp.sheet(cv, pp.ellipse(0, -28, 28, 28, seed=80, wob=0.002), 'cream', seed=80, lift=3, line_w=2.4)
        cv.save()
        cv.clipPath(pp.ellipse(0, -28, 28, 28, wob=0.0), skia.ClipOp.kIntersect, True)
        pp.part(cv, pp.ngon(0, -28, 11, 5, 0.0, r=2, wob=0.0), 'terra2', seed=81, lift=0.8, line_w=1.8)
        for i in range(5):
            a = -math.pi / 2 + i * 2 * math.pi / 5
            pp.part(cv, pp.ngon(26 * math.cos(a), -28 + 26 * math.sin(a), 11, 5, a + math.pi / 2, r=2, wob=0.0), 'terra', seed=82 + i, lift=0.8, line_w=1.8)
        cv.restore()
    return fn, (-32, -62, 32, 4)


@prop('bowl')
def _bowl(arg):
    col = arg or 'terra'

    def fn(cv):
        body = pp.poly(((-52, -34), (52, -34), (38, 0), (-38, 0)), r=(6, 6, 18, 18), seed=90)
        pp.sheet(cv, body, col, seed=90, lift=3, line_w=2.4)
        pp.part(cv, pp.ellipse(0, -34, 52, 11, seed=91), shade(col, 0.2), seed=91, lift=0, line_w=1.8)
        pp.part(cv, pp.ellipse(0, -35, 42, 8, seed=92), 'olive', seed=92, lift=0, line_w=1.4, rim=False)
        for i, x in enumerate((-22, -6, 12, 26)):
            pp.part(cv, pp.ellipse(x, -37 + (i % 2) * 2, 6, 3.4, seed=93 + i, wob=0.0), 'cream', seed=93 + i, lift=0.4, line_w=1.2, rim=False)
    return fn, (-60, -48, 60, 6)


@prop('catbowl')
def _catbowl(arg):
    def fn(cv):
        body = pp.poly(((-44, -28), (44, -28), (32, 0), (-32, 0)), r=(5, 5, 14, 14), seed=100)
        pp.sheet(cv, body, 'sky2', seed=100, lift=3, line_w=2.4)
        pp.part(cv, pp.ellipse(0, -28, 44, 9, seed=101), shade('sky2', 0.2), seed=101, lift=0, line_w=1.8)
        pp.part(cv, pp.blob(0, -32, 34, 9, seed=102, lobes=3), 'terra', seed=102, lift=0.6, line_w=1.4, rim=False)
        for i, x in enumerate((-18, -4, 10, 22)):
            pp.part(cv, pp.ellipse(x, -34 - (i % 2) * 3, 5, 4, seed=103 + i, wob=0.0), 'ginger2', seed=103 + i, lift=0.4, line_w=1.1, rim=False)
        pp.part(cv, pp.rrect(-34, -18, 68, 8, 3, seed=108), 'cream', seed=108, lift=0, line_w=1.2, rim=False)
    return fn, (-52, -44, 52, 6)


@prop('spoon')
def _spoon(arg):
    def fn(cv):
        pp.sheet(cv, pp.capsule(0, -8, 0, 40, 4.6, 3.6, seed=110), 'sand2', seed=110, lift=1.5, line_w=1.8)
        pp.sheet(cv, pp.ellipse(0, -22, 11, 15, seed=111), 'sand', seed=111, lift=1.5, line_w=2.0)
    return fn, (-16, -42, 16, 46)


@prop('soup')
def _soup(arg):
    def fn(cv):
        body = pp.poly(((-60, -42), (60, -42), (44, 0), (-44, 0)), r=(8, 8, 20, 20), seed=120)
        pp.sheet(cv, body, 'cream', seed=120, lift=3, line_w=2.6)
        pp.part(cv, pp.rrect(-56, -18, 112, 9, 4, seed=121), 'sky', seed=121, lift=0, line_w=1.4, rim=False)
        pp.part(cv, pp.ellipse(0, -42, 60, 13, seed=122), 'sand2', seed=122, lift=0, line_w=1.8)
        pp.part(cv, pp.ellipse(0, -43, 50, 10, seed=123), '#E49A4A', seed=123, lift=0, line_w=1.4, rim=False)
        for i, (x, y) in enumerate(((-24, -43), (-8, -41), (10, -44), (26, -42), (0, -46))):
            pp.part(cv, pp.ellipse(x, y, 5.5, 3.6, seed=124 + i, wob=0.0), 'terra' if i % 2 else 'olive', seed=124 + i, lift=0.4, line_w=1.1, rim=False)
    return fn, (-70, -58, 70, 6)


@prop('bread')
def _bread(arg):
    def fn(cv):
        pp.sheet(cv, pp.blob(0, -24, 54, 26, seed=130, lobes=4, amt=0.05), mix('sand2', 'terra', 0.35), seed=130, lift=3, line_w=2.4)
        for i, x in enumerate((-26, -4, 18)):
            pp.part(cv, pp.capsule(x - 7, -32, x + 6, -16, 4.6, 4.6, seed=131 + i), 'sand', seed=131 + i, lift=0.8, line_w=1.4, rim=False)
        pp.ellipse(0, 0, 1, 1)
    return fn, (-62, -56, 62, 6)


@prop('cube')
def _cube(arg):
    col = arg or 'terra'

    def fn(cv):
        pp.sheet(cv, pp.rrect(-26, -52, 52, 52, 8, seed=140), col, seed=140, lift=3, line_w=2.4)
        pp.part(cv, pp.ellipse(0, -26, 12, 12, seed=141, wob=0.0), tint(col, 0.55), seed=141, lift=0.5, line_w=1.5, rim=False)
        pp.part(cv, pp.rrect(-18, -44, 36, 8, 3, seed=142), tint(col, 0.3), seed=142, lift=0.0, line_w=1.2, rim=False)
    return fn, (-34, -60, 34, 6)


@prop('jar')
def _jar(arg):
    """Копилка - глиняный кувшинчик с прорезью (не зверь, без лица)."""
    def fn(cv):
        body = pp.blob(0, -50, 54, 52, seed=150, lobes=3, amt=0.03)
        pp.sheet(cv, body, 'terra', seed=150, lift=4, line_w=2.6)
        pp.part(cv, pp.rrect(-34, -112, 68, 18, 8, seed=151), 'terra2', seed=151, lift=1.6)          # горлышко
        pp.part(cv, pp.rrect(-20, -96, 40, 8, 4, seed=152), shade('terra2', 0.5), seed=152, lift=0, line_w=1.2, rim=False)   # прорезь
        for i in range(5):
            pp.part(cv, pp.ngon(-32 + i * 16, -52, 9, 4, 0, r=1.5, wob=0.0), 'cream', seed=153 + i, lift=0.6, line_w=1.4)
        pp.part(cv, pp.rrect(-48, -68, 96, 8, 4, seed=158), 'sand2', seed=158, lift=0.4, line_w=1.2, rim=False)
        pp.part(cv, pp.rrect(-48, -30, 96, 8, 4, seed=159), 'sand2', seed=159, lift=0.4, line_w=1.2, rim=False)
    return fn, (-62, -122, 62, 6)


@prop('stone')
def _stone(arg):
    base = mix('sand2', '#8E8470', 0.55)

    def fn(cv):
        pp.sheet(cv, pp.blob(0, -50, 92, 56, seed=160, lobes=5, amt=0.09), base, seed=160, lift=6, line_w=2.8)
        pp.part(cv, pp.blob(-12, -62, 56, 30, seed=161, lobes=4, amt=0.08), tint(base, 0.22), seed=161, lift=2.4)
        pp.part(cv, pp.blob(34, -38, 30, 20, seed=162, lobes=3, amt=0.08), shade(base, 0.18), seed=162, lift=2.0)
        pp.ink(cv, pp.smooth_curve([(-40, -24), (-20, -34), (4, -30)]), w=2.0, color=shade(base, 0.5), a=0.5)
    return fn, (-100, -112, 100, 8)


@prop('bag')
def _bag(arg):
    col = arg or 'olive'

    def fn(cv):
        # ручки - тонкие петли
        pp.ink(cv, pp.smooth_curve([(-20, 0), (-18, -24), (0, -34), (18, -24), (20, 0)]), w=5.5, color=shade(col, 0.45), a=0.95)
        body = pp.poly(((-42, 0), (42, 0), (50, 92), (-50, 92)), r=(4, 4, 12, 12), seed=170)
        pp.sheet(cv, pp.xform(body, dy=-0), col, seed=170, lift=4, line_w=2.4)
        pp.part(cv, pp.rrect(-46, 18, 92, 14, 5, seed=171), tint(col, 0.4), seed=171, lift=0.6, line_w=1.4, rim=False)
        pp.part(cv, pp.ngon(0, 58, 14, 4, 0, r=2.5, wob=0.0), 'cream', seed=172, lift=0.6, line_w=1.5)
    return fn, (-56, -40, 56, 98)


_PROPS['bags'] = _PROPS['bag']


@prop('rag')
def _rag(arg):
    def fn(cv):
        path = pp.poly(((-40, -6), (40, -6), (48, 52), (-34, 58)), r=(8, 8, 14, 14), seed=180)
        pp.sheet(cv, path, 'sky', seed=180, lift=2.5, line_w=2.2)
        for i in range(3):
            pp.part(cv, pp.rrect(-38, 4 + i * 16, 82, 7, 3, seed=181 + i), 'cream', seed=181 + i, lift=0, line_w=1.0, rim=False)
        pp.part(cv, pp.rrect(-30, -10, 28, 12, 5, seed=186), 'sky2', seed=186, lift=0.8, line_w=1.4)
    return fn, (-56, -18, 60, 70)


@prop('vase')
def _vase(arg):
    def fn(cv):
        pts = ((-24, -120), (24, -120), (30, -96), (58, -60), (52, -10), (40, 0), (-40, 0), (-52, -10), (-58, -60), (-30, -96))
        body = pp.poly(pts, r=(6, 6, 18, 30, 16, 10, 10, 16, 30, 18), seed=190)
        pp.sheet(cv, body, 'sky2', seed=190, lift=5, line_w=2.6)
        pp.part(cv, pp.rrect(-56, -70, 112, 14, 5, seed=191), 'cream', seed=191, lift=0.8, line_w=1.4, rim=False)
        for i in range(6):
            pp.part(cv, pp.ngon(-45 + i * 18, -63, 7, 4, 0, r=1, wob=0.0), 'terra', seed=192 + i, lift=0.4, line_w=1.2, rim=False)
        pp.part(cv, pp.rrect(-30, -128, 60, 14, 6, seed=198), 'terra', seed=198, lift=1.2, line_w=1.8)
        pp.part(cv, pp.blob(0, -34, 36, 16, seed=199, lobes=3), 'olive', seed=199, lift=0.6, line_w=1.4, rim=False)
    return fn, (-64, -136, 64, 8)


@prop('shard')
def _shard(arg):
    i = int(arg or 0)
    shapes = [((-26, 0), (6, -26), (28, -4), (4, 14)), ((-18, -10), (22, -16), (10, 14), (-22, 10)),
              ((-12, -18), (16, -4), (-4, 18)), ((-30, 2), (-6, -14), (24, 8), (-8, 16)), ((-10, -10), (12, -10), (8, 10), (-12, 6))]
    pts = shapes[i % len(shapes)]
    cols = ['sky2', 'sky2', 'cream', 'sky2', 'terra']

    def fn(cv):
        pp.sheet(cv, pp.poly(pts, r=2, wob=0.0, seed=200 + i), cols[i % 5], seed=200 + i, lift=2.0, line_w=2.0, rim_w=1.5)
    return fn, (-36, -30, 36, 24)


@prop('teapot')
def _teapot(arg):
    def fn(cv):
        pp.sheet(cv, pp.capsule(46, -34, 66, -64, 7, 5, seed=210), 'sand2', seed=210, lift=1.2, line_w=2.0)       # носик
        pp.sheet(cv, pp.blob(0, -34, 44, 32, seed=211, lobes=3), 'sky', seed=211, lift=3.5, line_w=2.4)
        pp.sheet(cv, pp.rrect(-20, -74, 40, 14, 7, seed=212), 'sky2', seed=212, lift=1.2, line_w=1.8)
        pp.part(cv, pp.ellipse(-48, -36, 14, 18, seed=213, wob=0.0), 'sand2', seed=213, lift=0.8, line_w=1.8, rim=False)
        pp.part(cv, pp.rrect(-34, -44, 68, 9, 4, seed=214), 'cream', seed=214, lift=0, line_w=1.2, rim=False)
        pp.part(cv, pp.ellipse(0, -80, 6, 5, seed=215, wob=0.0), 'terra', seed=215, lift=0.5, line_w=1.4, rim=False)
    return fn, (-70, -92, 74, 6)


@prop('cup')
def _cup(arg):
    col = arg or 'cream'

    def fn(cv):
        pp.sheet(cv, pp.ellipse(18, -18, 12, 12, seed=220, wob=0.0), col, seed=220, lift=0.8, line_w=2.0)
        pp.sheet(cv, pp.ellipse(18, -18, 6, 6, seed=221, wob=0.0), 'sand', seed=221, lift=0, line_w=1.4, rim=False, shadow=False)
        body = pp.poly(((-22, -34), (22, -34), (16, 0), (-16, 0)), r=(4, 4, 9, 9), seed=222)
        pp.sheet(cv, body, col, seed=222, lift=2.5, line_w=2.2)
        pp.part(cv, pp.ellipse(0, -34, 22, 5, seed=223, wob=0.0), 'terra', seed=223, lift=0, line_w=1.2, rim=False)
        pp.part(cv, pp.rrect(-19, -20, 38, 6, 3, seed=224), 'sky2', seed=224, lift=0, line_w=1.0, rim=False)
    return fn, (-30, -44, 36, 6)


@prop('saucer')
def _saucer(arg):
    def fn(cv):
        pp.sheet(cv, pp.ellipse(0, -4, 36, 8, seed=230), 'cream', seed=230, lift=1.5, line_w=2.0)
    return fn, (-42, -16, 42, 8)


@prop('tray')
def _tray(arg):
    def fn(cv):
        pp.sheet(cv, pp.rrect(-96, -18, 192, 20, 10, seed=240), 'sand2', seed=240, lift=3, line_w=2.4)
        pp.part(cv, pp.rrect(-86, -14, 172, 8, 4, seed=241), 'terra', seed=241, lift=0, line_w=1.2, rim=False)
    return fn, (-102, -28, 102, 10)


@prop('pot')
def _pot(arg):
    def fn(cv):
        for i, a in enumerate((-50, -22, 8, 34, 62, -76)):
            r = math.radians(a)
            tip = (120 * math.sin(r), -150 - 60 * math.cos(r) * (1 - abs(a) / 120))
            leaf = pp.poly(((0, -60), (-20 + 8 * math.sin(r), -108), (tip[0], tip[1]), (22 + 8 * math.sin(r), -104)), r=(6, 14, 14, 14), seed=250 + i)
            pp.sheet(cv, leaf, 'olive' if i % 2 else 'olive2', seed=250 + i, lift=3, line_w=2.4)
        body = pp.poly(((-60, -64), (60, -64), (46, 0), (-46, 0)), r=(8, 8, 14, 14), seed=260)
        pp.sheet(cv, body, 'terra', seed=260, lift=4, line_w=2.6)
        pp.part(cv, pp.rrect(-64, -78, 128, 22, 9, seed=261), 'terra2', seed=261, lift=1.6)
    return fn, (-150, -230, 150, 8)


# ---- составные динамические штуки (рисуются каждый кадр)
def cube_tower(canvas, x, y, n=6, t=0.0, wobble=0.0, colors=('terra', 'sky', 'olive', 'sand2', 'pink', 'glow'), cube=52, shadow=1.0):
    """Башня из n кубиков (низ - y). wobble 0..1 - качание (растёт к верху)."""
    for i in range(n):
        col = colors[i % len(colors)]
        sw = wobble * (i / max(1, n)) * 9 * math.sin(t * 7 + i * 0.4)
        off = ((i * 7919) % 11 - 5) * 0.8
        prop_sprite('cube:' + col).draw(canvas, x + sw + off, y - i * (cube - 2), sw * 0.6, cube / 52, cube / 52, shadow=shadow)


def cube_scatter(canvas, items, shadow=1.0):
    """items: [(x, y, rot, color, scale)] - рассыпанные кубики."""
    for x, y, rot, col, sc in items:
        prop_sprite('cube:' + col).draw(canvas, x, y, rot, sc, sc, shadow=shadow)


def water_stream(canvas, x, y0, y1, t, w=34, alpha=0.95):
    """Струя воды (бумажная лента с волнистыми краями) от (x,y0) вниз до y1; рябь движется."""
    n = 14
    pts, ws = [], []
    for i in range(n):
        u = i / (n - 1)
        pts.append((x + 3 * math.sin(t * 9 + u * 7), y0 + (y1 - y0) * u))
        ws.append(w * (0.9 + 0.12 * math.sin(t * 12 + u * 9)) * (1 - 0.18 * u))
    path = pp.ribbon(tuple(pts), tuple(ws), wob=0.0, seed=0)
    pp.sheet(canvas, path, 'sky', seed=9, lift=0, shadow=False, line_w=2.4, alpha=alpha)
    cv = canvas
    for j in range(4):
        u = ((t * 1.8 + j * 0.27) % 1.0)
        yy = y0 + (y1 - y0) * u
        pp.ink(cv, [(x - w * 0.22, yy), (x - w * 0.22 + 4, yy + 16)], w=3, color='cream', a=0.9 * alpha)
        pp.ink(cv, [(x + w * 0.18, yy + 10), (x + w * 0.18 + 3, yy + 24)], w=2.4, color='cream', a=0.8 * alpha)


def puddle(canvas, x, y, w, t=0.0, grow=1.0, alpha=1.0):
    """Лужа: голубая бумажная лужа с ободком и кольцами ряби; grow 0..1 растёт."""
    w = w * clamp01(grow)
    if w < 4:
        return
    h = w * 0.2
    pp.sheet(canvas, pp.blob(x, y, w / 2, h / 2, seed=300, lobes=5, amt=0.10, wob=0.004), 'sky', seed=300, lift=0.5, line_w=2.6, alpha=alpha, rim_w=2.6)
    pp.part(canvas, pp.blob(x - w * 0.06, y - h * 0.08, w * 0.34, h * 0.30, seed=301, lobes=4, amt=0.08), 'sky2', seed=301, lift=0, line_w=1.4, rim=False, alpha=alpha * 0.8)
    for j in range(2):
        u = ((t * 0.5 + j * 0.5) % 1.0)
        rr = w * (0.08 + 0.18 * u)
        canvas.drawOval(skia.Rect(x + w * 0.1 - rr, y - rr * 0.22, x + w * 0.1 + rr, y + rr * 0.22), pp.P('cream', 0.85 * (1 - u) * alpha, w=2.4))


def sink(canvas, x, y_base, t=0.0, flow=1.0, scale=1.0, water=True):
    """Кран с раковиной (вид спереди): столешница-тумба + раковина + изогнутый кран. flow 0..1 - сила струи.
    y_base - низ тумбы. Поверхность раковины (где сидит кот): y = y_base - 330*scale. Возвращает (x_spout, y_spout)."""
    s = scale
    canvas.save()
    canvas.translate(x, y_base)
    canvas.scale(s, s)
    pp.sheet(canvas, pp.rrect(-170, -330, 340, 330, 18, seed=400), 'olive', seed=400, lift=10, line_w=3.2)          # тумба
    pp.part(canvas, pp.rrect(-150, -250, 300, 210, 12, seed=401), 'olive2', seed=401, lift=2.4)
    pp.part(canvas, pp.ellipse(110, -150, 11, 11, seed=402, wob=0), 'cream', seed=402, lift=1.2, line_w=1.8)
    pp.sheet(canvas, pp.rrect(-190, -350, 380, 36, 14, seed=403), 'sand', seed=403, lift=6, line_w=3.0)            # столешница
    pp.part(canvas, pp.rrect(-120, -344, 240, 20, 10, seed=404), mix('sky', 'cream', 0.3), seed=404, lift=0, line_w=2.0, rim=False)  # раковина
    # кран: основание + дуга
    pp.sheet(canvas, pp.rrect(-22, -430, 44, 90, 12, seed=405), 'sand2', seed=405, lift=3, line_w=2.6)
    pp.sheet(canvas, pp.capsule(0, -420, 50, -450, 16, 14, seed=406), 'sand2', seed=406, lift=3, line_w=2.6)
    pp.sheet(canvas, pp.capsule(50, -450, 64, -420, 14, 11, seed=407), 'sand2', seed=407, lift=3, line_w=2.6)
    pp.sheet(canvas, pp.ellipse(-30, -440, 14, 14, seed=408, wob=0), 'terra', seed=408, lift=1.5, line_w=2.0)   # вентиль
    canvas.restore()
    sx, sy = x + 64 * s, y_base - 410 * s
    if water and flow > 0.02:
        water_stream(canvas, sx, sy, y_base - 336 * s, t, w=30 * s * flow)
    return sx, sy


# ====================================================================== слои (фоны)
class Layer:
    """Запечённая картинка слоя (в логических координатах холста) с запасом по краям для параллакса.
    Печётся в масштабе 1:1 к кадру (быстрый блит ~1 мс при статичной камере; при панораме/зуме - билинейно ~10 мс).
    Для сильных наездов (zoom > 1.25) поставьте paper.STATE.layer_res = 1.5 ДО первого рисования."""

    def __init__(self, key, fn, depth, margin=140, shadow=False, bbox=None, opaque=False):
        self.key, self.fn, self.depth, self.m, self.shadow = key, fn, depth, margin, shadow
        self.bbox = bbox or (-margin, -margin, W + margin, H + margin)
        self.opaque = opaque
        self.sp = None

    def sprite(self):
        res = pp.STATE.scale * getattr(pp.STATE, 'layer_res', 1.0)
        if self.sp is None or abs(self.sp.res - res) > 1e-6:
            self.sp = pp.bake(('LAYER',) + self.key, self.fn, self.bbox, shadow=False,
                              res=res, linear=True, opaque=self.opaque)
        return self.sp

    def draw(self, canvas, cam, alpha=1.0, extra=None):
        canvas.save()
        M = cam.matrix(self.depth)
        canvas.concat(skm(M))
        sc = pp.STATE.scale
        tx, ty = M[0, 2] * sc, M[1, 2] * sc
        aligned = (abs(M[0, 0] - 1) < 1e-6 and abs(M[1, 1] - 1) < 1e-6 and abs(M[0, 1]) < 1e-6 and abs(M[1, 0]) < 1e-6
                   and abs(tx - round(tx)) < 0.02 and abs(ty - round(ty)) < 0.02
                   and abs(getattr(pp.STATE, 'layer_res', 1.0) - 1.0) < 1e-6)
        self.sprite().draw(canvas, 0, 0, shadow=0, alpha=alpha, samp=pp._SAMP_NEAR if aligned else pp._SAMP_LIN)
        if extra:
            extra(canvas)
        canvas.restore()


def _moodwash(canvas, mood, amount):
    """Заливка настроения поверх фона (до героев): anger красный, calm голубой, heavy тёмный, warm тёплый."""
    if not mood or amount <= 0.01:
        return
    col = pp.PAL.get({'warm': 'glow', 'sunset': 'glow'}.get(mood, mood), mood)
    a = clamp01(amount)
    if mood == 'heavy':
        canvas.drawPaint(skia.Paint(Color=pp.rgba(col, 0.62 * a), BlendMode=skia.BlendMode.kMultiply))
        canvas.drawPaint(pp.P('#2B2342', 0.14 * a))
    else:
        canvas.drawPaint(skia.Paint(Color=pp.rgba(col, 0.50 * a), BlendMode=skia.BlendMode.kSoftLight))
        canvas.drawPaint(pp.P(col, 0.26 * a))


# ---------------------------------------------------------------------- комната
def _geo_band(cv, x, y, w, h, c1, c2, n=9, seed=0):
    """Полоска с геометрическим узором (ромбики) - бумажная аппликация."""
    pp.part(cv, pp.rrect(x, y, w, h, min(8, h / 2), seed=seed), c1, seed=seed, lift=1.2)
    step = w / n
    for i in range(n):
        pp.part(cv, pp.ngon(x + step * (i + 0.5), y + h / 2, h * 0.34, 4, 0, r=1.5, wob=0.0), c2, seed=seed + i + 1, lift=0.6, line_w=1.2, rim=False)


def _cushion(cv, cx, cy, w, h, c1, c2, seed, rot=0.0):
    """Подушка: скруглённый квадрат с каймой-стёжкой и ромбом посередине."""
    cv.save()
    cv.rotate(rot, cx, cy)
    pp.sheet(cv, pp.rrect(cx - w / 2, cy - h / 2, w, h, min(w, h) * 0.26, seed=seed), c1, seed=seed, lift=5, line_w=2.6)
    pp.ink(cv, pp.rrect(cx - w / 2 + 12, cy - h / 2 + 12, w - 24, h - 24, min(w, h) * 0.2, wob=0.002, seed=seed + 3), w=2.0, color=tint(c1, 0.55), a=0.8, close=True, dash=(7, 6))
    r = min(w, h) * 0.26
    pp.part(cv, pp.poly(((cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)), r=4, wob=0.0, seed=seed + 1), c2, seed=seed + 1, lift=1.6, line_w=1.8)
    pp.part(cv, pp.ngon(cx, cy, r * 0.42, 4, 0.0, r=2, wob=0.0), tint(c1, 0.45), seed=seed + 2, lift=0.8, line_w=1.3, rim=False)
    cv.restore()


def _room_bg(cv):
    # --- стена
    wall_base = 1180
    pp.sheet(cv, skia.Path.Rect(skia.Rect(-400, -400, W + 400, wall_base)), '#F6E4BF', seed=1, lift=0, shadow=False, edge=False, rim=False, tone=False)
    # нижняя панель стены (терракотовая вставка) + бордюр
    pp.part(cv, skia.Path.Rect(skia.Rect(-140, 1010, W + 140, wall_base)), mix('terra', 'sand', 0.48), seed=2, lift=4, rim_w=2.6, line_w=2.6)
    for i in range(14):
        pp.part(cv, pp.ngon(-40 + i * 100, 1102, 20, 4, 0, r=2, wob=0.0), mix('terra', 'sand', 0.22), seed=10 + i, lift=0.8, line_w=1.4, rim=False)
    pp.part(cv, skia.Path.Rect(skia.Rect(-140, 996, W + 140, 1014)), 'cream', seed=3, lift=1.5, line_w=2.0)
    # ниша-арка вокруг окна (слой бумаги светлее стены) + мелкий узор «ромбики» по стене
    for i in range(6):
        for j in range(5):
            x, y = 70 + i * 190 + (95 if j % 2 else 0), 120 + j * 150
            if 250 < x < 830 and 330 < y < 960:
                continue
            pp.part(cv, pp.ngon(x, y, 9, 4, 0, r=1, wob=0.0), '#E6D2A8', seed=15 + i * 5 + j, lift=0.4, line_w=1.0, line_a=0.0, rim=False, edge=False)
    niche = skia.Path()
    niche.moveTo(210, 1000)
    niche.lineTo(210, 760)
    niche.arcTo(skia.Rect(210, 330, 870, 990), 180, 180, False)
    niche.lineTo(870, 1000)
    niche.close()
    pp.part(cv, niche, '#F7EBD0', seed=20, lift=5.0, line_w=2.4, rim_w=3.0)
    # --- арочное окно
    wx0, wx1, wy0, wy1 = 340, 740, 470, 920
    arch = skia.Path()
    arch.moveTo(wx0, wy1)
    arch.lineTo(wx0, wy0 + 200)
    arch.arcTo(skia.Rect(wx0, wy0, wx1, wy0 + 400), 180, 180, False)
    arch.lineTo(wx1, wy1)
    arch.close()
    frame = pp.xform(arch, sx=1.14, sy=1.07, cx=540, cy=wy1)
    pp.sheet(cv, frame, 'terra', seed=30, lift=10, line_w=3.4)
    glass = pp.xform(arch, sx=0.95, sy=0.97, cx=540, cy=wy1)
    pp.part(cv, glass, mix('sky', 'cream', 0.25), seed=31, lift=0, line_w=2.4, rim_w=3.4)
    # небо в окне: два облачка и холм-слой (аппликация внутри стекла)
    cv.save()
    cv.clipPath(glass, skia.ClipOp.kIntersect, True)
    pp.part(cv, pp.cloud(480, 640, 150, 70, seed=2), 'cream', seed=32, lift=2.0, line_w=1.8)
    pp.part(cv, pp.cloud(650, 560, 110, 54, seed=3), 'cream', seed=33, lift=2.0, line_w=1.8)
    pp.part(cv, pp.blob(470, 930, 260, 110, seed=34, lobes=4, amt=0.08), 'olive', seed=34, lift=3, line_w=2.0)
    pp.part(cv, pp.blob(690, 950, 220, 100, seed=35, lobes=4, amt=0.08), 'olive2', seed=35, lift=3, line_w=2.0)
    cv.restore()
    # переплёт
    pp.part(cv, pp.rrect(wx0 + 190, wy0 + 40, 20, wy1 - wy0 - 40, 6, seed=36), 'terra2', seed=36, lift=2.0)
    pp.part(cv, pp.rrect(wx0 + 14, 690, 372, 20, 6, seed=37), 'terra2', seed=37, lift=2.0)
    # подоконник
    pp.sheet(cv, pp.rrect(wx0 - 34, wy1 - 6, 468, 30, 12, seed=46), 'sand2', seed=46, lift=7, line_w=3.0)
    # карниз и занавески со складками и подхватами
    pp.sheet(cv, pp.rrect(170, 420, 740, 20, 10, seed=39), 'sand2', seed=39, lift=6, line_w=2.6)
    for x in (170, 910):
        pp.sheet(cv, pp.ellipse(x, 430, 17, 17, seed=38, wob=0), 'terra', seed=38, lift=3, line_w=2.2)
    for sd, x in ((-1, 262), (1, 818)):
        w0, w1 = 64, 54
        top, bot = 440, 960
        pts = ((x - w0, top), (x + w0, top), (x + w1 + sd * 10, 770), (x + w0 + sd * 18, bot), (x - w0 + sd * 18, bot), (x - w1 + sd * 10, 770))
        pp.sheet(cv, pp.poly(pts, r=(6, 6, 30, 16, 16, 30), seed=36 + sd), 'olive', seed=36 + sd, lift=9, line_w=2.8)
        for k in range(4):
            xx = x - w0 + 16 + k * 28
            pp.ink(cv, pp.smooth_curve([(xx, 450), (xx + sd * 3 + 2, 700), (xx + sd * 9, bot - 10)]), w=2.6, color=shade('olive', 0.38), a=0.30)
        pp.part(cv, pp.rrect(x - w1 + sd * 10 - 6, 750, 2 * w1 + 12, 32, 14, seed=33), 'terra', seed=33, lift=3, line_w=2.2)
        pp.part(cv, pp.ellipse(x + sd * 10, 766, 7, 7, seed=34, wob=0), 'cream', seed=34, lift=0.8, line_w=1.4, rim=False)
    # --- пол
    pp.sheet(cv, skia.Path.Rect(skia.Rect(-400, wall_base - 6, W + 400, H + 400)), '#EBD3A2', seed=40, lift=0, shadow=False, edge=False, rim=False, tone=False)
    # тень от стены на пол (мягкая полоса)
    cv.save()
    cv.clipRect(skia.Rect(-400, wall_base - 6, W + 400, H + 400))
    cv.drawRect(skia.Rect(-140, wall_base - 6, W + 140, wall_base + 30), pp.P(pp.WORLD.shadow, 0.34, blur=16))
    cv.restore()
    # доски пола (линии) с лёгкой перспективой: расходятся от центра
    for i in range(-9, 10):
        x0 = 540 + i * 70
        x1 = 540 + i * 190
        pp.ink(cv, [(x0, wall_base), (x1, H + 60)], w=2.0, color=shade('#E2C896', 0.28), a=0.26)
    for j, yy in enumerate((1260, 1360, 1490, 1660, 1860)):
        pp.ink(cv, [(-140, yy), (W + 140, yy)], w=2.0, color=shade('#E2C896', 0.28), a=0.2)
    # световое пятно от окна на полу
    cv.save()
    sp = pp.poly(((380, 1250), (700, 1250), (860, 1560), (230, 1560)), r=24, seed=41)
    cv.drawPath(sp, pp.P('#FFF1C9', 0.30, blur=12))
    cv.restore()


def _room_carpet(cv):
    # ковёр в перспективе (трапеция), геометрический узор: ромбы, зубцы, кайма
    cx = 540
    top, bot = 1330, 1760
    tw, bw = 640, 960
    car = pp.poly(((cx - tw / 2, top), (cx + tw / 2, top), (cx + bw / 2, bot), (cx - bw / 2, bot)), r=(10, 10, 16, 16), seed=50)
    pp.sheet(cv, car, mix('terra', 'sand', 0.12), seed=50, lift=5, line_w=3.0)

    def pt(u, v):   # u -1..1 по ширине, v 0..1 сверху вниз
        w = lerp(tw, bw, v)
        return (cx + u * w / 2, lerp(top, bot, v))

    def quad(u0, u1, v0, v1):
        return pp.poly((pt(u0, v0), pt(u1, v0), pt(u1, v1), pt(u0, v1)), r=3, wob=0.0, seed=51)
    pp.part(cv, quad(-0.9, 0.9, 0.07, 0.93), mix('sand', 'cream', 0.2), seed=52, lift=1.6, line_w=2.0)
    pp.part(cv, quad(-0.8, 0.8, 0.14, 0.86), mix('terra', 'sand', 0.28), seed=53, lift=1.2, line_w=1.8)
    # центральные ромбы
    for i, (u, col) in enumerate(((-0.46, 'sky'), (0.0, 'olive'), (0.46, 'sky'))):
        p0, p1, p2, p3 = pt(u, 0.30), pt(u + 0.19, 0.50), pt(u, 0.70), pt(u - 0.19, 0.50)
        pp.part(cv, pp.poly((p0, p1, p2, p3), r=3, wob=0.0, seed=54 + i), col, seed=54 + i, lift=1.2, line_w=1.8)
        q0, q1, q2, q3 = pt(u, 0.38), pt(u + 0.10, 0.50), pt(u, 0.62), pt(u - 0.10, 0.50)
        pp.part(cv, pp.poly((q0, q1, q2, q3), r=2, wob=0.0, seed=58 + i), 'cream', seed=58 + i, lift=0.6, line_w=1.4, rim=False)
    # зубцы по краям
    for i in range(9):
        v = 0.12 + i * 0.09
        for u in (-0.84, 0.84):
            a, b, c2 = pt(u - 0.04, v), pt(u + 0.04, v), pt(u, v + 0.045)
            pp.part(cv, pp.poly((a, b, c2), r=1.5, wob=0.0, seed=70 + i), 'cream', seed=70 + i, lift=0.4, line_w=1.1, rim=False)
    # бахрома по короткой стороне (линии)
    for i in range(24):
        u = -0.95 + i * 0.0792
        x0, y0 = pt(u, 0.0)
        pp.ink(cv, [(x0, y0), (x0 + (u * 4), y0 - 16)], w=2.4, color=mix('sand', 'terra', 0.4), a=0.9)
        x1, y1 = pt(u, 1.0)
        pp.ink(cv, [(x1, y1), (x1 + u * 5, y1 + 18)], w=2.6, color=mix('sand', 'terra', 0.4), a=0.9)


def _room_mid(cv):
    # --- диван-маджлис вдоль стены: низкий, длинный, с подушками
    sofa_top, base = 1034, 1236
    seat = pp.rrect(40, sofa_top + 54, 1000, 148, 38, seed=80)
    pp.sheet(cv, pp.rrect(40, sofa_top - 28, 1000, 120, 44, seed=81), mix('olive', 'sand', 0.12), seed=81, lift=10, line_w=3.2)   # спинка
    pp.part(cv, pp.rrect(66, sofa_top - 8, 948, 70, 30, seed=82), mix('olive', 'cream', 0.2), seed=82, lift=2.4)
    pp.sheet(cv, seat, 'olive', seed=83, lift=10, line_w=3.2)
    for i in range(4):
        x = 66 + i * 240
        pp.part(cv, pp.rrect(x, sofa_top + 64, 232, 120, 28, seed=84 + i), mix('olive', 'cream', 0.14 if i % 2 else 0.04), seed=84 + i, lift=3.0)
        pp.ink(cv, [(x + 116, sofa_top + 80), (x + 116, sofa_top + 170)], w=1.8, color=shade('olive', 0.3), a=0.4, dash=(6, 6))
    pp.part(cv, pp.rrect(40, sofa_top + 160, 1000, 34, 16, seed=90), 'olive2', seed=90, lift=1.6)         # нижняя юбка
    for i in range(12):
        pp.part(cv, pp.ngon(76 + i * 84, sofa_top + 177, 10, 4, 0, r=1.5, wob=0.0), 'cream', seed=91 + i, lift=0.5, line_w=1.2, rim=False)
    for sd, x in ((-1, 60), (1, 1020)):    # подлокотники-валики
        pp.sheet(cv, pp.blob(x, sofa_top + 90, 52, 100, seed=110 + sd, lobes=3, amt=0.03), 'olive2', seed=110 + sd, lift=8, line_w=3.0)
    # подушки на диване
    _cushion(cv, 190, sofa_top + 36, 170, 150, 'terra', 'cream', 120, rot=-6)
    _cushion(cv, 330, sofa_top + 54, 150, 130, 'sky', 'cream', 122, rot=5)
    _cushion(cv, 810, sofa_top + 40, 160, 140, 'sand2', 'terra', 124, rot=-4)
    _cushion(cv, 940, sofa_top + 54, 150, 134, 'terra', 'sand', 126, rot=6)
    # --- полка на стене слева (для вазы) + настенный текстиль-ромбы (без письменности)
    pp.sheet(cv, pp.rrect(14, 780, 176, 24, 8, seed=130), 'sand2', seed=130, lift=8, line_w=2.8)
    pp.sheet(cv, pp.rrect(34, 804, 20, 40, 6, seed=131), 'terra2', seed=131, lift=2.4)
    pp.sheet(cv, pp.rrect(150, 804, 20, 40, 6, seed=132), 'terra2', seed=132, lift=2.4)
    pp.sheet(cv, pp.poly(((906, 520), (1062, 520), (1062, 760), (984, 800), (906, 760)), r=(6, 6, 10, 14, 10), seed=133), mix('sky', 'cream', 0.3), seed=133, lift=7, line_w=2.8)
    for i, (x, y, col) in enumerate(((984, 590, 'terra'), (984, 648, 'olive'), (984, 702, 'terra'))):
        pp.part(cv, pp.ngon(x, y, 30 - i * 4, 4, 0, r=3, wob=0.0), col, seed=140 + i, lift=1.4, line_w=1.8)
    pp.part(cv, pp.rrect(906, 520, 156, 18, 6, seed=145), 'sand2', seed=145, lift=1.2)


def _room_fg(cv):
    # крупные карточки по нижним углам (будут размыты tilt-shift'ом и доп. размытием)
    _cushion(cv, 40, 1900, 420, 300, 'terra', 'sand', 200, rot=-8)
    pp.part(cv, pp.blob(1040, 1930, 250, 130, seed=210, lobes=4, amt=0.06), 'olive2', seed=210, lift=6)
    pp.part(cv, pp.blob(900, 1960, 180, 120, seed=211, lobes=3, amt=0.06), 'olive', seed=211, lift=6)


class Room:
    """Комната дома. Плоскость героев: пол y 1300..1560 (линия ног), диван у стены (сиденье y~1100..1230)."""
    FLOOR_Y = 1480          # типичная линия ног героя
    FLOOR_MIN, FLOOR_MAX = 1290, 1620
    WALL_BASE = 1180
    SOFA_SEAT_Y = 1150      # поверхность сиденья дивана (для сидящих на нём героев, y_ground)
    CARPET_Y = 1540         # центр ковра
    WINDOW = (340, 470, 740, 920)
    SHELF = (14, 780, 190, 804)   # полка (x0,y0,x1,y1); вазу ставьте в (100, 780)
    TABLE_POS = (790, 1470)

    def __init__(self):
        self.l_bg = Layer(('room', 'bg'), _room_bg, 0.55, bbox=(-160, -160, W + 160, H + 160), opaque=True)
        self.l_carpet = Layer(('room', 'carpet'), _room_carpet, 0.9, bbox=(40, 1290, 1040, 1800))
        self.l_mid = Layer(('room', 'mid'), _room_mid, 0.70, bbox=(-60, 480, W + 60, 1290))
        self.l_fg = Layer(('room', 'fg'), _room_fg, 1.35, bbox=(-160, 1500, W + 160, H + 160))

    def draw_back(self, canvas, t, cam, mood=None, amount=0.0):
        """Стена с окном, пол, диван с подушками, ковёр. mood: 'anger'|'calm'|'heavy'|'warm' + amount 0..1."""
        self.l_bg.draw(canvas, cam)
        self.l_mid.draw(canvas, cam)
        self.l_carpet.draw(canvas, cam)
        _moodwash(canvas, mood, amount)

    draw = draw_back

    def draw_fg(self, canvas, t, cam, blur=1.0):
        """Крупные карточки переднего плана (по нижнему краю): мягко размыты."""
        canvas.save()
        cam.apply(canvas, self.l_fg.depth)
        sp = self._fg_blurred()
        sp.draw(canvas, 0, 0, shadow=0)
        canvas.restore()

    def _fg_blurred(self):
        if getattr(self, '_fgb', None) is None or self._fgb.res != pp.bake_res():
            def fn(cv):
                cv.save()
                layer = skia.Paint()
                layer.setImageFilter(skia.ImageFilters.Blur(10, 10))
                cv.saveLayer(None, layer)
                _room_fg(cv)
                cv.restore()
                cv.restore()
            self._fgb = pp.bake(('LAYER', 'room', 'fgblur'), fn, (-120, 1500, W + 120, H + 120), shadow=False)
        return self._fgb

    def table(self, canvas, x, y_ground, scale=1.0, items=()):
        """Низкий круглый столик (y_ground - пол). items - список имён реквизита, ставятся на столешницу по порядку."""
        s = scale
        canvas.save()
        canvas.translate(x, y_ground)
        canvas.scale(s, s)
        pp.ground_shadow(canvas, 20, 6, 300, 44, alpha=1.0)
        for sd in (-1, 1):       # ножки
            pp.sheet(canvas, pp.capsule(sd * 78, -78, sd * 98, 0, 13, 10, seed=500), 'sand2', seed=500, lift=3, line_w=2.4)
        pp.sheet(canvas, pp.rrect(-30, -92, 60, 60, 12, seed=501), 'sand2', seed=501, lift=3, line_w=2.4)      # центральная ножка
        pp.sheet(canvas, pp.ellipse(0, -118, 156, 42, seed=502), 'terra', seed=502, lift=8, line_w=3.0)         # торец
        pp.sheet(canvas, pp.ellipse(0, -128, 148, 36, seed=503), mix('terra', 'sand', 0.4), seed=503, lift=0, line_w=2.4)  # столешница
        pp.ink(canvas, pp.ellipse(0, -128, 124, 28, wob=0.0), w=2.0, color='cream', a=0.9, dash=(8, 7))
        for i in range(8):
            a = i * math.pi / 4
            pp.part(canvas, pp.ngon(112 * math.cos(a) * 0.86, -128 + 26 * math.sin(a) * 0.86, 6, 4, a, r=1, wob=0.0), 'cream', seed=504 + i, lift=0.4, line_w=1.0, rim=False)
        canvas.restore()
        return (x, y_ground - 128 * s)     # центр столешницы

    def table_top_y(self, y_ground, scale=1.0):
        return y_ground - 128 * scale


ROOM = Room()


# ---------------------------------------------------------------------- двор
def _yard_sky(cv):
    pp.sheet(cv, skia.Path.Rect(skia.Rect(-400, -400, W + 400, 900)), '#BFDDE8', seed=1, lift=0, shadow=False, edge=False, rim=False, tone=False)
    pp.part(cv, pp.blob(300, 140, 560, 230, seed=2, lobes=4, amt=0.04), '#CBE4EC', seed=2, lift=2, line_w=1.0, line_a=0.2, rim=False)
    pp.part(cv, pp.blob(800, 330, 520, 200, seed=3, lobes=4, amt=0.04), '#D3EAF0', seed=3, lift=2, line_w=1.0, line_a=0.2, rim=False)
    pp.part(cv, pp.blob(820, 100, 120, 120, seed=4, lobes=3, amt=0.02), '#FFEFC2', seed=4, lift=0, line_w=0, line_a=0.0, rim=False)   # солнце-диск


def _yard_wall(cv):
    top = 520
    base = 1190
    wall = pp.poly(((-140, top + 40), (-60, top + 8), (200, top + 24), (460, top), (700, top + 20), (980, top + 6), (1220, top + 34), (1220, base), (-140, base)),
                   r=(30, 30, 30, 30, 30, 30, 30, 4, 4), seed=10)
    pp.sheet(cv, wall, mix('sand', 'terra', 0.20), seed=10, lift=14, line_w=3.4)
    # глиняные «кирпичи» - вынесенные прямоугольники
    rng = np.random.RandomState(4)
    for r_ in range(7):
        y = top + 62 + r_ * 92
        off = 0 if r_ % 2 == 0 else 70
        for c_ in range(-1, 9):
            x = c_ * 140 + off
            if y + 74 > base - 6:
                continue
            pp.part(cv, pp.rrect(x, y, 128, 76, 18, seed=int(rng.randint(0, 999))), mix('sand', 'terra', 0.12 + 0.18 * rng.rand()), seed=int(rng.randint(0, 999)), lift=1.4, line_w=1.4, line_a=0.4, rim_w=1.8)
    # верхний гребень стены
    pp.part(cv, pp.poly(((-140, top + 40), (-60, top + 8), (200, top + 24), (460, top), (700, top + 20), (980, top + 6), (1220, top + 34), (1220, top + 66), (-140, top + 72)),
                        r=18, seed=11), mix('sand2', 'terra', 0.15), seed=11, lift=4, line_w=2.4)
    # арочные ворота (справа, для друзей)
    gx0, gx1, gy0 = 700, 960, 760
    gate = skia.Path()
    gate.moveTo(gx0, base)
    gate.lineTo(gx0, gy0 + 130)
    gate.arcTo(skia.Rect(gx0, gy0, gx1, gy0 + 260), 180, 180, False)
    gate.lineTo(gx1, base)
    gate.close()
    pp.sheet(cv, pp.xform(gate, sx=1.1, sy=1.04, cx=830, cy=base), 'terra2', seed=12, lift=8, line_w=3.2)
    pp.part(cv, gate, mix('olive2', 'umber', 0.2), seed=13, lift=0, line_w=2.4, rim_w=3.2)
    for i in range(6):
        pp.part(cv, pp.rrect(gx0 + 10 + i * 42, gy0 + 120 - (i % 2) * 0, 34, base - gy0 - 120, 8, seed=14 + i), mix('olive2', 'umber', 0.1 + 0.05 * (i % 2)), seed=14 + i, lift=1.2, line_w=1.4, rim=False, line_a=0.5)


def _yard_ground(cv):
    base = 1190
    pp.sheet(cv, skia.Path.Rect(skia.Rect(-400, base - 8, W + 400, H + 400)), '#E3CB98', seed=20, lift=0, shadow=False, edge=False, rim=False, tone=False)
    cv.save()
    cv.clipRect(skia.Rect(-400, base - 8, W + 400, H + 400))
    cv.drawRect(skia.Rect(-140, base - 8, W + 140, base + 34), pp.P(pp.WORLD.shadow, 0.34, blur=16))
    cv.restore()
    # каменная дорожка: плиты в перспективе от стены к низу, слегка петляет
    rng = np.random.RandomState(9)
    rows = 9
    for r_ in range(rows):
        v0, v1 = r_ / rows, (r_ + 1) / rows
        y0 = lerp(base + 20, H + 60, v0 ** 1.25)
        y1 = lerp(base + 20, H + 60, v1 ** 1.25) - 8
        w0 = lerp(300, 880, v0 ** 1.25)
        w1 = lerp(300, 880, v1 ** 1.25)
        cx0 = 540 - 60 * (1 - v0)
        cx1 = 540 - 60 * (1 - v1)
        n = 2 if r_ < 4 else 3
        for c_ in range(n):
            a0 = -0.5 + c_ / n
            a1 = -0.5 + (c_ + 1) / n
            pts = ((cx0 + a0 * w0 + 6, y0), (cx0 + a1 * w0 - 6, y0), (cx1 + a1 * w1 - 6, y1), (cx1 + a0 * w1 + 6, y1))
            col = mix('#CFC4AC', '#B8A98A', rng.rand())
            pp.sheet(cv, pp.poly(pts, r=(14, 14, 18, 18), seed=int(rng.randint(0, 999))), col, seed=int(rng.randint(0, 999)), lift=2.4, line_w=2.4, rim_w=2.4)
    # трава-кустики по краям (аппликация)
    for i, (x, y, s) in enumerate(((60, 1250, 1.0), (140, 1235, 0.7), (990, 1260, 1.0), (930, 1240, 0.8), (40, 1560, 1.2), (1040, 1620, 1.3))):
        for k in range(5):
            a = math.radians(-60 + k * 30)
            tip = (x + 70 * s * math.sin(a), y - 70 * s * math.cos(a))
            leaf = pp.poly(((x - 9 * s, y), (x + 9 * s, y), tip), r=(3, 3, 8), seed=30 + i * 10 + k, wob=0.0)
            pp.sheet(cv, leaf, 'olive' if k % 2 else 'olive2', seed=30 + i * 10 + k, lift=1.6, line_w=1.8, thick=False)


def _yard_step(cv):
    # ступенька у дома слева: два бруса
    x0, y0 = 40, 1330
    pp.sheet(cv, pp.rrect(x0, y0, 420, 66, 16, seed=40), mix('sand2', '#B8A98A', 0.4), seed=40, lift=8, line_w=3.0)
    pp.part(cv, pp.rrect(x0, y0 + 30, 420, 36, 12, seed=41), mix('#B8A98A', 'umber', 0.12), seed=41, lift=0, line_w=2.0, rim=False)
    pp.sheet(cv, pp.rrect(x0 + 40, y0 - 70, 340, 74, 16, seed=42), mix('sand2', '#B8A98A', 0.25), seed=42, lift=8, line_w=3.0)
    pp.part(cv, pp.rrect(x0 + 40, y0 - 34, 340, 34, 12, seed=43), mix('#B8A98A', 'umber', 0.12), seed=43, lift=0, line_w=2.0, rim=False)


class Yard:
    """Двор: небо, глиняная стена с воротами (друзья - за воротами), финиковая пальма, каменная дорожка, ступенька.
    Линия ног героя на дорожке y 1300..1600; ступенька: сидеть на её верхней плоскости y_ground = STEP_SEAT_Y."""
    FLOOR_Y = 1440
    FLOOR_MIN, FLOOR_MAX = 1280, 1640
    WALL_BASE = 1190
    STEP_X, STEP_SEAT_Y = (40, 460), 1262
    GATE = (700, 760, 960, 1190)

    def __init__(self):
        self.l_sky = Layer(('yard', 'sky'), _yard_sky, 0.25, bbox=(-200, -200, W + 200, 920), opaque=True)
        self.l_wall = Layer(('yard', 'wall'), _yard_wall, 0.55, bbox=(-160, 470, W + 160, 1230))
        self.l_ground = Layer(('yard', 'ground'), _yard_ground, 0.9, bbox=(-160, 1160, W + 160, H + 160), opaque=True)
        self.l_step = Layer(('yard', 'step'), _yard_step, 1.0, bbox=(0, 1230, 520, 1420))

    def draw_back(self, canvas, t, cam, mood=None, amount=0.0, palm=True, palm_scale=0.74, friends=False):
        self.l_sky.draw(canvas, cam)
        # облака плывут очень медленно (параллакс по времени)
        self._clouds(canvas, t, cam)
        self.l_wall.draw(canvas, cam)
        if friends:      # друзья за воротами (голоса - за кадром)
            friends_behind_gate(canvas, t, cam)
        if palm:
            self.palm(canvas, 200, 1240, t, cam, scale=palm_scale)
        self.l_ground.draw(canvas, cam)
        self.l_step.draw(canvas, cam)
        _moodwash(canvas, mood, amount)

    draw = draw_back

    def draw_fg(self, canvas, t, cam):
        """Передний план: размытая листва пальмы по краю."""
        canvas.save()
        cam.apply(canvas, 1.3)
        sp = self._fg_blurred()
        sp.draw(canvas, 0, 0, shadow=0)
        canvas.restore()

    def _fg_blurred(self):
        if getattr(self, '_fgb', None) is None or self._fgb.res != pp.bake_res():
            def fn(cv):
                lay = skia.Paint()
                lay.setImageFilter(skia.ImageFilters.Blur(11, 11))
                cv.saveLayer(None, lay)
                for i, (x, y, s) in enumerate(((20, 1930, 1.6), (1060, 1940, 1.8), (330, 1990, 1.2))):
                    for k in range(6):
                        a = math.radians(-70 + k * 28)
                        tip = (x + 220 * s * math.sin(a), y - 260 * s * math.cos(a))
                        leaf = pp.poly(((x - 30 * s, y), (x + 30 * s, y), tip), r=(6, 6, 30), seed=60 + i * 7 + k, wob=0.0)
                        pp.sheet(cv, leaf, 'olive' if k % 2 else 'olive2', seed=60 + i * 7 + k, lift=8, line_w=3.0)
                cv.restore()
            self._fgb = pp.bake(('LAYER', 'yard', 'fgblur'), fn, (-120, 1500, W + 120, H + 120), shadow=False)
        return self._fgb

    def _clouds(self, canvas, t, cam):
        canvas.save()
        cam.apply(canvas, 0.3)
        for i, (x, y, w, sp) in enumerate(((140, 250, 330, 5.0), (700, 150, 260, 3.4), (900, 420, 300, 4.2))):
            xx = (x + t * sp) % (W + 500) - 250
            _CLOUD_SP[i] = pp.bake(('CLOUD', i), lambda cv, w=w, i=i: pp.sheet(cv, pp.cloud(0, 0, w, w * 0.45, seed=i + 2), 'cream', seed=i + 20, lift=0, shadow=False, line_w=2.6),
                                   (-w * 0.47, -w * 0.28, w * 0.47, w * 0.24), res=_bgres(), linear=True)
            _CLOUD_SP[i].draw(canvas, xx, y, shadow=0.6)
        canvas.restore()

    def palm(self, canvas, x, y_base, t, cam, scale=1.0):
        """Финиковая пальма: ствол из бумажных колец + крона из 9 листьев-лент, плавно качается на ветру."""
        canvas.save()
        cam.apply(canvas, 0.8)
        s = scale
        trunk = _palm_trunk_sprite()
        trunk.draw(canvas, x, y_base, 0, s, s, shadow=1.0)
        sway = 1.6 * math.sin(t * 0.9) + 0.8 * math.sin(t * 1.7 + 1)
        top = (x + 18 * s + sway * 3, y_base - 760 * s)
        for i in range(9):
            a = -118 + i * 29.5
            ph = t * 1.2 + i * 0.7
            ang = a + sway * 2 + 3.2 * math.sin(ph)
            fr = _palm_frond_sprite(i % 3)
            fr.draw(canvas, top[0], top[1], ang, s, s, shadow=0.9)
        # финики - гроздь под кроной
        _palm_dates_sprite().draw(canvas, top[0] - 6 * s, top[1] + 12 * s, 2 * sway, s, s, shadow=1.0)
        canvas.restore()


_CLOUD_SP = {}


def _bgres():
    """Разрешение запекания для фоновых движущихся деталей (облака, пальма): 1:1 к кадру, без мипов."""
    return pp.STATE.scale * 1.0


def _palm_trunk_sprite():
    def fn(cv):
        n = 12
        for i in range(n):
            y = -i * 64
            w = lerp(74, 54, i / n)
            sway = 16 * (i / n) ** 1.5
            pp.sheet(cv, pp.rrect(-w / 2 + sway, y - 70, w, 74, 26, seed=70 + i), mix('terra2', 'sand', 0.5 + 0.1 * (i % 2)), seed=70 + i, lift=3.2, line_w=2.8, thick=False)
            pp.ink(cv, [(-w / 2 + 12 + sway, y - 40), (w / 2 - 12 + sway, y - 52)], w=2.0, color=shade('terra2', 0.2), a=0.5)
    return pp.bake(('PALM', 'trunk'), fn, (-80, -840, 90, 12), res=_bgres(), linear=True)


def _palm_frond_sprite(v):
    def fn(cv):
        L = 420 + 40 * v
        rib = pp.smooth_curve([(0, 0), (16, -L * 0.4), (42, -L * 0.8), (96, -L)])
        # лист: широкая зубчатая лента
        pts = []
        n = 11
        for i in range(n + 1):
            u = i / n
            cx, cy = 96 * u ** 1.9, -L * u
            wd = 56 * math.sin(math.pi * min(1, u * 1.05)) ** 0.8 + 6
            pts.append((cx - wd, cy + 10 * (i % 2)))
        for i in range(n, -1, -1):
            u = i / n
            cx, cy = 96 * u ** 1.9, -L * u
            wd = 56 * math.sin(math.pi * min(1, u * 1.05)) ** 0.8 + 6
            pts.append((cx + wd, cy + 10 * ((i + 1) % 2)))
        leaf = pp.poly(tuple(pts), r=6, seed=80 + v)
        pp.sheet(cv, leaf, mix('olive', 'olive2', 0.4 + 0.2 * v), seed=80 + v, lift=0, shadow=False, line_w=2.8)
        cv.drawPath(rib, pp.P(shade('olive2', 0.4), 0.8, w=3.4))
        for i in range(1, 8):
            u = i / 8
            cx, cy = 96 * u ** 1.9, -L * u
            pp.ink(cv, [(cx, cy), (cx - 38 * math.sin(math.pi * u), cy - 14)], w=2.0, color=shade('olive2', 0.35), a=0.45)
            pp.ink(cv, [(cx, cy), (cx + 38 * math.sin(math.pi * u), cy - 14)], w=2.0, color=shade('olive2', 0.35), a=0.45)
    return pp.bake(('PALM', 'frond', v), fn, (-66, -(440 + 40 * v), 166, 18), res=_bgres(), linear=True)


def _palm_dates_sprite():
    def fn(cv):
        for i, (x, y) in enumerate(((-30, 20), (-8, 36), (16, 22), (34, 40), (-18, 60), (8, 62), (28, 72), (-34, 48))):
            pp.sheet(cv, pp.ellipse(x, y, 11, 16, seed=90 + i, rot=0.2 * (i % 3 - 1)), mix(DATE, 'terra', 0.2), seed=90 + i, lift=1.2, line_w=1.8, thick=False)
    return pp.bake(('PALM', 'dates'), fn, (-60, 0, 60, 100), res=_bgres(), linear=True)


YARD = Yard()


def friends_behind_gate(canvas, t, cam, show=True, depth=0.55):
    """Силуэты друзей за воротами двора (рисуются после стены, до дорожки): три мальчика видны по пояс,
    подпрыгивают и машут. Голоса - за кадром. Возвращает nothing."""
    from . import chars
    if not show:
        return
    canvas.save()
    cam.apply(canvas, depth)
    gx0, gy0, gx1, base = Yard.GATE
    canvas.clipRect(skia.Rect(gx0 + 8, gy0 - 40, gx1 - 8, 1060))
    for i, (rig, x, sc) in enumerate(((chars.FRIENDS[0], 770, 0.72), (chars.FRIENDS[1], 830, 0.84), (chars.FRIENDS[2], 892, 0.7))):
        hop = max(0.0, math.sin(t * 5 + i * 1.9)) * 16
        pose = chars.Pose(bob=hop, arm_a=(150 + 14 * math.sin(t * 7 + i), 20), arm_b=(30, 20), head_tilt=3 * math.sin(t * 3 + i), breath=0)
        rig.draw(canvas, x, 1210 + 10 * i, sc, pose, t, floor_shadow=False)
    canvas.restore()
