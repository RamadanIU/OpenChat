# -*- coding: utf-8 -*-
"""Реквизит и мини-сцены в круглых рамках для ролика s06 «Опять суп?» (без лиц: у крестьянина и водителя гладкий овал)."""
import math

import numpy as np
import skia

from shorts.common import paper as pp, chars, sets
from shorts.common.paper import clamp01, lerp, mix, shade, tint

SKIN = mix('caramel', 'caramel2', 0.6)
SKIN_D = mix('caramel2', 'terra', 0.2)


# ---------------------------------------------------------------- напольные подушки (на них откидывается Юсуф)
def pillow_stack_sprite():
    def fn(cv):
        sets._cushion(cv, -10, -78, 300, 190, 'terra', 'cream', 600, rot=-5)
        sets._cushion(cv, 40, -150, 250, 170, 'sky', 'cream', 602, rot=7)
    return pp.bake(('S06', 'pillows'), fn, (-190, -260, 190, 20))


def draw_pillows(cv, x, y, s=1.0):
    pillow_stack_sprite().draw(cv, x, y, 0, s, s, shadow=1.0)


# ---------------------------------------------------------------- мелкий реквизит
def knife_sprite():
    def fn(cv):
        pp.sheet(cv, pp.poly(((0, -10), (92, -10), (104, 0), (92, 12), (0, 12)), r=(3, 3, 6, 3, 3), seed=620), '#D9D3C4', seed=620, lift=1.6, line_w=2.0)
        pp.part(cv, pp.rrect(-62, -9, 68, 20, 8, seed=621), 'terra2', seed=621, lift=1.4, line_w=2.0)
    return pp.bake(('S06', 'knife'), fn, (-66, -14, 108, 16))


def carrot_sprite(n=0):
    def fn(cv):
        body = pp.poly(((-8, -16), (74, -7), (78, 0), (74, 7), (-8, 16)), r=(10, 4, 4, 4, 10), seed=630 + n)
        pp.sheet(cv, body, '#E8873A', seed=630 + n, lift=2.0, line_w=2.0)
        for i, x in enumerate((8, 26, 44)):
            pp.ink(cv, [(x, -9 + i), (x + 6, -3 + i)], w=1.6, color='terra2', a=0.6)
        for i, a in enumerate((-30, 0, 28)):
            pp.sheet(cv, pp.capsule(-8, 0, -8 - 40 * math.cos(math.radians(a)), 40 * math.sin(math.radians(a)), 5.5, 3.5, seed=640 + i + n), 'olive', seed=640 + i + n, lift=0.8, line_w=1.6)
    return pp.bake(('S06', 'carrot', n), fn, (-56, -50, 82, 50))


def slice_sprite():
    def fn(cv):
        pp.sheet(cv, pp.ellipse(0, 0, 13, 13, seed=650), '#EE9440', seed=650, lift=1.0, line_w=1.6)
        pp.part(cv, pp.ellipse(0, 0, 6, 6, seed=651, wob=0.0), '#F6BE78', seed=651, lift=0.0, line_w=1.0, rim=False)
    return pp.bake(('S06', 'slice'), fn, (-15, -15, 15, 15))


def board_sprite():
    def fn(cv):
        pp.sheet(cv, pp.rrect(-170, -26, 340, 52, 22, seed=660), mix('sand', 'terra', 0.2), seed=660, lift=5, line_w=2.6)
        pp.part(cv, pp.rrect(-150, -16, 300, 32, 14, seed=661), mix('sand', 'cream', 0.3), seed=661, lift=0, line_w=1.6, rim=False)
        pp.part(cv, pp.ellipse(158, 0, 7, 7, seed=662, wob=0.0), mix('sand2', 'terra', 0.4), seed=662, lift=0, line_w=1.4)
    return pp.bake(('S06', 'board'), fn, (-176, -32, 176, 32))


# ================================================================= круглые рамки
R = 200.0                 # радиус рамки (логические px)


