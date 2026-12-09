# -*- coding: utf-8 -*-
"""ШОРТС №5 «Башня из кубиков» (сдерживать гнев). Сценарий 5 из scenarios_9x16.md.
Запуск (из корня репозитория):
    python3 shorts/s05_block_tower/s05_block_tower.py --dry --still 1.0     # кадр без озвучки
    python3 shorts/s05_block_tower/s05_block_tower.py --preview --dry       # черновик 540x960
    python3 shorts/s05_block_tower/s05_block_tower.py                       # финал (озвучка из кэша)
Ключ для озвучки: GOOGLE_ENV_FILE (значение нигде не печатается).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, '/home/user/OpenChat')
sys.path.insert(0, HERE)
import skia
from shorts.common import pipeline as pl, chars, sets, paper as pp
import s05_block_tower_props as K

pp.STATE.oversample = 2.0        # крупные планы (zoom до ~1.9): спрайты запекаем крупнее
pp.STATE.layer_res = 1.3

ROOM = sets.ROOM
P = chars.Pose
lerp, clamp01 = pp.lerp, pp.clamp01
FY = K.BASE_Y
CX_, CT_, CW_ = K.CUSHION_X, K.cushion_top_y(), K.CUSHION_W

LINES = {d['id']: d for d in json.load(open(os.path.join(HERE, 'lines.json'), encoding='utf-8'))}


def line(i):
    d = LINES[i]
    return pl.Line(d['char'], d['text'], d.get('style', ''))


def ease(x):
    return pp.ease_in_out(clamp01(x))


def pk(t, a, b):
    return clamp01((t - a) / max(1e-6, b - a))


def mixp(a, b, k):
    return (lerp(a[0], b[0], k), lerp(a[1], b[1], k))


def bstart(c, name):
    for b in c.tl.beats:
        if b.name == name:
            return b
    raise KeyError(name)


# ------------------------------------------------------------------ настроение фона (по абсолютному времени, плавно)
def moods(c):
    T = c.T
    a0 = bstart(c, 'anger').t0
    g0 = bstart(c, 'grandpa').t0
    au = bstart(c, 'audhu')
    l0 = au.t0 + au.line_t[0]
    bd = bstart(c, 'build').t0
    red = 0.74 * ease(pk(T, a0 + 0.05, a0 + 1.05)) * (1 - 0.16 * ease(pk(T, g0, g0 + 4.0)))
    red *= 1 - ease(pk(T, l0 + 0.2, l0 + 2.9))
    blue = 0.80 * ease(pk(T, l0 + 1.2, l0 + 4.0)) * (1 - 0.45 * ease(pk(T, bd, bd + 2.0)))
    return red, blue


def bg(c):
    red, blue = moods(c)
    if red > 0.01:
        c.back(ROOM, 'anger', min(1.0, red * 1.3))
        sets._moodwash(c.cv, 'anger', 0.55 * red)
    else:
        c.back(ROOM)
    if blue > 0.01:
        sets._moodwash(c.cv, 'calm', min(1.0, blue * 1.45))
        sets._moodwash(c.cv, 'calm', 0.45 * blue)
    return red, blue


def draw_sorted(items):
    for _, fn in sorted(items, key=lambda it: it[0]):
        fn()


# ------------------------------------------------------------------ персонажи (позы)
MARYAM, YUSUF, CAT = chars.MARYAM, chars.YUSUF, chars.CAT
MY = 1512                       # линия ног Марьям (чуть дальше от камеры, чем башня)
M_X0 = 436                      # Марьям у башни (слева)
CAT_X0, CAT_Y0 = 728, 1526
CAT_HIDE_X = CX_ - 96
CAT_TOP_X = CX_ - 40
Y_X = 272                       # Юсуф после вбегания


def maryam_reach(t, x=M_X0, A=None):
    """Хук: Марьям на цыпочках тянет руку к верхнему кубику; кубик-жёлтый зажат в другой руке."""
    A = K.sway(t) if A is None else A
    x5, y5, _ = K.tower_pose(K.N_OLD - 1, K.N_OLD, A)
    tgt = (x5 - 20, y5 - 12)
    low = (x5 - 120, y5 + 120)
    r = ease(pk(t, 0.0, 0.62))
    rise = ease(pk(t, 0.0, 0.55))
    base = P(facing=1, bob=17 * rise, lean=5 * rise, head_pitch=-0.55 * rise, arm_b=(34, 96), item_b='cube:' + K.CUBE_DYE)
    return K.reach(MARYAM, base, x, MY, 1.0, mixp(low, tgt, r), t)


def maryam_scared(t, x=M_X0):
    """Обвал: подскок испуга, затем сжимается и прижимает кубик к груди (t - от начала обвала)."""
    pf = maryam_reach(K.T_FREEZE + 0.3, x, A=K.A_FREEZE)
    k = pk(t, 0.16, 0.8)
    hop = chars.scared_hop(k, facing=1).with_(item_b='cube:' + K.CUBE_DYE, arm_b=(34, 96))
    w = ease(pk(t, 0.14, 0.30))
    p = chars.lerp_pose(pf, hop, w)
    settle = ease(pk(t, 0.8, 1.25))
    rest = chars.hand_on_chest(facing=1).with_(shoulders=0.7, head_pitch=0.55, item_b='cube:' + K.CUBE_DYE, arm_b=(34, 96))
    return chars.lerp_pose(p, rest, settle)


def yusuf_anger(T, t, amp, lean_kick=0.0):
    tr = math.sin(T * 41.0) * 0.7 + math.sin(T * 27.0) * 0.5
    return P(facing=1, arm_a=(15, 6), arm_b=(15, 6), lean=3.5 + 5 * amp + lean_kick, head_pitch=0.3, shoulders=0.5,
             head_tilt=-2 + 1.2 * tr, bob=0.8 * tr + 2.0 * amp, sy=1.0)


def cat_pose_scared(k, t, facing=-1):
    return chars.cat_arch(k, facing=facing, t=t)


def draw_cat(cv, x, y, pose, t, scale=1.0):
    return CAT.draw(cv, x, y, scale, pose, t)


def sweat_icon(cv, x, y, T, t0, size=0.9, side=1):
    chars.icon(cv, 'sweat', x, y, T, t0=t0, size=size, side=side)


# ------------------------------------------------------------------ БИТ 1: хук
def cam_hook(t):
    return sets.cam_keys(t, [(0.0, sets.Camera(530, 1352, 1.46)), (K.T_FREEZE, sets.Camera(528, 1348, 1.58)), (2.3, sets.Camera(526, 1342, 1.7))])


def b_hook(c):
    t, cv = c.t, c.cv
    bg(c)
    A = K.sway(t)
    with c.world():
        K.draw_tower(cv, K.N_OLD, A)
        draw_cat(cv, CAT_X0, CAT_Y0, chars.cat_tail_wag(t, facing=-1, freq=1.6, amp=18).with_(head_turn=-0.6), t)
        K.draw_cushion(cv)
        pm = maryam_reach(t)
        MARYAM.draw(cv, M_X0, MY, 1.0, pm, t)
        if t >= K.T_FREEZE:       # стоп-кадр: короткие штрихи «толчка» у верхнего кубика
            x5, y5, _ = K.tower_pose(K.N_OLD - 1, K.N_OLD, K.A_FREEZE)
            a = clamp01((t - K.T_FREEZE) / 0.12)
            for ang, r0, r1 in ((-150, 44, 70), (-120, 48, 78), (-30, 46, 72), (-60, 50, 80)):
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                pp.ink(cv, [(x5 + ca * r0, y5 - 26 + sa * r0), (x5 + ca * (r0 + (r1 - r0) * a), y5 - 26 + sa * (r0 + (r1 - r0) * a))],
                       w=4.0, color='terra2', a=0.85)
    c.front(ROOM)


def sfx_hook(b):
    return [(0.10, K.creak(0.55, 0.9, 1), 0.8), (0.55, K.creak(0.42, 0.8, 2), 0.7), (0.25, 'rustle_cloth', 0.35)]


# ------------------------------------------------------------------ БИТ 2: обвал
def cam_crash(t):
    return sets.cam_keys(t, [(0.0, sets.Camera(526, 1342, 1.7)), (0.28, sets.Camera(526, 1342, 1.7)), (1.9, sets.Camera(560, 1270, 1.1)),
                             (2.8, sets.Camera(540, 1250, 1.06))])


Y_RUN = (1.5, 2.6)               # Юсуф вбегает слева


def yusuf_run_x(t):
    return lerp(-110, Y_X, ease(pk(t, *Y_RUN)))


def b_crash(c):
    t, cv = c.t, c.cv
    bg(c)
    col = K.collapse()
    with c.world():
        items = []
        ck = pk(t, 0.18, 0.5)
        items.append((CAT_Y0, lambda: draw_cat(cv, CAT_X0, CAT_Y0, cat_pose_scared(ease(ck), t).with_(bob=36 * math.sin(math.pi * pk(t, 0.2, 0.62))), t)))
        items.append((1538, lambda: K.draw_cushion(cv)))
        mx = M_X0 - 36 * ease(pk(t, 0.2, 1.0))
        items.append((MY, lambda: MARYAM.draw(cv, mx, MY, 1.0, maryam_scared(t, mx), t)))
        yx = yusuf_run_x(t)
        if t > Y_RUN[0] - 0.05:
            dist = yx + 110
            running = t < Y_RUN[1] - 0.12
            if running:
                yp = chars.run(chars.step_phase(dist, 120.0), facing=1)
            else:
                yp = P(facing=1, lean=-5 * (1 - ease(pk(t, Y_RUN[1] - 0.12, Y_RUN[1] + 0.3))), arm_a=(30, 20), arm_b=(30, 20), head_pitch=0.2)
            items.append((FY + 6, lambda: YUSUF.draw(cv, yx, FY + 6, 1.0, yp, t)))
        for i in range(col.n):
            x, y, a, sx, sy = col.state(i, t)
            items.append((y, lambda i=i, x=x, y=y, a=a, sx=sx, sy=sy: K.draw_cube(cv, x, y, a, K.TOWER_COLS[i % len(K.TOWER_COLS)], sx, sy)))
        draw_sorted(items)
    c.front(ROOM)


def sfx_crash(b):
    col = K.collapse()
    ev = [(0.16, 'cubes', 0.75, dict(dur=0.5)), (0.34, 'meow_scared', 0.7)]
    for j, (ti, v, x) in enumerate(col.impacts):
        ev.append((ti, K.knock(j), min(1.0, 0.25 + v / 1100.0) * 0.9))
    ev += [(tt, 'step_carpet', 0.6) for tt in chars.footfalls(-110, Y_X, Y_RUN[0], Y_RUN[1] - 0.12, 120)]
    return ev


# ------------------------------------------------------------------ БИТ 3: гнев
def cam_anger(t):
    return sets.cam_keys(t, [(0.0, sets.Camera(390, 1262, 1.22)), (4.4, sets.Camera(375, 1250, 1.42))])


def pile(cv, skip=()):
    col = K.collapse()
    col.draw(cv, 99.0, skip=skip)


def b_anger(c):
    t, cv, T = c.t, c.cv, c.T
    amp = c.talk('yusuf')
    bg(c)
    a0 = bstart(c, 'anger').t0
    kick = 7 * math.exp(-max(0.0, c.since(0)) * 5.0) if c.since(0) > 0 else 0.0
    yp = yusuf_anger(T, t, amp, kick)
    with c.world():
        items = []
        items.append((CAT_Y0, lambda: draw_cat(cv, CAT_X0, CAT_Y0, chars.cat_arch(0.55, facing=-1, t=t).with_(ears=1.0), t)))
        items.append((1538, lambda: K.draw_cushion(cv)))
        mx = 480 + 18 * ease(pk(t, 0.3, 3.5))
        mp = chars.shoulders_drop(facing=-1).with_(head_pitch=1.0, arm_a=(-22, 128), arm_b=(6, 8), item_a='cube:' + K.CUBE_DYE, sy=0.985,
                                                   head_tilt=-3 + 1.4 * math.sin(T * 9))
        items.append((MY, lambda: MARYAM.draw(cv, mx, MY, 1.0, mp, t)))
        items.append((FY + 6, lambda: YUSUF.draw(cv, Y_X, FY + 6, 1.0, yp, t)))
        items.append((1400, lambda: pile(cv)))
        draw_sorted(items)
        hx, hy = YUSUF.anchor('head_top', Y_X, FY + 6, 1.0, yp, t)
        chars.icon(cv, 'steam', hx, hy - 6, T, t0=a0 + 0.35, size=1.25)
    c.front(ROOM)


def sfx_anger(b):
    return [(0.45, K.hiss(2.6, 0.55), 0.8), (b.line_t[0] + 0.05, 'rustle_cloth', 0.3)]


# ------------------------------------------------------------------ БИТ 4: Марьям прячется
M_HIDE_X = CX_ + 4


def peek_pose(shy=1.0, tilt=0.0, k=1.0):
    """Марьям за подушкой: над краем видна только макушка платка (~28 px). k: 0 - стоит, 1 - прижалась."""
    return P(facing=1, crouch=max(0.0, 0.45 - 0.5 * k), head_pitch=0.05 + 0.1 * k, shoulders=0.12 * k, head_tilt=tilt, arm_a=(-22, 128), arm_b=(6, 8), lean=2)


def maryam_hide_pose(t, T):
    run_k = pk(t, 0.12, 1.05)
    if run_k < 1.0:
        x = lerp(500, M_HIDE_X, ease(run_k))
        dist = x - 500
        p = chars.run(chars.step_phase(dist, 110.0), facing=1).with_(item_b='cube:' + K.CUBE_DYE)
        return x, p
    sink = ease(pk(t, 1.05, 1.5))
    return M_HIDE_X, peek_pose(1.0, 3 * math.sin(T * 5.0), sink)


def cam_hide(t):
    return sets.cam_keys(t, [(0.0, sets.Camera(560, 1255, 1.12)), (2.7, sets.Camera(620, 1262, 1.2))])


def b_hide(c):
    t, cv, T = c.t, c.cv, c.T
    bg(c)
    a0 = bstart(c, 'anger').t0
    yp = yusuf_anger(T, t, 0.0, 0.0).with_(head_turn=0.5)
    mx, mp = maryam_hide_pose(t, T)
    with c.world():
        items = []
        # кот ныряет за подушку: прыжок и затем прижимается у её края
        ck = ease(pk(t, 0.45, 1.05))
        cx = lerp(CAT_X0, CAT_HIDE_X, ck)
        hop = 44 * math.sin(math.pi * pk(t, 0.45, 1.05))
        items.append((CAT_Y0, lambda: draw_cat(cv, cx, CAT_Y0, chars.cat_arch(0.8 * (1 - ck) + 0.3, facing=-1 if ck < 0.5 else 1, t=t).with_(bob=hop, ears=1.0), t)))
        items.append((M_HIDE_X and MY - 0.1, lambda: MARYAM.draw(cv, mx, MY, 1.0, mp, t)))
        items.append((1538, lambda: K.draw_cushion(cv)))
        items.append((FY + 6, lambda: YUSUF.draw(cv, Y_X, FY + 6, 1.0, yp, t)))
        items.append((1400, lambda: pile(cv)))
        draw_sorted(items)
        hx, hy = YUSUF.anchor('head_top', Y_X, FY + 6, 1.0, yp, t)
        chars.icon(cv, 'steam', hx, hy - 6, T, t0=a0 + 0.35, size=1.25)
        if t > 1.5:
            sweat_icon(cv, M_HIDE_X, CT_ - 40, T, bstart(c, 'hide').t0 + 1.5, size=0.9, side=-1)
    c.front(ROOM)


def sfx_hide(b):
    ev = [(tt, 'step_carpet', 0.5) for tt in chars.footfalls(500, M_HIDE_X, 0.12, 1.05, 110)]
    return ev + [(0.55, 'meow_scared', 0.8), (0.9, 'rustle_cloth', 0.5)]


# ------------------------------------------------------------------ БИТ 5: дедушка в круглой рамке
FRAME_C, FRAME_R = (660, 722), 184
Y_STEP = (0.12, 0.5)
YG_X = 312


def cam_grandpa(t):
    return sets.cam_keys(t, [(0.0, sets.Camera(590, 1236, 1.18)), (6.0, sets.Camera(600, 1226, 1.24))])


def grandpa_gesture(t, amp):
    """Дедушка: ладонь мягко прижимает воздух вниз («сядь»), на «не гневайся» - поднятый палец."""
    d = math.sin(t * 2 * math.pi * 0.9)
    return P(facing=-1, arm_a=(74 + 14 * d, 18), arm_b=(26, 50), item_b='beads', lean=1.5, head_tilt=2 * amp - 1, bob=2.0 * amp, head_pitch=0.08)


def grandpa_finger(t, amp):
    return P(facing=-1, arm_a=(104, 74), arm_b=(26, 50), item_a='finger_up', item_b='beads', head_tilt=2 + amp, bob=2.0 * amp, head_pitch=0.0)


def frame_inner(c, t):
    def fn(cv, cx, cy, R):
        cv.drawRect(skia.Rect(cx - R, cy - R, cx + R, cy + R), pp.P(pp.mix('sky', 'cream', 0.55), 1.0))
        pp.part(cv, pp.ellipse(cx + R * 0.45, cy - R * 0.45, R * 0.25, R * 0.25, seed=61), 'glow', seed=61, lift=0, line_w=0, line_a=0, rim=False, edge=False)
        pp.part(cv, pp.blob(cx - R * 0.2, cy + R * 0.95, R * 1.2, R * 0.42, seed=62, lobes=3, amt=0.05), 'olive', seed=62, lift=3, line_w=2.0)
        pp.part(cv, pp.blob(cx + R * 0.5, cy + R * 1.05, R * 1.0, R * 0.40, seed=63, lobes=3, amt=0.05), 'sand', seed=63, lift=3, line_w=2.0)
        amp = c.talk('hasan')
        fin = c.line_active(0) and c.since(0) > c.beat.line_end[0] - c.beat.line_t[0] - 1.55
        pose = grandpa_finger(c.T, amp) if fin else grandpa_gesture(c.T, amp)
        chars.HASAN.draw(cv, cx + 14, cy + R * 0.82, 0.47, pose, c.T)
    return fn


def b_grandpa(c):
    t, cv, T = c.t, c.cv, c.T
    bg(c)
    a0 = bstart(c, 'anger').t0
    kw = ease(pk(t, *Y_STEP))
    yx = lerp(Y_X, YG_X, kw)
    if t < Y_STEP[1]:
        yp = chars.walk(chars.step_phase(yx - Y_X, 85.0), facing=1).with_(arm_a=(15, 6), arm_b=(15, 6), lean=5, head_pitch=0.3, shoulders=0.5)
    else:
        hold = ease(pk(t, Y_STEP[1], Y_STEP[1] + 0.25))
        yp = yusuf_anger(T, t, 0.0).with_(lean=3.5 - 2.0 * hold, shoulders=0.5 - 0.15 * hold, head_pitch=0.3 - 0.15 * hold, lift_a=7 * (1 - hold) * 0 + 0)
        yp = yp.with_(arm_a=(15 + 12 * hold, 6), arm_b=(15 + 12 * hold, 6))
    with c.world():
        items = []
        items.append((CAT_Y0, lambda: draw_cat(cv, CAT_HIDE_X, CAT_Y0, chars.cat_ears_back(facing=1).with_(bob=0), t)))
        mp = peek_pose()
        items.append((MY - 0.1, lambda: MARYAM.draw(cv, M_HIDE_X, MY, 1.0, mp, t)))
        items.append((1538, lambda: K.draw_cushion(cv)))
        items.append((FY + 6, lambda: YUSUF.draw(cv, yx, FY + 6, 1.0, yp, t)))
        items.append((1400, lambda: pile(cv)))
        draw_sorted(items)
        hx, hy = YUSUF.anchor('head_top', yx, FY + 6, 1.0, yp, t)
        chars.icon(cv, 'steam', hx, hy - 6, T, t0=a0 + 0.35, size=1.25)
        sweat_icon(cv, M_HIDE_X, CT_ - 40, T, bstart(c, 'hide').t0 + 1.5, size=0.9, side=-1)
    # рамка-воспоминание поверх сцены (резкая): пузырьки-«мысли» от головы Юсуфа, затем круг
    k = min(pp.spring((t - 0.42) / 0.55 * 1.0, freq=1.0, zeta=0.5), 1.08) if t > 0.42 else 0.0
    sx_, sy_ = c.cam.to_screen(hx, hy)
    fn = frame_inner(c, t)

    def draw_frame(cv2):
        bub = [(lerp(sx_ + 62, FRAME_C[0] - FRAME_R - 70, 0.0), sy_ - 4, 16), (sx_ + 120, sy_ - 52, 25), (sx_ + 195, sy_ - 112, 36)]
        K.memory_frame(cv2, FRAME_C[0], FRAME_C[1], FRAME_R, k, t, fn, bubbles=bub if k > 0.05 else None)
    c.sharp(draw_frame)


def sfx_grandpa(b):
    return [(0.22, 'step_carpet', 0.6), (0.44, 'shimmer', 0.9), (0.2, 'rustle_cloth', 0.3)]


# ------------------------------------------------------------------ БИТ 6: Юсуф садится, вдох, «Аузу...», голубой фон
AU_X = YG_X
SIT_Y = FY + 14


def yusuf_audhu(t, l0, l1, T):
    """Садится на ковёр, вдох, читает сидя, выдох. l0/l1 - начало/конец реплики в бите."""
    stand = yusuf_anger(T, t, 0.0).with_(lean=1.5, shoulders=0.35, head_pitch=0.15, arm_a=(27, 6), arm_b=(27, 6))
    sit_rest = chars.sit_cross(facing=1).with_(arm_a=(14, 28), arm_b=(14, 28), lean=1.5, head_pitch=0.1)
    s = ease(pk(t, 0.05, 0.68))
    p = chars.lerp_pose(stand, sit_rest, s)
    p = p.with_(bob=p.bob + 10 * math.sin(math.pi * pk(t, 0.45, 0.8)) * 0.0)
    inh = ease(pk(t, 0.62, 1.12))                       # вдох: плечи вверх, грудь вперёд, взгляд чуть вверх
    exh = ease(pk(t, l1 + 0.0, l1 + 0.85))               # выдох
    held = inh * (1 - exh)
    p = p.with_(bob=p.bob + 7 * held, lean=p.lean - 3.5 * held, head_pitch=p.head_pitch - 0.45 * held, shoulders=p.shoulders * (1 - 0.8 * held) - 0.0,
                arm_a=(p.arm_a[0] + 5 * held, p.arm_a[1] + 6 * held), arm_b=(p.arm_b[0] + 5 * held, p.arm_b[1] + 6 * held))
    # после выдоха: плечи опущены, голова чуть склонена, ровная спокойная посадка
    p = p.with_(shoulders=p.shoulders + 0.30 * exh, head_pitch=p.head_pitch + 0.10 * exh)
    return p


def cam_audhu(t):
    return sets.cam_keys(t, [(0.0, sets.Camera(540, 1250, 1.16)), (5.9, sets.Camera(570, 1240, 1.26))])


def b_audhu(c):
    t, cv, T = c.t, c.cv, c.T
    l0, l1 = c.beat.line_t[0], c.beat.line_end[0]
    red, blue = bg(c)
    a0 = bstart(c, 'anger').t0
    yp = yusuf_audhu(t, l0, l1, T)
    sit = clamp01(yp.sit)
    y_ground = lerp(FY + 6, SIT_Y, ease(pk(t, 0.05, 0.68)))
    with c.world():
        items = []
        ear = clamp01(1 - blue / 0.55)
        items.append((CAT_Y0, lambda: draw_cat(cv, CAT_HIDE_X, CAT_Y0, chars.cat_ears_back(facing=1).with_(ears=ear), t)))
        mp = peek_pose(1.0, 0.0, 0.5 + 0.5 * ear)
        items.append((MY - 0.1, lambda: MARYAM.draw(cv, M_HIDE_X, MY, 1.0, mp, t)))
        items.append((1538, lambda: K.draw_cushion(cv)))
        items.append((y_ground, lambda: YUSUF.draw(cv, AU_X, y_ground, 1.0, yp, t)))
        items.append((1400, lambda: pile(cv)))
        draw_sorted(items)
        hx, hy = YUSUF.anchor('head_top', AU_X, y_ground, 1.0, yp, t)
        steam_off = bstart(c, 'audhu').t0 + l0 + 1.5
        chars.icon(cv, 'steam', hx, hy - 6, T, t0=a0 + 0.35, t1=steam_off, size=1.25)
        chars.icon(cv, 'sparks', hx, hy - 16, T, t0=bstart(c, 'audhu').t0 + l1 + 0.3, t1=bstart(c, 'audhu').t0 + c.dur - 0.05, size=0.95)
    c.front(ROOM)


def sfx_audhu(b):
    return [(0.18, 'rustle_cloth', 0.4), (0.62, 'thump', 0.30), (0.60, K.inhale(0.55, 0.5), 0.9),
            (b.line_end[0] + 0.02, 'exhale', 0.8, dict(dur=1.5))]


# ------------------------------------------------------------------ БИТ 7: Марьям выглядывает и протягивает кубик
SORRY_X = 506
S_OUT, S_ARR, S_GIVE = 0.5, 2.1, 2.85


def cam_sorry(t):
    return sets.cam_keys(t, [(0.0, sets.Camera(610, 1262, 1.12)), (4.4, sets.Camera(590, 1252, 1.06))])


def b_sorry(c):
    t, cv, T = c.t, c.cv, c.T
    bg(c)
    amp = c.talk('maryam')
    # --- Марьям: выглядывает, выходит из-за подушки, идёт к Юсуфу, протягивает кубик
    if t < S_OUT:
        k_ = ease(pk(t, 0.0, S_OUT))
        mx, mp = M_HIDE_X, peek_pose(1.0, -4, 1.0 - 0.6 * k_).with_(crouch=0.0)
    else:
        mx = lerp(M_HIDE_X, SORRY_X, ease(pk(t, S_OUT, S_ARR)))
        if t < S_ARR - 0.02:
            mp = chars.walk(chars.step_phase(M_HIDE_X - mx, 70.0), facing=-1, speed=0.9).with_(head_pitch=0.2, arm_a=(78, 8), arm_b=(18, 30), lean=1.5)
        else:
            give = 1 - ease(pk(t, S_GIVE, S_GIVE + 0.6))
            mp = chars.hold_out(None, facing=-1).with_(arm_a=(lerp(26, 78, give), 8), arm_b=(14, 24), head_pitch=0.3 + 0.2 * (1 - give),
                                                      head_tilt=-3 + 2.5 * amp, bob=1.5 * amp)
    mh = MARYAM.anchor('hand_a', mx, MY, 1.0, mp, t)
    # --- Юсуф сидит спокойно; тянется к кубику Марьям и берёт его
    ysit = chars.sit_cross(facing=1).with_(arm_a=(14, 28), arm_b=(14, 28), lean=1.5, head_pitch=-0.05, shoulders=0.1)
    if t > S_ARR + 0.1:
        take = ease(pk(t, S_ARR + 0.15, S_GIVE))
        back = ease(pk(t, S_GIVE + 0.05, S_GIVE + 0.7))
        rest = (AU_X + 72, SIT_Y - 120)
        tgt = mixp(mixp((AU_X + 72, SIT_Y - 60), (mh[0], mh[1]), take), rest, back)
        ysit = K.reach(YUSUF, ysit.with_(lean=1.5 + 5 * take * (1 - back)), AU_X, SIT_Y, 1.0, tgt, t)
    if t < S_GIVE:
        mp = mp.with_(item_a=None)
    with c.world():
        items = []
        cat_p = chars.cat_tail_wag(t, facing=1, freq=1.4, amp=14).with_(ears=-0.2, head_turn=0.5)
        items.append((CAT_Y0, lambda: draw_cat(cv, CAT_HIDE_X, CAT_Y0, cat_p, t)))
        items.append((MY - 0.1 if t < S_OUT + 0.5 else MY + 3, lambda: MARYAM.draw(cv, mx, MY, 1.0, mp, t)))
        items.append((1538, lambda: K.draw_cushion(cv)))
        items.append((SIT_Y, lambda: YUSUF.draw(cv, AU_X, SIT_Y, 1.0, ysit, t)))
        items.append((1400, lambda: pile(cv)))
        draw_sorted(items)
        if t < S_GIVE and t > S_ARR - 0.5:       # кубик на ладони у Марьям
            K.draw_cube(cv, mh[0] - 4, mh[1] + 2, 0, K.CUBE_DYE)
        elif t < S_ARR - 0.5:
            K.draw_cube(cv, mh[0], mh[1] + 2, 0, K.CUBE_DYE)
        else:
            hx, hy = YUSUF.anchor('hand_a', AU_X, SIT_Y, 1.0, ysit, t)
            K.draw_cube(cv, hx + 4, hy + 2, 0, K.CUBE_DYE)
        if t < S_OUT + 0.2:
            sweat_icon(cv, M_HIDE_X, CT_ - 40, T, bstart(c, 'hide').t0 + 1.5, size=0.9, side=-1)
    c.front(ROOM)


def sfx_sorry(b):
    ev = [(tt, 'step_carpet', 0.5) for tt in chars.footfalls(M_HIDE_X, SORRY_X, S_OUT, S_ARR - 0.02, 70)]
    return ev + [(0.3, 'rustle_cloth', 0.4), (S_GIVE, 'rustle_cloth', 0.4)]


# ------------------------------------------------------------------ БИТ 8: строят вместе, кот кладёт мячик
Y_HOME, M_HOME = 470, 676
PLACE = [('y', 0.66), ('m', 1.30), ('y', 1.86), ('m', 2.42), ('y', 2.98), ('m', 3.54), ('y', 4.10)]
T_CAT_JUMP, T_CAT_LAND = 2.55, 3.2
T_THROW, T_BALL_REST = 4.62, 5.12
END_BUILD = 6.0
SC_C = 26 * K.CUBE_SC           # половина высоты кубика (центр над основанием)


def build_cubes():
    """Какие кубики из кучи берут Юсуф (слева) и Марьям (справа). Слот 0 - жёлтый кубик Марьям."""
    order = sorted(range(K.N_OLD), key=lambda i: K.collapse().rest[i][0])
    left, right = order[:3], order[3:]
    return {2: left[2], 4: left[1], 6: left[0], 1: right[0], 3: right[1], 5: right[2]}


BUILD_PICK = build_cubes()


def slot_col(k):
    return K.CUBE_DYE if k == 0 else K.TOWER_COLS[BUILD_PICK[k] % len(K.TOWER_COLS)]


def slot_xy(k):
    x, y, r = K.tower_pose(k, K.N_NEW, 0.0)
    return x, y


def tower_wobble(t):
    d = t - PLACE[-1][1]
    return 5.0 * pp.damped(d, 1.0, 2.3, 2.6) if d > 0 else 0.0


def person(who, t, T):
    """Юсуф ('y') / Марьям ('m') в сцене стройки -> (x, y_ground, поза, центр кубика в руке или None, k_берёт_с_кучи)."""
    rig = YUSUF if who == 'y' else MARYAM
    home = Y_HOME if who == 'y' else M_HOME
    hf = 1 if who == 'y' else -1
    gy = FY + 6 if who == 'y' else MY + 4
    hh = 236 if who == 'y' else 150            # высота руки при переноске
    col = K.collapse()
    ev = [(k, tp) for k, (w, tp) in enumerate(PLACE) if w == who]
    cur = None
    for i, (k, tp) in enumerate(ev):
        t0 = 0.0 if i == 0 else ev[i - 1][1] + 0.18
        if t0 <= t < tp + 0.18:
            cur = (k, tp, t0)
    if cur is None:
        last = PLACE[-1][1]
        base = chars.idle(T, facing=hf).with_(head_pitch=-0.3, arm_a=(14, 8), arm_b=(14, 8))
        if t > last + 0.25:
            base = chars.clap(T * 1.4, facing=hf) if who == 'm' else chars.arms_up(facing=hf).with_(head_pitch=-0.45, arm_a=(126 + 14 * math.sin(T * 6.5), 20), arm_b=(126 - 14 * math.sin(T * 6.5), 20))
        return home, gy, base, None
    k, tp, t0 = cur
    slot_c = (slot_xy(k)[0], slot_xy(k)[1] - SC_C)
    if k == 0:                   # Юсуф встаёт с жёлтым кубиком из сидячей позы и ставит основание башни
        su = ease(pk(t, 0.0, 0.36))
        x = lerp(AU_X, Y_HOME, ease(pk(t, 0.18, 0.5)))
        y = lerp(SIT_Y, gy, su)
        sit = chars.sit_cross(facing=1).with_(arm_a=(14, 28), arm_b=(14, 28), lean=1.5, head_pitch=-0.05, shoulders=0.1)
        stand = chars.idle(T, facing=1).with_(head_pitch=0.15)
        if 0.18 < t < 0.5:
            base = chars.walk(chars.step_phase(x - AU_X, 85.0), facing=1).with_(head_pitch=0.15)
        else:
            base = chars.lerp_pose(sit, stand, su)
        cr = ease(pk(t, 0.46, 0.62)) * (1 - ease(pk(t, tp + 0.02, tp + 0.16)))
        base = base.with_(crouch=cr, lean=base.lean + 14 * cr, arm_b=(14, 10) if t > 0.18 else base.arm_b)
        carry = (x + 44, y - 130)
        tgt = mixp((AU_X + 72, SIT_Y - 120), carry, ease(pk(t, 0.0, 0.3)))
        tgt = mixp(tgt, slot_c, ease(pk(t, 0.44, tp)))
        if t >= tp:
            tgt = mixp(slot_c, (x + 40, y - 80), ease(pk(t, tp + 0.02, tp + 0.18)))
        pose = K.reach(rig, base, x, y, 1.0, tgt, T)
        return x, y, pose, (tgt if t < tp else None)
    xc, yc = col.rest[BUILD_PICK[k]]
    cube_c = (xc, yc - SC_C)
    x_start = SORRY_X if (who == 'm' and k == 1) else home
    xp = max(home - 150, min(home + 150, xc - (52 if xc > home else -52)))
    fp = 1 if xc > xp else -1
    d1 = max(0.22, abs(xp - x_start) / 320.0)
    d2, d3, d4, d5 = 0.16, 0.20, max(0.16, abs(xp - home) / 320.0), 0.20
    tot = d1 + d2 + d3 + d4 + d5
    sc = (tp - t0) / tot
    b1, b2, b3, b4 = d1 * sc, (d1 + d2) * sc, (d1 + d2 + d3) * sc, (d1 + d2 + d3 + d4) * sc
    u = t - t0
    carry_p = lambda xx, ff: (xx + ff * 40, gy - hh)
    if u < b1:
        w_ = ease(u / b1)
        x = lerp(x_start, xp, w_)
        ff = 1 if xp > x_start else -1
        pose = chars.walk(chars.step_phase(x - x_start, 85.0), facing=ff, speed=0.9).with_(lean=3, head_pitch=0.2)
        return x, gy, pose, None
    if u < b3:
        x = xp
        sit = ease(pk(u, b1, b1 + 0.12 * sc)) * (1 - ease(pk(u, b2, b3)))
        base = P(facing=fp, sit=sit, lean=(10 if who == 'y' else 6) * sit, head_pitch=0.3 * sit)
        tgt = mixp(carry_p(x, fp), cube_c, ease(pk(u, b1, b1 + 0.14 * sc))) if u < b2 else mixp(cube_c, carry_p(x, fp), ease(pk(u, b2, b3)))
        pose = K.reach(rig, base, x, gy + 8 * sit, 1.0, tgt, T)
        return x, gy + 8 * sit, pose, (tgt if u >= b1 + 0.14 * sc else None)
    if u < b4:
        wb = ease(pk(u, b3, b4))
        x = lerp(xp, home, wb)
        ff = 1 if home > xp else -1
        if abs(home - xp) < 6:
            ff = hf
        base = chars.walk(chars.step_phase(x - xp, 85.0), facing=ff, speed=0.9).with_(head_pitch=0.0)
        pose = K.reach(rig, base, x, gy, 1.0, carry_p(x, ff), T)
        return x, gy, pose, carry_p(x, ff)
    rch = ease(pk(u, b4, tp - t0))
    need = max(0.0, (gy - slot_c[1]) - (170 if who == 'm' else 300))
    base = P(facing=hf, bob=(min(26.0, 8 + need * 0.35) * rch), lean=5 * rch, head_pitch=-0.35 * rch)
    tgt = mixp(carry_p(home, hf), slot_c, rch)
    if t >= tp:
        tgt = mixp(slot_c, (home + hf * 36, gy - 90), ease(pk(t, tp + 0.02, tp + 0.18)))
    pose = K.reach(rig, base, home, gy, 1.0, tgt, T)
    return home, gy, pose, (tgt if t < tp else None)


def b_build(c):
    t, cv, T = c.t, c.cv, c.T
    bg(c)
    amp = c.talk('yusuf')
    placed = {k: t - tp for k, (w, tp) in enumerate(PLACE) if t >= tp}
    col = K.collapse()
    taken = {BUILD_PICK[k] for k in placed if k in BUILD_PICK}
    figs = []
    for who in ('y', 'm'):
        x, gy, pose, cube_c = person(who, t, T)
        rig = YUSUF if who == 'y' else MARYAM
        if who == 'y':
            pose = pose.with_(head_tilt=pose.head_tilt + 2.5 * amp, bob=pose.bob + 1.5 * amp)
        figs.append((who, rig, x, gy, pose, cube_c))
    # какой кубик несут: определяем по текущему окну (берём из кучи и скрываем кубик в куче)
    carried = []
    for (who, rig, x, gy, pose, cube_c) in figs:
        if cube_c is None:
            continue
        ev = [(k, tp) for k, (w, tp) in enumerate(PLACE) if w == who]
        kk = None
        for i, (k, tp) in enumerate(ev):
            t0 = 0.0 if i == 0 else ev[i - 1][1] + 0.18
            if t0 <= t < tp:
                kk = k
        if kk is None:
            continue
        h = rig.anchor('hand_a', x, gy, 1.0, pose, T)
        carried.append((kk, h[0], h[1]))
        if kk in BUILD_PICK:
            taken.add(BUILD_PICK[kk])
    # кот: ныряет из-за подушки на верхушку и кладёт мячик
    jk = pk(t, T_CAT_JUMP, T_CAT_LAND)
    if t < T_CAT_JUMP:
        cx, cy_, cpose = CAT_HIDE_X, CAT_Y0, chars.cat_tail_wag(T, facing=1, freq=1.6, amp=14).with_(head_turn=0.4, ears=-0.1)
    elif t < T_CAT_LAND:
        cx = lerp(CAT_HIDE_X, CAT_TOP_X, ease(jk))
        cy_ = lerp(CAT_Y0, CT_ + 6, ease(jk)) - 130 * math.sin(math.pi * jk)
        cpose = chars.cat_jump(jk, facing=-1 if jk > 0.35 else 1).with_(bob=0)
    else:
        cx, cy_ = CAT_TOP_X, CT_ + 6
        thr = pk(t, T_THROW - 0.5, T_THROW)
        pv = ease(thr) if t < T_THROW + 0.2 else 1.0 - ease(pk(t, T_THROW + 0.2, T_THROW + 0.6))
        cpose = chars.cat_paw_reach(pv, facing=-1).with_(tail_wag=14 if t > T_BALL_REST else 6, tail_freq=1.6 if t > T_BALL_REST else 0.8)
        if t > T_BALL_REST + 0.2:
            cpose = chars.cat_tail_wag(T, facing=-1, freq=2.2, amp=22).with_(ears=-0.4, head_turn=-0.4)

    def draw_tower_now():
        for i in range(K.N_NEW):
            if i not in placed:
                continue
            x_, y_, r_ = K.tower_pose(i, K.N_NEW, tower_wobble(t))
            sq = pp.damped(placed[i], 1.0, 4.2, 9.0) * 0.5
            K.draw_cube(cv, x_, y_ + 6 * sq, r_, slot_col(i), 1 + 0.06 * sq, 1 - 0.10 * sq)

    with c.world():
        items = [(CAT_Y0 if t < T_CAT_LAND else 1537, lambda: draw_cat(cv, cx, cy_, cpose, T)),
                 (1538, lambda: K.draw_cushion(cv)), (FY - 1, draw_tower_now), (1400, lambda: pile(cv, skip=taken))]
        for (kk, hx, hy) in carried:
            items.append((FY + 0.5, lambda kk=kk, hx=hx, hy=hy: K.draw_cube(cv, hx, hy + 2, 0, slot_col(kk))))
        for (who, rig, x, gy, pose, cube_c) in figs:
            items.append((gy, lambda rig=rig, x=x, gy=gy, pose=pose: rig.draw(cv, x, gy, 1.0, pose, T)))
        draw_sorted(items)
        # мячик: у лапы -> бросок -> отскок -> лежит на верхнем кубике
        top = K.tower_pose(K.N_NEW - 1, K.N_NEW, tower_wobble(t))
        rest_xy = (top[0], top[1] - 52 * K.CUBE_SC + 3)
        bsc = 0.8
        if T_CAT_LAND + 0.1 <= t < T_THROW:
            paw = CAT.anchor('paw', cx, cy_, 1.0, cpose, T)
            sets.draw_prop(cv, 'ball', paw[0] - 6, paw[1] + 20, 0, bsc)
        elif t >= T_THROW:
            paw = CAT.anchor('paw', CAT_TOP_X, CT_ + 6, 1.0, chars.cat_paw_reach(1.0, facing=-1), T_THROW)
            s_ = pk(t, T_THROW, T_BALL_REST - 0.2)
            bx = lerp(paw[0] - 10, rest_xy[0], ease(s_))
            by = lerp(paw[1] + 18, rest_xy[1], s_) - 4 * 130 * s_ * (1 - s_)
            if t > T_BALL_REST - 0.2:
                d = t - (T_BALL_REST - 0.2)
                by = rest_xy[1] - 14 * abs(math.sin(d * 14)) * math.exp(-d * 9)
            sets.draw_prop(cv, 'ball', bx, by, 360 * s_, bsc)
            if t > T_BALL_REST + 0.1:
                chars.icon(cv, 'sparks', rest_xy[0], rest_xy[1] - 60, T, t0=bstart(c, 'build').t0 + T_BALL_REST + 0.1, size=1.0)
    c.front(ROOM)


def sfx_build(b):
    ev = [(tp, K.knock(40 + j), 0.8) for j, (w, tp) in enumerate(PLACE)]
    ev += [(T_CAT_JUMP + 0.02, 'hop', 0.6), (T_CAT_LAND, 'thump', 0.3), (T_THROW + 0.05, 'whistle_ball', 0.3),
           (T_BALL_REST - 0.2, 'ball_bounce', 0.7), (T_BALL_REST + 0.05, 'meow', 0.8), (0.2, 'rustle_cloth', 0.4)]
    return ev + [(tt, 'step_carpet', 0.4) for tt in chars.footfalls(AU_X, Y_HOME, 0.18, 0.5, 85)]


# ------------------------------------------------------------------ сборка
def cam_build(t):
    return sets.cam_keys(t, [(0.0, sets.Camera(620, 1240, 1.06)), (END_BUILD, sets.Camera(650, 1215, 1.0))])


BEATS = [
    pl.Beat('hook', b_hook, window=2.0, lead=0.1, pause=0.15, cam=cam_hook, sfx=sfx_hook, lines=[line('l01_no')]),
    pl.Beat('crash', b_crash, window=2.8, lead=0.0, pause=0.0, cam=cam_crash, sfx=sfx_crash),
    pl.Beat('anger', b_anger, window=3.0, lead=0.35, pause=0.45, cam=cam_anger, sfx=sfx_anger, lines=[line('l02_angry')]),
    pl.Beat('hide', b_hide, window=2.7, lead=0.0, pause=0.0, cam=cam_hide, trans='slide', sfx=sfx_hide),
    pl.Beat('grandpa', b_grandpa, window=3.0, lead=0.5, pause=0.25, cam=cam_grandpa, trans='cut', sfx=sfx_grandpa, lines=[line('l03_grandpa')]),
    pl.Beat('audhu', b_audhu, window=3.0, lead=1.15, pause=0.85, cam=cam_audhu, trans='fade', trans_dur=0.5, sfx=sfx_audhu, lines=[line('l04_audhu')]),
    pl.Beat('sorry', b_sorry, window=3.0, lead=0.7, pause=0.75, cam=cam_sorry, trans='cut', sfx=sfx_sorry, lines=[line('l05_sorry')]),
    pl.Beat('build', b_build, window=END_BUILD, lead=0.2, pause=0.0, cam=cam_build, trans='slide', sfx=sfx_build, lines=[line('l06_together')]),
]

SHORT = pl.Short('s05_block_tower', 'Ребёнок злится по пустякам? Этот приём из Сунны помогает', BEATS, out_dir=os.path.join(HERE, 'out'))

if __name__ == '__main__':
    sys.exit(pl.main(SHORT))
