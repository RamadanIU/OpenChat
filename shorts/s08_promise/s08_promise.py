# -*- coding: utf-8 -*-
"""ШОРТС №8 «Обещание» (урок: держать слово). Сценарий 8 из shorts/_source/scenarios_9x16.md.
Запуск (из корня репозитория):
    python3 shorts/s08_promise/s08_promise.py --still 3.0            # кадр (реплики берутся из кэша озвучки)
    python3 shorts/s08_promise/s08_promise.py --preview              # черновик 540x960
    python3 shorts/s08_promise/s08_promise.py                        # финал 1080x1920
Ключ озвучки: export GOOGLE_ENV_FILE=... (реплики уже в кэше; см. lines.json).
"""
import json
import math
import os
import sys

import skia

sys.path.insert(0, '/home/user/OpenChat')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shorts.common import pipeline as pl, chars, sets, paper as pp
from shorts.common.paper import clamp01, lerp
import s08_promise_props as pr

DOOR, ROOM = pr.DOOR, sets.ROOM
YUSUF, MARYAM, HASAN, CAT = chars.YUSUF, chars.MARYAM, chars.HASAN, chars.CAT
Cam = sets.Camera

PLAQUE = 'Ваш ребёнок держит обещания? Покажите ему эту историю'

# ---- реплики: текст и стиль берутся из lines.json (тот же файл ушёл в очередь озвучки, хэш кэша совпадает)
_LJ = json.load(open(os.path.join(HERE, 'lines.json'), encoding='utf-8'))
LN = {d['id']: pl.Line(d['char'], d['text'], d.get('style', '')) for d in _LJ}

# ---- геометрия мира
YX, YG = 735, 1480            # Юсуф в дверях
MX0, MG = 637, 1500           # Марьям держит его за подол
CAT_X = 995                   # кот сидит у правого косяка
BL_X, BL_Y = 310, 1522        # скатёрка с чайным набором
M_SEAT, Y_SEAT, CAT_SEAT = 430, 600, 150
BALL_S = 1.5
FRIEND_X = (800, 858, 912)


# ====================================================================== общие мелочи
def keys(t, kf, ease=pp.ease_in_out):
    return pp.keys(t, kf, ease)


def ball_at(cv, x, y, rot=0.0, s=BALL_S, name='ball'):
    """Мяч с центром в (x, y)."""
    sets.draw_prop(cv, name, x, y + 28 * s, rot, s)


def steam(cv, x, y, t, t0=0.0, size=1.0):
    """Парок над чашкой: три мягких бумажных облачка поднимаются и тают."""
    if t < t0:
        return
    sp = chars.icon_sprite('steam')
    k = t - t0
    for j in range(3):
        u = (k * 0.7 + j / 3.0) % 1.0
        a = math.sin(u * math.pi) * 0.85 * clamp01(k / 0.4)
        sp.draw(cv, x + 7 * math.sin(u * 6 + j * 2), y - 8 - 66 * u, 0, size * (0.22 + 0.26 * u), size * (0.22 + 0.26 * u), alpha=a, shadow=0.0)


def pose_ball_hand(rig, x, y, sc, pose, t):
    return rig.anchor('hand_a', x, y, sc, pose, t)


# ---- Марьям держится за подол: её рука всегда на краю камиса Юсуфа
def hold_x(ypose, mpose, t, yx=YX):
    hem_x = yx - 56 + 1.0 * ypose.lean
    hx = MARYAM.anchor('hand_a', 0, MG, 1.0, mpose, t)[0]
    return hem_x - hx + 8


def maryam_hold_pose(t, grip=1.0, head=0.35, tug=0.0):
    return chars.Pose(facing=1, lean=-6 - 3 * tug, arm_a=(lerp(6, 55, grip), lerp(8, 2, grip)), arm_b=(8, 10),
                      head_pitch=head, shoulders=0.25 * grip, head_tilt=-3 + 2 * tug)


def yusuf_door_pose(t, facing=1, tug=0.0, lean=7.0, guilt=0.0, ball=True):
    return chars.Pose(facing=facing, lean=lean + 2.5 * tug, bob=2.0 * max(0.0, tug), arm_a=(24, 58) if ball else (6, 8), arm_b=(4, 6),
                      head_pitch=-0.10 + 0.6 * guilt, head_tilt=-2, shoulders=0.5 * guilt,
                      leg_a=-6 * tug, leg_b=6 * tug)


