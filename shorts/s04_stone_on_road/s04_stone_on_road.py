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
YU_G = 312                              # Юсуф сидит на земле у ступеньки (сцены с Дедушкой)
CAT_G = 474                             # Финик сидит справа от Юсуфа
CAT_X = 105                             # Финик на левом краю нижней ступеньки
STONE_X0, STONE_Y, STONE_S = 690, 1472, 1.35      # камень на дорожке
STONE_X1 = 905                          # куда откатили
GATE_X, GATE_Y = 835, 1300              # «дверь соседа» (арка ворот)
GR_SC = 0.80                            # масштаб Дедушки (сидит на ступеньке)


def _plaque_lines(text):
    """Локальная замена pl.plaque_lines: текст плашки (57 знаков) в 2 строки целиком, шрифт 54-76 (в библиотеке при 56 px он не влезает
    в 900 px и последние слова молча обрезаются)."""
    for sz in (76, 72, 68, 64, 60, 58, 56, 55, 54, 52):
        ls = pp.wrap_text(text, sz, 940, True)
        if len(ls) <= 2:
            return sz, pp.balance_lines(ls, sz, 940, True)
    return 50, pp.wrap_text(text, 50, 940, True)[:2]


pl.plaque_lines = _plaque_lines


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
    # рука поднята, кувшинчик вверх дном (в предплечье спрайт торчит к локтю, т.е. горлышком вниз): трясёт вверх-вниз
    pose = Pose(facing=1, lean=-3 + 4 * s - 2 * stop, bob=7 * abs(s) * (1 - stop), arm_a=(108 - 30 * stop + 32 * s, 8 + 30 * stop - 26 * s * (1 - stop)),
                arm_b=(24 + 40 * stop, 30 + 40 * stop), head_pitch=-0.45 * (1 - stop) + 0.75 * stop + 0.1 * amp, head_tilt=-4 * stop,
                shoulders=0.55 * stop, item_a='jar', item_a_rot=lerp(8 * s, -70, stop), sy=1 - 0.015 * abs(s))
    c.back(YARD, 'heavy', 0.16 * ramp(t, 0.0, 0.5))
    with c.world():
        chars.YUSUF.draw(c.cv, 520, 1520, 1.25, pose, t)
        hx, hy = chars.YUSUF.anchor('head_top', 520, 1520, 1.25, pose, t)
        chars.icon(c.cv, 'sweat', hx, hy + 30, t, t0=2.0, size=1.1)
    c.front(YARD)


