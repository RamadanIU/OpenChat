# -*- coding: utf-8 -*-
"""ШОРТС №4 «Камень на дороге» (s04_stone_on_road). Урок: каждое доброе дело - садака, даже без денег.
Двор: глиняная стена, пальма, каменная дорожка, ступенька. Юсуф, Сосед, Финик, Дедушка Хасан.
Копилка - глиняный кувшинчик `jar`. Запуск (из корня репозитория):
    python3 shorts/s04_stone_on_road/s04_stone_on_road.py --dry --still 3.0
    python3 shorts/s04_stone_on_road/s04_stone_on_road.py --preview --dry
    python3 shorts/s04_stone_on_road/s04_stone_on_road.py
"""
import json
import math
import os
import sys

sys.path.insert(0, '/home/user/OpenChat')
from shorts.common import pipeline as pl, chars, sets, paper as pp
from shorts.common.chars import Pose, CatPose

HERE = os.path.dirname(os.path.abspath(__file__))
YARD = sets.YARD
clamp01, lerp = pp.clamp01, pp.lerp

# --- реплики: текст и стиль берём из lines.json (тот же файл ушёл в пакетную озвучку: хэш кэша совпадает)
_L = {d['id']: pl.Line(d['char'], d['text'], d.get('style', '')) for d in json.load(open(os.path.join(HERE, 'lines.json'), encoding='utf-8'))}

# --- геометрия двора (мир = холст 1080x1920)
STEP_UP, STEP_LO = 1262, 1332            # верх верхней / нижней ступеньки (сидеть)
GRAN_X = 190                            # Дедушка на верхней ступеньке
YU_X = 335                              # Юсуф на нижней ступеньке
JAR_X = 425                             # копилка рядом
CAT_X = 105                             # Финик на левом краю нижней ступеньки
STONE_X0, STONE_Y, STONE_S = 690, 1472, 1.35      # камень на дорожке
STONE_X1 = 905                          # куда откатили
GATE_X, GATE_Y = 835, 1300              # «дверь соседа» (арка ворот)
GR_SC = 0.80                            # масштаб Дедушки (сидит на ступеньке)


def ramp(t, a, b):
    return clamp01((t - a) / (b - a))


def E(k):
    return pp.ease_in_out(k)


# ====================================================================== общие помощники
def steps_times(fx, t0, t1, step=85.0, dt=1 / 90.0):
    """Моменты касания земли ногами при произвольном движении x(t): для шагов в sfx (в такт step_phase)."""
    out = []
    x0 = fx(0.0)
    prev = math.floor(chars.step_phase(fx(t0) - x0, step) / math.pi)
    t = t0
    while t <= t1:
        cur = math.floor(chars.step_phase(fx(t) - x0, step) / math.pi)
        if cur != prev:
            out.append(round(t, 3))
            prev = cur
        t += dt
    return out


def gait(fx, t, step=85.0, facing=1, speed=1.0):
    """Поза ходьбы по x(t): ноги не скользят; на месте плавно переходит в idle. Возвращает (x, pose)."""
    x = fx(t)
    v = (fx(t + 0.03) - fx(t - 0.03)) / 0.06
    ph = chars.step_phase(x - fx(0.0), step)
    k = clamp01(abs(v) / 55.0)
    pose = chars.lerp_pose(chars.idle(t, facing=facing), chars.walk(ph, facing=facing, speed=speed), k)
    return x, pose


def stone(cv, cx, ground_y, rot=0.0, s=STONE_S, squash=0.0, alpha=1.0):
    """Камень вращается вокруг своего центра (катится); squash - сплющивание от удара."""
    cy = ground_y - 50 * s
    a = math.radians(rot)
    ox, oy = cx - 50 * s * math.sin(a) * -1 * -1, cy + 50 * s * math.cos(a)
    ox = cx + 50 * s * math.sin(a) * -1
    sp = sets.prop_sprite('stone')
    sp.draw(cv, ox, oy, rot, s * (1 + squash), s * (1 - squash), alpha=alpha, shadow=1.0)