def _ring_sprite():
    def fn(cv):
        ring = skia.Path()
        ring.addCircle(0, 0, R + 24)
        ring.addCircle(0, 0, R - 2)
        ring.setFillType(skia.PathFillType.kEvenOdd)
        pp.sheet(cv, ring, 'terra', seed=700, lift=9, line_w=3.2)
        inner = skia.Path()
        inner.addCircle(0, 0, R + 10)
        inner.addCircle(0, 0, R + 1)
        inner.setFillType(skia.PathFillType.kEvenOdd)
        pp.part(cv, inner, 'cream', seed=701, lift=1.2, line_w=1.8)
        for i in range(12):
            a = i * math.pi / 6 + 0.26
            pp.part(cv, pp.ngon((R + 14) * math.cos(a), (R + 14) * math.sin(a), 5.5, 4, a, r=1, wob=0.0), 'terra2', seed=702 + i, lift=0.4, line_w=1.0, rim=False)
    return pp.bake(('S06', 'ring'), fn, (-R - 30, -R - 30, R + 30, R + 30))


def frame(cv, x, y, k, content, t, tilt=0.0):
    """Круглая рамка с pop-up (k - прогресс появления 0..1+), content(cv, t) рисует внутри круга радиуса R в локальных координатах."""
    if k <= 0.001:
        return
    s = max(0.001, pp.spring(min(k, 1.0) * 1.9, freq=1.0, zeta=0.34)) if k < 1.0 else 1.0 + 0.0
    if k >= 1.0:
        s = 1.0 + 0.04 * pp.damped(k - 1.0, 1.0, 3.0, 4.0) * 0.0
    cv.save()
    cv.translate(x, y)
    cv.rotate(tilt)
    cv.scale(s, s)
    ring = _ring_sprite()
    # подложка-тень и сам круг
    disc = skia.Path()
    disc.addCircle(0, 0, R)
    pp.cast_shadow(cv, disc, 10.0)
    cv.save()
    cv.clipPath(disc, skia.ClipOp.kIntersect, True)
    content(cv, t)
    cv.restore()
    ring.draw(cv, 0, 0, 0, 1, 1, shadow=0.0)
    cv.restore()


# ---------------------------------------------------------------- 1. дождь над полем
def _field_sprite():
    def fn(cv):
        sky = skia.Paint()
        sky.setShader(skia.GradientShader.MakeLinear([(0, -R), (0, 60)], [skia.Color(*pp.C(mix('sky2', 'heavy', 0.28))), skia.Color(*pp.C(mix('sky', 'cream', 0.35)))]))
        cv.drawRect(skia.Rect(-R - 10, -R - 10, R + 10, R + 10), sky)
        pp.part(cv, pp.blob(-110, 40, 190, 70, seed=710, lobes=4, amt=0.07), 'olive', seed=710, lift=2, line_w=2.0)
        pp.part(cv, pp.blob(120, 60, 200, 80, seed=711, lobes=4, amt=0.07), 'olive2', seed=711, lift=2, line_w=2.0)
        pp.sheet(cv, pp.poly(((-R - 20, 70), (R + 20, 70), (R + 20, R + 20), (-R - 20, R + 20)), r=4, seed=712), mix('olive', 'sand', 0.25), seed=712, lift=0, shadow=False, line_w=2.0, edge=False)
        for i in range(7):                       # борозды в перспективе
            x0 = -R + i * 66
            pp.ink(cv, [(x0 * 0.35, 80), (x0 * 1.5, R + 10)], w=5.0, color=mix('terra', 'sand', 0.3), a=0.55)
        for i, (x, y) in enumerate(((-120, 110), (-30, 96), (60, 120), (140, 100), (-90, 160), (20, 168), (110, 174))):   # росточки
            pp.part(cv, pp.capsule(x, y, x - 5, y - 16, 3.2, 2.2, seed=715 + i), 'olive2', seed=715 + i, lift=0.6, line_w=1.2, rim=False)
            pp.part(cv, pp.capsule(x, y, x + 6, y - 14, 3.2, 2.2, seed=725 + i), 'olive', seed=725 + i, lift=0.6, line_w=1.2, rim=False)
        for i, (x, y, w) in enumerate(((-70, -110, 190), (90, -80, 170))):
            pp.sheet(cv, pp.cloud(x, y, w, w * 0.5, seed=730 + i), mix('cream', 'heavy', 0.38), seed=730 + i, lift=3, line_w=2.0)
    return pp.bake(('S06', 'field'), fn, (-R - 12, -R - 12, R + 12, R + 12), shadow=False)


