# -*- coding: utf-8 -*-
"""ШОРТС №1 «Последний финик» (щедрость, делиться с близкими). Сценарий 1 из scenarios_9x16.md.
Запуск (из корня репозитория):
    python3 shorts/s01_last_date/s01_last_date.py --dry --still 3.0      # кадр без озвучки
    python3 shorts/s01_last_date/s01_last_date.py --preview --dry        # черновик 540x960
    python3 shorts/s01_last_date/s01_last_date.py                        # финал (озвучка из кэша)
Ключ для озвучки: GOOGLE_ENV_FILE (значение нигде не печатается).
"""
import math
import os
import sys

sys.path.insert(0, '/home/user/OpenChat')
import skia
from shorts.common import pipeline as pl, chars, sets, paper as pp

# крупные планы (zoom ~2): спрайты и слои запекаем чуть крупнее обычного, чтобы не мылило
pp.STATE.oversample = 2.2
pp.STATE.layer_res = 1.4

HERE = os.path.dirname(os.path.abspath(__file__))
ROOM = sets.ROOM


# ---- локальная правка озвучки (квоту не тратим): у реплики Юсуфа «Э-э...» TTS тянет ровную гласную ~0.9 с (звучит как гудение
# и ловится проверкой «нет устойчивых тонов»). Вырезаем затухающий хвост этой гласной и ставим короткую паузу: слова те же.
def _fix_y1(path):
    import numpy as np
    from shorts.common import tts_service as tts
    out = os.path.join(HERE, 'out', 'tts_fix', 'y1_short_e.wav')
    if not os.path.exists(out):
        x = np.asarray(tts.read_wav(path), np.float32)
        sr = tts.SR
        a, b = int(0.78 * sr), int(1.14 * sr)
        fo, fi = int(0.03 * sr), int(0.02 * sr)
        p1, p2 = x[:a].copy(), x[b:].copy()
        p1[-fo:] *= np.linspace(1, 0, fo)
        p2[:fi] *= np.linspace(0, 1, fi)
        y = np.concatenate([p1, np.zeros(int(0.07 * sr), np.float32), p2])
        os.makedirs(os.path.dirname(out), exist_ok=True)
        tts.write_wav(out, y)
    return out


def _install_voice_fix():
    from shorts.common import tts_service as tts
    if getattr(tts.say, '_s01_fixed', False):
        return
    orig = tts.say

    def say(character, text, style_extra='', verbose=True):
        p = orig(character, text, style_extra, verbose)
        if character == 'yusuf' and text.startswith('Э-э...'):
            return _fix_y1(p)
        return p
    say._s01_fixed = True
    tts.say = say


_install_voice_fix()
P = chars.Pose
lerp, clamp01 = pp.lerp, pp.clamp01

FY = 1480                       # линия ног
TX, TS = 510, 0.8               # столик: центр x, масштаб
TABLE_TOP = FY - 128 * TS       # центр столешницы по y
PLATE_X = TX - 55
PLATE_S = 0.95
DATE_PLATE = (PLATE_X + 22 * PLATE_S, TABLE_TOP + 6 - 10 * PLATE_S)   # где лежит финик на тарелке
YX = 330                        # Юсуф стоит у столика (лицом вправо)
MX = 770                        # Марьям у столика с другой стороны
CUSH_X = 905                    # подушка на полу
CAT_X0 = 150                    # Финик слева от Юсуфа (у его спины)
CUSH_SIT_Y = 1468               # линия «сиденья» на подушке

# ---------------------------------------------------------------- вспомогательное
def ease_out(x):
    return pp.ease_out(clamp01(x))


def ease_io(x):
    return pp.ease_in_out(clamp01(x))


def pk(t, t0, t1):
    """прогресс 0..1 внутри [t0,t1]"""
    return clamp01((t - t0) / max(1e-6, t1 - t0))


def seg(t, kf):
    return pp.keys(t, kf)


_CUSH = {}


def cushion_sprite():
    sp = _CUSH.get('c')
    if sp is None or sp.res != pp.bake_res():
        def fn(cv):
            sets._cushion(cv, 0, -34, 230, 74, 'sky', 'sand', 410)
        sp = pp.bake(('S01', 'cushion'), fn, (-125, -80, 125, 6))
        _CUSH['c'] = sp
    return sp


def draw_cushion(cv):
    cushion_sprite().draw(cv, CUSH_X, 1524, 0, 0.88, 0.88, shadow=1.0)


