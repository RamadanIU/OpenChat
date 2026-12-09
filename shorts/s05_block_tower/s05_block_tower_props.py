# -*- coding: utf-8 -*-
"""Свои пропсы и расчёты ролика s05 «Башня из кубиков»:
 - физика рассыпающейся башни (траектории с отскоком; кадр = функция времени, всё детерминированно по seed);
 - большая напольная подушка (за ней прячется Марьям), круглая рамка-воспоминание, решатель руки (IK);
 - шумы, которых нет в sfx.py (шипение пара, вдох, скрип, стук кубика): собираются из примитивов sfx.py.
Лиц здесь нет: только листы бумаги и числа."""
import math
import sys

import numpy as np
import skia

sys.path.insert(0, '/home/user/OpenChat')
from shorts.common import paper as pp, sets, chars, sfx
from shorts.common.paper import clamp01, lerp, mix, shade, tint

# ------------------------------------------------------------------ раскладка мира (плоскость героев)
BASE_Y = 1500            # линия ног и основание башни
TOWER_X = 560
CUBE_SC = 1.15           # масштаб кубика (52 px * 1.05)
STEP = 57.0              # шаг по высоте в башне
N_OLD = 6                # старая башня (~312 px)
N_NEW = 7                # новая башня (выше) + мячик сверху
TOWER_COLS = ('terra', 'sky', 'olive', 'sand2', 'pink', 'terra')
CUSHION_X, CUSHION_Y, CUSHION_W, CUSHION_H = 880, 1538, 250, 340
CUBE_DYE = 'glow'        # жёлтый кубик Марьям (тот, что она потом протягивает Юсуфу)


# ------------------------------------------------------------------ башня и её качание
def tower_pose(i, n, A, bx=TOWER_X, by=BASE_Y, step=STEP):
    """Положение i-го кубика (основание) в башне, наклонённой так, что верх смещён на A px. -> (x, y, rot)."""
    u = i / max(1, n - 1)
    off = A * u ** 1.5
    jx = ((i * 7919) % 11 - 5) * 0.8
    return bx + off + jx, by - i * step, 0.17 * off * (0.4 + 0.6 * u)


T_FREEZE = 0.92          # когда в хуке кадр замирает
A_FREEZE = -28.0          # смещение верха башни в момент стоп-кадра


def sway(t):
    """Покачивание башни в хуке: амплитуда растёт, в T_FREEZE фаза ровно на максимуме, дальше стоп-кадр."""
    if t >= T_FREEZE:
        return A_FREEZE
    w = (math.pi / 2 + 2 * math.pi) / T_FREEZE
    amp = A_FREEZE * (0.28 + 0.72 * (t / T_FREEZE) ** 1.3)
    return amp * math.sin(w * t)


def draw_cube(cv, x, y, rot=0.0, col='terra', sx=1.0, sy=1.0, sc=CUBE_SC, shadow=1.0, alpha=1.0):
    sets.prop_sprite('cube:' + col).draw(cv, x, y, rot, sc * sx, sc * sy, shadow=shadow, alpha=alpha)


def draw_tower(cv, n, A, t=0.0, n_show=None, pop=None, bx=TOWER_X, by=BASE_Y, cols=TOWER_COLS):
    """Башня из n кубиков; n_show - сколько рисовать; pop = {i: t_since_place} - «осадка» только что поставленного."""
    m = n if n_show is None else n_show
    for i in range(m):
        x, y, rot = tower_pose(i, n if n_show is None else max(n, 2), A, bx, by)
        sq = 0.0
        if pop and i in pop and pop[i] >= 0:
            sq = pp.damped(pop[i], 1.0, 4.2, 9.0) * 0.5
        draw_cube(cv, x, y + 1.5 * sq * 6, rot, cols[i % len(cols)], 1 + 0.06 * sq, 1 - 0.10 * sq)


