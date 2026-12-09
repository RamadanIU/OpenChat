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
    blue = 0.62 * ease(pk(T, l0 + 1.2, l0 + 4.0)) * (1 - 0.45 * ease(pk(T, bd, bd + 2.0)))
    return red, blue


def bg(c):
    red, blue = moods(c)
    if red > 0.01:
        c.back(ROOM, 'anger', min(1.0, red * 1.3))
        sets._moodwash(c.cv, 'anger', 0.55 * red)
    else:
        c.back(ROOM)
    if blue > 0.01:
        sets._moodwash(c.cv, 'calm', blue)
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
SORRY_X = 466
S_OUT, S_ARR, S_GIVE = 0.5, 2.0, 2.75


def cam_sorry(t):
    return sets.cam_keys(t, [(0.0, sets.Camera(600, 1262, 1.12)), (4.4, sets.Camera(590, 1252, 1.06))])


def b_sorry(c):
    t, cv, T = c.t, c.cv, c.T
    bg(c)
    amp = c.talk('maryam')
    # Юсуф сидит спокойно, голова поднята; принимает кубик после S_GIVE
    hand_t = ease(pk(t, S_ARR + 0.15, S_GIVE))
    cube_at_m = (SORRY_X - 78, FY - 52)
    ysit = chars.sit_cross(facing=1).with_(arm_a=(14, 28), arm_b=(14, 28), lean=1.5, head_pitch=-0.05, shoulders=0.1)
    if t > S_ARR + 0.15:
        take = ease(pk(t, S_ARR + 0.2, S_GIVE))
        back = ease(pk(t, S_GIVE + 0.05, S_GIVE + 0.7))
        tgt = mixp((AU_X + 70, SIT_Y - 70), cube_at_m, take * (1 - back))
        tgt = mixp(tgt, (AU_X + 72, SIT_Y - 120), back)
        ysit = K.reach(YUSUF, ysit.with_(lean=1.5 + 5 * take * (1 - back)), AU_X, SIT_Y, 1.0, tgt, t)
    # Марьям
    if t < S_OUT:
        mx, mp = M_HIDE_X, peek_pose(1.0, -4, 1.0 - 0.5 * ease(pk(t, 0.0, S_OUT))).with_(crouch=0.05 * ease(pk(t, 0.0, S_OUT)) * 0 - 0.0 + 0.3 * ease(pk(t, 0.0, S_OUT)) * 0)
        mface = 1
    else:
        wk = ease(pk(t, S_OUT, S_ARR))
        mx = lerp(M_HIDE_X, SORRY_X, wk)
        dist = M_HIDE_X - mx
        walking = t < S_ARR - 0.02
        if walking:
            mp = chars.walk(chars.step_phase(dist, 70.0), facing=-1, speed=0.9).with_(head_pitch=0.2, arm_a=(78, 8), arm_b=(18, 30), lean=1.5)
        else:
            give = 1 - ease(pk(t, S_GIVE, S_GIVE + 0.6))
            mp = chars.hold_out(None, facing=-1).with_(arm_a=(lerp(26, 78, give), 8), arm_b=(14, 24), head_pitch=0.3 + 0.2 * (1 - give), head_tilt=-3 + 2.5 * amp, bob=1.5 * amp)
        if t < S_GIVE:
            mp = mp.with_(item_a='cube:' + K.CUBE_DYE)
    with c.world():
        items = []
        cat_p = chars.cat_tail_wag(t, facing=1, freq=1.4, amp=14).with_(ears=-0.2, head_turn=0.5)
        items.append((CAT_Y0, lambda: draw_cat(cv, CAT_HIDE_X, CAT_Y0, cat_p, t)))
        items.append((MY - 0.1 if t < S_OUT + 0.5 else MY + 3, lambda: MARYAM.draw(cv, mx, MY, 1.0, mp, t)))
        items.append((1538, lambda: K.draw_cushion(cv)))
        items.append((SIT_Y, lambda: YUSUF.draw(cv, AU_X, SIT_Y, 1.0, ysit, t)))
        items.append((1400, lambda: pile(cv)))
        draw_sorted(items)
        if t >= S_GIVE:
            hx, hy = YUSUF.anchor('hand_a', AU_X, SIT_Y, 1.0, ysit, t)
            K.draw_cube(cv, hx + 4, hy + 26 * K.CUBE_SC - 8, 0, K.CUBE_DYE)
        if t < S_OUT + 0.2:
            sweat_icon(cv, M_HIDE_X, CT_ - 40, T, bstart(c, 'hide').t0 + 1.5, size=0.9, side=-1)
        chars.icon(cv, 'sparks', *YUSUF.anchor('head_top', AU_X, SIT_Y, 1.0, ysit, t), T, t0=bstart(c, 'audhu').t0 + 0.0, t1=bstart(c, 'sorry').t0 + 0.2, size=0.95)
    c.front(ROOM)


