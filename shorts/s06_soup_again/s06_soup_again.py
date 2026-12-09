# -*- coding: utf-8 -*-
"""ШОРТС №6 «Опять суп?»: благодарность людям и Аллаху. Запуск (из корня репозитория):
    python3 shorts/s06_soup_again/s06_soup_again.py --dry --still 1.0
    python3 shorts/s06_soup_again/s06_soup_again.py --preview --dry
    python3 shorts/s06_soup_again/s06_soup_again.py            # финал (озвучка из общего кэша)
"""
import math
import os
import sys

sys.path.insert(0, '/home/user/OpenChat')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from shorts.common import pipeline as pl, chars, sets, paper as pp
from shorts.common.paper import clamp01, lerp, ease_in_out as eio
import s06_soup_again_props as pr

ROOM = sets.ROOM

# ---------------------------------------------------------------- раскладка
TX, TY, TS = 565, 1540, 1.3            # стол: центр, пол, масштаб
TOP_Y = TY - 128 * TS                  # центр столешницы
YU_X, YU_Y, YU_S = 250, 1540, 1.3      # Юсуф сидит на полу у стола (смотрит вправо)
HA_X, HA_Y, HA_S = 915, 1530, 0.98     # место дедушки (сидит справа, смотрит влево)
CAT_X, CAT_Y, CAT_S = 700, 1635, 1.15  # Финик на переднем плане, его миска правее
CB_X = CAT_X + 130
PILLOW = (95, 1538)
BOWL_S = 1.5
BOWL_HW = 63 * BOWL_S                  # полуширина миски
BOWL_LAND = 555                        # куда мама ставит миску
BOWL_X = 635                           # где миска после «отодвинул»
BREAD_X = 470

# голос: стили (входят в хэш кэша озвучки - не менять после озвучки)
ST_SOUP = 'whining and grumpy, spoiled and disappointed, a short bratty complaint'
ST_PIZZA = 'pouting and demanding, whiny and stubborn, sulky'
ST_MOM = 'quietly hurt and a little sad, tired, soft, trailing off, not angry, from another room'
ST_Q = 'gentle and curious, asking a thoughtful question, calm'
ST_LIST = 'calm and thoughtful, naming one thing after another with small pauses, warm, a little faster'
ST_HADITH = 'serious, respectful and warm, measured natural speaking pace with ordinary expressive speech intonation, not monotone, not drawn out, no chanting, no humming'
ST_BISM = 'quiet, serious and reverent, calm and mature, soft, no childish playfulness'
ST_THX = 'sincere and warm, heartfelt, a little softer than usual, a bit shy'
ST_HAMD = 'quiet, serious and reverent, calm and grateful, soft, no excitement'


# ---------------------------------------------------------------- Юсуф тянется пальцем к миске: поза по нужной точке кончика
def _reach_pose(r, dx=0.0):
    lean = 1 + 14 * min(r, 1.4)
    sh = lerp(18, 106, min(r, 1.0)) + (lean - 1)         # лист компенсирует наклон корпуса: рука остаётся почти горизонтальной
    return chars.sit_cross().with_(arm_a=(sh, lerp(40, 2, min(r, 1.0))), item_a='finger', lean=lean)


def _tip_xy(r):
    p = _reach_pose(r)
    hx, hy = chars.YUSUF.anchor('hand_a', YU_X, YU_Y, YU_S, p, 0.0)
    ang = math.radians(p.arm_a[0] + p.arm_a[1] - p.lean)
    return hx + 34 * math.sin(ang), hy - 34 * math.cos(ang)


_RS = np.linspace(0.0, 1.4, 57)
_TIPX = np.maximum.accumulate(np.array([_tip_xy(r)[0] for r in _RS]) + _RS * 0.01)


def tip_of(r, dx=0.0):
    return float(np.interp(r, _RS, _TIPX)) + dx


def r_for_tip(x, dx=0.0):
    return float(np.interp(x - dx, _TIPX, _RS))


# ---------------------------------------------------------------- общие кусочки сцены
def put_bowl(cv, x, rot=0.0, sq=1.0, lift=0.0):
    cv.save()
    cv.translate(x, TOP_Y + 10 - lift)
    cv.scale(1 + (1 - sq) * 0.6, sq)
    sets.draw_prop(cv, 'soup', 0, 0, rot, BOWL_S)
    cv.restore()


