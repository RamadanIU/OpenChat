# -*- coding: utf-8 -*-
"""Свои декорации и анимированные пропсы ролика №7: умывальная, раковина с краном, струя из бумажных лент, лужа слоями бумаги,
дверь, клок камиса в «зубах» кота. Всё - функции времени (детерминированно)."""
import math
import sys

sys.path.insert(0, '/home/user/OpenChat')
import skia

from shorts.common import paper as pp, sets
from shorts.common.paper import mix, shade, tint, clamp01, lerp, smoothstep

W, H = 1080, 1920

# ------------------------------------------------------------------ геометрия (плоскость героев)
CX = 360                    # центр раковины
WALL_BASE = 1385            # линия пола у стены (низ шкафчика, порог двери)
COUNTER_Y = 1236            # поверхность столешницы
RIM_Y = 1178                # центр верхнего эллипса раковины
RIM_RX, RIM_RY = 135, 22
NOZZLE_X, NOZZLE_Y = CX - 8, 1038      # откуда бьёт вода
WATER_Y = RIM_Y + 4                    # уровень воды в раковине
COL_X = CX + 140                       # стойка крана
LEVER = (COL_X + 6, 1118)              # шарнир рычага крана
LEVER_LEN = 56
DOOR_X = 890                           # центр двери
PUDDLE_X = CX + 70
PUDDLE_TOP = WALL_BASE + 8


# ------------------------------------------------------------------ фон: стена (далёкий слой) и пол (плоскость героев)
def _wash_wall(cv):
    wb = 1760
    pp.sheet(cv, skia.Path.Rect(skia.Rect(-400, -400, W + 400, wb)), '#F0DBB2', seed=61, lift=0, shadow=False, edge=False, rim=False, tone=False)
    for i in range(7):
        for j in range(5):
            x, y = 70 + i * 170 + (85 if j % 2 else 0), 120 + j * 150
            if 150 < x < 600 and 450 < y < 900:
                continue
            pp.part(cv, pp.ngon(x, y, 9, 4, 0, r=1, wob=0.0), '#E4CD9F', seed=15 + i * 5 + j, lift=0.4, line_w=1.0, line_a=0.0, rim=False, edge=False)
    # окно-арка над раковиной
    wx0, wx1, wy0, wy1 = 235, 485, 520, 850
    arch = skia.Path()
    arch.moveTo(wx0, wy1)
    arch.lineTo(wx0, wy0 + 125)
    arch.arcTo(skia.Rect(wx0, wy0, wx1, wy0 + 250), 180, 180, False)
    arch.lineTo(wx1, wy1)
    arch.close()
    frame = pp.xform(arch, sx=1.16, sy=1.06, cx=360, cy=wy1)
    pp.sheet(cv, frame, 'terra', seed=630, lift=9, line_w=3.2)
    glass = pp.xform(arch, sx=0.93, sy=0.97, cx=360, cy=wy1)
    pp.part(cv, glass, mix('sky', 'cream', 0.3), seed=631, lift=0, line_w=2.2, rim_w=3.0)
    cv.save()
    cv.clipPath(glass, skia.ClipOp.kIntersect, True)
    pp.part(cv, pp.cloud(330, 650, 110, 52, seed=2), 'cream', seed=632, lift=1.8, line_w=1.6)
    pp.part(cv, pp.blob(330, 870, 190, 80, seed=34, lobes=4, amt=0.08), 'olive', seed=634, lift=2.5, line_w=1.8)
    pp.part(cv, pp.blob(450, 880, 160, 70, seed=35, lobes=4, amt=0.08), 'olive2', seed=635, lift=2.5, line_w=1.8)
    cv.restore()
    pp.part(cv, pp.rrect(350, wy0 + 30, 16, wy1 - wy0 - 30, 5, seed=636), 'terra2', seed=636, lift=1.8)
    pp.part(cv, pp.rrect(wx0 + 10, 690, 2 * (wx1 - wx0) / 2 - 20, 16, 5, seed=637), 'terra2', seed=637, lift=1.8)
    pp.sheet(cv, pp.rrect(wx0 - 28, wy1 - 4, wx1 - wx0 + 56, 26, 10, seed=638), 'sand2', seed=638, lift=6, line_w=2.6)
    # плитка (низ стены): кремовые плитки, терракотовый бордюр
    tb = 930
    pp.part(cv, skia.Path.Rect(skia.Rect(-140, tb, W + 140, wb)), mix('cream', 'sand', 0.22), seed=62, lift=4, rim_w=2.4, line_w=2.4)
    for x in range(-100, W + 140, 90):
        pp.ink(cv, [(x, tb), (x, wb)], w=1.8, color=shade('#EBD6AA', 0.3), a=0.35)
    for y in range(tb + 90, wb, 90):
        pp.ink(cv, [(-140, y), (W + 140, y)], w=1.8, color=shade('#EBD6AA', 0.3), a=0.35)
    for i, (x, y) in enumerate(((135, 1065), (315, 1245), (585, 1065), (765, 1245), (945, 1065))):
        pp.part(cv, pp.ngon(x, y, 22, 4, 0, r=2, wob=0.0), mix('olive', 'sand', 0.25), seed=640 + i, lift=0.7, line_w=1.3, rim=False)
    pp.part(cv, skia.Path.Rect(skia.Rect(-140, tb - 18, W + 140, tb + 4)), 'terra', seed=63, lift=2.4, line_w=2.0)
    for i in range(14):
        pp.part(cv, pp.ngon(-60 + i * 100, tb - 7, 7, 4, 0, r=1, wob=0.0), 'cream', seed=70 + i, lift=0.3, line_w=1.0, rim=False)
    # полотенце на крючке между раковиной и дверью
    pp.sheet(cv, pp.ellipse(640, 752, 12, 12, seed=650, wob=0), 'terra', seed=650, lift=2.4, line_w=2.0)
    pp.sheet(cv, pp.poly(((596, 762), (684, 762), (694, 1000), (590, 1000)), r=(8, 8, 12, 12), seed=651), 'olive', seed=651, lift=6, line_w=2.6)
    for k in range(3):
        pp.part(cv, pp.rrect(594, 880 + k * 30, 98, 12, 4, seed=652 + k), 'cream', seed=652 + k, lift=0.4, line_w=1.0, rim=False)


