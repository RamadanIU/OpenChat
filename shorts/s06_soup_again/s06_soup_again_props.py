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


def frame(cv, x, y, k, content, t, tilt=0.0, size=0.94):
    """Круглая рамка с pop-up (k - прогресс появления 0..1), content(cv, t) рисует внутри круга радиуса R в локальных координатах."""
    if k <= 0.001:
        return
    s = size * max(0.001, pp.spring(min(k, 1.0) * 1.9, freq=1.0, zeta=0.34)) if k < 1.0 else size
    cv.save()
    cv.translate(x, y)
    cv.rotate(tilt)
    cv.scale(s, s)
    disc = skia.Path()
    disc.addCircle(0, 0, R)
    pp.cast_shadow(cv, disc, 10.0)
    cv.save()
    cv.clipPath(disc, skia.ClipOp.kIntersect, True)
    content(cv, t)
    cv.restore()
    _ring_sprite().draw(cv, 0, 0, 0, 1, 1, shadow=0.0)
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
        pp.ink(cv, [(x0 - 0.18 * y, y), (x0 - 0.18 * y - 4, y + L)], w=3.8, color=col, a=0.95)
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


# ---------------------------------------------------------------- 3. грузовик везёт овощи
def _truck_bg_sprite():
    def fn(cv):
        sky = skia.Paint()
        sky.setShader(skia.GradientShader.MakeLinear([(0, -R), (0, 40)], [skia.Color(*pp.C('sky')), skia.Color(*pp.C(mix('cream', 'glow', 0.2)))]))
        cv.drawRect(skia.Rect(-R - 10, -R - 10, R + 10, R + 10), sky)
        pp.sheet(cv, pp.ellipse(-100, -120, 30, 30, seed=800), 'glow', seed=800, lift=0, shadow=False, line_w=2.0)
        pp.sheet(cv, pp.cloud(70, -110, 120, 50, seed=801), 'cream', seed=801, lift=2, line_w=1.8)
        pp.sheet(cv, pp.poly(((-R - 20, 84), (R + 20, 84), (R + 20, R + 20), (-R - 20, R + 20)), r=4, seed=802), mix('sand2', 'terra', 0.2), seed=802, lift=0, shadow=False, edge=False)
        pp.ink(cv, [(-R - 10, 84), (R + 10, 84)], w=3.0, color='terra2', a=0.6)
    return pp.bake(('S06', 'truckbg'), fn, (-R - 12, -R - 12, R + 12, R + 12), shadow=False)


def _hills_sprite(col, seed):
    def fn(cv):
        pts = [(x, 40 + 26 * math.sin(x / 70.0 + seed) + 12 * math.sin(x / 31.0 + seed * 2)) for x in range(-300, 301, 12)]
        pts += [(300, 100), (-300, 100)]
        pp.sheet(cv, pp.outline(np.array(pts), 0.0015, seed=seed, step=6), col, seed=seed, lift=2, line_w=2.0)
    return pp.bake(('S06', 'hills', seed), fn, (-304, -10, 304, 104), shadow=False)