# ------------------------------------------------------------------ физика обвала (кубики с отскоком)
class Collapse:
    """Обвал башни: каждый кубик - набор баллистических отрезков с отскоком (g, restitution), затем скольжение и поворот в покой.
    t - секунды от начала обвала. Детерминировано по seed. impacts - [(t, скорость, x)] для озвучки."""
    G = 2700.0
    E = 0.40

    def __init__(self, n, seed, bx=TOWER_X, by=BASE_Y, step=STEP):
        self.n, self.bx, self.by, self.step, self.seed = n, bx, by, step, seed
        rng = np.random.default_rng(seed)
        self.rel = [0.17 + 0.075 * (n - 1 - i) + rng.uniform(0, 0.035) for i in range(n)]
        self.cubes = [self._sim(i, rng) for i in range(n)]
        self.impacts = sorted([(t, v, x) for cb in self.cubes for (t, v, x) in cb['imp']])
        self.rest = [(cb['x_rest'], cb['y_land']) for cb in self.cubes]
        self.rest_t = max(cb['t_rest'] for cb in self.cubes)

    def lean(self, t):
        return A_FREEZE - 330.0 * (t / 0.5) ** 2

    def _sim(self, i, rng):
        n, G = self.n, self.G
        u = i / max(1, n - 1)
        t = self.rel[i]
        x, y, a = tower_pose(i, n, self.lean(t), self.bx, self.by, self.step)
        sign = 1.0 if rng.random() < (0.5 - 0.22 * u) else -1.0
        vx = sign * (190 + 260 * u ** 0.8 * rng.uniform(0.55, 1.15)) + rng.normal(0, 40)
        vy = -rng.uniform(120, 480) * (0.35 + 0.65 * u)
        w = rng.uniform(-1, 1) * 620.0
        y_land = max(y + 3, self.by + rng.uniform(-14, 66))
        segs, imps = [], []
        for _ in range(7):
            disc = vy * vy + 2 * G * (y_land - y)
            tau = max(1e-3, (-vy + math.sqrt(max(disc, 0.0))) / G)
            segs.append((t, x, y, vx, vy, a, w, t + tau))
            x += vx * tau
            a += w * tau
            vyi = vy + G * tau
            y = y_land
            t += tau
            imps.append((t, abs(vyi), x))
            vy, vx, w = -self.E * vyi, vx * 0.68, w * 0.5
            if abs(vy) < 120:
                break
        a_t = 90.0 * round(a / 90.0) + rng.uniform(-11, 11)
        x_rest = x + vx * (1 - math.exp(-7 * 0.6)) / 7
        return dict(segs=segs, imp=imps, t_last=t, x_last=x, a_last=a, vx_last=vx, a_t=a_t, y_land=y_land, x_rest=x_rest,
                    t_rest=t + 0.8)

    def state(self, i, t):
        """-> (x, y, rot, sx, sy) i-го кубика в момент t обвала."""
        cb = self.cubes[i]
        if t < self.rel[i]:
            x, y, a = tower_pose(i, self.n, self.lean(t), self.bx, self.by, self.step)
            return x, y, a, 1.0, 1.0
        if t >= cb['t_last']:
            d = t - cb['t_last']
            x = cb['x_last'] + cb['vx_last'] * (1 - math.exp(-7 * d)) / 7
            y = cb['y_land']
            a = cb['a_last'] + (cb['a_t'] - cb['a_last']) * (1 - math.exp(-9 * d))
        else:
            for (t0, x0, y0, vx, vy, a0, w, t1) in cb['segs']:
                if t0 <= t < t1:
                    d = t - t0
                    x, y, a = x0 + vx * d, y0 + vy * d + 0.5 * self.G * d * d, a0 + w * d
                    break
            else:
                x, y, a = cb['x_last'], cb['y_land'], cb['a_last']
        sx = sy = 1.0
        last = None
        for (ti, v, _) in cb['imp']:
            if ti <= t:
                last = (ti, v)
        if last is not None:
            dt = t - last[0]
            s = min(1.0, last[1] / 900.0)
            e = math.exp(-dt / 0.05) * s
            sx, sy = 1 + 0.13 * e, 1 - 0.20 * e
        return x, y, a, sx, sy

    def draw(self, cv, t, cols=TOWER_COLS, skip=(), only=None):
        order = sorted(range(self.n), key=lambda k: self.state(k, t)[1])
        for i in order:
            if i in skip or (only is not None and i not in only):
                continue
            x, y, a, sx, sy = self.state(i, t)
            draw_cube(cv, x, y, a, cols[i % len(cols)], sx, sy)


def _score_seed(seed, n):
    c = Collapse(n, seed)
    xs = sorted(x for x, _ in c.rest)
    left = [x for x in xs if 250 <= x <= TOWER_X - 40]
    right = [x for x in xs if TOWER_X + 40 <= x <= 940]
    bad = 0.0
    for x, yl in c.rest:
        if not 240 <= x <= 960:
            bad += 6
        if abs(x - TOWER_X) < 62:
            bad += 4          # место новой башни свободно
        if CUSHION_X - CUSHION_W / 2 - 20 <= x <= CUSHION_X + CUSHION_W / 2 + 20 and yl < CUSHION_Y + 12:
            bad += 5          # не прячем кубик за подушкой
    gaps = np.diff(xs)
    bad += 3.0 * float(np.sum(gaps < 52))
    bad += 4.0 * max(0, 3 - len(left)) + 4.0 * max(0, 2 - len(right))
    bad += 0.002 * abs(len(c.impacts) - 16) + 0.01 * (c.rest_t - c.rel[0])
    return bad