def draw_yusuf(cv, x, g, pose, t, ball=True, alpha=1.0):
    anc = YUSUF.draw(cv, x, g, 1.0, pose, t, alpha=alpha)
    if ball:
        hx, hy = anc['hand_a']
        ball_at(cv, hx + 6 * pose.facing, hy + 6, rot=0)
    return anc


def draw_cat_door(cv, t, look=0.0, facing=-1, ears=0.0, scale=0.95, y=1480):
    p = chars.cat_look(look, t, facing=facing).with_(ears=ears)
    return CAT.draw(cv, CAT_X, y, scale, p, t)


def blanket_and_tea(cv, t, cups=True, teapot=True):
    pr.blanket(cv, BL_X, BL_Y)
    pr.tea_set(cv, BL_X, BL_Y - 4, 1.0, cups=1, teapot=teapot)


def blanket_front(cv):
    """Передний край скатёрки поверх сидящих: скрывает срез подола по линии сиденья."""
    cv.save()
    cv.clipRect(skia.Rect(-200, BL_Y - 1.0, 1400, 2200))
    pr.blanket(cv, BL_X, BL_Y)
    cv.restore()


def door_outside(c, friends=True, hop=0.0, wave=1.0, leave=0.0, ball=True, ball_t0=0.0, ball_amp=1.0):
    """Динамика двора в проёме: друзья выглядывают из-за глиняной стены, мяч подпрыгивает над стеной."""
    def fn(cv, t):
        if friends and leave < 0.999:
            a1, a2 = c.talk('friend1'), c.talk('friend2')
            for i, rig in enumerate(chars.FRIENDS):
                amp = a1 if i == 0 else a2
                h = max(0.0, math.sin(t * 5.2 + i * 1.9)) * (8 + 18 * hop) + 36 * amp
                w = 1.0 if wave > 0 else 0.0
                pose = chars.Pose(facing=-1, bob=h, arm_a=(lerp(14, 150 + 16 * math.sin(t * 7 + i), w), 20), arm_b=(lerp(14, 30, w), 20),
                                  head_tilt=3 * math.sin(t * 3 + i) - 4 * leave, breath=0)
                rig.draw(cv, FRIEND_X[i], pr.DOOR_BASE + 150 * pp.ease_in_out(leave), 0.74 + 0.03 * i, pose, t, floor_shadow=False)
        if ball:
            P_ = 0.62
            ph = ((t - ball_t0) % P_) / P_
            y = 1390 - 400 * ball_amp * abs(math.sin(math.pi * ph))
            ball_at(cv, 862, y, rot=(t - ball_t0) * 140, s=1.25, name='ball_f')
    return fn


def ball_bounce_sfx(t0, t1, gain=0.5, period=0.62, offset=0.0):
    """Моменты касания мяча о землю (за стеной): тот же период, что и в door_outside."""
    out, k = [], 0
    while t0 + offset + k * period < t1:
        out.append((t0 + offset + k * period, 'ball_bounce', gain))
        k += 1
    return out


# ====================================================================== БИТ 1: хук 0-2 с
def b_hook(c):
    t = c.t
    tug = math.sin(t * 7.5)
    yp = yusuf_door_pose(t, tug=tug, lean=11.0).with_(leg_a=-12 * max(0.0, tug), leg_b=10 * max(0.0, -tug))
    mp = maryam_hold_pose(t, 1.0, 0.3, tug).with_(lean=-11 - 6 * tug)
    mp = mp.with_(bob=0.0)
    c.back(DOOR, outside=door_outside(c, friends=False, ball=False))
    with c.world():
        blanket_and_tea(c.cv, t)
        draw_cat_door(c.cv, t, look=0.8, ears=0.0)
        draw_yusuf(c.cv, YX + 7 * tug, YG, yp, t)
        mx = hold_x(yp, mp, t, YX + 7 * tug)
        manc = MARYAM.draw(c.cv, mx, MG, 1.0, mp.with_(bob=0), t)
        hx, hy = YUSUF.anchor('head_top', YX, YG, 1.0, yp, t)
        mhx, mhy = MARYAM.anchor('head_top', mx, MG, 1.0, mp, t)
        chars.icon(c.cv, 'exclaim', mhx + 44, mhy - 10, t, t0=0.10, size=1.3)
    c.front(DOOR)