def _wash_floor(cv):
    y0 = WALL_BASE
    pp.sheet(cv, skia.Path.Rect(skia.Rect(-400, y0, W + 400, H + 400)), '#E8CE9B', seed=40, lift=0, shadow=False, edge=False, rim=False, tone=False)
    cv.save()
    cv.clipRect(skia.Rect(-400, y0, W + 400, H + 400))
    cv.drawRect(skia.Rect(-140, y0, W + 140, y0 + 34), pp.P(pp.WORLD.shadow, 0.34, blur=14))
    cv.restore()
    for i in range(-9, 10):
        x0, x1 = 540 + i * 80, 540 + i * 210
        pp.ink(cv, [(x0, y0), (x1, H + 60)], w=2.0, color=shade('#E2C896', 0.28), a=0.30)
    for yy in (1450, 1535, 1640, 1780):
        pp.ink(cv, [(-140, yy), (W + 140, yy)], w=2.0, color=shade('#E2C896', 0.28), a=0.26)
    for i, (xx, yy) in enumerate(((120, 1500), (420, 1690), (800, 1560), (960, 1800))):
        pp.part(cv, pp.ngon(xx, yy, 26, 4, 0, r=2, wob=0.0), mix('sand2', 'olive', 0.18), seed=700 + i, lift=0.6, line_w=1.2, rim=False)
    # плетёный коврик у входа (заполняет пол внизу кадра)
    def mt(u, v):
        w = lerp(540, 800, v)
        return (560 + u * w / 2, lerp(1625, 1910, v))

    def mq(u0, u1, v0, v1):
        return pp.poly((mt(u0, v0), mt(u1, v0), mt(u1, v1), mt(u0, v1)), r=3, wob=0.0, seed=731)
    pp.sheet(cv, mq(-1, 1, 0, 1), mix('olive', 'sand', 0.25), seed=730, lift=4, line_w=2.8)
    pp.part(cv, mq(-0.9, 0.9, 0.07, 0.93), mix('cream', 'sand', 0.35), seed=732, lift=1.2, line_w=1.8)
    for i, v in enumerate((0.2, 0.38, 0.56, 0.74)):
        pp.part(cv, mq(-0.86, 0.86, v - 0.045, v + 0.045), 'terra' if i % 2 == 0 else 'olive2', seed=733 + i, lift=0.6, line_w=1.4, rim=False)
    for i in range(18):
        u = -0.95 + i * 0.1117
        x0, y0 = mt(u, 0.0)
        pp.ink(cv, [(x0, y0), (x0 + u * 3, y0 - 14)], w=2.4, color=mix('olive', 'sand', 0.5), a=0.9)
    # плинтус
    pp.sheet(cv, skia.Path.Rect(skia.Rect(-140, y0 - 16, W + 140, y0 + 2)), 'sand2', seed=660, lift=3, line_w=2.0)
    cv.save()
    cv.drawPath(pp.poly(((90, y0 + 20), (440, y0 + 20), (520, y0 + 190), (20, y0 + 190)), r=20, seed=41), pp.P('#FFF1C9', 0.28, blur=12))
    cv.restore()