def cat_bowl(cv):
    sets.draw_prop(cv, 'catbowl', CB_X, CAT_Y - 22, 0, 1.3)


def mood_mix(c, items):
    """items: [(mood, amount)] - только первый ненулевой применим в sets; выбираем наибольший вклад."""
    best = max(items, key=lambda a: a[1])
    return best if best[1] > 0.01 else (None, 0.0)


def hasan_sit_pose(t, amp=0.0, point=0.0):
    base = chars.sit_cross(facing=-1).with_(item_a='beads', arm_a=(26, 54), head_tilt=1.5 * math.sin(t * 0.8) + 2.5 * amp, bob=2 * amp)
    if point > 0:
        up = chars.sit_cross(facing=-1).with_(arm_a=(152, 4), item_a='finger', head_pitch=-0.45, head_tilt=-2, lean=-2)
        return chars.lerp_pose(base, up, point)
    return base


def hasan_x_walk(T0, t, dur, x0=1250, x1=950):
    """Дедушка входит справа в конце бита 3: путь по времени."""
    k = eio(clamp01((t - (dur - 1.1)) / 1.1))
    return lerp(x0, x1, k)


def cat_pose_turn(t, t_turn):
    k = clamp01((t - t_turn) / 0.4)
    a = chars.cat_sit(t, facing=1)
    b = chars.cat_ears_back(facing=-1)
    p = chars.lerp_cat(a, b, eio(k))
    return p.with_(facing=chars.turn(1, -1, k))


# ================================================================= БИТ 1: хук
def b_hook(c):
    t = c.t
    amp = c.talk('yusuf')
    c.back(ROOM)
    land_t = 0.40
    k = clamp01(t / land_t)
    sc_h = 1.25
    wd = 60 * sc_h * BOWL_S / 1.0 * 0.0 + 75.0                    # смещение запястья от центра миски (рука справа, перевёрнута)
    hx = BOWL_LAND + wd + 60 * (1 - pp.ease_out(k)) + 640 * pp.ease_in(clamp01((t - 0.62) / 0.45))
    hy = TOP_Y - 22 - (1 - pp.ease_out(k)) * 80
    rfn = lambda s: pp.keys(s, [(0.0, 0.0), (0.5, 0.0), (0.85, 1.0), (1.14, 1.4), (1.55, 1.0), (2.0, 0.15)])
    r = rfn(t)
    edge = BOWL_LAND - BOWL_HW + 6
    push = 0.0
    for i in range(0, 41):                                         # бегущий максимум: миску толкает кончик пальца
        s = t * i / 40.0
        push = max(push, tip_of(rfn(s)) - edge)
    glide = 30 * pp.ease_out(clamp01((t - 1.12) / 0.55))
    bowl_x = BOWL_LAND + max(0.0, push) + glide
    ypose = _reach_pose(r).with_(head_tilt=3 * amp - 3 * min(r, 1), head_pitch=0.12 + 0.2 * amp, bob=2 * amp)
    if r < 0.12:
        ypose = ypose.with_(item_a=None, arm_a=(18, 40))
    with c.world():
        pr.draw_pillows(c.cv, *PILLOW, 1.4)
        ROOM.table(c.cv, TX, TY, TS)
        if t >= land_t:
            sq = 1 - 0.10 * pp.damped(t - land_t, 1.0, 9.0, 7.0)
            chars.mom_hand(c.cv, hx, hy, rot=-2, scale=sc_h, kind='open', t=t, flip=True)
            put_bowl(c.cv, bowl_x, -2.5 * math.sin(clamp01((t - 0.9) / 0.6) * math.pi), sq)
            pr.steam_wisps(c.cv, bowl_x, TOP_Y - 70, t, t0=land_t + 0.05, s=1.5)
        else:
            chars.mom_hand(c.cv, hx, hy, rot=-2, scale=sc_h, kind='open', t=t, flip=True)
            sets.draw_prop(c.cv, 'soup', hx - wd, hy + 12, 0, BOWL_S)
        chars.YUSUF.draw(c.cv, YU_X, YU_Y, YU_S, ypose, t)
    c.front(ROOM)