# ====================================================================== БИТ 2: воспоминание об утре (круглая рамка)
def _memory_inner(c):
    t = c.t
    amp = c.talk('yusuf')
    end = c.beat.line_end[0]

    def fn(cv):
        cv.save()
        cv.translate(540, 990)
        cv.scale(0.86, 0.86)
        cv.translate(-540, -960)
        cam = Cam(538, 1285, 1.12 + 0.10 * clamp01(t / 4.0), t=t)
        ROOM.draw_back(cv, t, cam, 'warm', 0.45)
        cam.apply(cv, 1.0)
        yp = chars.hand_on_chest(facing=1).with_(bob=2 * amp, head_tilt=3 * amp + 2, lean=2)
        yanc = YUSUF.draw(cv, 385, 1480, 1.0, yp, t)
        mp = chars.idle(t, facing=-1).with_(head_pitch=-0.08, head_tilt=3, arm_a=(10, 20), arm_b=(6, 10))
        MARYAM.draw(cv, 690, 1500, 1.0, mp, t)
        hx, hy = YUSUF.anchor('chest', 385, 1480, 1.0, yp, t)
        chars.icon(cv, 'sparks', hx, hy + 20, t, t0=end - 0.45, size=1.0)
        cv.restore()
    return fn


def b_memory(c):
    t = c.t
    # фон: та же дверь, чуть приглушена; Юсуф и Марьям в позе конца хука
    yp = yusuf_door_pose(t, tug=0.0)
    mp = maryam_hold_pose(t, 1.0, 0.3, 0.0)
    c.back(DOOR, outside=door_outside(c, friends=False, ball=False))
    with c.world():
        blanket_and_tea(c.cv, t)
        draw_cat_door(c.cv, t, look=0.8)
        draw_yusuf(c.cv, YX, YG, yp, t)
        MARYAM.draw(c.cv, hold_x(yp, mp, t), MG, 1.0, mp, t)
    c.front(DOOR)
    k = pp.ease_out_back(clamp01((t - 0.05) / 0.5))
    c.cv.drawPaint(pp.P('#3C3552', 0.30 * clamp01(t / 0.4)))
    pr.draw_round_frame(c.cv, 540, 990, 330, _memory_inner(c), k)


# ====================================================================== БИТ 3: снова дверь, друзья за стеной
def b_friends(c):
    t = c.t
    a1 = c.talk('friend1') + c.talk('friend2')
    tug = 0.4 * math.sin(t * 7)
    face = keys(t, [(0, 1), (0.6, 1)])
    yp = yusuf_door_pose(t, tug=tug, lean=9 + 4 * clamp01(a1)).with_(head_pitch=-0.3 + 0.0, bob=3 * clamp01(a1))
    mp = maryam_hold_pose(t, 1.0, 0.45, tug)
    c.back(DOOR, outside=door_outside(c, friends=True, hop=1.0, ball_t0=0.0))
    with c.world():
        blanket_and_tea(c.cv, t)
        draw_cat_door(c.cv, t, look=1.0 * math.sin(t * 2), ears=0.0)
        yanc = draw_yusuf(c.cv, YX, YG, yp, t)
        MARYAM.draw(c.cv, hold_x(yp, mp, t), MG, 1.0, mp, t)
        hx, hy = YUSUF.anchor('head_top', YX, YG, 1.0, yp, t)
        chars.icon(c.cv, 'exclaim', hx + 26, hy - 6, t, t0=c.beat.line_t[0] + 0.1, size=0.95)
    c.front(DOOR)


