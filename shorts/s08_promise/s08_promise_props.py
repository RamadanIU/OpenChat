# -*- coding: utf-8 -*-
"""Свои декорации и реквизит шортса s08 «Обещание»: дверной проём во двор (сцена), игрушечный чайный набор на скатёрке,
круглая рамка-воспоминание. Всё рисуется общей библиотекой (paper/sets/chars), лиц нет."""
import math
import os
import sys

import skia

sys.path.insert(0, '/home/user/OpenChat')
from shorts.common import paper as pp, sets, chars
from shorts.common.paper import mix, shade, tint, lerp, clamp01

W, H = pp.W, pp.H

# ---------------------------------------------------------------- геометрия двери (мир = холст)
DOOR_X0, DOOR_X1 = 510, 1010
DOOR_CX = (DOOR_X0 + DOOR_X1) / 2
DOOR_TOP = 600
DOOR_R = (DOOR_X1 - DOOR_X0) / 2
DOOR_BASE = 1420          # порог / линия стены с полом
YARD_WALL_TOP = 1320      # низкая глиняная стена за дверью (друзья прячутся за ней)


def door_path(extra_bottom=0.0):
    p = skia.Path()
    p.moveTo(DOOR_X0, DOOR_BASE + extra_bottom)
    p.lineTo(DOOR_X0, DOOR_TOP + DOOR_R)
    p.arcTo(skia.Rect(DOOR_X0, DOOR_TOP, DOOR_X1, DOOR_TOP + 2 * DOOR_R), 180, 180, False)
    p.lineTo(DOOR_X1, DOOR_BASE + extra_bottom)
    p.close()
    return p


def _diff(a, b):
    return skia.Op(a, b, skia.PathOp.kDifference_PathOp)


# ---------------------------------------------------------------- мяч друзей (жёлтый с голубой полосой, чтобы не путать с мячом Юсуфа)
@sets.prop('ball_f')
def _ball_f(arg):
    def fn(cv):
        pp.sheet(cv, pp.ellipse(0, -28, 28, 28, seed=90, wob=0.002), 'glow', seed=90, lift=3, line_w=2.4)
        cv.save()
        cv.clipPath(pp.ellipse(0, -28, 28, 28, wob=0.0), skia.ClipOp.kIntersect, True)
        pp.part(cv, pp.rrect(-34, -37, 68, 16, 6, seed=91), 'sky2', seed=91, lift=0.8, line_w=1.6)
        pp.part(cv, pp.rrect(-34, -17, 68, 7, 3, seed=92), 'terra', seed=92, lift=0.6, line_w=1.4)
        cv.restore()
    return fn, (-32, -62, 32, 4)


# ---------------------------------------------------------------- слои двери
def _out_sky(cv):
    """Двор, каким его видно в проёме: небо, облака, дальние холмы. (Глиняная стена - отдельным слоем поверх друзей.)"""
    pp.sheet(cv, skia.Path.Rect(skia.Rect(-400, -400, W + 400, H + 400)), '#BFDDE8', seed=1, lift=0, shadow=False, edge=False, rim=False, tone=False)
    pp.part(cv, pp.blob(700, 760, 420, 200, seed=2, lobes=4, amt=0.04), '#CBE4EC', seed=2, lift=2, line_w=1.0, line_a=0.2, rim=False)
    pp.part(cv, pp.blob(950, 700, 110, 110, seed=4, lobes=3, amt=0.02), '#FFEFC2', seed=4, lift=0, line_w=0, line_a=0.0, rim=False)
    pp.sheet(cv, pp.cloud(640, 900, 230, 100, seed=2), 'cream', seed=21, lift=2, line_w=2.0)
    pp.sheet(cv, pp.cloud(880, 1010, 170, 76, seed=3), 'cream', seed=22, lift=2, line_w=2.0)
    pp.part(cv, pp.blob(600, 1330, 360, 120, seed=34, lobes=4, amt=0.08), 'olive', seed=34, lift=3, line_w=2.0)
    pp.part(cv, pp.blob(1000, 1340, 300, 110, seed=35, lobes=4, amt=0.08), 'olive2', seed=35, lift=3, line_w=2.0)