def _wash_fg(cv):
    pp.part(cv, pp.rrect(-40, 1790, 330, 250, 60, seed=720), 'terra', seed=720, lift=6)
    pp.ink(cv, pp.smooth_curve([(-20, 1820), (130, 1700), (270, 1810)]), w=14, color=shade('olive', 0.1), a=0.9)
    pp.part(cv, pp.blob(1010, 1930, 240, 130, seed=721, lobes=4, amt=0.06), 'olive2', seed=721, lift=6)
    pp.part(cv, pp.blob(870, 1960, 170, 120, seed=722, lobes=3, amt=0.06), 'olive', seed=722, lift=6)


class Washroom:
    FLOOR_Y = 1450

    def __init__(self):
        self.l_wall = sets.Layer(('s07', 'wall'), _wash_wall, 0.55, bbox=(-420, -160, W + 560, H + 700), opaque=True)
        self.l_floor = sets.Layer(('s07', 'floor'), _wash_floor, 1.0, bbox=(-700, WALL_BASE - 40, W + 800, H + 800))
        self._fgb = None

    def draw_back(self, canvas, t, cam, mood=None, amount=0.0):
        self.l_wall.draw(canvas, cam)
        self.l_floor.draw(canvas, cam)
        sets._moodwash(canvas, mood, amount)

    draw = draw_back

    def draw_fg(self, canvas, t, cam, blur=1.0):
        canvas.save()
        cam.apply(canvas, 1.35)
        self._fg_blurred().draw(canvas, 0, 0, shadow=0)
        canvas.restore()

    def _fg_blurred(self):
        if self._fgb is None or self._fgb.res != pp.bake_res():
            def fn(cv):
                cv.save()
                layer = skia.Paint()
                layer.setImageFilter(skia.ImageFilters.Blur(10, 10))
                cv.saveLayer(None, layer)
                _wash_fg(cv)
                cv.restore()
                cv.restore()
            self._fgb = pp.bake(('S07', 'fgblur'), fn, (-120, 1500, W + 120, H + 120), shadow=False)
        return self._fgb


WASH = Washroom()


# ------------------------------------------------------------------ статические пропсы (запечённые, плоскость героев)
def _cabinet(cv):
    pp.sheet(cv, pp.rrect(CX - 190, COUNTER_Y + 22, 380, WALL_BASE - COUNTER_Y - 22, 14, seed=400), 'olive', seed=400, lift=9, line_w=3.0)
    for k, x in enumerate((CX - 175, CX + 3)):
        pp.part(cv, pp.rrect(x, COUNTER_Y + 40, 172, WALL_BASE - COUNTER_Y - 62, 10, seed=401 + k), 'olive2', seed=401 + k, lift=2.0)
    for k, x in enumerate((CX - 18, CX + 18)):
        pp.part(cv, pp.ellipse(x, COUNTER_Y + 92, 9, 9, seed=403 + k, wob=0), 'cream', seed=403 + k, lift=1.0, line_w=1.6)
    pp.sheet(cv, pp.rrect(CX - 218, COUNTER_Y - 4, 436, 40, 14, seed=405), 'sand', seed=405, lift=6, line_w=3.0)