# ====================================================================== БИТ 4: Юсуф мечется между дверью и Марьям
def b_dilemma(c):
    t = c.t
    flips = [(0.0, 1), (0.55, 1), (0.85, -1), (1.55, -1), (1.85, 1), (2.55, 1), (2.85, -1), (3.6, -1), (3.9, -1)]
    face = keys(t, flips, pp.ease_in_out_cubic)
    sw = math.sin(t * 5)
    yp = yusuf_door_pose(t, facing=face, tug=0.5 * sw, lean=3.0, guilt=0.4).with_(arm_a=(18, 40), head_tilt=-2 + 3 * sw)
    mp = maryam_hold_pose(t, 1.0, 0.6, 0.0)
    look = keys(t, [(0, 1), (0.7, 1), (1.0, -1), (1.7, -1), (2.0, 1), (2.7, 1), (3.0, -1)], pp.ease_in_out)
    c.back(DOOR, outside=door_outside(c, friends=True, hop=0.5, wave=0.0, ball_t0=0.0, ball_amp=0.9))
    with c.world():
        blanket_and_tea(c.cv, t)
        draw_cat_door(c.cv, t, look=look, ears=0.0)
        draw_yusuf(c.cv, YX, YG, yp, t)
        MARYAM.draw(c.cv, hold_x(yp, mp, t), MG, 1.0, mp, t)
        hx, hy = YUSUF.anchor('head_top', YX, YG, 1.0, yp, t)
        chars.icon(c.cv, 'question', hx, hy - 6, t, t0=0.3, size=1.0)
        chars.icon(c.cv, 'sweat', hx, hy - 6, t, t0=1.2, size=0.8)
    c.front(DOOR)


# ====================================================================== БИТ 5: Марьям отпускает камис и уходит к чаепитию (тишина)
SAD_WALK = (0.95, 2.75)


def _maryam_sad(t, mx_start):
    """Состояние Марьям в бите 5: (x, y, поза). Отпускает подол, медленно идёт влево, садится, опускает голову."""
    t0, t1 = SAD_WALK
    grip = 1.0 - pp.ease_in_out(clamp01((t - 0.25) / 0.55))
    head = keys(t, [(0, 0.5), (0.8, 0.9), (4.0, 1.0)])
    k = clamp01((t - t0) / (t1 - t0))
    x = lerp(mx_start, M_SEAT, pp.ease_in_out(k))
    dist = mx_start - x
    sit = pp.ease_in_out(clamp01((t - (t1 - 0.1)) / 0.7))
    g = lerp(MG, BL_Y - 2, sit)
    if t < t0:
        pose = chars.Pose(facing=1, lean=-6 * grip + 3 * (1 - grip), arm_a=(lerp(6, 55, grip), lerp(8, 2, grip)), arm_b=(6, 10), head_pitch=head,
                          shoulders=lerp(0.25, 0.85, 1 - grip))
        face = 1.0
    else:
        face = keys(t, [(t0 - 0.12, 1), (t0 + 0.1, -1)], pp.ease_in_out_cubic)
        if k < 1.0:
            pose = chars.walk(chars.step_phase(dist, 70.0), facing=face, speed=0.5).with_(arm_a=(3, 6), arm_b=(3, 6), shoulders=0.9, head_pitch=head)
        else:
            pose = chars.Pose(facing=-1, sit=sit, lean=3, head_pitch=head, shoulders=0.8, arm_a=(14, 34), arm_b=(14, 34))
        pose = pose.with_(facing=face)
        if k >= 1.0 or sit > 0:
            pose = pose.with_(sit=sit, facing=-1, leg_a=0, leg_b=0, lift_a=0, lift_b=0, bob=0)
    return x, g, pose


def b_sad(c):
    t = c.t
    yp0 = yusuf_door_pose(0, facing=-1, tug=0, lean=0.0, guilt=0.8)
    mx_start = hold_x(yusuf_door_pose(0, facing=1, lean=7.0), maryam_hold_pose(0, 1.0, 0.5), 0)
    mx, mg, mp = _maryam_sad(t, mx_start)
    ypose = chars.pose_keys(t, [(0.0, yusuf_door_pose(0, facing=1, lean=7.0)),
                                (0.5, yp0.with_(facing=-0.3)), (0.9, yp0.with_(facing=-1))], pp.ease_in_out)
    heavy = 0.58 * pp.ease_in_out(clamp01(t / 1.6))
    cam = [(0.0, Cam(650, 1230, 1.25)), (2.0, Cam(570, 1260, 1.3)), (4.0, Cam(470, 1300, 1.38))]
    c.cam = sets.cam_keys(t, cam)
    c.back(DOOR, 'heavy', heavy, outside=door_outside(c, friends=True, hop=0.0, wave=0.0, ball=False))
    with c.world():
        blanket_and_tea(c.cv, t)
        draw_cat_door(c.cv, t, look=-0.6, ears=0.9, y=1480)
        ball_hand = t < 99
        draw_yusuf(c.cv, YX, YG, ypose, t)
        MARYAM.draw(c.cv, mx, mg, 1.0, mp, t)
        blanket_front(c.cv)
        hx, hy = YUSUF.anchor('head_top', YX, YG, 1.0, ypose, t)
        chars.icon(c.cv, 'sweat', hx, hy - 6, t, t0=0.9, size=0.85, side=-1)
    c.front(DOOR)