def _out_wall(cv):
    """Низкая глиняная стена двора за дверью (рисуется ПОСЛЕ друзей и мяча: они выглядывают из-за неё)."""
    x0, x1, top, base = -200, W + 260, YARD_WALL_TOP, DOOR_BASE + 40
    pp.sheet(cv, pp.rrect(x0, top, x1 - x0, base - top, 20, seed=60), mix('sand', 'terra', 0.20), seed=60, lift=8, line_w=3.0)
    import numpy as np
    rng = np.random.RandomState(6)
    for r_ in range(2):
        y = top + 22 + r_ * 62
        off = 0 if r_ % 2 == 0 else 60
        for c_ in range(-2, 11):
            x = c_ * 120 + off
            pp.part(cv, pp.rrect(x, y, 110, 52, 14, seed=int(rng.randint(0, 999))), mix('sand', 'terra', 0.12 + 0.18 * rng.rand()),
                    seed=int(rng.randint(0, 999)), lift=1.2, line_w=1.3, line_a=0.4, rim_w=1.6)
    pp.part(cv, pp.rrect(x0, top - 6, x1 - x0, 26, 12, seed=61), mix('sand2', 'terra', 0.15), seed=61, lift=3, line_w=2.2)


def _wall_floor(cv):
    base = DOOR_BASE
    door = door_path(extra_bottom=40)
    wall = _diff(skia.Path.Rect(skia.Rect(-420, -420, W + 420, base)), door)
    pp.sheet(cv, wall, '#F6E4BF', seed=1, lift=12, shadow=True, edge=True, rim=True, tone=False, line_w=3.0, thick=False)
    # мелкие ромбики узора на стене
    for i in range(7):
        for j in range(6):
            x, y = 20 + i * 190 + (95 if j % 2 else 0), 380 + j * 150
            if DOOR_X0 - 80 < x < DOOR_X1 + 80 and y > 520:
                continue
            pp.part(cv, pp.ngon(x, y, 9, 4, 0, r=1, wob=0.0), '#E6D2A8', seed=15 + i * 5 + j, lift=0.4, line_w=1.0, line_a=0.0, rim=False, edge=False)
    # нижняя терракотовая панель (разрыв в проёме двери) + бордюр
    panel = _diff(skia.Path.Rect(skia.Rect(-160, 1250, W + 160, base)), skia.Path.Rect(skia.Rect(DOOR_X0 - 4, 1200, DOOR_X1 + 4, base + 30)))
    pp.part(cv, panel, mix('terra', 'sand', 0.48), seed=2, lift=4, rim_w=2.6, line_w=2.6)
    for i in range(12):
        x = -40 + i * 100
        if DOOR_X0 - 40 < x < DOOR_X1 + 40:
            continue
        pp.part(cv, pp.ngon(x, 1338, 20, 4, 0, r=2, wob=0.0), mix('terra', 'sand', 0.22), seed=10 + i, lift=0.8, line_w=1.4, rim=False)
    band = _diff(skia.Path.Rect(skia.Rect(-160, 1236, W + 160, 1254)), skia.Path.Rect(skia.Rect(DOOR_X0 - 4, 1200, DOOR_X1 + 4, base + 30)))
    pp.part(cv, band, 'cream', seed=3, lift=1.5, line_w=2.0)
    # рама двери: терракотовая арка вокруг проёма
    outer = pp.xform(door_path(), sx=1.11, sy=1.045, cx=DOOR_CX, cy=base)
    ring = _diff(outer, door_path(extra_bottom=40))
    pp.sheet(cv, ring, 'terra', seed=30, lift=11, line_w=3.2)
    inner = _diff(pp.xform(door_path(), sx=1.035, sy=1.012, cx=DOOR_CX, cy=base), door_path(extra_bottom=40))
    pp.part(cv, inner, 'terra2', seed=31, lift=1.2, line_w=1.8)
    # замковый камень-ромб над аркой
    pp.part(cv, pp.poly(((DOOR_CX, DOOR_TOP - 92), (DOOR_CX + 26, DOOR_TOP - 62), (DOOR_CX, DOOR_TOP - 32), (DOOR_CX - 26, DOOR_TOP - 62)), r=4, wob=0.0, seed=32),
            'cream', seed=32, lift=2.0, line_w=2.0)
    # вымпел-текстиль (ромбы, без письменности) и полка слева
    pp.sheet(cv, pp.poly(((130, 640), (286, 640), (286, 880), (208, 920), (130, 880)), r=(6, 6, 10, 14, 10), seed=133), mix('sky', 'cream', 0.3), seed=133, lift=7, line_w=2.8)
    for i, (x, y, col) in enumerate(((208, 710, 'terra'), (208, 768, 'olive'), (208, 822, 'terra'))):
        pp.part(cv, pp.ngon(x, y, 30 - i * 4, 4, 0, r=3, wob=0.0), col, seed=140 + i, lift=1.4, line_w=1.8)
    pp.part(cv, pp.rrect(130, 640, 156, 18, 6, seed=145), 'sand2', seed=145, lift=1.2)
    pp.sheet(cv, pp.rrect(300, 1020, 140, 22, 8, seed=130), 'sand2', seed=130, lift=8, line_w=2.6)
    pp.sheet(cv, pp.rrect(318, 1042, 18, 34, 6, seed=131), 'terra2', seed=131, lift=2.4)
    pp.sheet(cv, pp.rrect(404, 1042, 18, 34, 6, seed=132), 'terra2', seed=132, lift=2.4)
    # пол
    pp.sheet(cv, skia.Path.Rect(skia.Rect(-420, base, W + 420, H + 420)), '#EBD3A2', seed=40, lift=0, shadow=False, edge=False, rim=False, tone=False)
    cv.save()
    cv.clipRect(skia.Rect(-420, base, W + 420, H + 420))
    cv.drawRect(skia.Rect(-140, base, W + 140, base + 40), pp.P(pp.WORLD.shadow, 0.34, blur=16))
    cv.restore()
    for i in range(-9, 10):
        x0 = 540 + i * 70
        x1 = 540 + i * 190
        pp.ink(cv, [(x0, base), (x1, H + 60)], w=2.0, color=shade('#E2C896', 0.28), a=0.26)
    for yy in (1480, 1560, 1670, 1820):
        pp.ink(cv, [(-140, yy), (W + 140, yy)], w=2.0, color=shade('#E2C896', 0.28), a=0.2)
    # порог и полоса солнечного света от двери на полу
    pp.sheet(cv, pp.rrect(DOOR_X0 - 40, base - 12, DOOR_X1 - DOOR_X0 + 80, 34, 12, seed=47), 'sand2', seed=47, lift=5, line_w=2.6)
    cv.save()
    sp = pp.poly(((DOOR_X0 + 30, base + 22), (DOOR_X1 - 30, base + 22), (DOOR_X1 + 130, 1700), (DOOR_X0 - 130, 1700)), r=24, seed=41)
    cv.drawPath(sp, pp.P('#FFF1C9', 0.34, blur=14))
    cv.restore()