def _faucet(cv):
    # стойка + носик (позади раковины)
    pp.sheet(cv, pp.rrect(COL_X - 20, 984, 40, COUNTER_Y - 984 + 4, 12, seed=410), 'terra', seed=410, lift=4, line_w=2.6)
    pp.sheet(cv, pp.capsule(COL_X, 1002, NOZZLE_X + 6, 1002, 17, 17, seed=411), 'terra', seed=411, lift=4, line_w=2.6)
    pp.sheet(cv, pp.capsule(NOZZLE_X, 1008, NOZZLE_X, NOZZLE_Y - 6, 17, 12, seed=412), 'terra2', seed=412, lift=3, line_w=2.4)
    pp.part(cv, pp.rrect(COL_X - 14, 1090, 28, 56, 8, seed=413), 'terra2', seed=413, lift=1.2)


def _basin(cv):
    pts = ((CX - RIM_RX, RIM_Y), (CX + RIM_RX, RIM_Y), (CX + RIM_RX - 22, COUNTER_Y - 6), (CX - RIM_RX + 22, COUNTER_Y - 6))
    pp.sheet(cv, pp.poly(pts, r=(10, 10, 22, 22), seed=420), 'cream', seed=420, lift=6, line_w=2.8)
    pp.part(cv, pp.rrect(CX - 100, RIM_Y + 26, 200, 14, 6, seed=421), mix('cream', 'sand', 0.35), seed=421, lift=0, line_w=1.2, rim=False)
    pp.sheet(cv, pp.ellipse(CX, RIM_Y, RIM_RX + 6, RIM_RY + 6, seed=422), 'cream', seed=422, lift=2, line_w=2.8)
    pp.part(cv, pp.ellipse(CX, RIM_Y + 2, RIM_RX - 12, RIM_RY - 4, seed=423), mix('cream', 'sand2', 0.5), seed=423, lift=0, line_w=1.8, rim=False)


def _lever(cv):
    pp.sheet(cv, pp.capsule(0, 0, LEVER_LEN, 0, 11, 8, seed=430), 'cream', seed=430, lift=3, line_w=2.2)
    pp.part(cv, pp.ellipse(LEVER_LEN, 0, 16, 16, seed=431, wob=0), 'glow', seed=431, lift=1.2, line_w=1.8)
    pp.part(cv, pp.ellipse(0, 0, 12, 12, seed=432, wob=0), 'terra2', seed=432, lift=1.0, line_w=1.6)


def _door(cv):
    dx, top = DOOR_X, WALL_BASE - 735
    wd = 148
    arch = skia.Path()
    arch.moveTo(dx - wd, WALL_BASE)
    arch.lineTo(dx - wd, top + wd)
    arch.arcTo(skia.Rect(dx - wd, top, dx + wd, top + 2 * wd), 180, 180, False)
    arch.lineTo(dx + wd, WALL_BASE)
    arch.close()
    frame = pp.xform(arch, sx=1.13, sy=1.04, cx=dx, cy=WALL_BASE)
    pp.sheet(cv, frame, 'terra', seed=440, lift=10, line_w=3.4)
    pp.sheet(cv, arch, mix('sand', 'terra', 0.42), seed=441, lift=0, shadow=False, line_w=2.6)
    cv.save()
    cv.clipPath(arch, skia.ClipOp.kIntersect, True)
    # коридор за дверью: стена, пол, световое пятно, край шторы
    pp.part(cv, skia.Path.Rect(skia.Rect(dx - wd, WALL_BASE - 130, dx + wd, WALL_BASE)), mix('sand', 'cream', 0.35), seed=442, lift=0, line_w=1.4, rim=False)
    pp.part(cv, pp.poly(((dx - wd + 20, WALL_BASE - 100), (dx + wd - 20, WALL_BASE - 100), (dx + wd, WALL_BASE), (dx - wd, WALL_BASE)), r=4, seed=443), mix('cream', 'glow', 0.25), seed=443, lift=0, line_w=1.0, rim=False)
    pp.part(cv, pp.rrect(dx + wd - 62, top + 80, 70, 560, 14, seed=444), 'olive', seed=444, lift=5, line_w=2.2)
    cv.restore()
    pp.sheet(cv, pp.rrect(dx - wd - 24, WALL_BASE - 14, 2 * wd + 48, 18, 6, seed=445), 'sand2', seed=445, lift=4, line_w=2.4)    # порог