# ====================================================================== БИТ 6: дедушка с чётками в круглой рамке
def _hasan_inner(c):
    t = c.t
    amp = c.talk('hasan')

    def fn(cv):
        cv.save()
        cv.translate(560, 760)
        cv.scale(0.72, 0.72)
        cv.translate(-540, -960)
        cam = Cam(540, 1150, 1.002 + 0.20 * pp.ease_in_out(clamp01((t - 0.6) / 4.5)), t=t)
        ROOM.draw_back(cv, t, cam, 'calm', 0.42)
        cam.apply(cv, 1.0)
        lean = 1.5 * math.sin(t * 0.5)
        hp = chars.idle(t, facing=-1).with_(item_a='beads', arm_a=(30 + 3 * math.sin(t * 1.1), 52), bob=1.5 * amp, head_tilt=2 * amp - 1, head_pitch=0.12 + 0.1 * amp, lean=lean)
        HASAN.draw(cv, 540, 1480, 0.92, hp, t)
        cv.restore()
    return fn


def b_hasan(c):
    t = c.t
    cam = [(0.0, Cam(520, 1100, 1.3)), (c.dur, Cam(500, 1110, 1.36))]
    c.cam = sets.cam_keys(t, cam)
    mx, mg, mp = M_SEAT, BL_Y - 2, chars.Pose(facing=-1, sit=1.0, lean=3, head_pitch=1.0, shoulders=0.8, arm_a=(14, 34), arm_b=(14, 34), breath=1.2)
    yp = yusuf_door_pose(0, facing=-1, lean=0.0, guilt=0.8)
    c.back(DOOR, 'heavy', 0.6, outside=door_outside(c, friends=True, hop=0.0, wave=0.0, ball=False))
    with c.world():
        blanket_and_tea(c.cv, t)
        draw_cat_door(c.cv, t, look=-0.6, ears=0.9)
        draw_yusuf(c.cv, YX, YG, yp.with_(head_pitch=0.5), t)
        MARYAM.draw(c.cv, mx, mg, 1.0, mp, t)
        blanket_front(c.cv)
    c.front(DOOR)
    close = 1.0 - pp.ease_in_out(clamp01((t - (c.dur - 0.4)) / 0.4))
    k = pp.ease_out_back(clamp01((t - 0.05) / 0.5)) * close
    c.cv.drawPaint(pp.P('#3C3552', 0.22 * clamp01(t / 0.4) * close))
    pr.draw_round_frame(c.cv, 560, 760, 290, _hasan_inner(c), k, ring_color='olive')