def _truck_parts():
    def cab(cv):
        pp.sheet(cv, pp.poly(((30, -62), (86, -62), (122, -14), (126, 30), (30, 30)), r=(8, 14, 10, 6, 6), seed=810), 'sky2', seed=810, lift=3, line_w=2.6)
        pp.part(cv, pp.poly(((42, -52), (82, -52), (108, -16), (42, -16)), r=(6, 6, 8, 3), seed=811), mix('cream', 'sky', 0.35), seed=811, lift=0, line_w=1.8)
        pp.part(cv, pp.rrect(30, 14, 96, 16, 6, seed=812), 'terra2', seed=812, lift=1.0, line_w=1.6, rim=False)
        pp.part(cv, pp.ellipse(122, 6, 6, 8, seed=813, wob=0.0), 'glow', seed=813, lift=0.6, line_w=1.2, rim=False)

    def bed(cv):
        pp.sheet(cv, pp.poly(((-134, -26), (24, -26), (24, 30), (-134, 30)), r=4, seed=814), mix('sand2', 'terra', 0.4), seed=814, lift=3, line_w=2.6)
        for i in range(5):
            pp.ink(cv, [(-128 + i * 32, -22), (-128 + i * 32, 26)], w=2.0, color='terra2', a=0.45)
        pp.part(cv, pp.rrect(-138, -32, 166, 12, 4, seed=815), 'terra2', seed=815, lift=1.0, line_w=1.6)

    def load(cv):
        # овощи горкой над бортом: морковь, капуста, помидоры
        for i, (x, y, r, col) in enumerate(((-110, -38, 22, 'olive'), (-70, -46, 24, '#E8873A'), (-28, -40, 22, 'terra'), (-92, -64, 20, '#E8873A'), (-48, -68, 22, 'olive'), (-4, -58, 19, 'terra'), (-70, -86, 18, 'olive2'))):
            pp.sheet(cv, pp.ellipse(x, y, r, r * 0.92, seed=820 + i), col, seed=820 + i, lift=1.4, line_w=1.8)
            pp.part(cv, pp.ellipse(x - 5, y - 4, r * 0.45, r * 0.35, seed=830 + i, wob=0.0), tint(col, 0.35), seed=830 + i, lift=0, line_w=1.0, rim=False)

    def driver(cv):
        pp.sheet(cv, pp.ellipse(64, -34, 17, 21, seed=840), SKIN, seed=840, lift=1.0, line_w=2.0)
        pp.sheet(cv, pp.poly(((48, -42), (80, -42), (76, -56), (52, -56)), r=(3, 3, 12, 12), seed=841), 'cream', seed=841, lift=1.0, line_w=1.8)
        pp.sheet(cv, pp.poly(((46, -18), (84, -18), (88, -14), (44, -14)), r=2, seed=842), mix('olive', 'umber', 0.2), seed=842, lift=0.8, line_w=1.6)

    def wheel(cv):
        pp.sheet(cv, pp.ellipse(0, 0, 31, 31, seed=850, wob=0.002), mix('ink', 'umber', 0.4), seed=850, lift=2, line_w=2.4)
        pp.part(cv, pp.ellipse(0, 0, 17, 17, seed=851, wob=0.0), 'sand', seed=851, lift=0.6, line_w=1.6)
        for i in range(4):
            a = i * math.pi / 2
            pp.ink(cv, [(0, 0), (15 * math.cos(a), 15 * math.sin(a))], w=2.6, color='terra2', a=0.8)
        pp.part(cv, pp.ellipse(0, 0, 5, 5, seed=852, wob=0.0), 'terra2', seed=852, lift=0.4, line_w=1.0, rim=False)
    bb = lambda k: {'cab': (-4, -70, 134, 38), 'bed': (-144, -40, 34, 38), 'load': (-136, -112, 6, -14), 'driver': (30, -66, 98, -8), 'wheel': (-36, -36, 36, 36)}[k]
    return {k: pp.bake(('S06', 'truck', k), fn, bb(k)) for k, fn in (('cab', cab), ('bed', bed), ('load', load), ('driver', driver), ('wheel', wheel))}