def scene_rain(cv, t):
    _field_sprite().draw(cv, 0, 0, shadow=0)
    rng = np.random.RandomState(3)
    col = mix('sky2', 'cream', 0.15)
    for i in range(44):
        x0 = rng.uniform(-R - 40, R + 40)
        sp = rng.uniform(420, 620)
        y0 = rng.uniform(0, 520)
        y = -R - 30 + ((y0 + t * sp) % 520)
        L = rng.uniform(18, 30)
        pp.ink(cv, [(x0 - 0.18 * y, y), (x0 - 0.18 * y - 4, y + L)], w=3.0, color=col, a=0.85)
    for i in range(10):                         # круги на земле
        ph = (t * 1.3 + i * 0.37) % 1.0
        x, y = -150 + (i * 97) % 300, 90 + (i * 53) % 100
        cv.drawOval(skia.Rect(x - 14 * ph, y - 5 * ph, x + 14 * ph, y + 5 * ph), pp.P('cream', 0.7 * (1 - ph), w=2.0))


# ---------------------------------------------------------------- 2. крестьянин собирает морковь
def _farm_sprite():
    def fn(cv):
        sky = skia.Paint()
        sky.setShader(skia.GradientShader.MakeLinear([(0, -R), (0, 40)], [skia.Color(*pp.C('sky')), skia.Color(*pp.C(mix('cream', 'glow', 0.25)))]))
        cv.drawRect(skia.Rect(-R - 10, -R - 10, R + 10, R + 10), sky)
        pp.sheet(cv, pp.ellipse(110, -110, 38, 38, seed=740), 'glow', seed=740, lift=0, shadow=False, line_w=2.0)
        pp.part(cv, pp.blob(-100, 40, 200, 60, seed=741, lobes=4, amt=0.07), 'olive', seed=741, lift=2, line_w=2.0)
        pp.part(cv, pp.blob(130, 52, 180, 56, seed=742, lobes=4, amt=0.07), mix('olive', 'sand', 0.4), seed=742, lift=2, line_w=2.0)
        pp.sheet(cv, pp.poly(((-R - 20, 62), (R + 20, 62), (R + 20, R + 20), (-R - 20, R + 20)), r=4, seed=743), mix('terra', 'sand', 0.45), seed=743, lift=0, shadow=False, edge=False)
        for i in range(5):
            y = 96 + i * 30
            pp.ink(cv, [(-R - 10, y), (R + 10, y + 4)], w=4.0, color=mix('terra2', 'sand', 0.3), a=0.45)
        for i, x in enumerate(range(-170, 190, 52)):         # ботва моркови
            for j, y in enumerate((100, 150)):
                xx, yy = x + 20 * (j % 2), y
                for k, a in enumerate((-24, 0, 24)):
                    pp.part(cv, pp.capsule(xx, yy, xx + 20 * math.sin(math.radians(a)), yy - 28 * math.cos(math.radians(a)), 3.4, 2.2, seed=750 + i + j * 9 + k), 'olive' if k % 2 else 'olive2', seed=750 + i + j * 9 + k, lift=0.5, line_w=1.1, rim=False)
    return pp.bake(('S06', 'farm'), fn, (-R - 12, -R - 12, R + 12, R + 12), shadow=False)


def _farmer_parts():
    robe = mix('olive2', 'umber', 0.25)
    shirt = mix('sand2', 'terra', 0.3)

    def body(cv):
        pp.sheet(cv, pp.poly(((-34, -150), (34, -150), (44, -20), (-44, -20)), r=(16, 16, 8, 8), seed=770), robe, seed=770, lift=3, line_w=2.4)
        pp.part(cv, pp.rrect(-34, -86, 68, 12, 5, seed=771), 'terra2', seed=771, lift=0.6, line_w=1.4, rim=False)

    def legs(cv):
        for sd in (-1, 1):
            pp.sheet(cv, pp.capsule(sd * 18, -30, sd * 20, 0, 16, 14, seed=772 + sd), mix('sand', 'cream', 0.3), seed=772 + sd, lift=1.6, line_w=2.0)
            pp.sheet(cv, pp.ellipse(sd * 22 + 6, 4, 22, 9, seed=774 + sd), 'terra2', seed=774 + sd, lift=1.0, line_w=1.8)

    def head(cv):
        pp.sheet(cv, pp.ellipse(0, -30, 36, 44, seed=776), SKIN, seed=776, lift=2.4, line_w=2.4)
        # соломенная шляпа с широкими полями (голова покрыта)
        pp.sheet(cv, pp.ellipse(0, -62, 74, 17, seed=777), mix('sand', 'glow', 0.4), seed=777, lift=3, line_w=2.4)
        pp.sheet(cv, pp.poly(((-38, -62), (38, -62), (32, -92), (-32, -92)), r=(4, 4, 18, 18), seed=778), mix('sand', 'glow', 0.35), seed=778, lift=2, line_w=2.2)
        pp.part(cv, pp.rrect(-38, -72, 76, 9, 3, seed=779), 'terra', seed=779, lift=0.4, line_w=1.2, rim=False)

    def arm(cv):
        pp.sheet(cv, pp.capsule(0, 0, 0, 62, 11, 9, seed=780), robe, seed=780, lift=1.6, line_w=2.0)
        pp.sheet(cv, pp.ellipse(0, 70, 11, 11, seed=781), SKIN, seed=781, lift=0.8, line_w=1.8)
    return {
        'body': pp.bake(('S06', 'f_body'), body, (-50, -156, 50, -14)),
        'legs': pp.bake(('S06', 'f_legs'), legs, (-48, -40, 56, 16)),
        'head': pp.bake(('S06', 'f_head'), head, (-80, -112, 80, 20)),
        'arm': pp.bake(('S06', 'f_arm'), arm, (-18, -12, 18, 84)),
    }