# ====================================================================== БИТ 7: Юсуф кладёт мяч и отказывает друзьям
def b_decide(c):
    t = c.t
    ls = c.beat.line_t[0]
    le = c.beat.line_end[0]
    amp = c.talk('yusuf')
    # Юсуф: приседает, кладёт мяч, встаёт, идёт к порогу и кричит
    crouch_k = pp.ease_in_out(clamp01(t / 0.45)) * (1 - pp.ease_in_out(clamp01((t - 0.85) / 0.45)))
    face = keys(t, [(0.0, -1), (0.35, -1), (0.8, 1)], pp.ease_in_out_cubic)
    walk_k = clamp01((t - 1.0) / 0.8)
    x = lerp(YX, YX + 85, pp.ease_in_out(walk_k))
    walking = 0.0 < walk_k < 1.0
    drop_t = 0.55
    if t < 1.3 and not walking:
        yp = chars.crouch(crouch_k, facing=face).with_(arm_a=(34 * crouch_k + 24 * (1 - crouch_k), 30 * crouch_k + 58 * (1 - crouch_k)), arm_b=(12, 12), head_pitch=0.2 * crouch_k)
    elif walking:
        yp = chars.walk(chars.step_phase(x - YX, 80.0), facing=1).with_(arm_a=(8, 10), arm_b=(8, 10), head_pitch=-0.1)
    else:
        shout = clamp01((t - ls - 0.15) / 0.3)
        yp = chars.Pose(facing=1, lean=6 + 3 * amp, bob=3 * amp, arm_a=(lerp(8, 142 + 8 * amp, shout), lerp(10, 22 + 30 * amp * math.sin(t * 9.0), shout)), arm_b=(lerp(8, 12, shout), 12),
                        head_pitch=-0.25 * shout, head_tilt=2 + 3 * amp)
    # где у него рука с мячом
    anc0 = YUSUF.anchor('hand_a', YX, YG, 1.0, chars.crouch(1.0, facing=-1).with_(arm_a=(34, 30), arm_b=(12, 12), head_pitch=0.2), 0.5)
    ball_floor = (anc0[0] - 6, YG + 8)
    # Мария: сидит, голова опущена, к концу реплики поднимает
    lift = pp.ease_in_out(clamp01((t - (le - 1.35)) / 0.9))
    mp = chars.Pose(facing=-1, sit=1.0, lean=3 - 3 * lift, head_pitch=lerp(1.0, 0.05, lift), shoulders=lerp(0.8, 0.0, lift),
                    arm_a=(lerp(14, 30, lift), lerp(34, 60, lift)), arm_b=(lerp(14, 30, lift), lerp(34, 60, lift)), breath=1.2)
    # кот трусит влево к скатёрке
    cat_k = clamp01((t - 0.5) / 4.3)
    cx = lerp(CAT_X, CAT_SEAT, pp.ease_in_out(cat_k))
    # друзья: ждут, после реплики машут и прячутся
    leave = pp.ease_in_out(clamp01((t - (le + 0.2)) / 0.7))
    # фон: тяжесть -> покой
    heavy = 0.6 * (1 - pp.ease_in_out(clamp01(t / 1.2)))
    calm = 0.36 * pp.ease_in_out(clamp01((t - (le - 1.2)) / 1.2))
    cam = [(0.0, Cam(560, 1230, 1.3)), (1.4, Cam(640, 1215, 1.2)), (c.dur, Cam(690, 1200, 1.2))]
    c.cam = sets.cam_keys(t, cam)
    c.back(DOOR, 'heavy' if heavy > 0.01 else 'calm', heavy if heavy > 0.01 else calm,
           outside=door_outside(c, friends=True, hop=0.2, wave=1.0 if t > le - 0.3 else 0.0, leave=leave, ball=leave < 0.9, ball_t0=0.0, ball_amp=1.0 - leave))
    with c.world():
        blanket_and_tea(c.cv, t)
        # кот (за спинами)
        if cat_k < 1.0:
            cp = chars.cat_walk(chars.step_phase(CAT_X - cx, 60.0), facing=-1)
            CAT.draw(c.cv, cx, lerp(1462, 1496, pp.ease_in_out(cat_k)), 0.95, cp, t)
        else:
            cf = chars.turn(-1, 1, clamp01((t - 4.8) / 0.4))
            CAT.draw(c.cv, cx, 1496, 0.95, chars.cat_sit(t, facing=cf), t)
        MARYAM.draw(c.cv, M_SEAT, BL_Y - 2, 1.0, mp, t)
        blanket_front(c.cv)
        anc = YUSUF.draw(c.cv, x, YG, 1.0, yp, t)
        if t < drop_t:
            hx, hy = anc['hand_a']
            ball_at(c.cv, hx + 4 * yp.facing, hy + 6)
        else:
            k = (t - drop_t) / 0.4
            hx0, hy0 = YUSUF.anchor('hand_a', YX, YG, 1.0, chars.crouch(1.0, facing=-1).with_(arm_a=(34, 30), arm_b=(12, 12), head_pitch=0.2), drop_t)
            floor_c = YG + 10 - 28 * BALL_S
            bx = hx0 - 4 + 22 * pp.ease_out(clamp01((t - drop_t) / 1.2))
            if k < 1.0:
                yy = lerp(hy0 + 6, floor_c, pp.ease_in(clamp01(k)))
            else:
                u = k - 1.0
                yy = floor_c - 34 * abs(math.sin(math.pi * min(u * 1.5, 1.0))) * math.exp(-u * 2.5) if u < 0.66 else floor_c
            ball_at(c.cv, bx, yy, rot=120 * clamp01((t - drop_t) / 1.2))
        hx, hy = YUSUF.anchor('head_top', x, YG, 1.0, yp, t)
    c.front(DOOR)