def bag_on_ground(cv, x, y, col='olive', s=0.95, rot=0.0):
    sets.draw_prop(cv, 'bag:' + col, x, y - 98 * s, rot, s)


def grandpa(c, t, pose=None, amp=0.0, x=GRAN_X, y=STEP_UP, scale=GR_SC, **kw):
    base = chars.sit_cross(facing=1).with_(item_a='beads', arm_a=(30, 52), head_tilt=1.5 + 3 * amp, bob=1.5 * amp)
    p = pose if pose is not None else base
    return chars.HASAN.draw(c.cv, x, y, scale, p, t)


def cat_sit_at(c, x, y, scale=0.95, facing=1, **kw):
    return chars.CAT.draw(c.cv, x, y, scale, chars.cat_sit(c.t, facing=facing, **kw), c.t)


# ====================================================================== БИТ 1: хук (0–2 с): Юсуф трясёт перевёрнутую копилку
def b_hook(c):
    t = c.t
    amp = c.talk('yusuf')
    stop = E(ramp(t, 1.55, 2.15))                       # трясти перестал, заглядывает внутрь
    s = math.sin(2 * math.pi * 3.4 * t) * (1 - stop) * ramp(t, 0.0, 0.07)
    pose = Pose(facing=1, lean=-3 + 4 * s - 2 * stop, bob=7 * abs(s) * (1 - stop), arm_a=(152 - 40 * stop + 15 * s, 8 + 30 * stop),
                arm_b=(24 + 40 * stop, 30 + 40 * stop), head_pitch=-0.45 * (1 - stop) + 0.75 * stop + 0.1 * amp, head_tilt=-4 * stop,
                shoulders=0.55 * stop, item_a='jar', item_a_rot=lerp(176 + 14 * s, 138, stop), sy=1 - 0.015 * abs(s))
    c.back(YARD, 'heavy', 0.16 * ramp(t, 0.0, 0.5))
    with c.world():
        a = chars.YUSUF.draw(c.cv, 520, 1450, 1.12, pose, t)
        hx, hy = chars.YUSUF.anchor('head_top', 520, 1450, 1.12, pose, t)
        chars.icon(c.cv, 'sweat', hx, hy + 30, t, t0=2.0, size=1.1)
    c.front(YARD)


# ====================================================================== БИТ 2: ступенька, подперев голову (рассказчик)
def b_sit(c):
    t = c.t
    sigh = pp.damped(max(0.0, t - 2.1), 1.0, 0.9, 1.4) * (1 if t > 2.1 else 0)
    look = E(ramp(t, 4.0, 4.8))                          # поднимает голову: слышит шаги
    yp = chars.chin_in_hands(facing=1).with_(head_pitch=0.28 + 0.14 * math.sin(t * 0.9) + 0.18 * sigh - 0.3 * look,
                                              lean=3 + 3 * sigh - 2 * look, head_turn=-0.5 * look,
                                              arm_a=(-10 + 28 * look, 138 - 70 * look), arm_b=(-10 + 28 * look, 138 - 70 * look))
    c.back(YARD, 'heavy', 0.12 + 0.2 * ramp(t, 0.0, 1.5))
    with c.world():
        grandpa(c, t, pose=chars.sit_cross(facing=1).with_(item_a='beads', arm_a=(30, 52), head_tilt=1.0 * math.sin(t * 0.5), head_pitch=0.08))
        chars.CAT.draw(c.cv, CAT_X, STEP_LO + 4, 0.95, chars.cat_lie(t, facing=1).with_(ears=0.4), t)
        sets.draw_prop(c.cv, 'jar', JAR_X, STEP_LO, -4, 0.82)
        chars.YUSUF.draw(c.cv, YU_X, STEP_LO, 1.0, yp, t)
    c.front(YARD)


# ====================================================================== БИТ 3: Сосед спотыкается о камень
NB_Y = 1462
NB_TRIP_X = 505