# ================================================================= БИТ 2: «Хочу пиццу!»
def b_pizza(c):
    t = c.t
    amp = c.talk('yusuf')
    kl = eio(clamp01(t / 0.5))
    mood, am = 'anger', 0.34 * eio(clamp01(t / 0.7))
    c.back(ROOM, mood, am)
    yp = chars.cross_arms().with_(sit=1.0, lean=lerp(4, -10, kl), head_tilt=lerp(0, -7, kl) + 3 * amp, head_turn=-0.9 * kl,
                                  head_pitch=lerp(0.1, -0.25, kl), bob=3 * amp)
    t_turn = c.beat.line_end[0] + 0.2
    with c.world():
        pr.draw_pillows(c.cv, *PILLOW, 1.4)
        ROOM.table(c.cv, TX, TY, TS)
        put_bowl(c.cv, BOWL_X)
        pr.steam_wisps(c.cv, BOWL_X, TOP_Y - 70, t, s=1.5, a=0.6)
        chars.YUSUF.draw(c.cv, YU_X, YU_Y, YU_S, yp, t)
        hx, hy = chars.YUSUF.anchor('head_top', YU_X, YU_Y, YU_S, yp, t)
        chars.icon(c.cv, 'steam', hx, hy - 10, t, t0=0.35, size=0.85)
        cat_bowl(c.cv)
        chars.CAT.draw(c.cv, CAT_X, CAT_Y, CAT_S, cat_pose_turn(t, t_turn), t)
    c.front(ROOM)


# ================================================================= БИТ 3: мама ставит хлеб
def b_bread(c):
    t, dur = c.t, c.dur
    lt, le = c.beat.line_t[0], c.beat.line_end[0]
    # настроение: красное быстро уходит, на мамином голосе фон темнеет (тяжесть на сердце)
    if t < 0.4:
        mood, am = 'anger', 0.34 * (1 - t / 0.4)
    else:
        mood, am = 'heavy', 0.46 * eio(clamp01((t - 0.4) / max(le - 0.4, 0.5)))
    c.back(ROOM, mood, am)
    sc_h = 1.25
    # рука: с хлебом сверху справа - кладёт - медленно отъезжает вправо, ссутулившись - уходит за кадр (за миской: мама стоит дальше)
    t_put = 0.75
    kin = clamp01(t / t_put)
    kdr = eio(clamp01((t - t_put) / max(le - t_put, 0.5)))
    kout = eio(clamp01((t - (le + 0.05)) / 1.2))
    wx = BREAD_X + 75 + 560 * (1 - pp.ease_out(kin)) + 130 * kdr + 650 * kout
    wy = TOP_Y - 26 - (1 - pp.ease_out(kin)) * 120 + 10 * kdr + 30 * kout
    rot = -2 - 7 * eio(clamp01((t - lt) / 1.0)) + 7 * kout
    # Юсуф: руки скрещены, отвернулся; после маминых слов плечи опускаются
    sl = eio(clamp01((t - le + 0.3) / 0.8))
    yp = chars.cross_arms().with_(sit=1.0, lean=-10 + 5 * sl, head_tilt=-7 + 10 * sl, head_turn=-0.9 + 0.5 * sl, head_pitch=-0.25 + 0.75 * sl,
                                  shoulders=0.9 * sl, bob=0)
    with c.world():
        pr.draw_pillows(c.cv, *PILLOW, 1.4)
        ROOM.table(c.cv, TX, TY, TS)
        chars.mom_hand(c.cv, wx, wy, rot=rot, scale=sc_h, kind='open', t=t * 0.6, flip=True)
        put_bowl(c.cv, BOWL_X)
        pr.steam_wisps(c.cv, BOWL_X, TOP_Y - 70, t, s=1.5, a=0.5)
        if t >= t_put:
            sq = 1 - 0.07 * pp.damped(t - t_put, 1.0, 9.0, 7.0)
            c.cv.save()
            c.cv.translate(BREAD_X, TOP_Y + 14)
            c.cv.scale(1 + (1 - sq) * 0.5, sq)
            sets.draw_prop(c.cv, 'bread', 0, 0, 0, 1.5)
            c.cv.restore()
        else:
            sets.draw_prop(c.cv, 'bread', wx - 75, wy + 14, 0, 1.5)
        chars.YUSUF.draw(c.cv, YU_X, YU_Y, YU_S, yp, t)
        hx, hy = chars.YUSUF.anchor('head_top', YU_X, YU_Y, YU_S, yp, t)
        chars.icon(c.cv, 'sweat', hx, hy - 4, t, t0=le + 0.15, size=0.9)
        cat_bowl(c.cv)
        chars.CAT.draw(c.cv, CAT_X, CAT_Y, CAT_S, chars.cat_ears_back(facing=-1), t)
    c.front(ROOM)