# ====================================================================== БИТ 8: чаепитие втроём
def b_tea(c):
    t = c.t
    ls = c.beat.line_t[0]
    cam = [(0.0, Cam(400, 1250, 1.3)), (c.dur, Cam(360, 1245, 1.45))]
    c.cam = sets.cam_keys(t, cam)
    c.back(DOOR, 'warm', 0.32 * pp.ease_in_out(clamp01(t / 1.5)), outside=door_outside(c, friends=True, leave=1.0, ball=False), palm=True)
    with c.world():
        pr.blanket(c.cv, BL_X, BL_Y)
        # кот: сидит третьим гостем и пьёт из чашки (лапа тянется к чашке)
        sip = 0.5 + 0.5 * math.sin(max(0.0, t - 1.9) * 2.6)
        cp = chars.cat_sit(t, facing=1).with_(paw=0.55 + 0.25 * sip, head_pitch=0.15 + 0.12 * sip, tail_wag=14, tail_freq=1.3)
        canc = CAT.draw(c.cv, CAT_SEAT, 1496, 0.95, cp, t)
        # Юсуф: приходит справа, садится, берёт чашку
        wk = clamp01(t / 0.9)
        yx = lerp(900, Y_SEAT, pp.ease_in_out(wk))
        sit = pp.ease_in_out(clamp01((t - 0.85) / 0.5))
        g = lerp(YG, BL_Y - 2, sit)
        if wk < 1.0:
            yp = chars.walk(chars.step_phase(900 - yx, 80.0), facing=-1, speed=1.1).with_(arm_a=(10, 10), arm_b=(10, 10))
        else:
            reach = pp.ease_in_out(clamp01((t - 1.45) / 0.5))
            yp = chars.Pose(facing=-1, sit=sit, lean=2, arm_a=(lerp(14, 38, reach), lerp(34, 100, reach)), arm_b=(14, 34), head_pitch=0.15)
        # Марьям: поднимает голову, поворачивается к Юсуфу и хлопает
        mf = keys(t, [(0.0, -1), (0.35, -1), (0.65, 1)], pp.ease_in_out_cubic)
        clap_k = clamp01((t - ls) / 0.25)
        cph = (t - ls) * 2.2
        base = chars.clap(cph, facing=mf).with_(sit=1.0, lean=0, shoulders=0.0)
        idle_ = chars.Pose(facing=mf, sit=1.0, head_pitch=lerp(1.0, 0.0, pp.ease_in_out(clamp01(t / 0.5))), shoulders=lerp(0.8, 0.0, clamp01(t / 0.5)), arm_a=(14, 34), arm_b=(14, 34))
        mp = chars.lerp_pose(idle_, base, clap_k)
        amp = c.talk('maryam')
        mp = mp.with_(bob=mp.bob + 2 * amp)
        MARYAM.draw(c.cv, M_SEAT, BL_Y - 2, 1.0, mp, t)
        yanc = YUSUF.draw(c.cv, yx, g, 1.0, yp, t)
        blanket_front(c.cv)
        pr.tea_set(c.cv, BL_X, BL_Y - 4, 1.0, cups=0)
        pr.cup_at(c.cv, 322, BL_Y + 16, 1.0)
        # чашка у Юсуфа: на скатёрке -> в руке
        grab = pp.ease_in_out(clamp01((t - 1.75) / 0.4))
        hx, hy = yanc['hand_a']
        cx0, cy0 = 540, BL_Y + 12
        if t < 1.45:
            pr.cup_at(c.cv, cx0, cy0, 1.0)
        else:
            pr.cup_at(c.cv, lerp(cx0, hx - 4, grab), lerp(cy0, hy + 16, grab), 1.0, saucer=grab < 0.5)
        # чашка у кота
        px, py = canc['paw']
        pr.cup_at(c.cv, px + 8, py + 16, 0.9, saucer=False)
        # пар и значки
        steam(c.cv, 322, BL_Y - 40, t, 1.2, 0.9)
        steam(c.cv, px + 10, py - 20, t, 1.6, 0.9)
        steam(c.cv, lerp(cx0, hx - 4, grab), lerp(cy0, hy + 16, grab) - 36, t, 2.0, 0.9)
        mhx, mhy = MARYAM.anchor('head_top', M_SEAT, BL_Y - 2, 1.0, mp, t)
        chars.icon(c.cv, 'sparks', mhx, mhy - 8, t, t0=ls + 0.25, size=1.0)
    c.front(DOOR)