def sfx_sorry(b):
    ev = [(tt, 'step_carpet', 0.5) for tt in chars.footfalls(M_HIDE_X, SORRY_X, S_OUT, S_ARR - 0.02, 70)]
    return ev + [(0.3, 'rustle_cloth', 0.4), (S_GIVE, 'rustle_cloth', 0.4)]


# ------------------------------------------------------------------ БИТ 8: строят вместе, кот кладёт мячик
Y_HOME, M_HOME = 470, 676
PLACE = [('y', 0.74), ('m', 1.30), ('y', 1.86), ('m', 2.42), ('y', 2.98), ('m', 3.54), ('y', 4.10)]
T_CAT_JUMP, T_CAT_LAND = 2.55, 3.2
T_THROW, T_BALL_REST = 4.62, 5.12
END_BUILD = 6.0


def build_cubes():
    """Какие кубики из кучи берут Юсуф (слева) и Марьям (справа). Слот 0 - жёлтый кубик Марьям."""
    pile_x = sorted(range(K.N_OLD), key=lambda i: K.collapse().rest[i][0])
    left, right = pile_x[:3], pile_x[3:]
    ys = [left[2], left[1], left[0]]            # Юсуф сначала берёт ближние к башне
    ms = right[:]
    return {2: ys[0], 4: ys[1], 6: ys[2], 1: ms[0], 3: ms[1], 5: ms[2]}


BUILD_PICK = build_cubes()


def slot_xy(k):
    x, y, r = K.tower_pose(k, K.N_NEW, 0.0)
    return x, y


def tower_wobble(t):
    tp = PLACE[-1][1]
    d = t - tp
    return 5.0 * pp.damped(d, 1.0, 2.3, 2.6) if d > 0 else 0.0


def person_state(who, t):
    """Юсуф ('y') или Марьям ('m') в build: позиция, поза, куда рисовать кубик в руке (или None)."""
    rig = YUSUF if who == 'y' else MARYAM
    home = Y_HOME if who == 'y' else M_HOME
    hf = 1 if who == 'y' else -1
    gy = FY + 6 if who == 'y' else MY + 4
    ev = [(k, tp) for k, (w, tp) in enumerate(PLACE) if w == who]
    h_reach = 250 if who == 'y' else 150
    return rig, home, hf, gy, ev, h_reach