def draw_table(cv, dates, big_date=0.0):
    """Столик с тарелкой. dates=1 -> финик (обычный), big_date>0 -> крупный финик для хука (масштаб big_date)."""
    ROOM.table(cv, TX, FY, TS)
    sets.draw_prop(cv, 'plate:%d' % (dates if not big_date else 0), PLATE_X, TABLE_TOP + 6, 0, PLATE_S)
    if big_date:
        sets.draw_prop(cv, 'date', DATE_PLATE[0], DATE_PLATE[1], -12, big_date)


def head_top(rig, x, y, s, pose, t):
    return rig.anchor('head_top', x, y, s, pose, t)


# ---------------------------------------------------------------- позы Юсуфа
def y_hook(t):
    """0..1.3 с: крадётся к тарелке, хватает финик, подносит к груди и прячет руки за спину (лицом вправо)."""
    p0 = P(facing=1, crouch=0.8, lean=14, arm_a=(48, 8), arm_b=(-12, 34), head_pitch=0.4, head_turn=0.3)
    p1 = P(facing=1, crouch=0.9, lean=18, arm_a=(55, 0), arm_b=(-12, 34), head_pitch=0.4, head_turn=0.3)
    p2 = p1.with_(crouch=0.92, lean=19, head_turn=0.5)                           # схватил (финик рисуем отдельно, крупно)
    p3 = P(facing=1, crouch=0.45, lean=4, arm_a=(38, 96), arm_b=(6, 8), head_pitch=0.1, head_turn=0.6)
    p4 = P(facing=1, crouch=0.15, lean=-1, arm_a=(16, -90), arm_b=(30, 12), arm_a_z=0, arm_b_z=0, item_a='date', head_pitch=0.0, head_turn=0.5)
    p5 = P(facing=1, lean=-1.5, head_tilt=1.5, head_turn=0.45, arm_a=(12, -105), arm_a_z=0, arm_b=(14, -108), arm_b_z=0, item_a='date')
    return chars.pose_keys(t, [(0.0, p0), (0.22, p1), (0.34, p2), (0.55, p3), (0.88, p4), (1.25, p5)], ease=pp.ease_in_out)


def y_hidden(t, with_item=True):
    """Стоит лицом вправо, руки за спиной; из-за спины торчит финик (левая рука)."""
    sway = 1.4 * math.sin(t * 2.1)
    return P(facing=1, lean=-1.5 + 0.6 * sway, head_tilt=1.5 + sway, head_turn=0.45,
             arm_a=(12, -105), arm_a_z=0, arm_b=(30, 10), arm_b_z=0, item_b='date' if with_item else None)


def y_hop(k, held=True):
    """Подпрыгивает от щекотки лапой: k 0..1; руки с фиником взлетают."""
    h = math.sin(clamp01(k) * math.pi)
    return P(facing=1, bob=78 * h, lean=-9 * h, sy=1 + 0.07 * h, sx=1 - 0.03 * h,
             arm_a=(24 + 120 * h, 20 * h + 8), arm_b=(30 + 110 * h, 14 + 20 * h), arm_a_z=1 if h > 0.2 else 0, arm_b_z=1 if h > 0.12 else 0,
             item_b='date', leg_a=-10 * h, leg_b=12 * h, lift_a=16 * h, lift_b=12 * h, head_pitch=-0.45 * h, head_turn=0.3 * (1 - h))


# ---------------------------------------------------------------- БИТ 1: хук
T_GRAB, T_HIDE = 0.34, 0.68


def b_hook(c):
    t = c.t
    c.back(ROOM)
    with c.world():
        draw_table(c.cv, 0, big_date=1.45 if t < T_GRAB else 0.0)
        chars.CAT.draw(c.cv, CAT_X0, FY + 10, 1.0, chars.cat_look(0.6, t, facing=1).with_(head_pitch=-0.15), t)
        anc = chars.YUSUF.draw(c.cv, YX, FY, 1.0, y_hook(t), t)
        if T_GRAB <= t < T_HIDE:                    # финик в кулаке - крупно, в кадре, пока не спрятан за спину
            hx, hy = anc['hand_a']
            sets.draw_prop(c.cv, 'date', hx + 6, hy - 2, -20 + 30 * pk(t, T_GRAB, T_HIDE), 1.45 - 0.2 * pk(t, T_GRAB, T_HIDE))
    c.front(ROOM)