# ====================================================================== БИТ 2: ступенька, подперев голову (рассказчик)
def b_sit(c):
    t = c.t
    sigh = pp.damped(max(0.0, t - 2.1), 1.0, 0.9, 1.4) * (1 if t > 2.1 else 0)
    look = E(ramp(t, 4.0, 4.8))                          # поднимает голову: слышит шаги
    yp = chars.chin_in_hands(facing=1).with_(head_pitch=0.42 + 0.10 * math.sin(t * 0.9) + 0.18 * sigh - 0.6 * look,
                                              lean=4 + 3 * sigh - 4 * look, head_turn=-0.5 * look, shoulders=0.35 * (1 - look),
                                              arm_a=(-34 + 52 * look, 150 - 100 * look), arm_b=(-34 + 52 * look, 150 - 100 * look))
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
    roll_rot = 360.0 * E(ramp(t, ROLL0, ROLL1))          # один оборот: ложится ровно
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
        pb = Pose(facing=1, lean=lerp(4, 16, kpush) + 9 * lunge + jit * 0.5, crouch=0.30 * kpush, bob=jit * 0.4, arm_a=(78, 6), arm_b=(30, 62),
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


# ====================================================================== БИТ 5: Юсуф берёт пакет и несёт к двери соседа
def sc_nb(y):
    return 0.9 + 0.1 * clamp01((y - 1300) / 162.0)


def sc_yu(y):
    return 0.92 + 0.16 * clamp01((y - 1300) / 245.0)


def e_nb_xy(t):
    """Сосед: подходит к пакетам (0-0.55), присел (-0.9), идёт к двери (0.9-2.75)."""
    k1 = E(ramp(t, 0.0, 0.55))
    k2 = E(ramp(t, 0.95, 2.75))
    x = lerp(lerp(445, 575, k1), GATE_X + 30, k2)
    y = lerp(NB_Y, GATE_Y, k2)
    return x, y


def e_yu_xy(t):
    k1 = E(ramp(t, 0.0, 0.45))
    k2 = E(ramp(t, 1.0, 2.75))
    x = lerp(lerp(640, 530, k1), GATE_X - 115, k2)
    y = lerp(lerp(1545, 1495, k1), GATE_Y + 6, k2)
    return x, y


def b_door(c):
    t = c.t
    amp = c.talk('neighbor')
    nx, ny = e_nb_xy(t)
    yx, yy = e_yu_xy(t)
    nsc, ysc = sc_nb(ny), sc_yu(yy)
    # --- Сосед
    crouch_n = E(ramp(t, 0.55, 0.8)) * (1 - E(ramp(t, 0.85, 1.1)))
    walkn = chars.lerp_pose(chars.idle(t, facing=1), chars.walk(chars.step_phase(nx - 445, 82.0), facing=1, speed=0.9), clamp01(abs(nx - e_nb_xy(t + 0.05)[0]) / 2.5 * 8))
    pn = walkn.with_(crouch=0.55 * crouch_n, lean=walkn.lean + 10 * crouch_n, arm_a=(walkn.arm_a[0] + 10 * crouch_n, 10))
    has_bag_n = t > 0.78
    at_door = t > 2.8
    if has_bag_n and not at_door:
        pn = pn.with_(item_a='bag:terra', item_a_rot=7 * math.sin(t * 6))
    # у двери: ставит пакет, кладёт руку Юсуфу на плечо, кивает
    if at_door:
        kd = E(ramp(t, 2.8, 3.1))
        kh = E(ramp(t, 3.15, 3.5))
        pn = chars.idle(t, facing=-1 if t > 3.1 else 1).with_(crouch=0.45 * kd * (1 - ramp(t, 3.0, 3.15)), lean=6 * kd, arm_a=(lerp(10, 66, kh), lerp(10, 16, kh)), arm_b=(8, 10),
                                                              head_tilt=3 + 4 * amp, bob=2 * amp)
    # --- Юсуф
    crouch_y = E(ramp(t, 0.45, 0.72)) * (1 - E(ramp(t, 0.78, 1.0)))
    wy = chars.lerp_pose(chars.idle(t, facing=1), chars.walk(chars.step_phase(yx - 640, 80.0), facing=1, speed=0.95),
                         clamp01(abs(yx - e_yu_xy(t + 0.05)[0]) / 2.5 * 8))
    py = wy.with_(crouch=0.6 * crouch_y, lean=wy.lean + 12 * crouch_y, arm_a=(wy.arm_a[0] + 20 * crouch_y, 10), shoulders=0.0)
    if t > 0.7 and t < 2.9:
        py = py.with_(item_a='bag:olive', item_a_rot=5 * math.sin(t * 6.3), arm_a=(py.arm_a[0] * 0.4 + 6, 14))
    if t >= 2.9:
        kp = E(ramp(t, 2.9, 3.2)) * (1 - E(ramp(t, 3.25, 3.5)))
        py = chars.idle(t, facing=1).with_(crouch=0.6 * kp, lean=10 * kp, arm_a=(14, 10), head_pitch=0.25 * E(ramp(t, 3.3, 3.6)), head_tilt=2)
        if t < 3.1:
            py = py.with_(item_a='bag:olive')
    c.back(YARD)
    with c.world():
        stone(c.cv, STONE_X1, STONE_Y, 0.0, STONE_S, 0.0)
        if t < 0.78:
            bag_on_ground(c.cv, 589, NB_Y - 4, 'terra', 0.95, rot=3)
        if t < 0.72:
            bag_on_ground(c.cv, 545, NB_Y - 10, 'olive', 0.95)
        if t >= 3.1:
            bag_on_ground(c.cv, GATE_X - 5, GATE_Y + 14, 'olive', 0.9 * ysc)
        if t >= 3.0:
            bag_on_ground(c.cv, GATE_X + 90, GATE_Y + 10, 'terra', 0.9)
        chars.NEIGHBOR.draw(c.cv, nx, ny, nsc, pn, t)
        chars.YUSUF.draw(c.cv, yx, yy, ysc, py, t)
    c.front(YARD)


def door_sfx(b):
    ev = [(t, 'step_stone', 0.85) for t in steps_times(lambda t: e_yu_xy(t)[0], 1.0, 2.8, 80.0)]
    ev += [(t, 'step_stone', 0.7) for t in steps_times(lambda t: e_nb_xy(t)[0], 0.0, 0.5, 82.0)]
    ev += [(0.72, 'rustle_bags', 0.8), (0.8, 'rustle_bags', 0.7), (3.1, 'sack_drop', 0.7), (3.0, 'rustle_bags', 0.6), (0.2, 'wind', 0.4, {'dur': 3.0})]
    return ev


# ====================================================================== БИТ 6: возвращается грустный, садится рядом с дедушкой
def f_x(t):
    return lerp(790, 332, E(ramp(t, 0.0, 2.35)))


def b_return(c):
    t = c.t
    amp = c.talk('yusuf')
    kS = E(ramp(t, 2.3, 2.85))
    x = f_x(t) if t < 2.3 else lerp(f_x(2.3), YU_G, kS)
    y = 1440
    hop = 0.0
    wk = chars.lerp_pose(chars.idle(t, facing=-1), chars.walk(chars.step_phase(f_x(t) - 790, 84.0), facing=-1, speed=0.8),
                         clamp01(abs(f_x(t + 0.05) - f_x(t)) / 2.5 * 8))
    sad = wk.with_(shoulders=0.85, head_pitch=0.75, lean=wk.lean + 3)
    sit = chars.sit_cross(facing=-1).with_(head_pitch=0.5 + 0.05 * math.sin(t * 2.0), shoulders=0.5, head_tilt=-2 + 3 * amp, arm_a=(14, 50), arm_b=(14, 50))
    yp = chars.lerp_pose(sad, sit, kS).with_(bob=hop)
    look = E(ramp(t, 1.9, 2.5))
    cat_x = lambda tt: max(CAT_G, f_x(tt) + 150)
    kc = clamp01(abs(cat_x(t + 0.05) - cat_x(t)) / 2.5 * 8)
    cat_p = chars.lerp_cat(chars.cat_sit(t, facing=-1, ears=0.3), chars.cat_walk(chars.step_phase(cat_x(t) - cat_x(0), 62.0), facing=-1), kc)
    cat_x = cat_x(t)
    c.back(YARD, 'heavy', 0.1 + 0.2 * ramp(t, 0.0, 1.0))
    with c.world():
        grandpa(c, t, pose=chars.sit_cross(facing=1).with_(item_a='beads', arm_a=(30, 52), head_turn=-0.2 * look + 0.4, head_pitch=0.1, head_tilt=2 * look))
        sets.draw_prop(c.cv, 'jar', JAR_X, STEP_LO, -4, 0.82)
        chars.CAT.draw(c.cv, cat_x, 1450, 0.95, cat_p, t)
        chars.YUSUF.draw(c.cv, x, y, 1.0, yp, t)
    c.front(YARD)


def return_sfx(b):
    ev = [(t, 'step_stone', 0.8) for t in steps_times(f_x, 0.0, 2.3, 84.0)]
    ev += [(2.45, 'hop', 0.6), (2.85, 'rustle_cloth', 0.5), (0.1, 'wind', 0.4, {'dur': 3.0}), (3.0, 'exhale', 0.4, {'dur': 0.7})]
    return ev


# ====================================================================== БИТ 7: Дедушка объясняет (хадис - серьёзно, без шуток)
def b_lesson(c):
    t = c.t
    lt = c.beat.line_t[0]
    tl = t - lt
    amp = c.talk('hasan')
    sp = (E(ramp(tl, -0.1, 0.4)) * (1 - E(ramp(tl, 1.5, 1.9))))                  # «разводит руками»
    p1 = E(ramp(tl, 1.5, 1.9)) * (1 - E(ramp(tl, 3.0, 3.3)))                    # показывает на камень
    p2 = E(ramp(tl, 3.0, 3.4)) * (1 - E(ramp(tl, 4.3, 4.7)))                    # показывает на дверь соседа
    fg = E(ramp(tl, 4.8, 5.3))                                                  # поднятый палец
    base = chars.sit_cross(facing=1).with_(head_tilt=1.5 + 3 * amp, bob=1.2 * amp, item_a='beads', arm_a=(30, 52), arm_b=(18, 40))
    if sp > 0.01:
        base = chars.lerp_pose(base, base.with_(item_a=None, arm_a=(66, 26), arm_b=(66, 26), head_tilt=3), sp)
    if p1 > 0.01:
        base = chars.lerp_pose(base, base.with_(item_a='finger', arm_a=(86, 0), arm_b=(18, 40), lean=3, head_turn=0.4), p1)
    if p2 > 0.01:
        base = chars.lerp_pose(base, base.with_(item_a='finger', arm_a=(118, 0), arm_b=(18, 40), lean=2, head_turn=0.5), p2)
    if fg > 0.01:
        base = chars.lerp_pose(base, chars.raise_finger(facing=1).with_(sit=1.0, head_tilt=2 + 3 * amp, bob=1.2 * amp, arm_a=(108, 78 + 6 * math.sin(tl * 2.2))), fg)
    aha = E(ramp(tl, 7.0, 7.5))
    yp = chars.sit_cross(facing=-1).with_(head_pitch=0.45 - 0.75 * aha, shoulders=0.5 * (1 - aha), arm_a=(14, 50), arm_b=(14, 50), head_tilt=-2 + 3 * aha)
    cat_p = chars.cat_sit(t, facing=-1, ears=0.3 - 0.9 * aha)
    c.back(YARD, 'calm', 0.18 * ramp(t, 0.0, 1.0) + 0.06)
    with c.world():
        chars.HASAN.draw(c.cv, GRAN_X, STEP_UP, GR_SC, base, t)
        sets.draw_prop(c.cv, 'jar', JAR_X, STEP_LO, -4, 0.82)
        stone(c.cv, STONE_X1, STONE_Y, 0.0, STONE_S, 0.0)
        chars.CAT.draw(c.cv, CAT_G, 1450, 0.95, cat_p, t)
        chars.YUSUF.draw(c.cv, YU_G, 1440, 1.0, yp, t)
    c.front(YARD)


def lesson_sfx(b):
    lt = b.line_t[0]
    return [(0.0, 'wind', 0.4, {'dur': 4.0}), (lt + 0.0, 'rustle_cloth', 0.35), (lt + 1.5, 'rustle_cloth', 0.35), (lt + 3.0, 'rustle_cloth', 0.35), (lt + 4.8, 'rustle_cloth', 0.35)]


# ====================================================================== БИТ 8: радость - «две садаки», искры, Финик тоже подпрыгивает
JUMPS = [(0.12, 0.78), (0.95, 1.6), (1.75, 2.3)]


def b_joy(c):
    t = c.t
    amp = c.talk('yusuf')
    kj = None
    for a, b in JUMPS:
        if a <= t < b:
            kj = (t - a) / (b - a)
    rise = E(ramp(t, 0.0, 0.12))
    if kj is None:
        yp = chars.idle(t, facing=1).with_(arm_a=(34 + 120 * ramp(t, 2.3, 2.5) * 0 + 10 * math.sin(t * 5), 20), arm_b=(34, 20), head_pitch=-0.3, bob=0.0)
        if t < 0.12:
            yp = chars.crouch(0.55 * (1 - rise) + 0.01, facing=1).with_(head_pitch=-0.2)
        elif t >= JUMPS[-1][1]:
            yp = chars.arms_up(facing=1).with_(arm_a=(120 + 12 * math.sin(t * 6), 10), arm_b=(120 - 12 * math.sin(t * 6), 10))
    else:
        yp = chars.jump(kj, facing=1)
        yp = yp.with_(bob=yp.bob * 0.78)
    cp = chars.cat_tail_wag(t, facing=-1, amp=30)
    for a, b in JUMPS:
        a2, b2 = a + 0.06, b + 0.04
        if a2 <= t < b2:
            h = math.sin(math.pi * (t - a2) / (b2 - a2))
            cp = CatPose(facing=-1, pitch=0.12 * h, bob=88 * h, sy=1 + 0.08 * h, sx=1 - 0.04 * h, paw=0.9 * h, ears=-0.6 * h, tail_ang=-70, tail_wag=20, tail_freq=2.0, head_pitch=-0.3 * h)
    gp = chars.sit_cross(facing=1).with_(arm_a=(66, 26), arm_b=(66, 26), head_tilt=3 + 3 * math.sin(t * 3.0), bob=1.0)
    c.back(YARD, 'warm', 0.5 * ramp(t, 0.0, 0.7))
    with c.world():
        chars.HASAN.draw(c.cv, GRAN_X, STEP_UP, GR_SC, gp, t)
        sets.draw_prop(c.cv, 'jar', JAR_X, STEP_LO, -4, 0.82)
        chars.CAT.draw(c.cv, 470, 1462, 1.0, cp, t)
        chars.YUSUF.draw(c.cv, 320, 1448, 1.08, yp, t)
        hx, hy = chars.YUSUF.anchor('head_top', 320, 1448, 1.08, yp, t)
        chars.icon(c.cv, 'sparks', hx, hy + 8, t, t0=0.15, size=1.25)
    c.front(YARD)


def joy_sfx(b):
    ev = [(0.12, 'shimmer', 0.9), (0.1, 'hop', 0.6), (0.9, 'hop', 0.5), (0.8, 'hop', 0.35), (1.65, 'thump', 0.35), (1.7, 'hop', 0.5), (0.35, 'meow_short', 0.9), (1.2, 'meow', 0.9)]
    return ev


# ====================================================================== сборка
def cam(*kf):
    return [(t, sets.Camera(x, y, z)) for t, x, y, z in kf]


BEATS = [
    pl.Beat('hook_jar', b_hook, window=2.0, lead=0.12, pause=0.12, lines=[_L['l01']],
            cam=cam((0.0, 560, 1250, 1.5), (2.96, 560, 1240, 1.3)),
            sfx=[(0.22 + 0.294 * i, 'knock', 0.8) for i in range(5)] + [(0.05, 'rustle_cloth', 0.5), (0.2, 'wind', 0.35, {'dur': 2.5})]),
    pl.Beat('step_sad', b_sit, window=4.0, lead=0.2, pause=0.1, lines=[_L['l02']], trans='slide',
            cam=cam((0.0, 330, 1170, 1.5), (5.2, 340, 1160, 1.36)),
            sfx=[(0.0, 'wind', 0.55, {'dur': 4.0}), (2.1, 'exhale', 0.45, {'dur': 0.9}), (3.2, 'wind', 0.45, {'dur': 2.5})]),
    pl.Beat('trip', b_trip, window=3.0, lead=1.3, pause=0.2, lines=[_L['l03']], trans='fade', trans_dur=0.4,
            cam=cam((0.0, 440, 1215, 1.15), (3.9, 540, 1225, 1.25)), sfx=trip_sfx),
    pl.Beat('roll_stone', b_roll, window=3.2, lead=0.0, pause=0.0, lines=[],
            cam=cam((0.0, 480, 1235, 1.2), (1.3, 570, 1240, 1.4), (2.4, 720, 1245, 1.4), (3.2, 770, 1250, 1.3)), sfx=roll_sfx),
    pl.Beat('door_bag', b_door, window=3.0, lead=0.7, pause=0.1, lines=[_L['l04']],
            cam=cam((0.0, 600, 1380, 1.12), (3.7, 760, 1340, 1.25)), sfx=door_sfx),
    pl.Beat('return_sit', b_return, window=3.0, lead=0.9, pause=0.15, lines=[_L['l05']], trans='hole', trans_dur=0.5,
            cam=cam((0.0, 600, 1290, 1.05), (3.8, 330, 1175, 1.5)), sfx=return_sfx),
    pl.Beat('hadith', b_lesson, window=3.0, lead=0.3, pause=0.25, lines=[_L['l06']],
            cam=cam((0.0, 320, 1170, 1.5), (1.7, 330, 1175, 1.55), (3.0, 540, 1290, 1.0), (4.6, 560, 1290, 1.06), (5.9, 310, 1175, 1.5), (8.4, 300, 1165, 1.62)),
            sfx=lesson_sfx),
    pl.Beat('joy', b_joy, window=2.5, lead=0.1, pause=0.3, lines=[_L['l07']], trans='slide',
            cam=cam((0.0, 270, 1140, 1.25), (3.3, 280, 1130, 1.18)), sfx=joy_sfx),
]

SHORT = pl.Short('s04_stone_on_road', 'Как объяснить ребёнку, что добро — это не только деньги', BEATS, out_dir=os.path.join(HERE, 'out'))

if __name__ == '__main__':
    sys.exit(pl.main(SHORT))