def scene_truck(cv, t):
    _truck_bg_sprite().draw(cv, 0, 0, shadow=0)
    for sp, par, y in ((_hills_sprite(mix('olive', 'sand', 0.5), 3), 22.0, 6), (_hills_sprite('olive', 5), 48.0, 26)):
        off = (t * par) % 600
        for dx in (-600, 0, 600):
            sp.draw(cv, -off + dx, y, 0, 1, 1, shadow=0)
    for i in range(6):                                   # дорожная разметка бежит назад
        x = ((-t * 260 + i * 100) % 600) - 300
        pp.ink(cv, [(x, 140), (x + 46, 140)], w=5.0, color='cream', a=0.85)
    P = _truck_parts()
    bob = 2.4 * math.sin(t * 13.0) + 1.2 * math.sin(t * 7.3)
    gy = 84
    cv.save()
    cv.translate(-6, gy - 30 + bob - 4)
    cv.scale(1.12, 1.12)
    P['bed'].draw(cv, 0, 0, 0, 1, 1, shadow=0.7)
    P['load'].draw(cv, 0, 0, 0, 1, 1, shadow=0.5)
    P['cab'].draw(cv, 0, 0, 0, 1, 1, shadow=0.7)
    P['driver'].draw(cv, 0, 0, 0, 1, 1, shadow=0.0)
    cv.restore()
    for wx in (-82, 74):
        P['wheel'].draw(cv, wx * 1.12 - 6, gy - 30 + bob * 0.3, -t * 420 % 360, 1.12, 1.12, shadow=0.8)
    for i in range(4):                                   # пыль за кузовом
        u = ((t * 1.1 + i * 0.25) % 1.0)
        cv.drawCircle(-150 - 90 * u, gy - 8 - 26 * u, 10 + 22 * u, pp.P('cream', 0.55 * (1 - u)))


# ---------------------------------------------------------------- 4. мамины руки режут овощи
def _kitchen_sprite():
    def fn(cv):
        pp.sheet(cv, pp.poly(((-R - 20, -R - 20), (R + 20, -R - 20), (R + 20, 40), (-R - 20, 40)), r=4, seed=860), mix('cream', 'sand', 0.35), seed=860, lift=0, shadow=False, edge=False)
        for i in range(7):
            for j in range(3):
                x, y = -R + 30 + i * 66 + (33 if j % 2 else 0), -R + 40 + j * 56
                pp.part(cv, pp.ngon(x, y, 9, 4, 0, r=1, wob=0.0), mix('sand', 'sky', 0.25), seed=861 + i + j * 8, lift=0.4, line_w=1.0, line_a=0.0, rim=False, edge=False)
        pp.sheet(cv, pp.poly(((-R - 20, 40), (R + 20, 40), (R + 20, R + 20), (-R - 20, R + 20)), r=4, seed=862), mix('terra', 'sand', 0.35), seed=862, lift=0, shadow=False, line_w=2.4)
        pp.part(cv, pp.rrect(-R - 10, 34, 2 * R + 20, 14, 4, seed=863), 'sand2', seed=863, lift=1.6, line_w=1.8)
        # кастрюля с овощами сзади (без лиц и надписей)
        pp.sheet(cv, pp.poly(((-170, -60), (-96, -60), (-90, 30), (-176, 30)), r=(8, 8, 10, 10), seed=864), 'sky2', seed=864, lift=3, line_w=2.4)
        pp.part(cv, pp.rrect(-180, -68, 92, 14, 6, seed=865), 'sand2', seed=865, lift=1.2, line_w=1.8)
    return pp.bake(('S06', 'kitchen'), fn, (-R - 12, -R - 12, R + 12, R + 12), shadow=False)


def _carrot_body_sprite():
    def fn(cv):
        pp.sheet(cv, pp.poly(((-84, -17), (30, -9), (92, 0), (30, 9), (-84, 17)), r=(14, 6, 5, 6, 14), seed=870), '#E8873A', seed=870, lift=2.0, line_w=2.0)
        for i, x in enumerate((-60, -36, -12, 12)):
            pp.ink(cv, [(x, -10 + i), (x + 7, -2 + i)], w=1.6, color='terra2', a=0.55)
    return pp.bake(('S06', 'carrotbody'), fn, (-90, -22, 98, 22))