def cam_hook(t):
    if t < 0.36:
        k = pp.ease_out(t / 0.36)                   # резкий наезд
        z, cx, cy = lerp(2.0, 2.30, k), lerp(420, 440, k), lerp(1290, 1310, k)
    elif t < 1.05:
        k = (t - 0.36) / 0.69
        z, cx, cy = 2.30 + 0.08 * k, 440 + 8 * k, 1310 - 6 * k
    else:
        k = pp.ease_in_out(clamp01((t - 1.05) / 1.9))
        z, cx, cy = lerp(2.38, 1.0, k), lerp(448, 540, k), lerp(1304, 1075, k)
    return sets.Camera(cx, cy, z, t=t)


# ---------------------------------------------------------------- БИТ 2: Марьям входит
M_X0, M_X1, M_T0, M_T1 = 1250, MX, 0.0, 2.3


def m_walk_x(t):
    return lerp(M_X0, M_X1, pk(t, M_T0, M_T1))


def b_maryam_in(c):
    t = c.t
    amp = c.talk('maryam')
    walking = t < M_T1
    x = m_walk_x(t)
    if walking:
        mp = chars.walk(chars.step_phase(M_X0 - x, 85.0), facing=-1, speed=0.9).with_(bob=0)
        mp = mp.with_(head_pitch=0.1)
    else:
        k = ease_io(pk(t, M_T1, M_T1 + 0.9))
        base = chars.idle(t, facing=-1).with_(head_pitch=0.15 + 0.55 * k, shoulders=0.85 * k, arm_a=(6 - 6 * k, 8), arm_b=(6, 8))
        mp = base.with_(bob=1.5 * amp, head_tilt=-2 * amp)
    c.back(ROOM)
    with c.world():
        draw_table(c.cv, 0)
        chars.CAT.draw(c.cv, CAT_X0, FY + 10, 1.0, chars.cat_look(0.5 * math.sin(t * 0.9), t, facing=1).with_(head_pitch=-0.1), t)
        chars.YUSUF.draw(c.cv, YX, FY, 1.0, y_hidden(t), t)
        chars.MARYAM.draw(c.cv, x, FY + 14, 1.0, mp, t)
    c.front(ROOM)


def cam_maryam_in(t):
    k = ease_io(pk(t, 0.0, 4.2))
    return sets.Camera(lerp(500, 540, k), lerp(1130, 1150, k), lerp(1.2, 1.3, k), t=t)


# ---------------------------------------------------------------- БИТ 3: «Э-э... закончились!»
def b_yusuf_sweat(c):
    t = c.t
    amp = c.talk('yusuf')
    yp = y_hidden(t).with_(bob=2.0 * amp, head_tilt=1.5 + 3 * amp, head_turn=0.45 * (1 - ease_io(pk(t, 0.3, 0.8))), lean=-1.5 + 1.2 * math.sin(t * 7.0))
    # кот: смотрит то на Юсуфа, то на его руки
    look = seg(t, [(0.0, -0.2), (0.7, -0.2), (1.0, 0.7), (1.8, 0.7), (2.1, -0.25), (3.0, -0.25), (3.3, 0.7)])
    cat = chars.cat_look(0.0, t, facing=1).with_(head_pitch=look * -0.8, head_turn=0.4, head_tilt=-6 * look)
    hx, hy = head_top(chars.YUSUF, YX, FY, 1.0, yp, t)
    c.back(ROOM)
    with c.world():
        draw_table(c.cv, 0)
        chars.CAT.draw(c.cv, CAT_X0 + 25, FY + 10, 1.0, cat, t)
        chars.YUSUF.draw(c.cv, YX, FY, 1.0, yp, t)
        chars.icon(c.cv, 'sweat', hx, hy + 34, t, t0=0.25, size=1.5)
    c.front(ROOM)


def cam_sweat(t):
    k = ease_io(pk(t, 0.0, 3.6))
    return sets.Camera(lerp(260, 290, k), lerp(1190, 1180, k), lerp(1.5, 1.7, k), t=t)


# ---------------------------------------------------------------- БИТ 4: кот трогает финик, Юсуф подпрыгивает
T_TOUCH, T_HOP0, T_HOP1 = 1.5, 1.72, 2.4