# ================================================================= БИТ 4: дедушка садится, показывает на окно
HA_X0 = 1170           # откуда дедушка входит


def b_window(c):
    t = c.t
    lt, le = c.beat.line_t[0], c.beat.line_end[0]
    amp = c.talk('hasan')
    T_WALK, T_SIT = 0.65, 0.55
    k_w = clamp01(t / T_WALK)
    hx = lerp(HA_X0, HA_X, eio(k_w))
    ks = eio(clamp01((t - T_WALK) / T_SIT))
    if t < T_WALK:
        hp = chars.walk(chars.step_phase(HA_X0 - hx, 85.0) + 0.3, facing=-1).with_(item_a='beads', arm_a=(20, 50))
    else:
        stand = chars.idle(t, facing=-1).with_(item_a='beads', arm_a=(26, 54))
        hp = chars.lerp_pose(stand, hasan_sit_pose(t, amp), ks)
        if ks >= 1.0:
            kp = eio(clamp01((t - lt - 0.1) / 0.5))
            hp = hasan_sit_pose(t, amp, point=kp)
    am = 0.46 * (1 - eio(clamp01((t - 0.2) / 2.0)))
    c.back(ROOM, 'heavy', am)
    yp = chars.cross_arms().with_(sit=1.0, lean=-5, head_tilt=3, head_turn=0.2, head_pitch=0.55, shoulders=0.9 - 0.3 * eio(clamp01((t - lt) / 1.5)))
    with c.world():
        pr.draw_pillows(c.cv, *PILLOW, 1.4)
        ROOM.table(c.cv, TX, TY, TS)
        put_bowl(c.cv, BOWL_X)
        pr.steam_wisps(c.cv, BOWL_X, TOP_Y - 70, t, s=1.5, a=0.5)
        sets.draw_prop(c.cv, 'bread', BREAD_X, TOP_Y + 14, 0, 1.5)
        chars.YUSUF.draw(c.cv, YU_X, YU_Y, YU_S, yp, t)
        yx, yy = chars.YUSUF.anchor('head_top', YU_X, YU_Y, YU_S, yp, t)
        chars.icon(c.cv, 'question', yx, yy - 4, t, t0=lt + 0.45, size=0.95)
        chars.HASAN.draw(c.cv, hx, HA_Y, HA_S, hp, t)
        cat_bowl(c.cv)
        chars.CAT.draw(c.cv, CAT_X, CAT_Y, CAT_S, chars.cat_ears_back(facing=-1), t)
    c.front(ROOM)


def cam_window(t):
    # камера стоит, пока дедушка садится, потом плывёт к окну
    k = eio(clamp01((t - 1.75) / 3.4))
    return sets.Camera(lerp(540, 600, k), lerp(1235, 860, k), lerp(1.0, 1.2, k))


# ================================================================= БИТ 5: цепочка в круглых рамках
CH = [(310, 660), (770, 885), (310, 1110), (770, 1335)]
CH_SCENES = [pr.scene_rain, pr.scene_farmer, pr.scene_truck, pr.scene_cut]
CH_T = [0.05, 2.3, 3.55, 4.85]            # секунды от начала реплики (по паузам в WAV)


def b_chain(c):
    t = c.t
    lt = c.beat.line_t[0]
    pr.chain_layer().draw(c.cv, c.cam)
    with c.world():
        for i in range(1, 4):                     # пунктирные стрелки между рамками
            k = clamp01((t - lt - CH_T[i] + 0.1) / 0.5)
            if k <= 0:
                continue
            (x0, y0), (x1, y1) = CH[i - 1], CH[i]
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            c.cv.drawPath(pp.smooth_curve([(x0 + (x1 - x0) * 0.42, y0 + (y1 - y0) * 0.42), (mx + 30, my - 8), (x0 + (x1 - x0) * 0.58, y0 + (y1 - y0) * 0.58)]),
                          _dash(k))
        for i, (x, y) in enumerate(CH):
            ti = t - lt - CH_T[i]
            pr.frame(c.cv, x, y, ti / 0.5, CH_SCENES[i], max(ti, 0.0) + 0.0, tilt=(-2.0, 2.0, -1.5, 1.5)[i], size=0.98)