def b_build(c):
    t, cv, T = c.t, c.cv, c.T
    bg(c)
    amp = c.talk('yusuf')
    placed = {k: t - tp for k, (w, tp) in enumerate(PLACE) if t >= tp}
    n_show = len(placed)
    col = K.collapse()
    taken = {BUILD_PICK[k] for k in placed}
    carrying = []                 # [(x, y, rot)] кубики в руках
    figs = []
    for who in ('y', 'm'):
        rig, home, hf, gy, ev, h_reach = person_state(who, t)
        # окно действия для текущего слота
        cur = None
        for (k, tp) in ev:
            if tp - 1.02 <= t < tp + 0.28:
                cur = (k, tp)
        if who == 'y' and t < PLACE[0][1] + 0.28:
            cur = (0, PLACE[0][1])
        x, pose, cube_xy = home, None, None
        if cur is None:
            nxt = [tp for (k, tp) in ev if tp - 1.02 > t]
            pose = (chars.idle(T, facing=hf) if who == 'y' else chars.idle(T, facing=hf)).with_(head_pitch=-0.35, arm_a=(14, 8), arm_b=(14, 8))
            if t > PLACE[-1][1] + 0.3:
                pose = chars.clap(T * 1.5 if who == 'm' else T * 0.9, facing=hf) if who == 'm' else chars.arms_up(facing=hf).with_(head_pitch=-0.5, arm_a=(120 + 12 * math.sin(T * 6), 20), arm_b=(120 - 12 * math.sin(T * 6), 20))
        else:
            k, tp = cur
            u = t - (tp - 1.0)
            sx_, sy_ = slot_xy(k)
            slot_c = (sx_, sy_ - 26 * K.CUBE_SC)
            if k == 0:   # Юсуф встаёт из сидячей позы с жёлтым кубиком, идёт и ставит основание
                su = ease(pk(t, 0.0, 0.42))
                xw = lerp(AU_X, Y_HOME, ease(pk(t, 0.22, 0.62)))
                x = xw
                base = chars.lerp_pose(chars.sit_cross(facing=1).with_(arm_a=(14, 28), arm_b=(14, 28), lean=1.5, head_pitch=-0.05),
                                       chars.idle(T, facing=1).with_(head_pitch=0.2), su)
                if t < 0.62 and t > 0.22:
                    base = chars.walk(chars.step_phase(xw - AU_X, 85.0), facing=1).with_(arm_b=(14, 10))
                crouch = ease(pk(t, 0.5, 0.70)) * (1 - ease(pk(t, 0.74, 1.0)))
                base = base.with_(crouch=crouch if t > 0.4 else 0.0, lean=base.lean + 12 * crouch)
                carry = (x + 46, FY - 150)
                r = ease(pk(t, 0.30, 0.72))
                tgt = mixp((AU_X + 80, SIT_Y - 100) if t < 0.3 else carry, slot_c, r)
                pose = K.reach(rig, base, x, gy if t > 0.4 else lerp(SIT_Y, gy, su), 1.0, tgt, T)
                cube_xy = tgt if t < tp else None
                pose = pose
                x_draw_y = gy if t > 0.4 else lerp(SIT_Y, gy, su)
            else:
                xc, yc = col.rest[BUILD_PICK[k]]
                yc_c = yc - 26 * K.CUBE_SC
                sgn = 1 if xc > home else -1
                xp = max(home - 130, min(home + 130, xc - sgn * 56))
                if who == 'm':
                    xp = max(home - 130, min(home + 130, xc + (56 if xc < home else -56)))
                    sgn = -1 if xc < xp else 1
                f_pick = 1 if xc > xp else -1
                s1, s2, s3, s4 = 0.24, 0.50, 0.72, 0.90
                if u < s1:
                    w_ = ease(u / s1)
                    x = lerp(home, xp, w_)
                    fcur = f_pick if w_ > 0.1 else hf
                    pose = chars.walk(chars.step_phase(x - home, 85.0), facing=fcur, speed=0.9).with_(lean=3)
                elif u < s4 - 0.14:
                    x = xp
                    fcur = f_pick
                    cr = ease(pk(u, s1, s2)) * (1 - ease(pk(u, s2 + 0.02, s3)))
                    base = P(facing=fcur, crouch=cr, lean=(24 if who == 'y' else 14) * cr, head_pitch=0.35 * cr, sit=0.0)
                    grab = ease(pk(u, s1 + 0.08, s2))
                    carry = (x + fcur * 40, gy - h_reach)
                    lift = ease(pk(u, s2, s3))
                    tgt = mixp(mixp(carry, (xc, yc_c), 1.0 - lift) if u > s2 else (xc, yc_c), carry, 0.0) if u <= s2 else mixp((xc, yc_c), carry, lift)
                    if u < s1 + 0.08:
                        tgt = mixp(carry, (xc, yc_c), ease(pk(u, s1, s1 + 0.08)))
                    pose = K.reach(rig, base, x, gy, 1.0, tgt, T)
                    cube_xy = tgt if u >= s2 - 0.04 else None
                else:
                    wb = ease(pk(u, s3, s4))
                    x = lerp(xp, home, wb)
                    fcur = hf if pk(u, s3, s4) > 0.5 else f_pick
                    rch = ease(pk(u, s4 - 0.14, 1.0))
                    base = chars.walk(chars.step_phase(x - xp, 85.0), facing=fcur, speed=0.9) if wb < 1.0 and rch < 0.05 else P(facing=hf)
                    carry = (x + hf * 40, gy - h_reach)
                    need = max(0.0, (gy - slot_c[1]) - (180 if who == 'm' else 330))
                    base = base.with_(bob=min(24.0, 14 + need * 0.3) * rch, lean=base.lean + 5 * rch, head_pitch=-0.3 * rch)
                    tgt = mixp(carry, slot_c, rch)
                    pose = K.reach(rig, base, x, gy, 1.0, tgt, T)
                    cube_xy = tgt if t < tp else None
        if who == 'y':
            pose = pose.with_(head_tilt=pose.head_tilt + 2.5 * amp, bob=pose.bob + 1.5 * amp)
        gg = gy
        if who == 'y' and cur is not None and cur[0] == 0 and t < 0.4:
            gg = lerp(SIT_Y, gy, ease(pk(t, 0.0, 0.42)))
        figs.append((who, rig, x, gg, pose, cube_xy))
        if cube_xy is not None:
            h = rig.anchor('hand_a', x, gg, 1.0, pose, T)
            carrying.append((h[0], h[1]))
    # --- рисуем
    # кот: ныряет из-за подушки на верхушку и кладёт мячик
    jk = pk(t, T_CAT_JUMP, T_CAT_LAND)
    if t < T_CAT_JUMP:
        cx, cy_, cpose = CAT_HIDE_X, CAT_Y0, chars.cat_tail_wag(T, facing=1, freq=1.6, amp=14).with_(head_turn=0.4, ears=-0.1)
    elif t < T_CAT_LAND:
        cx = lerp(CAT_HIDE_X, CAT_TOP_X, ease(jk))
        cy_ = lerp(CAT_Y0, CT_ + 6, ease(jk)) - 120 * math.sin(math.pi * jk)
        cpose = chars.cat_jump(jk, facing=-1 if jk > 0.35 else 1).with_(bob=0)
    else:
        cx, cy_ = CAT_TOP_X, CT_ + 6
        thr = pk(t, T_THROW - 0.5, T_THROW)
        cpose = chars.cat_paw_reach(ease(thr) if t < T_THROW + 0.2 else 1.0 - ease(pk(t, T_THROW + 0.2, T_THROW + 0.6)), facing=-1).with_(tail_wag=14 if t > T_BALL_REST else 6, tail_freq=1.6 if t > T_BALL_REST else 0.8)
        if t > T_BALL_REST + 0.2:
            cpose = chars.cat_tail_wag(T, facing=-1, freq=2.2, amp=22).with_(ears=-0.4, head_turn=-0.4)
    with c.world():
        items = []
        items.append((CAT_Y0 if t < T_CAT_LAND else 1537, lambda: draw_cat(cv, cx, cy_, cpose, T) if True else None))
        items.append((1538 + 0.5 if t >= T_CAT_LAND else 1538, lambda: K.draw_cushion(cv)))
        ptop = None

        def draw_tower_part():
            pop = dict(placed)
            K.draw_tower(cv, K.N_NEW, tower_wobble(t), n_show=None if False else None or K.N_NEW, pop=pop) if False else None
            for i in range(K.N_NEW):
                if i not in placed:
                    continue
                x_, y_, r_ = K.tower_pose(i, K.N_NEW, tower_wobble(t))
                sq = pp.damped(placed[i], 1.0, 4.2, 9.0) * 0.5
                K.draw_cube(cv, x_, y_ + 6 * sq, r_, K.TOWER_COLS[i % len(K.TOWER_COLS)], 1 + 0.06 * sq, 1 - 0.10 * sq)
        items.append((FY - 1, draw_tower_part))
        items.append((1400, lambda: pile(cv, skip=taken)))
        for (who, rig, x, gg, pose, cube_xy), (hx, hy) in zip([f for f in figs if f[5] is not None], carrying):
            items.append((gg - 0.5, lambda hx=hx, hy=hy: K.draw_cube(cv, hx, hy + 26 * K.CUBE_SC - 6, 0, K.CUBE_DYE if False else K.TOWER_COLS[0])))
        for (who, rig, x, gg, pose, cube_xy) in figs:
            items.append((gg, lambda rig=rig, x=x, gg=gg, pose=pose: rig.draw(cv, x, gg, 1.0, pose, T)))
        draw_sorted(items)
        # мячик: у лапы -> бросок -> отскок -> лежит на верхнем кубике
        top = K.tower_pose(K.N_NEW - 1, K.N_NEW, tower_wobble(t))
        rest_xy = (top[0], top[1] - 52 * K.CUBE_SC + 3)
        bsc = 0.8
        if t >= T_CAT_LAND + 0.1 and t < T_THROW:
            paw = CAT.anchor('paw', cx, cy_, 1.0, cpose, T)
            sets.draw_prop(cv, 'ball', paw[0] - 6, paw[1] + 20, 0, bsc)
        elif t >= T_THROW:
            paw = CAT.anchor('paw', CAT_TOP_X, CT_ + 6, 1.0, chars.cat_paw_reach(1.0, facing=-1), T_THROW)
            s_ = pk(t, T_THROW, T_BALL_REST - 0.2)
            bx = lerp(paw[0] - 10, rest_xy[0], ease(s_))
            by = lerp(paw[1] + 18, rest_xy[1], s_ ** 1.0) - 4 * 120 * s_ * (1 - s_)
            if t > T_BALL_REST - 0.2:
                d = t - (T_BALL_REST - 0.2)
                by = rest_xy[1] - 14 * abs(math.sin(d * 14)) * math.exp(-d * 9)
            sets.draw_prop(cv, 'ball', bx, by, 360 * s_, bsc)
            if t > T_BALL_REST + 0.1:
                chars.icon(cv, 'sparks', rest_xy[0], rest_xy[1] - 360 * 0 - 60, T, t0=bstart(c, 'build').t0 + T_BALL_REST + 0.1, size=1.0)
    c.front(ROOM)


def sfx_build(b):
    ev = []
    for j, (w, tp) in enumerate(PLACE):
        ev.append((tp, K.knock(40 + j), 0.8))
    ev += [(T_CAT_JUMP + 0.02, 'hop', 0.6), (T_CAT_LAND, 'thump', 0.3), (T_THROW + 0.05, 'whistle_ball', 0.3),
           (T_BALL_REST - 0.2, 'ball_bounce', 0.7), (T_BALL_REST + 0.05, 'meow', 0.8), (0.2, 'rustle_cloth', 0.4)]
    return ev + [(tt, 'step_carpet', 0.4) for tt in chars.footfalls(AU_X, Y_HOME, 0.22, 0.62, 85)]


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