def nb_x(t):
    return lerp(190, NB_TRIP_X, ramp(t, 0.0, 1.25))


def b_trip(c):
    t = c.t
    lt = c.beat.line_t[0]                                # «Ох!» совпадает с началом спотыкания
    t_hit = lt + 0.12
    amp = c.talk('neighbor')
    # --- Сосед: ход -> замирание -> рывок вперёд -> качание пакетов -> ставит пакеты -> показывает на камень
    bag_rot_a = bag_rot_b = 0.0
    items = dict(item_a='bag:olive', item_b='bag:terra')
    drop_t = 2.75
    if t < lt - 0.05:
        x, pose = gait(nb_x, t, 88.0)
        pose = pose.with_(**items)
        bag_rot_a = 8 * math.sin(t * 6.0)
        bag_rot_b = -8 * math.sin(t * 6.0)
    else:
        x = NB_TRIP_X
        k0 = ramp(t, lt - 0.05, t_hit)                   # зацепился: нога вперёд, замер
        k1 = E(ramp(t, t_hit, t_hit + 0.42))             # рывок вперёд
        r = max(0.0, t - (t_hit + 0.42))                 # возврат с перелётом
        spring_back = math.exp(-3.4 * r) * math.cos(10 * r) if t > t_hit + 0.42 else 1.0
        lean = lerp(-5, 30, k1) if r == 0 else 30 * spring_back
        pose = chars.idle(t).with_(lean=lean - 5 * (1 - k1) * k0, bob=34 * math.sin(math.pi * clamp01(k1 * 1.1)) * (1 - ramp(t, t_hit + 0.45, t_hit + 0.6)),
                                   leg_a=lerp(0, 30, k0) * (1 - k1) + 10 * k1 * (1 - ramp(t, t_hit + 0.5, t_hit + 0.9)),
                                   lift_a=26 * k0 * (1 - k1), arm_a=(lerp(8, 118, k1) * spring_back + 14, 10), arm_b=(lerp(8, 126, k1) * spring_back + 14, 10),
                                   head_pitch=0.25 * k1 * spring_back, **items)
        bag_rot_a = (-62 * k1) * (1 if r == 0 else spring_back) + (30 * math.sin(7 * r) * math.exp(-2.6 * r) if r > 0 else 0)
        bag_rot_b = -(bag_rot_a) * 0.8
        if t > drop_t:      # присел поставить пакеты, потом показывает на камень
            kd = E(ramp(t, drop_t, drop_t + 0.3))
            ku = E(ramp(t, drop_t + 0.45, drop_t + 0.9))
            pose = chars.idle(t).with_(crouch=0.55 * kd * (1 - ku), lean=8 * kd * (1 - ku), arm_a=(lerp(10, 20, kd), 10), arm_b=(lerp(10, 20, kd), 10),
                                       head_pitch=0.2 * kd * (1 - ku), **(items if t < drop_t + 0.22 else {}))
            if t > drop_t + 0.45:
                jab = 8 * amp
                pose = pose.with_(arm_a=(lerp(10, 86, ku) + jab, 4), arm_b=(8, 10), item_a='finger', head_tilt=3 * math.sin(t * 7) * amp + 3, lean=2 + 3 * amp)
    pose = pose.with_(item_a_rot=bag_rot_a if pose.item_a and pose.item_a.startswith('bag') else 0.0,
                      item_b_rot=bag_rot_b if pose.item_b else 0.0)
    # --- камень: удар - сплющивание и покачивание
    kh = max(0.0, t - t_hit)
    wob = pp.damped(kh, 6.0, 3.2, 3.8) if t > t_hit else 0.0
    sq = 0.07 * math.exp(-9 * kh) if t > t_hit else 0.0
    # --- Юсуф на ступеньке замечает
    kn = E(ramp(t, t_hit, t_hit + 0.3))
    yp = chars.sit_cross(facing=1).with_(head_pitch=-0.15 * kn, head_turn=-0.6 * kn, lean=-3 * kn, arm_a=(18 + 10 * kn, 40), arm_b=(18 + 10 * kn, 40))
    cat_p = chars.cat_lie(t, facing=1).with_(ears=0.4 - 1.2 * kn * (1 - ramp(t, t_hit + 1.0, t_hit + 1.6)), head_pitch=0.3 - 0.5 * kn)
    c.back(YARD, 'heavy', 0.1 * (1 - ramp(t, 0.0, 1.0)))
    with c.world():
        grandpa(c, t, pose=chars.sit_cross(facing=1).with_(item_a='beads', arm_a=(30, 52), head_turn=0.5 * kn, head_pitch=0.0))
        chars.CAT.draw(c.cv, CAT_X, STEP_LO + 4, 0.95, cat_p, t)
        sets.draw_prop(c.cv, 'jar', JAR_X, STEP_LO, -4, 0.82)
        chars.YUSUF.draw(c.cv, YU_X, STEP_LO, 1.0, yp, t)
        stone(c.cv, STONE_X0, STONE_Y, wob, STONE_S, sq)
        if t > drop_t + 0.2:      # пакеты стоят на земле
            bag_on_ground(c.cv, NB_TRIP_X + 40, NB_Y - 10, 'olive', 0.95)
            bag_on_ground(c.cv, NB_TRIP_X + 84, NB_Y - 4, 'terra', 0.95, rot=3)
        chars.NEIGHBOR.draw(c.cv, x, NB_Y, 1.0, pose, t)
        hx, hy = chars.NEIGHBOR.anchor('head_top', x, NB_Y, 1.0, pose, t)
        chars.icon(c.cv, 'exclaim', hx, hy + 6, t, t0=t_hit, t1=t_hit + 1.3, size=1.0)
        hx2, hy2 = chars.YUSUF.anchor('head_top', YU_X, STEP_LO, 1.0, yp, t)
        chars.icon(c.cv, 'exclaim', hx2, hy2, t, t0=t_hit + 0.45, t1=t_hit + 1.7, size=0.9)
    c.front(YARD)