def b_cat_poke(c):
    t = c.t
    # кот: обходит Юсуфа сзади (идёт «за» ним), садится у руки и тянет лапу к финику
    walk_x0, walk_x1 = 60, 208
    kx = pk(t, 0.05, 1.15)
    cx = lerp(walk_x0, walk_x1, ease_io(kx))
    cy = lerp(FY + 36, FY - 10, ease_io(kx))
    if t < 1.15:
        cp = chars.cat_walk(chars.step_phase(cx - walk_x0, 62.0) * 1.0, facing=1).with_(tail_ang=-55, ears=-0.3)
    elif t < T_TOUCH + 0.1:
        k = ease_out(pk(t, 1.15, T_TOUCH))
        cp = chars.cat_paw_reach(k, facing=1).with_(tail_wag=14, tail_freq=2.2)
    elif t < T_HOP0 + 0.1:
        cp = chars.cat_paw_reach(1.0, facing=1).with_(tail_wag=14)
    else:
        k = ease_out(pk(t, T_HOP0 + 0.05, T_HOP0 + 0.45))
        back = chars.cat_arch(k, facing=1, t=t)
        cp = back.with_(bob=40 * math.sin(clamp01(pk(t, T_HOP0 + 0.05, T_HOP1)) * math.pi), roll=-10 * k)
        cx -= 28 * k
    # Юсуф
    if t < T_TOUCH:
        yp = y_hidden(t)
    elif t < T_HOP0:
        k = pk(t, T_TOUCH, T_HOP0)                  # замирание
        yp = y_hidden(t).with_(head_pitch=-0.25 * k, sy=1 + 0.02 * k, lean=-0.5, head_turn=0.45 * (1 - k), head_tilt=0.5, arm_b=(30, 10))
    elif t < T_HOP1:
        yp = y_hop(pk(t, T_HOP0, T_HOP1))
    else:
        k = ease_out(pk(t, T_HOP1, T_HOP1 + 0.4))
        yp = P(facing=1, lean=-2 * k, arm_a=(14, 12), arm_b=(lerp(70, 62, k), 30), item_b='date', head_pitch=0.35 * k, head_turn=0.2,
               sy=1 - 0.02 * math.sin(k * 3.14), shoulders=0.3 * k)
        yp = yp.with_(bob=0)
    hx, hy = head_top(chars.YUSUF, YX, FY, 1.0, yp, t)
    c.back(ROOM)
    with c.world():
        draw_table(c.cv, 0)
        # кот за спиной Юсуфа (сначала кот, потом Юсуф) - обходит сзади
        chars.CAT.draw(c.cv, cx, cy, 1.0 if t < 1.15 else 1.0, cp, t)
        chars.YUSUF.draw(c.cv, YX, FY, 1.0, yp, t)
        chars.icon(c.cv, 'exclaim', hx, hy - 8, t, t0=T_TOUCH + 0.04, t1=T_HOP1 + 0.3)
    c.front(ROOM)


def cam_poke(t):
    z = seg(t, [(0.0, 1.45), (T_TOUCH, 1.75), (T_HOP0 + 0.1, 1.95), (3.0, 1.7)])
    shake = 5.0 * math.exp(-max(0.0, t - T_HOP0) * 6.0) if t >= T_HOP0 else 0.0
    return sets.Camera(lerp(250, 270, ease_io(pk(t, 0, 3.0))), 1215, z, shake=shake, t=t)


# ---------------------------------------------------------------- БИТ 5: «Ничего...» Марьям отворачивается и садится
def y_caught(t):
    return P(facing=1, lean=-2, arm_a=(14, 12), arm_b=(62, 30), item_b='date', head_pitch=0.35, head_turn=0.2, shoulders=0.3, breath=1.0)


def maryam_b5(t):
    """Видит финик (замирает), 'Ничего...', поворачивается и уходит к подушке, садится, голова опущена."""
    sit_pose = chars.sit_cross(facing=1).with_(head_pitch=1.0, shoulders=0.9)
    if t < 0.45:
        return chars.idle(t, facing=-1).with_(head_pitch=0.65, shoulders=0.85, head_turn=-0.4 * pk(t, 0.0, 0.4)), MX, FY + 14
    if t < 1.0:
        k = pk(t, 0.45, 1.0)                                        # поворот
        f = chars.turn(-1, 1, k)
        return chars.idle(t, facing=f).with_(head_pitch=0.8, shoulders=0.9), MX, FY + 14
    if t < 1.95:
        k = pk(t, 1.0, 1.95)
        x = lerp(MX, CUSH_X - 10, k)
        wp = chars.walk(chars.step_phase(x - MX, 85.0), facing=1, speed=0.7).with_(bob=0, head_pitch=0.9, shoulders=0.9)
        return wp, x, FY + 14
    k = ease_io(pk(t, 1.95, 2.6))
    pose = chars.lerp_pose(chars.idle(t, facing=1).with_(head_pitch=0.9, shoulders=0.9), sit_pose, k)
    return pose, lerp(CUSH_X - 10, CUSH_X, k), lerp(FY + 14, CUSH_SIT_Y, k)