def _dash(k):
    import skia
    p = pp.P('terra2', 0.8 * k, w=6)
    p.setPathEffect(skia.DashPathEffect.Make([12, 14], 0))
    return p


def cam_chain(t):
    # сначала камера крупно на первой рамке (дождь), затем отъезжает, пока появляются остальные кадры цепочки
    k = eio(clamp01((t - 1.75) / 1.25))
    return sets.Camera(lerp(310, 540, k), lerp(675, 972, k), lerp(1.5, 1.03, k))


# ================================================================= БИТ 6: «Кто не благодарит людей...» - лампочка
def b_realize(c):
    t = c.t
    lt, le = c.beat.line_t[0], c.beat.line_end[0]
    amp = c.talk('hasan')
    t_bulb = lt + 2.6
    if t < t_bulb:
        mood, am = 'heavy', 0.3 * (1 - eio(clamp01(t / (t_bulb + 0.01))))
    else:
        mood, am = 'calm', 0.5 * eio(clamp01((t - t_bulb) / 0.9))
    c.back(ROOM, mood, am)
    kd = eio(clamp01((t - 0.1) / 1.5))
    yp = chars.lerp_pose(chars.cross_arms().with_(sit=1.0, lean=-5, shoulders=0.5, head_pitch=0.5),
                         chars.sit_cross().with_(arm_a=(8, 14), arm_b=(8, 14), lean=2, head_pitch=0.3, shoulders=0.15), kd)
    yp = yp.with_(head_pitch=yp.head_pitch + 0.25 * eio(clamp01((t - t_bulb) / 0.8)) * 0)
    with c.world():
        pr.draw_pillows(c.cv, *PILLOW, 1.4)
        ROOM.table(c.cv, TX, TY, TS)
        put_bowl(c.cv, BOWL_X)
        pr.steam_wisps(c.cv, BOWL_X, TOP_Y - 70, t, s=1.5, a=0.5)
        sets.draw_prop(c.cv, 'bread', BREAD_X, TOP_Y + 14, 0, 1.5)
        chars.YUSUF.draw(c.cv, YU_X, YU_Y, YU_S, yp, t)
        yx, yy = chars.YUSUF.anchor('head_top', YU_X, YU_Y, YU_S, yp, t)
        chars.icon(c.cv, 'bulb', yx, yy - 6, t, t0=t_bulb, size=1.05)
        chars.HASAN.draw(c.cv, HA_X, HA_Y, HA_S, hasan_sit_pose(t, amp), t)
        cat_bowl(c.cv)
        chars.CAT.draw(c.cv, CAT_X, CAT_Y, CAT_S, chars.cat_ears_back(facing=-1), t)
    c.front(ROOM)