class _DepthCam:
    """Камера-обёртка: любой запрошенный depth заменяется на фиксированный (чтобы пальма шла в слое двора за дверью)."""

    def __init__(self, cam, depth):
        self.cam, self.depth = cam, depth

    def apply(self, canvas, depth=1.0):
        self.cam.apply(canvas, self.depth)


class Door:
    """Дверной проём в стене комнаты; в проёме - двор (небо, холмы, пальма, глиняная стена; друзья и мяч - динамически).
    c.back(DOOR, mood, amount, outside=fn)  fn(canvas, t) рисует во дворе (слой глубины 0.5, до глиняной стены)."""
    FLOOR_Y = 1480

    def __init__(self):
        self.l_sky = sets.Layer(('s08', 'door', 'sky'), _out_sky, 0.5, bbox=(-200, -200, W + 200, H + 200), opaque=True)
        self.l_ywall = sets.Layer(('s08', 'door', 'ywall'), _out_wall, 0.5, bbox=(-260, YARD_WALL_TOP - 60, W + 320, DOOR_BASE + 100))
        self.l_wall = sets.Layer(('s08', 'door', 'wall'), _wall_floor, 0.75, bbox=(-200, -200, W + 200, H + 200))

    def draw_back(self, canvas, t, cam, mood=None, amount=0.0, outside=None, palm=True):
        self.l_sky.draw(canvas, cam)
        if palm:
            sets.YARD.palm(canvas, 930, DOOR_BASE + 10, t, _DepthCam(cam, 0.5), scale=0.58)
        if outside is not None:
            canvas.save()
            cam.apply(canvas, 0.5)
            outside(canvas, t)
            canvas.restore()
        self.l_ywall.draw(canvas, cam)
        self.l_wall.draw(canvas, cam)
        sets._moodwash(canvas, mood, amount)

    draw = draw_back

    def draw_fg(self, canvas, t, cam):
        sets.ROOM.draw_fg(canvas, t, cam)


DOOR = Door()