def b_maryam_leaves(c):
    t = c.t
    mp, mx, my = maryam_b5(t)
    yp = y_caught(t)
    heavy = 0.5 * ease_io(pk(t, 0.3, 1.8))
    c.back(ROOM, 'heavy', heavy)
    with c.world():
        draw_table(c.cv, 0)
        chars.CAT.draw(c.cv, 215, FY - 10, 1.0, chars.cat_arch(max(0.0, 1 - t / 0.7), facing=1, t=t) if t < 0.7 else chars.cat_sit(t, facing=1).with_(ears=0.3), t)
        chars.YUSUF.draw(c.cv, YX, FY, 1.0, yp, t)
        chars.MARYAM.draw(c.cv, mx, my, 1.0, mp, t)
        if t > 1.95:
            draw_cushion(c.cv)
    c.front(ROOM)


def cam_leaves(t):
    k = ease_io(pk(t, 0.9, 2.4))
    return sets.Camera(lerp(520, 640, k), lerp(1210, 1150, k), lerp(1.35, 1.2, k), t=t)


# ---------------------------------------------------------------- БИТ 6: лампочка
def b_idea(c, t=None, still=False):
    t = c.t if t is None else t
    look_d = ease_io(pk(t, 1.0, 1.5))
    pose = chars.lerp_pose(P(facing=1, arm_a=(35, 100), arm_b=(6, 8), item_a='date', head_pitch=0.55, lean=3, head_turn=0.1),
                           P(facing=1, arm_a=(35, 100), arm_b=(6, 8), item_a='date', head_pitch=0.0, lean=1, head_turn=0.75, head_tilt=3), look_d)
    mp = chars.sit_cross(facing=1).with_(head_pitch=1.0, shoulders=0.9)
    heavy = 0.5 * (1 - ease_io(pk(t, 1.9, 2.8)))
    warm = 0.28 * ease_io(pk(t, 2.0, 3.0))
    c.back(ROOM, 'heavy' if heavy > 0.02 else 'warm', heavy if heavy > 0.02 else warm)
    hx, hy = head_top(chars.YUSUF, YX, FY, 1.0, pose, t)
    with c.world():
        draw_table(c.cv, 0)
        chars.CAT.draw(c.cv, 215, FY - 10, 1.0, chars.cat_sit(t, facing=1).with_(head_tilt=6 * math.sin(t * 1.1)), t)
        chars.YUSUF.draw(c.cv, YX, FY, 1.0, pose, t)
        chars.MARYAM.draw(c.cv, CUSH_X, CUSH_SIT_Y, 1.0, mp, t)
        draw_cushion(c.cv)
        chars.icon(c.cv, 'bulb', hx, hy - 4, t, t0=2.0, size=1.15)
    c.front(ROOM)


def cam_idea(t):
    k = ease_io(pk(t, 0.0, 4.8))
    return sets.Camera(lerp(640, 620, k), lerp(1170, 1120, k), lerp(1.12, 1.26, k), t=t)


# ---------------------------------------------------------------- БИТ 7: воспоминание в круглой рамке
MEM_C = (540, 1010)
MEM_R = 468


def _mem_ring(cv):
    pp.sheet(cv, pp.ellipse(0, 0, MEM_R + 40, MEM_R + 40, seed=31), 'cream', seed=31, lift=12, line_w=3.0)
    pp.part(cv, pp.ellipse(0, 0, MEM_R + 20, MEM_R + 20, seed=32), 'sand2', seed=32, lift=2.0, line_w=2.4)
    pp.ink(cv, pp.ellipse(0, 0, MEM_R + 30, MEM_R + 30, wob=0.0, seed=33), w=2.4, color='terra2', a=0.8, dash=(10, 9))