# ====================================================================== сборка
def _ball_bounce_beat(t0, t1, gain, offset=0.0):
    return ball_bounce_sfx(t0, t1, gain, 0.62, offset)


def sfx_hook(b):
    return [(0.18, 'rustle_cloth', 0.35)]


def sfx_memory(b):
    return [(0.1, 'rustle_cloth', 0.25), (b.line_end[0] - 0.55, 'shimmer', 0.85)]


def sfx_friends(b):
    return _ball_bounce_beat(0.0, b.dur - 0.1, 0.5)


def sfx_dilemma(b):
    return _ball_bounce_beat(0.0, b.dur - 0.1, 0.26)


def sfx_decide(b):
    ev = [(0.95, 'ball_bounce', 0.4), (1.27, 'ball_bounce', 0.2), (1.05, 'rustle_cloth', 0.3)]
    ev += [(t_, 'step_wood', 0.55) for t_ in chars.footfalls(YX, YX + 85, 1.0, 1.8, 80)]
    ev += _ball_bounce_beat(0.0, b.line_end[0] + 0.2, 0.42, 0.0)
    return ev


def sfx_tea(b):
    ls = b.line_t[0]
    ev = [(t_, 'step_wood', 0.55) for t_ in chars.footfalls(900, Y_SEAT, 0.0, 0.9, 80)]
    ev += [(0.95, 'rustle_cloth', 0.35), (1.55, 'cups', 0.5), (2.05, 'cup_clink', 0.4)]
    ev += [(ls + 0.25 + 0.45 * i, 'clap', 0.45) for i in range(4)]
    ev += [(1.8, 'purr', 0.45, dict(dur=2.6))]
    return ev


BEATS = [
    pl.Beat('hook', b_hook, window=2.0, lead=0.15, pause=0.3, lines=[LN['l01_maryam_hook']],
            cam=[(0.0, Cam(745, 1240, 1.72)), (2.0, Cam(715, 1225, 1.4))], sfx=sfx_hook),
    pl.Beat('memory', b_memory, window=4.0, lead=0.45, pause=0.35, lines=[LN['l02_yusuf_oath']],
            cam=[(0.0, Cam(715, 1225, 1.4)), (4.0, Cam(705, 1225, 1.38))], sfx=sfx_memory),
    pl.Beat('friends', b_friends, window=4.0, lead=0.25, pause=0.5, trans='fade', trans_dur=0.4,
            lines=[LN['l03_friend1'], LN['l04_friend2']],
            cam=[(0.0, Cam(840, 1205, 1.2)), (4.0, Cam(800, 1215, 1.4))], sfx=sfx_friends),
    pl.Beat('dilemma', b_dilemma, window=4.0, lead=0.3, pause=0.5, trans='slide', trans_dur=0.4,
            lines=[LN['l05_yusuf_hesitant']],
            cam=[(0.0, Cam(760, 1215, 1.2)), (4.0, Cam(740, 1225, 1.32))], sfx=sfx_dilemma),
    pl.Beat('sad', b_sad, window=4.0, lead=0.0, pause=0.0, lines=[], trans='fade', trans_dur=0.4),
    pl.Beat('hasan', b_hasan, window=5.6, lead=0.45, pause=0.55, lines=[LN['l06_hasan']]),
    pl.Beat('decide', b_decide, window=4.0, lead=0.9, pause=0.4, lines=[LN['l07_yusuf_decide']], sfx=sfx_decide),
    pl.Beat('tea', b_tea, window=4.6, lead=1.2, pause=0.9, trans='slide', trans_dur=0.45, lines=[LN['l08_maryam_tea']], sfx=sfx_tea),
]


def _plaque_two_lines(text):
    # библиотечный plaque_lines режет длинный текст (теряет «эту историю»): ставим две строки вручную, 50 px
    return 50, ['Ваш ребёнок держит обещания?', 'Покажите ему эту историю']


pl.plaque_lines = _plaque_two_lines

SHORT = pl.Short('s08_promise', PLAQUE, BEATS, out_dir=os.path.join(HERE, 'out'))

if __name__ == '__main__':
    sys.exit(pl.main(SHORT))