def scene_cut(cv, t):
    _kitchen_sprite().draw(cv, 0, 0, shadow=0)
    cyc = 0.55
    n = int(t / cyc)
    ph = (t % cyc) / cyc
    chop = pp.keys(ph, [(0.0, 0.0), (0.55, 0.0), (0.72, 1.0), (0.86, 1.0), (1.0, 0.0)]) if False else pp.keys(ph, [(0.0, 0.0), (0.45, 0.0), (0.62, 1.0), (0.78, 1.0), (1.0, 0.0)])
    board_sprite().draw(cv, 0, 96, 0, 1.0, 1.0, shadow=0.9)
    # морковь укорачивается с правого конца; отрезанные кружки копятся справа
    shrink = min(n, 7) * 13 + (13 * pp.ease_in_out(clamp01((ph - 0.6) / 0.15)) if n < 7 else 0)
    cx0, cx1 = -128, 24 - shrink + 8
    cv.save()
    cv.clipRect(skia.Rect(-400, -100, cx1 + 70, 200))
    _carrot_body_sprite().draw(cv, -34, 74, 0, 1.0, 1.0, shadow=0.6)
    cv.restore()
    for i in range(min(n, 7)):
        sx = 70 + (i % 4) * 22
        sy = 86 - (i // 4) * 12
        slice_sprite().draw(cv, sx, sy, 7 * i, 1.0, 0.8, shadow=0.5)
    # левая рука придерживает морковь, правая (рукав уходит за круг) режет ножом, лезвие в кулаке
    chars.mom_hand(cv, -112, 54, rot=-6, scale=0.62, kind='open', t=t, sway=False)
    cutx = cx1 + 4
    ox = cutx + 66
    oy = 24 - 34 * (1 - chop)
    ang = 40 + 22 * (1 - chop)
    cv.save()
    cv.translate(ox, oy)
    cv.rotate(-ang)
    cv.scale(-0.8, 0.8)
    knife_sprite().draw(cv, 0, 0, 0, 1, 1, shadow=0.7)
    cv.restore()
    chars.mom_hand(cv, ox + 24, oy - 4, rot=-4, scale=0.62, kind='fist', t=t, sway=False, flip=True)


# ---------------------------------------------------------------- фон цепочки (бумага с ромбиками)
def _chain_bg(cv):
    sky = skia.Paint()
    sky.setShader(skia.GradientShader.MakeLinear([(0, 0), (0, 1920)], [skia.Color(*pp.C(mix('cream', 'sky', 0.22))), skia.Color(*pp.C(mix('cream', 'sand', 0.55)))]))
    cv.drawRect(skia.Rect(-200, -200, 1280, 2120), sky)
    for i in range(7):
        for j in range(12):
            x, y = 40 + i * 170 + (85 if j % 2 else 0), 60 + j * 170
            pp.part(cv, pp.ngon(x, y, 10, 4, 0, r=1, wob=0.0), mix('sand', 'cream', 0.3), seed=900 + i + j * 8, lift=0.4, line_w=1.0, line_a=0.0, rim=False, edge=False)
    pp.sheet(cv, pp.blob(540, 1790, 700, 240, seed=901, lobes=5, amt=0.05), mix('olive', 'sand', 0.45), seed=901, lift=5, line_w=2.6)


_CHAIN_LAYER = None


def chain_layer():
    global _CHAIN_LAYER
    if _CHAIN_LAYER is None:
        _CHAIN_LAYER = sets.Layer(('s06', 'chainbg'), _chain_bg, 0.6, bbox=(-200, -200, 1280, 2120), opaque=True)
    return _CHAIN_LAYER


# ---------------------------------------------------------------- пар над миской (тонкие бумажные завитки, без «облаков»)
def steam_wisps(cv, x, y, t, t0=0.0, s=1.0, a=0.8, n=3):
    if t < t0:
        return
    k = clamp01((t - t0) / 0.5)
    for j in range(n):
        ph = ((t - t0) * 0.55 + j / n) % 1.0
        xx = x + (j - (n - 1) / 2) * 44 * s
        pts = [(xx + 20 * s * math.sin(ph * 6 + j * 1.7 + i * 1.1), y - i * 24 * s - ph * 36 * s) for i in range(5)]
        al = a * k * math.sin(ph * math.pi)
        cv.drawPath(pp.smooth_curve(pts), pp.P('cream', al, w=8 * s))