def memory_inner(c, t):
    """Содержимое круга (экранные координаты): дедушка гладит Юсуфа по голове."""
    amp = c.talk('hasan')
    cam = sets.Camera(500, 1075, 1.02, t=t)
    ROOM.draw_back(c.cv, t, cam, 'calm', 0.5)
    stroke = math.sin(t * 2 * math.pi * 0.95)
    yu = chars.idle(t, facing=-1).with_(head_pitch=0.25, head_tilt=-3 + 1.5 * stroke, arm_a=(6, 8), arm_b=(6, 8), shoulders=0.1)
    ys, hs = 0.98, 0.86
    yx, yy = 520, FY
    hpose = chars.Pose(facing=1, arm_a=(66 + 4 * stroke, 26 + 7 * stroke), arm_b=(14, 46), item_b='beads', lean=2.5,
                       head_tilt=2 * amp - 1, bob=2.0 * amp, head_pitch=0.1)
    # подгоняем x дедушки так, чтобы ладонь лежала на макушке Юсуфа
    tx, ty = chars.YUSUF.anchor('head_top', yx, yy, ys, yu, t)
    ax, ay = chars.HASAN.anchor('hand_a', 0.0, FY, hs, hpose, t)
    hx = tx - ax + 6
    with c_world(c, cam):
        chars.HASAN.draw(c.cv, hx, FY, hs, hpose, t)
        chars.YUSUF.draw(c.cv, yx, yy, ys, yu, t)


import contextlib


@contextlib.contextmanager
def c_world(c, cam, depth=1.0):
    c.cv.save()
    cam.apply(c.cv, depth)
    try:
        yield
    finally:
        c.cv.restore()


def b_memory(c):
    t = c.t
    cv = c.cv
    # фон: предыдущая сцена притушена кремовой «вуалью»
    sub = Fake(c, 4.6)
    b_idea(sub, t=4.6, still=True)
    cv.drawPaint(pp.P('cream', 0.55))
    k = min(pp.spring(t / 0.5, freq=1.0, zeta=0.62), 1.05) if t > 0 else 0.0
    close = ease_io(pk(t, c.dur - 0.4, c.dur - 0.05))
    s = max(0.001, k * (1 - 0.9 * close))
    cv.save()
    cv.translate(*MEM_C)
    cv.scale(s, s)
    _mem_ring(cv)
    path = skia.Path()
    path.addCircle(0, 0, MEM_R)
    cv.save()
    cv.clipPath(path, skia.ClipOp.kIntersect, True)
    cv.translate(-MEM_C[0], -MEM_C[1])
    memory_inner(c, t)
    cv.restore()
    pp.ink(cv, pp.ellipse(0, 0, MEM_R, MEM_R, wob=0.0, seed=34), w=3.0, color='ink', a=0.6)
    cv.restore()


class Fake:
    """Подмена контекста: рисуем предыдущую сцену как фон для воспоминания (камера статична)."""
    def __init__(self, c, t):
        self.cv, self.t, self.T, self.beat, self.tl, self.dur = c.cv, t, c.T, c.beat, c.tl, c.dur
        self.cam = cam_idea(t)
        self.cam.t = t
        self.u, self.fps = 1.0, c.fps

    def back(self, setobj, mood=None, amount=0.0, **kw):
        setobj.draw_back(self.cv, self.t, self.cam, mood, amount, **kw)

    def front(self, setobj):
        setobj.draw_fg(self.cv, self.t, self.cam)

    def world(self, depth=1.0):
        return c_world(self, self.cam, depth)

    def talk(self, ch):
        return 0.0


# ---------------------------------------------------------------- БИТ 8: делится
S_BREAK, S_W0, S_W1, S_GIVE = 0.5, 0.65, 1.95, 2.05
S_YX1, S_MX1 = 600, 782