# ---------------------------------------------------------------- игрушечный чайный набор на скатёрке
def _blanket(cv):
    cloth = pp.scallop(0, 0, 330, 60, n=22, depth=0.045, seed=5)
    pp.sheet(cv, cloth, mix('sky', 'cream', 0.25), seed=5, lift=4, line_w=2.8)
    pp.part(cv, pp.ellipse(0, 0, 296, 46, seed=6), mix('cream', 'sand', 0.3), seed=6, lift=0.8, line_w=1.8)
    pp.ink(cv, pp.ellipse(0, 0, 268, 38, wob=0.0), w=2.0, color='terra', a=0.7, dash=(9, 8))
    for i in range(14):
        a = i * 2 * math.pi / 14
        x, y = 312 * math.cos(a) * 0.93, 56 * math.sin(a) * 0.93
        pp.part(cv, pp.ngon(x, y, 9, 4, a, r=1.5, wob=0.0), 'terra' if i % 2 else 'olive', seed=7 + i, lift=0.4, line_w=1.1, rim=False)


def blanket(cv, x, y, scale=1.0):
    sp = pp.bake(('s08', 'blanket'), _blanket, (-350, -80, 350, 80), shadow=False)
    sp.draw(cv, x, y, 0, scale, scale, shadow=0)


def tea_set(cv, x, y, scale=1.0, cups=2, teapot=True):
    """Поднос с чайником, двумя чашками на блюдцах и тарелочкой с финиками; (x,y) - центр скатёрки."""
    s = scale
    sets.draw_prop(cv, 'tray', x, y + 8 * s, 0, 1.3 * s)
    if teapot:
        sets.draw_prop(cv, 'teapot', x - 52 * s, y - 6 * s, 0, 1.0 * s)
    sets.draw_prop(cv, 'plate:3', x - 140 * s, y + 4 * s, 0, 0.55 * s)
    for i in range(cups):
        cx = x + (38 + 62 * i) * s
        sets.draw_prop(cv, 'saucer', cx, y - 4 * s, 0, 0.8 * s)
        sets.draw_prop(cv, 'cup', cx, y - 6 * s, 0, 0.85 * s)


def cup_at(cv, x, y, scale=1.0, saucer=True, rot=0.0):
    if saucer:
        sets.draw_prop(cv, 'saucer', x, y + 2 * scale, 0, 0.8 * scale)
    sets.draw_prop(cv, 'cup', x, y, rot, 0.85 * scale)


# ---------------------------------------------------------------- круглая рамка-воспоминание
def draw_round_frame(cv, cx, cy, r, inner, k=1.0, ring_color='terra', seed=20):
    """Бумажная круглая рамка (кадр-воспоминание). inner(cv) рисует содержимое в экранных координатах внутри круглого клипа.
    k - масштаб появления (0..1, с перелётом)."""
    if k <= 0.01:
        return
    cv.save()
    cv.translate(cx, cy)
    cv.scale(k, k)
    cv.translate(-cx, -cy)
    disc = pp.ellipse(cx, cy, r, r, seed=seed + 1)
    pp.cast_shadow(cv, pp.ellipse(cx, cy, r + 30, r + 30, seed=seed + 2), lift=16)
    cv.save()
    cv.clipPath(disc, skia.ClipOp.kIntersect, True)
    inner(cv)
    # мягкая тёплая виньетка по краю: воспоминание
    sh = skia.Paint()
    col = pp.WORLD.shadow
    sh.setShader(skia.GradientShader.MakeRadial(skia.Point(cx, cy), r, [skia.Color(col[0], col[1], col[2], 0), skia.Color(col[0], col[1], col[2], 90)], [0.62, 1.0]))
    cv.drawPaint(sh)
    cv.restore()
    ring = _diff(pp.ellipse(cx, cy, r + 36, r + 36, seed=seed + 3), pp.ellipse(cx, cy, r - 3, r - 3, seed=seed + 4))
    pp.sheet(cv, ring, ring_color, seed=seed + 5, lift=9, line_w=3.2)
    pp.ink(cv, pp.ellipse(cx, cy, r + 18, r + 18, wob=0.0), w=2.0, color='cream', a=0.85, close=True, dash=(9, 8))
    for i in range(16):
        a = i * 2 * math.pi / 16
        pp.part(cv, pp.ngon(cx + (r + 18) * math.cos(a), cy + (r + 18) * math.sin(a), 6.5, 4, a, r=1.2, wob=0.0), 'cream' if i % 2 else 'sand', seed=seed + 10 + i,
                lift=0.4, line_w=1.0, rim=False)
    cv.restore()