def _baked(name, fn, bbox, shadow=True):
    return pp.bake(('S07', name), fn, bbox, shadow=shadow)


def draw_cabinet(cv):
    _baked('cabinet', _cabinet, (CX - 240, COUNTER_Y - 30, CX + 240, WALL_BASE + 6)).draw(cv, 0, 0)


def draw_faucet_back(cv):
    _baked('faucet', _faucet, (CX - 40, 960, COL_X + 40, COUNTER_Y + 10)).draw(cv, 0, 0)


def draw_basin(cv):
    _baked('basin', _basin, (CX - RIM_RX - 20, RIM_Y - 40, CX + RIM_RX + 20, COUNTER_Y + 4)).draw(cv, 0, 0)


def draw_lever(cv, ang):
    """Рычаг крана; ang 0 = открыт (торчит вправо-вверх), 80 = закрыт (опущен вниз)."""
    sp = _baked('lever', _lever, (-20, -26, LEVER_LEN + 30, 26))
    sp.draw(cv, LEVER[0], LEVER[1], rot=-30 + ang, shadow=1.0)


def draw_door(cv):
    dx = DOOR_X
    _baked('door', _door, (dx - 190, WALL_BASE - 790, dx + 190, WALL_BASE + 14)).draw(cv, 0, 0)


def lever_tip(ang):
    a = math.radians(-30 + ang)
    return (LEVER[0] + LEVER_LEN * math.cos(a), LEVER[1] + LEVER_LEN * math.sin(a))


# ------------------------------------------------------------------ вода
def _drop_sprite():
    def fn(cv):
        pts = ((0, -13), (9, 4), (0, 12), (-9, 4))
        pp.sheet(cv, pp.poly(pts, r=(2, 7, 7, 7), wob=0.0, seed=801), 'sky', seed=801, lift=0, shadow=False, line_w=1.6, rim_w=1.5)
    return pp.bake(('S07', 'drop'), fn, (-14, -16, 14, 16), shadow=False)


def _ribbon_pts(x, y0, y1, t, amp, f1, k1, ph, n=16, w=40, wvar=0.24, taper=0.14):
    pts, ws = [], []
    for i in range(n):
        u = i / (n - 1)
        pts.append((x + amp * (0.4 + 0.9 * u) * math.sin(2 * math.pi * (f1 * t - k1 * u) + ph), y0 + (y1 - y0) * u))
        ws.append(max(3.0, w * (1 + wvar * math.sin(2 * math.pi * (2.7 * t - 1.9 * u) + ph)) * (1 - taper * u)))
    return tuple((round(a, 2), round(b, 2)) for a, b in pts), tuple(round(v, 2) for v in ws)


def jet(cv, t, w=44.0, alpha=1.0, cut=0.0, y1=None):
    """Струя из носика в раковину: три волнистые бумажные ленты разных оттенков. cut 0..1: струя перерезана (верх падает вниз)."""
    y1 = y1 if y1 is not None else WATER_Y
    y0 = NOZZLE_Y + (y1 - NOZZLE_Y) * pp.ease_in(clamp01(cut))
    if y1 - y0 < 6 or w < 4:
        return
    ww = w * (1 - 0.35 * clamp01(cut))
    for (col, k, ph, f1, amp, sd) in (('sky2', 1.18, 0.0, 1.7, 3.2, 11), ('sky', 1.0, 2.1, 2.1, 2.4, 12), (mix('sky', 'cream', 0.55), 0.40, 4.0, 2.6, 1.5, 13)):
        pts, ws = _ribbon_pts(NOZZLE_X, y0, y1, t, amp, f1, 1.25, ph, w=ww * k)
        pp.sheet(cv, pp.ribbon(pts, ws, wob=0.0, seed=0), col, seed=sd, lift=0, shadow=False, line_w=2.2, alpha=alpha, line_a=0.8 * alpha)
    for j in range(4):
        u = (t * 1.9 + j * 0.26) % 1.0
        yy = y0 + (y1 - y0) * u
        xx = NOZZLE_X + 5 * math.sin(2 * math.pi * (2.1 * t - 1.25 * u) + 2.1)
        pp.ink(cv, [(xx - ww * 0.2, yy), (xx - ww * 0.2 + 3, yy + 18)], w=3, color='cream', a=0.9 * alpha)
        pp.ink(cv, [(xx + ww * 0.17, yy + 12), (xx + ww * 0.17 + 2, yy + 26)], w=2.4, color='cream', a=0.8 * alpha)