def pick_seed(n=N_OLD, lo=1, hi=500):
    best, bs = None, 1e9
    for s in range(lo, hi):
        sc = _score_seed(s, n)
        if sc < bs:
            best, bs = s, sc
    return best


SEED = 10946
COLLAPSE = None


def collapse():
    global COLLAPSE
    if COLLAPSE is None:
        COLLAPSE = Collapse(N_OLD, SEED)
    return COLLAPSE


# ------------------------------------------------------------------ решатель руки (IK) для марионетки
def _ik_local(L1, L2, dx, dy, elbow=1.0):
    d = math.hypot(dx, dy)
    d = min(max(d, abs(L1 - L2) + 1.0), L1 + L2 - 0.6)
    ce = (d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2)
    el = math.acos(max(-1.0, min(1.0, ce))) * elbow
    phi = math.atan2(dx, dy)
    al = math.atan2(L2 * math.sin(el), L1 + L2 * math.cos(el))
    return math.degrees(phi - al), math.degrees(el)


def reach(rig, base, x, y, scale, target, t=0.0, arm='a', iters=4, elbow=1.0):
    """Поза base, у которой рука `arm` ('a'|'b') тянется в точку target (экранные/мировые координаты). Итеративно уточняется по anchor."""
    side = 1.0 if arm == 'a' else -1.0
    f = base.facing if abs(base.facing) >= 0.12 else 0.12
    s = rig.s
    pose = base
    vt = None
    for k in range(iters):
        hip = rig.anchor('hip', x, y, scale, pose, t)
        shx = hip[0] + side * f * s.shoulder_dx * scale
        shy = hip[1] + s.shoulder_y * scale
        if vt is None:
            vt = [(target[0] - shx) / (scale * f), (target[1] - shy) / scale]
        else:
            h = rig.anchor('hand_' + arm, x, y, scale, pose, t)
            vt[0] += (target[0] - h[0]) / (scale * f)
            vt[1] += (target[1] - h[1]) / scale
        sh, el = _ik_local(s.L1, s.L2, side * vt[0], vt[1], elbow)
        pose = base.with_(**{'arm_' + arm: (sh, el)})
    return pose


# ------------------------------------------------------------------ большая напольная подушка
def _cushion_fn(cv):
    w, h = CUSHION_W, CUSHION_H
    body = pp.rrect(-w / 2, -h, w, h, 70, seed=301)
    pp.sheet(cv, body, mix('sky2', 'sky', 0.35), seed=301, lift=8, line_w=3.0)
    pp.ink(cv, pp.rrect(-w / 2 + 16, -h + 16, w - 32, h - 32, 56, wob=0.002, seed=303), w=2.4, color='cream', a=0.85, close=True, dash=(9, 7))
    cx, cy = 0, -h * 0.52
    r = 82
    pp.part(cv, pp.poly(((cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)), r=5, wob=0.0, seed=311), 'terra', seed=311, lift=1.8, line_w=2.0)
    pp.part(cv, pp.poly(((cx, cy - r * 0.62), (cx + r * 0.62, cy), (cx, cy + r * 0.62), (cx - r * 0.62, cy)), r=4, wob=0.0, seed=312), 'cream', seed=312, lift=1.0, line_w=1.6, rim=False)
    pp.part(cv, pp.ngon(cx, cy, r * 0.22, 4, 0.0, r=2, wob=0.0), 'terra2', seed=313, lift=0.6, line_w=1.4, rim=False)
    for sd in (-1, 1):   # кисточки по нижним углам
        pp.part(cv, pp.capsule(sd * (w / 2 - 22), -22, sd * (w / 2 - 22), 10, 7, 5, seed=320 + sd), 'terra2', seed=320 + sd, lift=1.2, line_w=1.6)


def cushion_sprite():
    return pp.bake(('S05', 'cushion'), _cushion_fn, (-CUSHION_W / 2 - 8, -CUSHION_H - 8, CUSHION_W / 2 + 8, 24))