def b_share(c):
    t = c.t
    amp = c.talk('maryam')
    kw = ease_io(pk(t, S_W0, S_W1))
    yx, yy = lerp(YX, S_YX1, kw), lerp(FY, FY + 36, kw)
    ys = lerp(1.0, 1.03, kw)
    if t < S_BREAK:                                  # держит финик двумя руками у груди
        k = ease_io(pk(t, 0.0, 0.45))
        yp = P(facing=1, arm_a=(lerp(14, 30, k), lerp(12, 104, k)), arm_b=(lerp(14, 30, k), lerp(12, 104, k)), item_a='date', head_pitch=0.45, lean=2)
    elif t < S_W0:                                   # разломил: две половинки расходятся
        k = ease_out(pk(t, S_BREAK, S_W0))
        yp = P(facing=1, arm_a=(lerp(30, 56, k), lerp(104, 44, k)), arm_b=(lerp(30, 50, k), lerp(104, 80, k)), item_a='date_half', item_b='date_half',
               head_pitch=0.3, lean=2, sx=1 + 0.02 * math.sin(k * 3.14))
    elif t < S_W1:
        wk = chars.walk(chars.step_phase(yx - YX, 85.0), facing=1, speed=0.8).with_(bob=2.0)
        yp = wk.with_(arm_a=(56, 8), arm_b=(14, 40), item_a='date_half', item_b='date_half', lean=3, head_pitch=0.3)
    else:
        k = ease_out(pk(t, S_W1, S_W1 + 0.25))
        back = ease_io(pk(t, S_GIVE + 0.1, S_GIVE + 0.5))
        yp = P(facing=1, arm_a=(lerp(50, 22, back), lerp(8, 20, back)), arm_b=(14, 40), item_a='date_half' if t < S_GIVE else None, item_b='date_half',
               lean=lerp(4, 1, back), head_pitch=0.3, head_tilt=2 * math.sin(t * 3.0))
    # Марьям: встаёт с подушки, подходит, принимает половинку, хлопает
    sit_pose = chars.sit_cross(facing=1).with_(head_pitch=1.0, shoulders=0.9)
    stand = ease_out(pk(t, 0.9, 1.4))
    if t < 1.4:
        mp = chars.lerp_pose(sit_pose, chars.idle(t, facing=1).with_(head_pitch=-0.2), stand)
        mp = mp.with_(facing=chars.turn(1, -1, pk(t, 1.2, 1.6)))
        mx, my = CUSH_X - 8 * stand, lerp(CUSH_SIT_Y, FY + 40, stand)
    elif t < 2.0:
        k = pk(t, 1.4, 2.0)
        mx, my = lerp(CUSH_X - 8, S_MX1, ease_io(k)), FY + 40
        mp = chars.walk(chars.step_phase((CUSH_X - 8) - mx, 85.0), facing=-1, speed=0.7).with_(bob=0, head_pitch=-0.15)
    elif t < S_GIVE + 0.2:
        mx, my = S_MX1, FY + 40
        mp = chars.idle(t, facing=-1).with_(arm_a=(64, 14), head_pitch=-0.15, head_tilt=2)
        if t >= S_GIVE:
            mp = mp.with_(item_a='date_half')
    else:
        mx, my = S_MX1, FY + 40
        mp = chars.clap((t - S_GIVE - 0.2) * 1.8, facing=-1).with_(item_a='date_half', bob=1.5 + 3 * amp)
    warm = 0.5 * ease_io(pk(t, 0.9, 2.4))
    c.back(ROOM, 'warm', warm)
    # кот: сидит у ноги Юсуфа, бежит следом и трётся о ноги
    kc = ease_io(pk(t, 0.85, 2.0))
    cat_x = lerp(CAT_X0 + 90, S_YX1 - 92, kc)
    if t < 0.85:
        cp = chars.cat_sit(t, facing=1)
    elif t < 2.0:
        cp = chars.cat_walk(chars.step_phase(cat_x - (CAT_X0 + 90), 62.0), facing=1)
    else:
        cp = chars.cat_rub(t, facing=1)
        cat_x += 8 * math.sin(t * 5.0)
    with c.world():
        draw_table(c.cv, 0)
        if t < 1.4:
            chars.MARYAM.draw(c.cv, mx, my, 1.0, mp, t)
            draw_cushion(c.cv)
        else:
            draw_cushion(c.cv)
            chars.MARYAM.draw(c.cv, mx, my, 1.0, mp, t)
        chars.YUSUF.draw(c.cv, yx, yy, ys, yp, t)
        chars.CAT.draw(c.cv, cat_x, FY + 46 if t >= 0.85 else FY + 10, 1.0, cp, t)
        if t > S_GIVE + 0.3:
            mxh, myh = chars.MARYAM.anchor('head_top', mx, my, 1.0, mp, t)
            chars.icon(c.cv, 'sparks', mxh, myh - 4, t, t0=S_GIVE + 0.35, size=1.0)
    c.front(ROOM)


def cam_share(t):
    k = ease_io(pk(t, 0.0, 3.9))
    return sets.Camera(lerp(600, 650, k), 1200, lerp(1.2, 1.27, k), t=t)


# ---------------------------------------------------------------- сборка
def sfx_hook(b):
    return [(0.05, 'whoosh', 0.35), (T_GRAB, 'rustle_paper', 0.75), (0.74, 'rustle_cloth', 0.85)]


