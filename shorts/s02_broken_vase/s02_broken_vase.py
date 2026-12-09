# -*- coding: utf-8 -*-
"""ШОРТС №2 «Разбитая ваза» (s02_broken_vase). Урок: честность, признаваться в ошибке.
Комната дома: полка с вазой, диван, ковёр. Юсуф, Дедушка Хасан, Финик. Мяч, ваза, осколки.
Настроение фона: тёплый -> 'heavy' (ложь, тяжесть на сердце) -> признание -> снова тёплый.
Запуск (из корня репозитория):
    python3 shorts/s02_broken_vase/s02_broken_vase.py --dry --still 3.0
    python3 shorts/s02_broken_vase/s02_broken_vase.py --preview --dry
    python3 shorts/s02_broken_vase/s02_broken_vase.py
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, '/home/user/OpenChat')
from shorts.common import pipeline as pl, chars, sets, paper as pp
from shorts.common.chars import Pose, CatPose

HERE = os.path.dirname(os.path.abspath(__file__))
ROOM = sets.ROOM
Camera = sets.Camera
clamp01, lerp = pp.clamp01, pp.lerp

# --- реплики: текст и стиль из lines.json (тот же файл ушёл в пакетную озвучку: хэш кэша совпадает)
_L = {d['id']: pl.Line(d['char'], d['text'], d.get('style', '')) for d in json.load(open(os.path.join(HERE, 'lines.json'), encoding='utf-8'))}

# --- геометрия (мир = холст 1080x1920)
FLOOR = 1500                    # линия ног героев
SHELF = (100, 780)              # где стоит ваза: верх полки (слой глубины 0.7)
VS = 1.1                        # масштаб вазы на полке
SOFA_SEAT = 1150                # сиденье дивана (слой 0.7)
CAT_X = 700                     # Финик на диване
HAS_X = 870                     # Дедушка
X_L = 350                       # куда упала ваза (центр кучки осколков)
YX_HOOK = 440                   # Юсуф-«метатель» в хуке
HEAVY = 0.85                    # глубина «тяжести на сердце»


def ramp(t, a, b):
    return clamp01((t - a) / (b - a))


def E(k):
    return pp.ease_in_out(k)


# ====================================================================== помощники
def hero_pt(cam, x, y, d):
    """Точка слоя глубины d (диван/полка 0.7, ковёр 0.9) -> координаты плоскости героев при текущей камере:
    предмет «стоит» на слое, даже если камера едет."""
    sx, sy = cam.to_screen(x, y, d)
    v = np.linalg.inv(cam.matrix(1.0)) @ np.array([sx, sy, 1.0])
    return float(v[0]), float(v[1])


def dscale(cam, d):
    return (1 + (cam.zoom - 1) * d) / cam.zoom


def gait(fx, t, step=85.0, facing=1, speed=1.0):
    """Поза ходьбы по x(t) (ноги не скользят); на месте плавно переходит в idle. -> (x, pose)."""
    x = fx(t)
    v = (fx(t + 0.03) - fx(t - 0.03)) / 0.06
    ph = chars.step_phase(x - fx(0.0), step)
    k = clamp01(abs(v) / 55.0)
    return x, chars.lerp_pose(chars.idle(t, facing=facing), chars.walk(ph, facing=facing, speed=speed), k)


def steps_times(fx, t0, t1, step=85.0, dt=1 / 90.0):
    out, x0 = [], fx(0.0)
    prev = math.floor(chars.step_phase(fx(t0) - x0, step) / math.pi)
    t = t0
    while t <= t1:
        cur = math.floor(chars.step_phase(fx(t) - x0, step) / math.pi)
        if cur != prev:
            out.append(round(t, 3))
            prev = cur
        t += dt
    return out


def cat_sofa(c, pose, x=CAT_X, sc=1.0):
    """Финик на диване: слой 0.7 пересчитан в плоскость героев."""
    cx, cy = hero_pt(c.cam, x, SOFA_SEAT, 0.7)
    return chars.CAT.draw(c.cv, cx, cy, sc * dscale(c.cam, 0.7), pose, c.t)


def hasan(c, pose, x=HAS_X, sc=0.95):
    return chars.HASAN.draw(c.cv, x, 1470, sc, pose, c.t)


def hasan_idle(t, amp=0.0, facing=-1, **kw):
    """Дедушка стоит, чётки в дальней руке."""
    return chars.idle(t, facing=facing).with_(item_b='beads', arm_b=(28, 52), head_tilt=1.5 * math.sin(t * 0.5) + 3 * amp, bob=2 * amp, **kw)


def mood_back(c, heavy=0.0, warm=0.0):
    c.back(ROOM, 'heavy' if heavy > 0.01 else None, heavy)
    if warm > 0.01:
        sets._moodwash(c.cv, 'warm', warm)


# ---------------------------------------------------------------------- свой реквизит: осколок-кучка и ковровый «карман»
CARPET_TOP, CARPET_BOT, CARPET_TW, CARPET_BW = 1330, 1760, 640, 960


def carpet_pt(u, v):
    w = lerp(CARPET_TW, CARPET_BW, v)
    return (540 + u * w / 2, lerp(CARPET_TOP, CARPET_BOT, v))


FL_U0, FL_U1, FL_V0, FL_V1 = -1.0, -0.68, 0.27, 0.55      # кусок левого края ковра, который Юсуф приподнимает


def _flap_pt(c, u, v, h):
    """Точка лоскута ковра с подъёмом h (шарнир - левый край, свободный край уходит вверх и к шарниру)."""
    k = (u - FL_U0) / (FL_U1 - FL_U0)
    x, y = carpet_pt(u, v)
    x, y = x - 0.5 * h * k, y - 0.6 * h * k
    return hero_pt(c.cam, x, y, 0.9)


def flap_back(c, h):
    """Тёмная щель под приподнятым лоскутом: рисуется ДО осколков."""
    if h < 0.5:
        return
    pts = [hero_pt(c.cam, *carpet_pt(u, v), 0.9) for u, v in ((FL_U0, FL_V0), (FL_U1, FL_V0), (FL_U1, FL_V1), (FL_U0, FL_V1))]
    c.cv.drawPath(pp.poly(tuple(pts), r=3, wob=0.0, seed=300), pp.P('#4A2E1E', 0.62 * clamp01(h / 16.0)))


def flap_front(c, h):
    """Сам лоскут (цвета ковра: кайма, полоса, поле) поверх осколков: они «уходят под ковёр»."""
    if h < 0.5:
        return
    cv = c.cv

    def quad(u0, u1, v0, v1):
        return tuple(_flap_pt(c, u, v, h) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
    pp.sheet(cv, pp.poly(quad(FL_U0, FL_U1, FL_V0, FL_V1), r=4, wob=0.0, seed=301), pp.mix('terra', 'sand', 0.12), seed=50, lift=max(2.0, h * 0.22), line_w=2.6)
    pp.part(cv, pp.poly(quad(-0.9, FL_U1, FL_V0, FL_V1), r=2, wob=0.0, seed=302), pp.mix('sand', 'cream', 0.2), seed=52, lift=1.0, line_w=1.6)
    pp.part(cv, pp.poly(quad(-0.8, FL_U1, FL_V0, FL_V1), r=2, wob=0.0, seed=303), pp.mix('terra', 'sand', 0.28), seed=53, lift=0.8, line_w=1.4)
    # торец лоскута (изнанка ковра) вдоль свободного края: даёт объём и читается как «приподнято»
    th = 2 + 0.1 * h
    e0, e1 = _flap_pt(c, FL_U1, FL_V0, h), _flap_pt(c, FL_U1, FL_V1, h)
    pp.part(cv, pp.poly(((e0[0], e0[1]), (e1[0], e1[1]), (e1[0], e1[1] + th), (e0[0], e0[1] + th)), r=1.5, wob=0.0, seed=305), pp.shade('sand2', 0.35), seed=306, lift=0.4, line_w=1.4, rim=False)
    for v in (0.39, 0.48):
        tri = (_flap_pt(c, -0.84 - 0.04, v, h), _flap_pt(c, -0.84 + 0.04, v, h), _flap_pt(c, -0.84, v + 0.045, h))
        pp.part(cv, pp.poly(tri, r=1.5, wob=0.0, seed=304), 'cream', seed=70, lift=0.4, line_w=1.1, rim=False)


# осколки: (вид, dx, dy, угол, масштаб, «отступ» от руки при заметании)
SHARDS = [(0, -48, -2, 20, 1.55, 4), (1, -14, 8, -40, 1.7, 9), (2, 16, -6, 70, 1.3, 14), (3, 44, 6, 10, 1.6, 19),
          (4, 74, 0, -20, 1.25, 24), (2, -32, 12, 100, 1.1, 29), (1, 30, 12, 35, 1.35, 34), (0, 60, 10, 160, 1.0, 39)]
HIDDEN = [218 - 0.5 * m for (_, _, _, _, _, m) in SHARDS]        # где осколки лежат под ковром (внутри лоскута)


def shards_scatter(c, t):
    """Первые 0.45 с после удара: осколки разлетаются от места падения и оседают (подскок)."""
    for i, (kind, dx, dy, ang, sc, m) in enumerate(SHARDS):
        k = clamp01((t - 0.02 * i) / 0.42)
        e = pp.ease_out(k)
        hop = -70 * math.sin(math.pi * k) * (0.6 + 0.4 * (i % 3) / 2)
        x = lerp(X_L, X_L + dx, e)
        y = FLOOR - 6 + lerp(0, dy, e) + hop
        sets.draw_prop(c.cv, 'shard:%d' % kind, x, y, ang * e + 220 * (1 - e), sc * (0.9 + 0.1 * e))


def shards_static(c, xs):
    for (kind, dx, dy, ang, sc, m), x in zip(SHARDS, xs):
        sets.draw_prop(c.cv, 'shard:%d' % kind, x, FLOOR - 6 + dy, ang + 0.9 * (X_L + dx - x), sc)


# ====================================================================== БИТ 1: хук (0–2 с)
T_HIT, T_FALL, T_LAND, T_FREEZE = 0.60, 1.00, 1.52, 1.50
THROW = Pose(facing=-1, lean=9, arm_a=(128, 8), arm_b=(38, 48), leg_a=18, leg_b=-10, head_pitch=-0.3)


def hook_cam(t):
    return sets.cam_keys(t, [(0.0, Camera(330, 940, 1.6)), (0.6, Camera(325, 945, 1.6)), (1.5, Camera(470, 1070, 1.12)), (2.0, Camera(480, 1075, 1.18))])


def _vase_geom(t):
    """Ваза: (base_x, base_y, rot, scale) в плоскости героев. Качается на полке после удара, потом падает и замирает у пола."""
    t = min(t, T_FREEZE)
    cam = hook_cam(t)
    if t < T_FALL:
        bx, by = hero_pt(cam, SHELF[0], SHELF[1], 0.7)
        rot = pp.keys(t, [(T_HIT, 0), (0.68, -10), (0.80, 8), (0.89, -6), (0.97, 14), (T_FALL, 21)])
        return bx, by, rot, VS * dscale(cam, 0.7)
    cam0 = hook_cam(T_FALL)
    bx0, by0 = hero_pt(cam0, SHELF[0], SHELF[1], 0.7)
    s0, rot0 = VS * dscale(cam0, 0.7), 21.0
    h0 = 62 * s0
    cx0, cy0 = bx0 + h0 * math.sin(math.radians(rot0)), by0 - h0 * math.cos(math.radians(rot0))
    s1, rot1 = 1.05, 100.0
    cx1, cy1 = X_L, FLOOR - 58 * s1
    u = clamp01((t - T_FALL) / (T_LAND - T_FALL))
    cx, cy = lerp(cx0, cx1, u), lerp(cy0, cy1, u * u)
    rot, s = lerp(rot0, rot1, u ** 1.2), lerp(s0, s1, u)
    h = 62 * s
    return cx - h * math.sin(math.radians(rot)), cy + h * math.cos(math.radians(rot)), rot, s


def _vase_hit_center():
    cam = hook_cam(T_HIT)
    bx, by = hero_pt(cam, SHELF[0], SHELF[1], 0.7)
    return bx + 6, by - 62 * VS * dscale(cam, 0.7)


def _ball_after(dt):
    """Мяч после удара: отскок вправо-вниз, прыжки, катится и замирает. -> (x, y_center, spin)."""
    x, y = _vase_hit_center()
    vx, vy, g, fl = 330.0, -260.0, 2800.0, FLOOR - 28
    n = int(max(0.0, dt) * 240)
    for _ in range(n):
        vy += g / 240
        x += vx / 240
        y += vy / 240
        if y >= fl:
            y = fl
            if vy > 120:
                vy = -vy * 0.48
                vx *= 0.8
            else:
                vy = 0.0
                vx *= 1 - 2.2 / 240
    return x, y, dt * 500


def draw_ball(c, x, y_center, rot, alpha=1.0, sc=1.0):
    sets.draw_prop(c.cv, 'ball', x, y_center + 28 * sc, rot, sc, alpha=alpha, shadow=1.0 if alpha > 0.9 else 0.3)


def b_hook(c):
    t = c.t
    ts = min(t, T_FREEZE)
    hand = chars.YUSUF.anchor('hand_a', YX_HOOK, FLOOR, 1.0, THROW, 0.0)
    follow = THROW.with_(arm_a=(146, 10), lean=11)
    if ts < 0.85:
        ypose = chars.lerp_pose(THROW, follow, E(ramp(ts, 0.0, 0.25)))
    else:
        ypose = chars.lerp_pose(follow, chars.arms_up(facing=-1), E(ramp(ts, 0.85, 1.3)))
    c.back(ROOM)
    with c.world():
        cat_sofa(c, chars.cat_sit(ts, facing=-1).with_(head_tilt=4, ears=-0.4))
        chars.YUSUF.draw(c.cv, YX_HOOK, FLOOR, 1.0, ypose, ts)
        # мяч: вылетает из руки в вазу (с шлейфом), после удара отскакивает
        vx, vy = _vase_hit_center()
        if ts < T_HIT:
            u = ts / T_HIT
            for j in range(4, 0, -1):
                uj = max(0.0, u - 0.07 * j)
                bx, by = lerp(hand[0], vx, uj), lerp(hand[1] + 6, vy, uj) - 150 * math.sin(math.pi * uj) * 0.9
                draw_ball(c, bx, by, 700 * uj, alpha=0.32 - 0.07 * j, sc=1.0 - 0.05 * j)
            bx, by = lerp(hand[0], vx, u), lerp(hand[1] + 6, vy, u) - 150 * math.sin(math.pi * u) * 0.9
            draw_ball(c, bx, by, 700 * u)
        else:
            bx, by, sp = _ball_after(ts - T_HIT)
            draw_ball(c, bx, by, sp)
        # ваза
        vbx, vby, vrot, vs = _vase_geom(t)
        sets.draw_prop(c.cv, 'vase', vbx, vby, vrot, vs)
        chars.icon(c.cv, 'sparks', vx, vy - 20, ts, t0=T_HIT, t1=T_HIT + 0.3, size=0.9)
    c.front(ROOM)


# ====================================================================== БИТ 2: Юсуф замер, осколки (рассказчик, 2–5 с)
YX2 = 440


def b_oops(c):
    t = c.t
    tr = math.sin(2 * math.pi * 7 * t) * math.exp(-1.6 * t)
    pose = chars.arms_up(facing=-1).with_(arm_a=(150 + 5 * tr, 10), arm_b=(150 - 5 * tr, 10), head_pitch=-0.45, head_tilt=-2 * tr, bob=2 * max(0, tr))
    mood_back(c)
    with c.world():
        cat_sofa(c, chars.cat_sit(t, facing=-1).with_(head_tilt=6, ears=-0.4))
        bx, by, sp = _ball_after(0.9 + t)
        draw_ball(c, bx, by, sp)
        shards_scatter(c, t)
        chars.YUSUF.draw(c.cv, YX2, FLOOR, 1.0, pose, t)
        hx, hy = chars.YUSUF.anchor('head_top', YX2, FLOOR, 1.0, pose, t)
        chars.icon(c.cv, 'exclaim', hx, hy - 85, t, t0=0.25, size=1.5)
    c.front(ROOM)


# ====================================================================== БИТ 3: заметает осколки под ковёр (5–9 с)
SW_PERIOD = 0.5


def sweep_pose(t):
    """Юсуф присел, одна рука заметает осколки влево (толчок-возврат), вторая придерживает ковёр. -> (x, pose)."""
    x = lerp(YX2, 384, E(ramp(t, 0.30, 2.30)))
    k = E(ramp(t, 0.0, 0.35))
    ph = (t - 0.5) / SW_PERIOD
    ext = (0.5 - 0.5 * math.cos(2 * math.pi * ph)) if 0.5 <= t <= 2.5 else 0.0
    up = E(ramp(t, 0.3, 0.8)) * (1 - E(ramp(t, 2.45, 2.9)))
    pose = chars.crouch(1.0 * k, facing=-1).with_(arm_a=(lerp(40, 80, ext), lerp(40, 12, ext)), arm_b=(-lerp(24, 62, up), -lerp(34, 14, up)),
                                                   lean=lerp(0, 13, k), head_pitch=0.5 * k, head_turn=0.4 * math.sin(t * 2.2))
    return x, pose


def sweep_frontier(t):
    """Левый край кучки: осколки толкает рука (бегущий минимум x ладони)."""
    f = 1e9
    tau = 0.5
    while tau <= min(t, 2.6):
        x, p = sweep_pose(tau)
        f = min(f, chars.YUSUF.anchor('hand_a', x, FLOOR, 1.0, p, tau)[0])
        tau += 1 / 40.0
    return f


def flap_h(t):
    return lerp(30.0, 10.0, E(ramp(t, 2.55, 3.0))) * E(ramp(t, 0.30, 0.75)) if t < 3.0 else 10.0


def b_sweep(c):
    t = c.t
    x, pose = sweep_pose(t)
    if t > 2.45:    # встаёт, отряхивает ладони
        stand = E(ramp(t, 2.45, 2.95))
        pose = chars.lerp_pose(pose, chars.clap(phase=(t - 2.9) * 2.4, facing=-1).with_(head_pitch=0.15), stand)
        x = 384
    h = flap_h(t)
    f = sweep_frontier(t)
    xs = [max(min(X_L + dx, f - m - 6), HIDDEN[i]) for i, (_, dx, _, _, _, m) in enumerate(SHARDS)]
    mood_back(c)
    with c.world():
        cat_sofa(c, chars.cat_sit(t, facing=-1).with_(head_tilt=16 + 3 * math.sin(t * 1.3), ears=0.1))
        bx, by, sp = _ball_after(1.9 + t)
        draw_ball(c, bx, by, sp)
        flap_back(c, h)
        shards_static(c, xs)
        flap_front(c, h)
        chars.YUSUF.draw(c.cv, x, FLOOR, 1.0, pose, t)
    c.front(ROOM)


# ====================================================================== БИТ 4: входит дедушка (9–13 с)
YX4 = 384


def b_grandpa(c):
    t = c.t
    fx = lambda tt: lerp(1240, HAS_X, E(ramp(tt, 0.05, 1.05)))
    hx, hp = gait(fx, t, step=95.0, facing=-1, speed=0.9)
    amp = c.talk('hasan')
    look = E(ramp(t, 0.9, 1.4))
    hp = chars.lerp_pose(hp, hasan_idle(t, amp, head_pitch=-0.3), look) if t > 0.9 else hp.with_(item_b='beads')
    fy = chars.turn(-1, 1, E(ramp(t, 0.0, 0.3)))
    sway = 1.5 * math.sin(t * 1.9)
    yp = chars.lerp_pose(chars.clap(phase=0.0, facing=1).with_(head_pitch=0.15), chars.arms_behind_back(facing=1).with_(head_tilt=2 + sway), E(ramp(t, 0.0, 0.4))).with_(facing=fy)
    cf = chars.turn(-1, 1, E(ramp(t, 0.3, 0.75)))
    mood_back(c)
    with c.world():
        cat_sofa(c, chars.cat_sit(t, facing=cf).with_(head_tilt=8, ears=-0.2))
        bx, by, sp = _ball_after(5.0)
        draw_ball(c, bx, by, 0)
        flap_back(c, 10)
        shards_static(c, HIDDEN)
        flap_front(c, 10)
        chars.YUSUF.draw(c.cv, YX4, FLOOR, 1.0, yp, t)
        yx, yy = chars.YUSUF.anchor('head_top', YX4, FLOOR, 1.0, yp, t)
        chars.icon(c.cv, 'sweat', yx, yy + 10, t, t0=0.5, size=1.0)
        hasan(c, hp, x=hx)
        if t > 1.0:
            ax, ay = chars.HASAN.anchor('head_top', hx, 1470, 0.95, hp, t)
            chars.icon(c.cv, 'question', ax, ay - 6, t, t0=1.05, t1=2.3, size=1.0)
    c.front(ROOM)


# ====================================================================== БИТ 5: «Это Финик!» (13–17 с)
def b_blame(c):
    t = c.t
    amp = c.talk('yusuf')
    st = c.beat.line_t[0]
    point_k = E(ramp(t, st - 0.15, st + 0.2))
    jerk = math.sin(2 * math.pi * 3 * (t - st)) * math.exp(-3 * max(0, t - st)) * (1 if t > st else 0)
    yp = chars.lerp_pose(chars.arms_behind_back(facing=1), chars.point(dirn=1, facing=1, up=34).with_(head_tilt=-3), point_k).with_(bob=2 * amp + 2 * abs(jerk), head_pitch=-0.1 * point_k)
    tw = E(ramp(t, 0.55, 1.45))                                  # Финик медленно поворачивается к Юсуфу
    cf = chars.turn(1, -1, tw)
    ears = E(ramp(t, 0.7, 1.9))
    me = c.beat.line_end[0] + 0.12                                # возмущённое мяу
    puff = E(ramp(t, me, me + 0.2))
    cp = chars.cat_sit(t, facing=cf).with_(ears=ears, head_tilt=12 * tw, tail_wag=3, tail_ang=-100 - 8 * ears, tail_puff=0.0, fur=0.0, sy=1 + 0.05 * puff * math.sin(8 * (t - me)) * math.exp(-4 * max(0, t - me)), head_pitch=0.15 * ears)
    mood_back(c)
    with c.world():
        cat_sofa(c, cp)
        draw_ball(c, *_ball_after(5.0)[:2], 0)
        flap_back(c, 10)
        shards_static(c, HIDDEN)
        flap_front(c, 10)
        chars.YUSUF.draw(c.cv, YX4, FLOOR, 1.0, yp, t)
        hx, hy = chars.YUSUF.anchor('head_top', YX4, FLOOR, 1.0, yp, t)
        chars.icon(c.cv, 'sweat', hx, hy + 10, t, t0=0.0, size=1.0)
        hasan(c, hasan_idle(t, 0.0, head_pitch=0.1).with_(head_turn=0.2))
        cx, cy = hero_pt(c.cam, CAT_X, SOFA_SEAT, 0.7)
        ax, ay = chars.CAT.anchor('head_top', cx, cy, dscale(c.cam, 0.7), cp, t)
        chars.icon(c.cv, 'steam', ax, ay - 20, t, t0=me + 0.05, t1=me + 0.9, size=0.7)
    c.front(ROOM)


# ====================================================================== БИТ 6: кот уходит, Юсуфу тяжело (17–21 с)
def b_leave(c):
    t = c.t
    amp = c.talk('narrator')
    # --- кот
    cam = c.cam
    sx, sy = hero_pt(cam, CAT_X, SOFA_SEAT, 0.7)
    ss = dscale(cam, 0.7)
    turn_k = E(ramp(t, 0.0, 0.35))
    jump_k = ramp(t, 0.55, 1.05)
    gx0, gy0 = 600.0, 1538.0
    wx0, wx1, tw0, tw1 = gx0, -150.0, 1.05, 4.9
    wk = ramp(t, tw0, tw1)
    cx = lerp(wx0, wx1, wk)
    if t < 0.55:
        cpose = chars.cat_sit(t, facing=-1).with_(head_pitch=-0.5 * turn_k, ears=0.8, head_tilt=-6 * turn_k, tail_ang=-100 + 80 * turn_k, tail_curl=22 * turn_k, tail_wag=3)
        cat_xy = (sx, sy)
        cscale = ss
    elif t < 1.05:
        h = jump_k
        cpose = chars.cat_jump(h, facing=-1).with_(ears=0.5, tail_ang=-30, tail_curl=14)
        cat_xy = (lerp(sx, gx0, E(h)), lerp(sy, gy0, h * h * 0.5 + 0.5 * h))
        cscale = lerp(ss, 1.0, h)
    else:
        ph = chars.step_phase(wx0 - cx, 66.0)
        cpose = chars.cat_walk(ph, facing=-1).with_(tail_ang=-14, tail_curl=10, tail_wag=2.5, head_pitch=-0.3, ears=0.5)
        cat_xy = (cx, gy0)
        cscale = 1.0
    # --- Юсуф: смотрит вслед, плечи опускаются
    sh = E(ramp(t, 1.4, 2.6))
    fy = chars.turn(1, -1, E(ramp(t, 1.7, 2.5)))
    yp = chars.lerp_pose(chars.point(dirn=1, facing=1, up=20), chars.shoulders_drop(facing=1), E(ramp(t, 0.35, 1.1))).with_(facing=fy)
    yp = yp.with_(shoulders=sh, head_pitch=lerp(0.0, 0.85, sh), item_a=None if t > 0.9 else 'finger', bob=0.0)
    heavy = HEAVY * E(ramp(t, 1.0, 3.0))
    mood_back(c, heavy)
    with c.world():
        draw_ball(c, *_ball_after(5.0)[:2], 0)
        flap_back(c, 10)
        shards_static(c, HIDDEN)
        flap_front(c, 10)
        if t < 0.95:
            chars.CAT.draw(c.cv, cat_xy[0], cat_xy[1], cscale, cpose, t)
        chars.YUSUF.draw(c.cv, YX4, FLOOR, 1.0, yp, t)
        if t >= 0.95:
            chars.CAT.draw(c.cv, cat_xy[0], cat_xy[1], cscale, cpose, t)
    c.front(ROOM)


# ====================================================================== БИТ 7: Юсуф признаётся (21–26 с)
YX7 = 700


def b_confess(c):
    t = c.t
    amp = c.talk('yusuf')
    fx = lambda tt: lerp(YX4, YX7, E(ramp(tt, 0.0, 1.35)))
    x, wp = gait(fx, t, step=70.0, facing=1, speed=0.8)
    stop = E(ramp(t, 1.0, 1.5))
    sp = chars.fists(facing=1).with_(shoulders=0.9, head_pitch=0.9 + 0.05 * amp, bob=1.0 * amp, lean=3)
    yp = chars.lerp_pose(wp.with_(shoulders=0.9, head_pitch=0.9), sp, stop)
    mood_back(c, HEAVY)
    with c.world():
        draw_ball(c, *_ball_after(5.0)[:2], 0)
        flap_back(c, 10)
        shards_static(c, HIDDEN)
        flap_front(c, 10)
        hasan(c, hasan_idle(t, 0.0, head_pitch=0.15))
        chars.YUSUF.draw(c.cv, x, FLOOR, 1.0, yp, t)
    c.front(ROOM)


# ====================================================================== БИТ 8: дедушка кладёт руку на плечо, фон светлеет (26–31 с)
def b_forgive(c):
    t = c.t
    amp = c.talk('hasan')
    hand_k = E(ramp(t, 0.1, 0.7))
    hp = chars.lerp_pose(hasan_idle(t, amp, head_pitch=0.15), hasan_idle(t, amp, head_pitch=0.3).with_(arm_a=(42, -40), lean=3, crouch=0.5), hand_k)
    lift = E(ramp(t, 0.9, 2.6))
    yp = chars.fists(facing=1).with_(shoulders=0.9 * (1 - lift), head_pitch=lerp(0.9, 0.1, lift), bob=0.0, lean=3 - 2 * lift,
                                      arm_a=(lerp(14, 8, lift), 6), arm_b=(lerp(14, 8, lift), 6))
    heavy = HEAVY * (1 - E(ramp(t, 0.6, 2.0)))
    warm = 0.32 * E(ramp(t, 1.4, 3.0))
    # Финик возвращается сам (мирно, хвост вверх) и садится рядом с Юсуфом
    ct0, ct1 = c.dur - 3.3, c.dur - 0.9
    ck = E(ramp(t, ct0, ct1))
    cx = lerp(150, 560, ck)
    ph = chars.step_phase(cx - 150, 66.0)
    walking = ck < 0.995
    sit_k = E(ramp(t, ct1 - 0.1, ct1 + 0.5))
    cwalk = chars.cat_walk(ph, facing=1).with_(tail_ang=-30, tail_curl=14, ears=-0.1)
    csit = chars.cat_sit(t, facing=1).with_(head_tilt=-4, ears=-0.1)
    cpose = chars.lerp_cat(cwalk, csit, sit_k) if t >= ct0 else None
    mood_back(c, heavy, warm)
    with c.world():
        draw_ball(c, *_ball_after(5.0)[:2], 0)
        flap_back(c, 10)
        shards_static(c, HIDDEN)
        flap_front(c, 10)
        if cpose is not None:
            chars.CAT.draw(c.cv, cx, 1538 if sit_k < 1 else 1538, 1.0, cpose, t)
        hasan(c, hp)
        chars.YUSUF.draw(c.cv, YX7, FLOOR, 1.0, yp, t)
    c.front(ROOM)


# ====================================================================== БИТ 9: «И тебя прости, Финик» (31–34 с)
def b_cat_bowl(c):
    t = c.t
    amp = c.talk('yusuf')
    down = E(ramp(t, 0.0, 0.5))
    pet = ramp(t, 0.6, 3.0)
    stroke = math.sin(2 * math.pi * 1.6 * (t - 0.6)) * pet
    yx = lerp(YX7, 760, E(ramp(t, 0.0, 0.45)))
    yp = chars.crouch(0.8 * down, facing=-1).with_(arm_a=(lerp(8, 70, down) + 8 * stroke, lerp(8, 40, down) - 12 * stroke), arm_b=(lerp(8, 12, down), lerp(8, 14, down)),
                                                      head_pitch=0.3 * down + 0.05 * amp, bob=1.0 * amp, lean=lerp(0, 8, down))
    bowl_k = E(ramp(t, 0.1, 0.45))
    eat = ramp(t, 0.6, 1.0)
    cpose = chars.lerp_cat(chars.cat_sit(t, facing=1), chars.cat_eat(t, facing=1, speed=2.4), eat)
    mood_back(c, 0.0, 0.3)
    with c.world():
        draw_ball(c, *_ball_after(5.0)[:2], 0)
        flap_back(c, 10)
        shards_static(c, HIDDEN)
        flap_front(c, 10)
        hasan(c, hasan_idle(t, 0.0, head_pitch=0.2))
        chars.CAT.draw(c.cv, 560, 1538, 1.0, cpose, t)
        sets.draw_prop(c.cv, 'catbowl', 668, 1538 - 22 * (1 - bowl_k), 0, 1.5, alpha=bowl_k)
        chars.YUSUF.draw(c.cv, yx, FLOOR, 1.0, yp, t)
    c.front(ROOM)


# ====================================================================== сборка
BEATS = [
    pl.Beat('hook', b_hook, window=2.0, lead=0.0, pause=0.0, cam=hook_cam,
            sfx=[(0.02, 'whistle_ball', 0.9), (T_HIT, 'knock', 0.8), (0.72, 'knock', 0.35), (0.85, 'knock', 0.3), (0.94, 'knock', 0.25),
                 (0.78, 'ball_bounce', 0.5), (1.12, 'ball_bounce', 0.4), (1.0, 'rustle_cloth', 0.3)]),
    pl.Beat('oops', b_oops, window=2.6, lead=0.45, pause=0.25, lines=[_L['l1']], cam=[(0.0, Camera(440, 1060, 1.12)), (2.6, Camera(450, 1075, 1.22))],
            sfx=[(0.0, 'shard', 1.0), (0.3, 'ball_bounce', 0.4), (0.62, 'ball_bounce', 0.25)]),
    pl.Beat('sweep', b_sweep, window=3.2, lead=0.0, pause=0.0, cam=[(0.0, Camera(430, 1070, 1.28)), (3.2, Camera(400, 1085, 1.4))], trans='cut',
            sfx=lambda b: [(0.35, 'rustle_cloth', 0.5)] + [(0.55 + SW_PERIOD * k, 'rustle_paper', 0.6) for k in range(4)] + [(2.6, 'rustle_cloth', 0.5), (2.95, 'clap', 0.25), (3.1, 'clap', 0.2)]),
    pl.Beat('grandpa', b_grandpa, window=3.7, lead=1.0, pause=0.3, lines=[_L['l2']], cam=[(0.0, Camera(500, 1050, 1.0)), (3.8, Camera(520, 1050, 1.06))],
            sfx=lambda b: [(t, 'step_carpet', 0.8) for t in steps_times(lambda tt: lerp(1240, HAS_X, E(ramp(tt, 0.05, 1.05))), 0.05, 1.05, 95.0)]),
    pl.Beat('blame', b_blame, window=3.0, lead=0.3, pause=0.3, lines=[_L['l3']], cam=[(0.0, Camera(560, 1050, 1.1)), (3.0, Camera(520, 1060, 1.2))],
            sfx=lambda b: [(b.line_end[0] + 0.12, 'meow_grumpy', 0.9)]),
    pl.Beat('leave', b_leave, window=4.4, lead=0.35, pause=0.3, lines=[_L['l4']], cam=[(0.0, Camera(430, 1060, 1.32)), (4.6, Camera(330, 1070, 1.36))], sfx=[]),
    pl.Beat('confess', b_confess, window=5.2, lead=0.9, pause=0.35, lines=[_L['l5']], cam=[(0.0, Camera(600, 1070, 1.2)), (5.4, Camera(680, 1075, 1.26))],
            sfx=lambda b: [(t, 'step_carpet', 0.55) for t in steps_times(lambda tt: lerp(YX4, YX7, E(ramp(tt, 0.0, 1.35))), 0.0, 1.35, 70.0)]),
    pl.Beat('forgive', b_forgive, window=8.0, lead=0.45, pause=0.3, lines=[_L['l6']], cam=[(0.0, Camera(680, 1075, 1.2)), (3.0, Camera(670, 1060, 1.3)), (6.0, Camera(640, 1090, 1.22)), (8.3, Camera(650, 1090, 1.25))],
            sfx=lambda b: [(0.25, 'rustle_cloth', 0.4), (1.5, 'exhale', 0.45)]),
    pl.Beat('catbowl', b_cat_bowl, window=2.7, lead=0.35, pause=0.4, lines=[_L['l7']], cam=[(0.0, Camera(630, 1130, 1.3)), (2.9, Camera(640, 1190, 1.45))],
            sfx=lambda b: [(0.4, 'cups', 0.5), (0.9, 'purr', 0.45, {'dur': 2.0})]),
]

SHORT = pl.Short('s02_broken_vase', 'Как научить ребёнка не врать? Покажите ему эту историю', BEATS, out_dir=os.path.join(HERE, 'out'))

if __name__ == '__main__':
    sys.exit(pl.main(SHORT))