def fan_spray(cv, t, k=1.0, alpha=1.0):
    """Лапа закрыла носик: вода веером бьёт в стороны и вниз (короткие волнистые ленты)."""
    if k < 0.02:
        return
    x0, y0 = NOZZLE_X, NOZZLE_Y + 6
    for i, ang in enumerate((-78, -52, -28, -6, 16, 40, 66)):
        a = math.radians(ang)
        L = (70 + 46 * ((i * 37) % 5) / 4.0) * k
        pts = []
        for s in range(8):
            u = s / 7
            wob = 6 * math.sin(2 * math.pi * (3.0 * t - 1.4 * u) + i)
            px = x0 + L * u * math.sin(a) + wob * math.cos(a)
            py = y0 + L * u * (-math.cos(a)) * 0.2 + 0.0 + 120 * (u * u) * (L / 110.0) * (0.4 + 0.6 * k) + 18 * u
            pts.append((round(px, 2), round(py, 2)))
        ws = tuple(max(3.0, 15 * (1 - 0.8 * s / 7) * k) for s in range(8))
        pp.sheet(cv, pp.ribbon(tuple(pts), ws, wob=0.0, seed=0), 'sky' if i % 2 else mix('sky', 'cream', 0.4), seed=20 + i, lift=0, shadow=False, line_w=1.8, alpha=alpha, line_a=0.8 * alpha)


def droplets(cv, t, cx, cy, n=9, spread=150.0, up=190.0, period=0.55, scale=1.0, alpha=1.0, seed=0):
    """Брызги: капли по параболам от точки (cx, cy), цикл period; детерминированно."""
    sp = _drop_sprite()
    for i in range(n):
        ph = ((i * 0.6180339 + seed * 0.37) % 1.0)
        u = ((t / period + ph) % 1.0)
        side = (((i * 7 + seed) % 5) - 2) / 2.0 + 0.12 * math.sin(i)
        x = cx + side * spread * u
        y = cy - up * (0.4 + 0.6 * ((i * 3) % 4) / 3.0) * u + 330 * u * u * (0.5 + 0.1 * (i % 3))
        a = (1 - smoothstep(0.65, 1.0, u)) * alpha * smoothstep(0.0, 0.06, u)
        sp.draw(cv, x, y, rot=side * 40 * u, sx=scale * (0.7 + 0.5 * ((i * 5) % 3) / 2.0), sy=scale * (0.7 + 0.5 * ((i * 5) % 3) / 2.0), alpha=a, shadow=0.0)


def basin_water(cv, t, level=1.0, hit=1.0):
    """Вода в раковине (овал с рябью); hit - сила струи (кольца от удара)."""
    a = clamp01(level)
    pp.part(cv, pp.ellipse(CX, RIM_Y + 2, RIM_RX - 14, RIM_RY - 6, seed=424), mix('sky', 'sky2', 0.35), seed=424, lift=0, line_w=1.8, rim=False, alpha=a)
    pp.part(cv, pp.ellipse(CX - 4, RIM_Y + 1, RIM_RX - 40, RIM_RY - 10, seed=425), 'sky', seed=425, lift=0, line_w=1.2, rim=False, alpha=0.9 * a)
    for j in range(3):
        u = ((t * 0.9 + j / 3.0) % 1.0)
        rx, ry = 10 + 80 * u, 2 + 11 * u
        cv.drawOval(skia.Rect(NOZZLE_X - rx, WATER_Y - ry, NOZZLE_X + rx, WATER_Y + ry), pp.P('cream', 0.85 * (1 - u) * a * hit, w=2.4))