def _basket_sprite():
    def fn(cv):
        pp.sheet(cv, pp.poly(((-52, -50), (52, -50), (40, 0), (-40, 0)), r=(8, 8, 12, 12), seed=790), mix('sand2', 'terra', 0.35), seed=790, lift=3, line_w=2.4)
        for i in range(4):
            pp.ink(cv, [(-44 + i * 28, -46), (-34 + i * 22, -4)], w=2.0, color='terra2', a=0.5)
        pp.part(cv, pp.rrect(-54, -56, 108, 12, 5, seed=791), 'terra2', seed=791, lift=1.0, line_w=1.6)
    return pp.bake(('S06', 'basket'), fn, (-60, -62, 60, 6))


def scene_farmer(cv, t):
    _farm_sprite().draw(cv, 0, 0, shadow=0)
    P = _farmer_parts()
    cyc = (t / 1.7) % 1.0                    # цикл: нагнуться -> выдернуть -> выпрямиться -> положить в корзину
    bend = pp.keys(cyc, [(0.0, 0.0), (0.18, 1.0), (0.42, 1.0), (0.62, 0.05), (1.0, 0.0)])
    pull = pp.keys(cyc, [(0.0, 0.0), (0.30, 0.0), (0.46, 1.0), (0.62, 1.0), (0.86, 0.0), (1.0, 0.0)])
    fx, fy = -30, 168
    # корзина с морковью
    bx, by = 112, 176
    _basket_sprite().draw(cv, bx, by, 0, 1, 1, shadow=0.8)
    for i, dx in enumerate((-30, -6, 20)):
        carrot_sprite(i).draw(cv, bx + dx, by - 54, -68 + i * 12, 0.5, 0.5, shadow=0.0)
    P['legs'].draw(cv, fx, fy, 0, 1, 1, shadow=0.8)
    cv.save()
    cv.translate(fx, fy - 20)
    cv.rotate(46 * bend)
    cv.translate(0, 20)
    sc = 1.0
    cv.translate(0, -2)
    P['body'].draw(cv, 0, 0, 0, 1, 1, shadow=0.8)
    cv.save()
    cv.translate(0, -148)
    cv.rotate(-8 * bend)
    P['head'].draw(cv, 0, 0, 0, 1, 1, shadow=0.8)
    cv.restore()
    # рука: тянется вниз к грядке, затем несёт морковь к корзине
    cv.save()
    cv.translate(22, -136)
    ang = lerp(6, -4, bend) + 0
    cv.rotate(ang)
    P['arm'].draw(cv, 0, 0, 0, 1, 1, shadow=0.8)
    cv.restore()
    cv.restore()
    # морковь: торчит из земли, выдёргивается (поднимается), потом летит в корзину
    cx, cy = fx + 92, fy + 6
    if cyc < 0.46:
        rise = 0.0 if cyc < 0.30 else (cyc - 0.30) / 0.16
        carrot_sprite(5).draw(cv, cx, cy - 26 * rise, -88, 0.62, 0.62, shadow=0.5)
    elif cyc < 0.86:
        u = pp.ease_in_out((cyc - 0.46) / 0.40)
        carrot_sprite(5).draw(cv, lerp(cx, bx - 4, u), lerp(cy - 26, by - 70, u) - 50 * math.sin(math.pi * u), lerp(-88, -60, u), 0.62, 0.62, shadow=0.5)