# ================================================================= БИТ 7: «Бисмиллях. Спасибо, мама! Альхамдулиллях.»
def b_thanks(c):
    t = c.t
    lt = c.beat.line_t
    le = c.beat.line_end
    # настроение: голубой покой -> тёплый, когда Юсуф благодарит маму
    kw = eio(clamp01((t - lt[1]) / 1.0))
    if kw > 0.01:
        mood, am = 'warm', 0.32 * kw
    else:
        mood, am = 'calm', 0.5 * (1 - eio(clamp01(t / 0.8)) * 0.2)
    c.back(ROOM, mood, am)
    dxs = 40 * eio(clamp01((t - 0.0) / 0.55))                         # Юсуф придвигается к столу
    # миска: придвигает к себе
    kb = eio(clamp01((t - 0.35) / 0.55))
    bowl_x = lerp(BOWL_X, 508, kb)
    pull = kb < 1.0
    if t < 0.95:
        r = r_for_tip(bowl_x - BOWL_HW + 10, dxs) if t > 0.2 else r_for_tip(BOWL_X - BOWL_HW + 10, dxs) * eio(clamp01(t / 0.2))
        yp = _reach_pose(r).with_(head_pitch=0.2)
    else:
        kf = eio(clamp01((t - 0.9) / 0.35))
        base = chars.lerp_pose(_reach_pose(r_for_tip(bowl_x - BOWL_HW + 10, dxs)), chars.hands_folded().with_(sit=1.0), kf)
        yp = base
    # руки сложены, голова склонена (серьёзно, без движений); на «Спасибо» чуть поворачивается к маминой руке
    fold = chars.hands_folded().with_(sit=1.0, lean=2)
    if t >= 0.95:
        kt = eio(clamp01((t - lt[1] + 0.1) / 0.35)) * (1 - eio(clamp01((t - le[1] - 0.05) / 0.4)))
        bow1 = eio(clamp01((t - lt[0]) / 0.3)) * (1 - eio(clamp01((t - le[0] - 0.1) / 0.3)))
        bow3 = eio(clamp01((t - lt[2]) / 0.3))
        yp = chars.lerp_pose(base if t < 1.3 else fold, fold, 1.0).with_(
            head_pitch=0.35 + 0.3 * bow1 + 0.3 * bow3 - 0.45 * kt, head_turn=0.6 * kt, head_tilt=4 * kt, lean=2 + 3 * kt)
    # мамина рука со ложкой
    sc_h = 1.25
    t_in = lt[1] - 0.95
    kin = eio(clamp01((t - t_in) / 0.8))
    kset = eio(clamp01((t - lt[1] - 0.1) / 0.6))
    wob = 0.0
    wx = lerp(bowl_x + 260 + 560, bowl_x + 150, kin) + 28 * eio(clamp01((t - le[1]) / 0.8))
    wy = lerp(TOP_Y - 120, TOP_Y - 56, kin) - 40 * eio(clamp01((t - le[1]) / 0.8))
    mrot = -8 + 10 * math.sin(max(t - le[1], 0) * 7.0) * (1 - clamp01((t - le[1] - 1.0) / 0.6)) * (1 if t > le[1] else 0)
    kc = eio(clamp01((t - 0.9) / 0.6))                           # кот поворачивается к миске и ест
    eat = chars.cat_walk(0.0, facing=1).with_(lift_fb=0, lift_ha=0, fa=0, fb=0, ha=0, hb=0, head_pitch=0.8 + 0.2 * math.sin(t * 10),
                                                  tail_ang=-62, tail_wag=12, tail_freq=1.6, ears=-0.2, bob=0)
    cat_p = chars.lerp_cat(chars.cat_ears_back(facing=-1), eat, kc).with_(facing=chars.turn(-1, 1, kc))
    with c.world():
        pr.draw_pillows(c.cv, *PILLOW, 1.4)
        ROOM.table(c.cv, TX, TY, TS)
        if t >= t_in - 0.05:
            chars.mom_hand(c.cv, wx, wy, rot=mrot, scale=sc_h, kind='open', t=t, flip=True)
        put_bowl(c.cv, bowl_x)
        pr.steam_wisps(c.cv, bowl_x, TOP_Y - 70, t, s=1.5, a=0.5)
        sets.draw_prop(c.cv, 'bread', BREAD_X - 10, TOP_Y + 14, 0, 1.5)
        if t >= t_in - 0.05:
            ang = lerp(-90, -140, kset)
            sets.draw_prop(c.cv, 'spoon', lerp(wx - 75, bowl_x + 12, kset), lerp(wy + 20, TOP_Y - 22, kset), ang, 1.3)
        chars.YUSUF.draw(c.cv, YU_X + dxs, YU_Y, YU_S, yp, t)
        yx, yy = chars.YUSUF.anchor('head_top', YU_X + dxs, YU_Y, YU_S, yp, t)
        chars.icon(c.cv, 'sparks', yx, yy - 6, t, t0=lt[1] + 0.35, t1=le[1] + 0.9, size=0.9)
        chars.HASAN.draw(c.cv, HA_X, HA_Y, HA_S, hasan_sit_pose(t, 0.0), t)
        cat_bowl(c.cv)
        chars.CAT.draw(c.cv, CAT_X, CAT_Y, CAT_S, cat_p, t)
    c.front(ROOM)