def draw_cushion(cv, x=CUSHION_X, y=CUSHION_Y, rot=0.0, sy=1.0):
    cushion_sprite().draw(cv, x, y, rot, 1.0, sy)


def cushion_top_y(y=CUSHION_Y):
    return y - CUSHION_H + 8


# ------------------------------------------------------------------ круглая рамка-воспоминание (дедушка)
def memory_frame(cv, cx, cy, R, k, t, inner, bubbles=None):
    """Бумажная круглая рамка (зубчатый край) с вырезом-картинкой. k - масштаб появления (пружинка, 0..~1.1).
    inner(cv, cx, cy, R) рисует содержимое внутри круга (обрезается по кругу). bubbles - [(x, y, r)] «мысленные» кружки."""
    if k <= 0.01:
        return
    if bubbles:
        for (bx, by, br) in bubbles:
            kb = clamp01(k) * 1.0
            pp.sheet(cv, pp.ellipse(bx, by, br * kb, br * kb, seed=int(bx)), 'cream', seed=int(bx), lift=5, line_w=2.4)
    cv.save()
    cv.translate(cx, cy)
    cv.scale(k, k)
    cv.rotate(1.2 * math.sin(t * 1.3))
    pp.sheet(cv, pp.scallop(0, 0, R + 34, R + 34, n=22, depth=0.045, seed=7), 'cream', seed=7, lift=12, line_w=3.2)
    pp.ink(cv, pp.ellipse(0, 0, R + 17, R + 17, wob=0.002, seed=8), w=2.0, color=shade('sand2', 0.1), a=0.6, close=True, dash=(10, 8))
    circ = pp.ellipse(0, 0, R, R, wob=0.0)
    cv.save()
    cv.clipPath(circ, skia.ClipOp.kIntersect, True)
    inner(cv, 0, 0, R)
    # мягкая тень вдоль края выреза (глубина), как у бумажной рамки
    ring = skia.Path()
    ring.addCircle(0, 0, R + 60)
    ring.addCircle(0, 0, R)
    ring.setFillType(skia.PathFillType.kEvenOdd)
    cv.drawPath(ring, pp.P(pp.WORLD.shadow, 0.34, blur=9))
    cv.restore()
    pp.ink(cv, circ, w=3.0, color=shade('sand2', 0.3), a=0.9, close=True)
    cv.restore()


# ------------------------------------------------------------------ шумы (из примитивов sfx.py; нетональные)
def _seed_rng(name):
    import zlib
    return sfx._rng(zlib.crc32(name.encode()))


def hiss(dur=2.2, peak=0.5):
    """Шипение пара: полоса шума 2.5-9 кГц, медленное нарастание и спад, лёгкая неровность."""
    r = _seed_rng('hiss%.2f' % dur)
    n = int(dur * sfx.SR)
    x = sfx._filt(sfx._noise(n, r), 2200, 9000) * sfx._env(n, 0.35, 0.55)
    x = x * (0.75 + 0.25 * sfx._slow(n, r, 7))
    return (x / (np.max(np.abs(x)) + 1e-9) * peak).astype(np.float32)


def inhale(dur=0.9, peak=0.4):
    """Вдох: выдох наоборот (нарастание шума, обрыв)."""
    x = np.flip(sfx.render('exhale', seed=11, dur=dur)).copy()
    return (x / (np.max(np.abs(x)) + 1e-9) * peak).astype(np.float32)


def creak(dur=0.6, peak=0.4, seed=1):
    """Скрип дерева/игрушки: шум с «залипанием» (stick-slip), без тона."""
    r = sfx._rng(seed)
    n = int(dur * sfx.SR)
    am = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * np.cumsum(r.uniform(35, 75, n)) / sfx.SR))
    am = sfx._filt(am.astype(np.float32), hi=300)
    x = sfx._filt(sfx._noise(n, r), 380, 1500) * am * sfx._bump(n, 0.25, 0.3)
    return (x / (np.max(np.abs(x)) + 1e-9) * peak).astype(np.float32)


def knock(seed=0, peak=0.6):
    """Один стук кубика: щелчок 1-6 кГц + глухая нота-удар (шум до 700 Гц)."""
    r = sfx._rng(5000 + int(seed))
    k = int(0.09 * sfx.SR)
    x = sfx._filt(sfx._noise(k, r), 1100, 5500) * sfx._env(k, 0.0004, 0.012) + 0.55 * sfx._filt(sfx._noise(k, r), hi=700) * sfx._env(k, 0.001, 0.022)
    return (x / (np.max(np.abs(x)) + 1e-9) * peak).astype(np.float32)