def trip_sfx(b):
    lt = b.line_t[0]
    th = lt + 0.12
    ev = [(t, 'step_stone', 0.9) for t in steps_times(nb_x, 0.0, lt - 0.1, 88.0)]
    ev += [(0.1, 'wind', 0.5, {'dur': 3.0}), (th, 'thump', 0.9), (th + 0.02, 'rustle_bags', 0.9), (th + 0.35, 'rustle_bags', 0.8), (th + 0.8, 'rustle_bags', 0.5),
           (th + 0.06, 'knock', 0.6), (2.75 + 0.25, 'sack_drop', 0.8)]
    return ev


# ====================================================================== БИТ 4: Юсуф откатывает камень, Финик «помогает»
Y_PUSH = 1545                      # Юсуф и кот ближе к зрителю
CAT_PUSH_Y = 1585
ROLL0, ROLL1 = 2.0, 3.05           # откат камня (с)


def stone_x(t):
    return lerp(STONE_X0, STONE_X1, E(ramp(t, ROLL0, ROLL1)))


def yus_run_x(t):
    return lerp(YU_X, 455, E(ramp(t, 0.42, 1.12)))


def b_roll(c):
    t = c.t
    sx = stone_x(t)
    sh = 0.0
    if 1.2 < t < ROLL0:             # напряжение: камень чуть покачивается, не поддаётся
        sh = 1.0
    moving = ROLL0 <= t <= ROLL1 + 0.05
    # вращение при качении: угол = путь / радиус (радиус ~ 62*масштаб)
    roll_rot = (sx - STONE_X0) / (62.0 * STONE_S) * (180 / math.pi)
    rock = (3.2 * math.sin(t * 17) * ramp(t, 1.3, 1.4) * (1 - ramp(t, ROLL0 - 0.1, ROLL0)) if sh else 0.0)
    hop = 7 * abs(math.sin((sx - STONE_X0) / 36.0)) * (1 if moving else 0) * ramp(t, ROLL0, ROLL0 + 0.1) * (1 - ramp(t, ROLL1 - 0.1, ROLL1))
    # --- Юсуф: вскакивает со ступеньки, бежит, толкает
    if t < 0.42:
        kj = ramp(t, 0.0, 0.42)
        # присел (с ступеньки) -> прыжок вниз
        if t < 0.12:
            yp = chars.sit_cross(facing=1).with_(lean=6 * ramp(t, 0.0, 0.12), arm_a=(30, 60), arm_b=(30, 60))
            yx, yy = YU_X, STEP_LO
        else:
            kk = ramp(t, 0.12, 0.42)
            yp = chars.lerp_pose(chars.crouch(0.6, facing=1), chars.jump(0.5, facing=1), E(ramp(kk, 0.0, 0.45))).with_(facing=1)
            yx = YU_X + 20 * kk
            yy = lerp(STEP_LO, Y_PUSH, kk * kk)
            yp = yp.with_(bob=yp.bob * 0.45)
    elif t < 1.2:
        yx = yus_run_x(t)
        yy = Y_PUSH
        ph = chars.step_phase(yx - YU_X, 108.0)
        yp = chars.run(ph, facing=1)
    else:
        # упёрся в камень: стоит у левого края камня
        stone_left = STONE_X0 - 105 * STONE_S + (sx - STONE_X0)
        kpush = E(ramp(t, 1.15, 1.45))
        strain = 1.0 if t < ROLL0 else 0.0
        jit = 2.4 * math.sin(t * 38) * strain
        lunge = E(ramp(t, ROLL0 - 0.1, ROLL0 + 0.2))
        pb = Pose(facing=1, lean=lerp(4, 16, kpush) + 9 * lunge + jit * 0.5, crouch=0.30 * kpush, bob=jit * 0.4, arm_a=(78, 6), arm_b=(78, 6),
                  head_pitch=0.35 * kpush, shoulders=0.2 * kpush)
        tail = E(ramp(t, ROLL1, ROLL1 + 0.35))
        pb = chars.lerp_pose(pb, chars.idle(t, facing=1).with_(arm_a=(20, 24), arm_b=(150, 90), head_tilt=3, head_pitch=-0.1), tail)   # вытер пот / выпрямился
        yy = Y_PUSH
        hand_dx = chars.YUSUF.anchor('hand_a', 0, yy, 1.08, pb, t)[0]
        if t < 1.45:
            yx = lerp(yus_run_x(1.12), stone_left - hand_dx + 14, E(ramp(t, 1.12, 1.45)))
        else:
            yx = stone_left - hand_dx + 14
        if t >= ROLL1:
            yx = (STONE_X0 - 105 * STONE_S + (STONE_X1 - STONE_X0)) - hand_dx + 14 - 38 * tail
        yp = pb
    ysc = 1.08 if t >= 0.42 else 1.0
    if t >= 0.42:
        ysc = 1.08
    # --- Финик: «помогает» лапой
    if t < 0.5:
        cp = chars.cat_keys(t, [(0.0, chars.cat_lie(t, facing=1).with_(ears=-0.5)), (0.2, chars.cat_arch(0.7, facing=1, t=t)), (0.5, chars.cat_arch(0.3, facing=1, t=t))])
        cx, cy, cat_scale = CAT_X + 8 * ramp(t, 0.2, 0.5), STEP_LO + 4, 0.95
    elif t < 1.35:
        kk = ramp(t, 0.5, 1.35)
        cxx = lerp(CAT_X + 10, 470, E(kk))
        cp = chars.cat_walk(chars.step_phase(cxx - CAT_X, 62.0), facing=1)
        cx = cxx
        cy = lerp(STEP_LO + 4, CAT_PUSH_Y, ramp(kk, 0.0, 0.5))
        cat_scale = 1.0
    else:
        cat_scale = 1.0
        cy = CAT_PUSH_Y
        stone_left = STONE_X0 - 105 * STONE_S + (sx - STONE_X0)
        push = 0.75 + 0.25 * math.sin(t * 9)
        trot = chars.cat_walk(chars.step_phase(sx - STONE_X0, 62.0), facing=1) if moving else None
        cp0 = chars.cat_paw_reach(1.0, facing=1).with_(paw=push, tail_ang=-40, tail_curl=-6, tail_wag=3, ears=-0.4)
        if moving:
            cp = trot.with_(paw=0.9 * push, pitch=0.7, fa=0, head_pitch=0.2, tail_ang=-30, tail_curl=-8)
        else:
            cp = cp0
        after = E(ramp(t, ROLL1 + 0.05, ROLL1 + 0.5))
        if t > ROLL1:       # гордо садится, хвост трубой
            cp = chars.lerp_cat(cp0, chars.cat_sit(t, facing=1).with_(tail_ang=-12, tail_curl=-12, tail_wag=6, ears=-0.6, head_tilt=-4), after)
        paw_dx = chars.CAT.anchor('paw', 0, cy, cat_scale, cp, t)[0]
        cx = stone_left - paw_dx + 8
        if t > ROLL1:
            cx = (STONE_X0 - 105 * STONE_S + (STONE_X1 - STONE_X0)) - paw_dx - 20 + 20 * after
    c.back(YARD)
    with c.world():
        grandpa(c, t, pose=chars.sit_cross(facing=1).with_(item_a='beads', arm_a=(30, 52), head_turn=0.6, head_pitch=0.0))
        sets.draw_prop(c.cv, 'jar', JAR_X, STEP_LO, -4, 0.82)
        if t < 0.12:
            chars.YUSUF.draw(c.cv, yx, yy, ysc, yp, t)
        # Сосед стоит, пакеты рядом
        nbp = chars.idle(t, facing=1).with_(arm_a=(28, 40), arm_b=(18, 24), head_tilt=3 * math.sin(t * 3), head_pitch=0.05)
        stone(c.cv, sx, STONE_Y, roll_rot + rock, STONE_S, 0.0)
        bag_on_ground(c.cv, NB_TRIP_X + 40, NB_Y - 10, 'olive', 0.95)
        bag_on_ground(c.cv, NB_TRIP_X + 84, NB_Y - 4, 'terra', 0.95, rot=3)
        chars.NEIGHBOR.draw(c.cv, NB_TRIP_X - 30 - 30 * ramp(t, 0.0, 0.7), NB_Y, 1.0, nbp, t)
        if t >= 0.12:
            chars.YUSUF.draw(c.cv, yx, yy, ysc, yp, t)
        chars.CAT.draw(c.cv, cx, cy, cat_scale, cp, t)
        if 1.5 < t < ROLL0 + 0.2:
            hx, hy = chars.YUSUF.anchor('head_top', yx, yy, ysc, yp, t)
            chars.icon(c.cv, 'sweat', hx, hy + 24, t, t0=1.6, t1=ROLL0 + 0.2, size=0.9)
    c.front(YARD)


def roll_sfx(b):
    ev = [(t, 'step_stone', 0.85) for t in steps_times(yus_run_x, 0.42, 1.12, 108.0)]
    ev += [(0.12, 'hop', 0.7), (0.42, 'thump', 0.6)]
    ev += [(1.5, 'exhale', 0.55, {'dur': 0.35}), (1.75, 'exhale', 0.6, {'dur': 0.4}), (1.95, 'exhale', 0.7, {'dur': 0.45}),
           (1.05, 'meow_short', 0.9), (2.45, 'meow', 0.9)]
    ev += [(ROLL0 + 0.06 + i * 0.26, 'thump', 0.8) for i in range(4)]
    ev += [(ROLL0 + 0.0, 'whoosh', 0.35), (ROLL1 + 0.12, 'thump', 0.9)]
    return ev