def sfx_maryam_in(b):
    ev = [(t, 'step_carpet', 0.8) for t in chars.footfalls(M_X0, M_X1, M_T0, M_T1, 85)]
    ev.append((M_T1 + 0.1, 'exhale', 0.5))
    return ev


def sfx_sweat(b):
    return [(b.line_end[0] + 0.15, 'meow_short', 0.8)]


def sfx_poke(b):
    ev = [(t, 'step_carpet', 0.35) for t in (0.3, 0.6, 0.9)]
    ev += [(T_TOUCH, 'rustle_paper', 0.6), (T_HOP0 + 0.02, 'hop', 0.8), (T_HOP0 + 0.08, 'meow_scared', 0.95), (T_HOP1, 'thump', 0.5)]
    return ev


def sfx_leaves(b):
    return [(1.0, 'rustle_cloth', 0.35), (1.15, 'step_carpet', 0.5), (1.5, 'step_carpet', 0.5), (1.95, 'step_carpet', 0.4), (2.3, 'rustle_cloth', 0.5)]


def sfx_idea(b):
    return [(2.0, 'shimmer', 0.85)]


def sfx_memory(b):
    return [(0.1, 'pshik', 0.5), (1.5, 'rustle_cloth', 0.25), (3.2, 'rustle_cloth', 0.2), (b.line_end[0] + 0.1, 'whoosh', 0.25)]


def sfx_share(b):
    ev = [(S_BREAK + 0.02, 'knock', 0.6), (S_BREAK + 0.08, 'rustle_paper', 0.5), (S_GIVE, 'rustle_cloth', 0.45)]
    ev += [(t, 'step_carpet', 0.5) for t in chars.footfalls(YX, S_YX1, S_W0, S_W1, 85)]
    ev += [(t, 'clap', 0.5) for t in (2.3, 2.55, 2.8, 3.05)] + [(2.0, 'purr', 0.45, dict(dur=1.9))]
    return ev


BEATS = [
    pl.Beat('hook', b_hook, window=2.0, lead=0.15, pause=0.12, cam=cam_hook, sfx=sfx_hook,
            lines=[pl.Line('narrator', 'Последний финик... и его хочет не только Юсуф!', 'brisk, playful, intriguing, a bit faster')]),
    pl.Beat('maryam_in', b_maryam_in, window=3.0, lead=0.35, pause=0.1, cam=cam_maryam_in, trans='slide', sfx=sfx_maryam_in,
            lines=[pl.Line('maryam', 'А финики уже закончились?..', 'soft, hopeful but a little disappointed, voice trails off')]),
    pl.Beat('sweat', b_yusuf_sweat, window=3.0, lead=0.45, pause=0.8, cam=cam_sweat, trans='cut', sfx=sfx_sweat,
            lines=[pl.Line('yusuf', 'Э-э... закончились!', 'nervous, hesitant, quickly pretending, slightly cheeky')]),
    pl.Beat('poke', b_cat_poke, window=3.0, lead=0.0, pause=0.0, cam=cam_poke, trans='cut', sfx=sfx_poke),
    pl.Beat('leaves', b_maryam_leaves, window=3.2, lead=0.35, pause=1.5, cam=cam_leaves, trans='slide', sfx=sfx_leaves,
            lines=[pl.Line('maryam', 'Ничего...', 'very quiet, sad, resigned, almost a whisper')]),
    pl.Beat('idea', b_idea, window=3.0, lead=0.25, pause=0.3, cam=cam_idea, trans='cut', sfx=sfx_idea,
            lines=[pl.Line('narrator', 'И тут Юсуф вспомнил, чему учил дедушка.', 'gentle, with a hint of realization, slightly slower')]),
    pl.Beat('memory', b_memory, window=3.0, lead=0.45, pause=0.35, trans='cut', sfx=sfx_memory,
            lines=[pl.Line('hasan', 'Не уверует никто из вас, пока не пожелает брату того же, что желает себе.',
                           'serious, tender and warm, slow and clear, with a small pause after the comma')]),
    pl.Beat('share', b_share, window=3.0, lead=1.3, pause=0.8, cam=cam_share, trans='fade', trans_dur=0.4, sfx=sfx_share,
            lines=[pl.Line('maryam', 'Спасибо, Юсуф!', 'joyful, bright, happy')]),
]

SHORT = pl.Short('s01_last_date', 'Мультик, после которого ребёнок начинает делиться', BEATS, out_dir=os.path.join(HERE, 'out'))

if __name__ == '__main__':
    sys.exit(pl.main(SHORT))