def overflow(cv, t, k=1.0, y1=None, alpha=1.0):
    """Вода переливается через край раковины и стекает по фасаду шкафчика на пол (две волнистые ленты)."""
    if k < 0.03:
        return
    y1 = y1 if y1 is not None else PUDDLE_TOP + 12
    y_start = RIM_Y + RIM_RY + 4
    for x, ph, w0 in ((CX - 62, 0.0, 34), (CX + 92, 1.7, 28)):
        pts, ws = _ribbon_pts(x, y_start, y1, t, 4.0, 1.7, 1.1, ph, n=12, w=w0 * k, wvar=0.16, taper=0.0)
        pp.sheet(cv, pp.ribbon(pts, ws, wob=0.0, seed=0), 'sky', seed=30 + int(ph), lift=0, shadow=False, line_w=2.2, alpha=alpha, line_a=0.8 * alpha)
        pp.sheet(cv, pp.ellipse(x, y_start + 2, w0 * 0.62 * k, 9, seed=33, wob=0), 'sky2', seed=34, lift=0, shadow=False, line_w=1.8, alpha=alpha)
        for j in range(2):
            u = (t * 1.1 + j * 0.5 + ph * 0.1) % 1.0
            yy = y_start + (y1 - y_start) * u
            pp.ink(cv, [(x - w0 * 0.2 * k, yy), (x - w0 * 0.2 * k + 2, yy + 20)], w=2.6, color='cream', a=0.85 * alpha)
        # кольца от падения в лужу
        for j in range(2):
            u = (t * 0.9 + j * 0.5 + ph * 0.2) % 1.0
            rx, ry = 8 + 40 * u, 2 + 8 * u
            cv.drawOval(skia.Rect(x - rx, y1 + 6 - ry, x + rx, y1 + 6 + ry), pp.P('cream', 0.8 * (1 - u) * alpha * k, w=2.2))


def puddle_width(Tm, t_start=1.6, tau=7.0, wmax=900.0):
    s = Tm - t_start
    if s <= 0:
        return 0.0
    return wmax * (1 - math.exp(-s / tau)) * smoothstep(0.0, 1.2, s)


def puddle(cv, w, t, alpha=1.0, cx=PUDDLE_X):
    """Лужа слоями бумаги (три листа разного голубого + блик + рябь)."""
    if w < 8:
        return
    rx = w / 2
    ry = max(6.0, w * 0.105)
    cy = PUDDLE_TOP + ry * 0.92
    pp.sheet(cv, pp.blob(cx, cy, rx, ry, seed=310, lobes=5, amt=0.10, wob=0.004), 'sky2', seed=310, lift=0.8, line_w=2.8, rim_w=2.6, alpha=alpha)
    pp.part(cv, pp.blob(cx - w * 0.02, cy - ry * 0.04, rx * 0.86, ry * 0.80, seed=311, lobes=4, amt=0.09), 'sky', seed=311, lift=0.4, alpha=alpha)
    pp.part(cv, pp.blob(cx - w * 0.12, cy - ry * 0.10, rx * 0.50, ry * 0.46, seed=312, lobes=3, amt=0.08), mix('sky', 'cream', 0.45), seed=312, lift=0.2, alpha=0.9 * alpha, rim=False)
    for j in range(3):
        u = (t * 0.45 + j / 3.0) % 1.0
        rr = rx * (0.10 + 0.55 * u)
        cv.drawOval(skia.Rect(cx - 0.1 * w - rr, cy - rr * 0.2, cx - 0.1 * w + rr, cy + rr * 0.2), pp.P('cream', 0.55 * (1 - u) * alpha, w=2.2))


def cloth_flap(cv, hem, head, t=0.0):
    """Клок камиса, зажатый мордой кота: от подола (hem) к морде (head)."""
    hx, hy = hem
    gx, gy = head
    sway = 3 * math.sin(t * 9)
    pts = ((hx + 6, hy - 22), (hx + 6, hy + 8), (gx + 4, gy + 10 + sway), (gx + 14, gy - 6 + sway))
    col = pp.PAL['kamis']
    pp.part(cv, pp.poly(pts, r=(3, 3, 6, 6), wob=0.0, seed=850), col, seed=850, lift=1.8, line_w=1.8)
    pp.ink(cv, [(hx + 6, hy + 2), (gx + 6, gy + 6 + sway)], w=3.0, color=mix('kamis', 'sky2', 0.7), a=0.9)