def sfx_thanks(b):
    lt, le = b.line_t, b.line_end
    # на «Бисмиллях» и «Альхамдулиллях» звуков нет: только голос; мурчание кота - во время «Спасибо, мама!»
    return [(0.12, 'rustle_cloth', 0.45), (0.78, 'dish', 0.5), (lt[1] - 0.55, 'rustle_cloth', 0.35), (lt[1] + 0.45, 'spoon', 0.45),
            (lt[1] - 0.05, 'purr', 0.45, {'dur': max(0.8, lt[2] - lt[1] - 0.15)})]


def sfx_chain(b):
    lt = b.line_t[0]
    return [(lt + 0.1, 'rain', 0.55)] + [(lt + CH_T[1] + 0.35 + 0.55 * i, 'step_sand', 0.45) for i in range(3)] + \
           [(lt + CH_T[2] + 0.1, 'rustle_bags', 0.35), (lt + CH_T[3] + 0.3, 'knife_board', 0.6), (lt + CH_T[3] + 1.5, 'knife_board', 0.6)]


def sfx_bread(b):
    return [(0.3, 'rustle_cloth', 0.4), (0.74, 'thump', 0.45)]


def sfx_window(b):
    return [(t, 'step_carpet', 0.6) for t in chars.footfalls(HA_X0, HA_X, 0.0, 0.65, 85)] + [(0.78, 'rustle_cloth', 0.5)]


BEATS = [
    pl.Beat('hook', b_hook, window=2.0, lead=0.5, pause=0.2, lines=[pl.Line('yusuf', 'Опять суп?!', ST_SOUP)],
            cam=[(0.0, sets.Camera(432, 1262, 1.78)), (2.0, sets.Camera(440, 1255, 1.66))],
            sfx=[(0.12, 'rustle_cloth', 0.4), (0.40, 'dish', 0.95), (0.9, 'knock', 0.4)]),
    pl.Beat('pizza', b_pizza, window=3.0, lead=0.35, pause=1.35, lines=[pl.Line('yusuf', 'Хочу пиццу!', ST_PIZZA)],
            cam=[(0.0, sets.Camera(500, 1360, 1.4)), (3.4, sets.Camera(520, 1360, 1.3))],
            sfx=lambda b: [(0.1, 'rustle_cloth', 0.5), (b.line_end[0] + 0.35, 'meow_grumpy', 0.9)]),
    pl.Beat('bread', b_bread, window=3.5, lead=0.9, pause=1.0, lines=[pl.Line('mom', 'Я варила его всё утро...', ST_MOM)],
            cam=[(0.0, sets.Camera(545, 1340, 1.32)), (4.2, sets.Camera(565, 1340, 1.24))], sfx=sfx_bread),
    pl.Beat('window', b_window, window=4.0, lead=1.2, pause=0.6, lines=[pl.Line('hasan', 'Юсуф, а откуда этот суп?', ST_Q)],
            cam=cam_window, sfx=sfx_window),
    pl.Beat('chain', b_chain, window=6.0, lead=0.35, pause=0.35, trans='hole', trans_dur=0.5,
            lines=[pl.Line('hasan', 'Аллах послал дождь, люди вырастили овощи, мама потратила своё утро.', ST_LIST)],
            cam=cam_chain, sfx=sfx_chain),
    pl.Beat('realize', b_realize, window=4.0, lead=0.55, pause=0.3, trans='slide', trans_dur=0.5,
            lines=[pl.Line('hasan', 'Кто не благодарит людей, тот не благодарит Аллаха.', ST_HADITH)],
            cam=[(0.0, sets.Camera(580, 1330, 1.1)), (7.0, sets.Camera(610, 1335, 1.22))],
            sfx=lambda b: [(b.line_t[0] + 2.6, 'shimmer', 0.8)]),
    pl.Beat('thanks', b_thanks, window=4.5, lead=1.0, pause=0.6, trans='cut',
            lines=[pl.Line('yusuf', 'Бисмиллях.', ST_BISM), pl.Line('yusuf', 'Спасибо, мама!', ST_THX), pl.Line('yusuf', 'Альхамдулиллях.', ST_HAMD)],
            cam=[(0.0, sets.Camera(585, 1335, 1.18)), (6.0, sets.Camera(590, 1340, 1.1))], sfx=sfx_thanks),
]

SHORT = pl.Short('s06_soup_again', 'Если ребёнок капризничает за столом — покажите ему это', BEATS, out_dir=os.path.join(HERE, 'out'))

if __name__ == '__main__':
    sys.exit(pl.main(SHORT))
