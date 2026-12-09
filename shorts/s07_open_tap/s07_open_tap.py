# -*- coding: utf-8 -*-
"""ШОРТС №7 «Кран, который не закрыли» (урок: не расточительствовать).
Запуск (из корня репозитория):
    python3 shorts/s07_open_tap/s07_open_tap.py --dry --still 1.0
    python3 shorts/s07_open_tap/s07_open_tap.py --preview --dry
    python3 shorts/s07_open_tap/s07_open_tap.py            # финал
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, '/home/user/OpenChat')
sys.path.insert(0, HERE)
from shorts.common import pipeline as pl, chars, sets, paper as pp
from shorts.common.paper import clamp01, lerp, smoothstep
import s07_open_tap_props as P

ROOM = sets.ROOM
WASH = P.WASH
CAT = chars.CAT
YUS = chars.YUSUF
HAS = chars.HASAN

YG = 1420                    # земля Юсуфа в умывальной
CAT_Y = 1242                 # кот стоит на столешнице
CAT_X0 = 190
YR = 1500                    # земля Юсуфа в комнате
ROOM_T0 = None


# ------------------------------------------------------------------ вспомогательное
def tb(c, name):
    return next(b.t0 for b in c.tl.beats if b.name == name)


def reach(sx, sy, f, tx, ty, L1=50.0, L2=56.0):
    """IK руки Юсуфа: плечо в (sx,sy), смотрит f (+1/-1), цель (tx,ty) -> (плечо, локоть) в градусах."""
    u, v = (tx - sx) * f, ty - sy
    d = max(1e-3, min(math.hypot(u, v), L1 + L2 - 0.5))
    phi = math.degrees(math.atan2(u, v))
    cosa = max(-1.0, min(1.0, (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)))
    a1 = phi - math.degrees(math.acos(cosa))
    ex, ey = L1 * math.sin(math.radians(a1)), L1 * math.cos(math.radians(a1))
    ang2 = math.degrees(math.atan2(u / max(1e-3, math.hypot(u, v)) * d - ex, v / max(1e-3, math.hypot(u, v)) * d - ey))
    return a1, ang2 - a1


def yus_shoulder(x, yg, f, bob=0.0):
    return x + f * 51.0, yg - 266.0 - bob


CLOSE_AT = 1.0       # когда в бите 'close' кран закрыт полностью


def water_state(c):
    Tc = tb(c, 'close') + CLOSE_AT
    T = c.T
    cut = clamp01((T - Tc) / 0.38)
    over = smoothstep(0.9, 1.7, T) * (1 - smoothstep(Tc, Tc + 0.7, T))
    pw = P.puddle_width(min(T, Tc + 0.6))
    return Tc, cut, over, pw


def sink_scene(c, jet_w=36.0, cut_extra=0.0, fan=0.0, wipe=0.0, show_jet=True):
    cv, T = c.cv, c.T
    Tc, cut, over, pw = water_state(c)
    pw *= (1 - 0.93 * wipe)
    P.puddle(cv, pw, T)
    P.draw_door(cv)
    P.draw_cabinet(cv)
    P.draw_faucet_back(cv)
    P.draw_basin(cv)
    flow_hit = (1 - cut) * (1 - 0.7 * clamp01(cut_extra))
    P.basin_water(cv, T, 1.0, flow_hit)
    P.overflow(cv, T, over, y1=P.PUDDLE_TOP + 14)
    ang = 80.0 * pp.ease_in_out(clamp01((T - tb(c, 'close') - 0.45) / 0.55))
    if show_jet:
        cc = max(cut, clamp01(cut_extra))
        P.jet(cv, T, w=jet_w, cut=cc)
        if cut < 0.05 and cut_extra < 0.5:
            P.droplets(cv, T, P.NOZZLE_X, P.WATER_Y - 2, n=9, spread=120, up=140, period=0.55, scale=0.9)
    P.draw_lever(cv, ang)
    return ang


def footfall_times(f_dist, d_total, step_len, t0, t1, n_samples=400):
    """Моменты касаний земли для движения с законом dist(t)=f_dist(t) от t0 до t1."""
    out, nxt = [], step_len * 0.5
    prev = f_dist(t0)
    for i in range(1, n_samples + 1):
        t = lerp(t0, t1, i / n_samples)
        d = f_dist(t)
        while d >= nxt and nxt <= d_total:
            out.append(t)
            nxt += step_len
        prev = d
    return out


def water_snd(gain=0.8, extra=0.3):
    return lambda b: [(0.0, 'water_stream', gain, {'dur': b.dur + extra})]


# ------------------------------------------------------------------ БИТ 1: хук 0-2 с (крупно: вода хлещет, Юсуф убегает)
HOOK_X0 = 205


def hook_dist(t):
    s = clamp01((t - 0.8) / 1.2)
    return 1100.0 * s ** 1.6


def b_hook(c):
    t = c.t
    c.back(WASH)
    with c.world():
        sink_scene(c, jet_w=40.0)
        # Юсуф: моет руки у струи -> стряхивает воду -> бежит вправо
        sx, sy = yus_shoulder(HOOK_X0, YG, 1)
        sh, el = reach(sx, sy, 1, P.NOZZLE_X - 12, 1150)
        if t < 0.52:
            pose = chars.idle(t, facing=1).with_(arm_a=(sh + 5 * math.sin(t * 16), el), arm_b=(-34 + 8 * math.sin(t * 16 + 1), 110),
                                                lean=3, head_pitch=0.35)
            x = HOOK_X0
        elif t < 0.8:
            k = (t - 0.52) / 0.28
            fl = 14 * math.sin(t * 46)
            pose = chars.Pose(facing=1, arm_a=(95 + fl, 30 - fl), arm_b=(95 - fl, 30 + fl), head_pitch=-0.1, lean=2 + 4 * k, bob=6 * math.sin(k * math.pi))
            x = HOOK_X0
        else:
            d = hook_dist(t)
            pose = chars.run(chars.step_phase(d, 105.0), facing=1)
            x = HOOK_X0 + d
        YUS.draw(c.cv, x, YG, 1.0, pose, t)
    c.front(WASH)


HOOK_STEPS = footfall_times(hook_dist, 1100.0, 105.0, 0.8, 2.0)


# ------------------------------------------------------------------ БИТ 2: кот на столешнице в ужасе (рассказчик)
def b_cat(c):
    t = c.t
    c.back(WASH)
    k = pp.ease_out_back(clamp01((t - 0.05) / 0.4))
    with c.world():
        sink_scene(c)
        pose = chars.cat_arch(clamp01(k), t=t).with_(roll=-4 * clamp01(k) + 1.6 * math.sin(t * 34) * clamp01(k), tail_wag=2.5, head_turn=0.3)
        CAT.draw(c.cv, CAT_X0 + 4 * math.sin(t * 29) * clamp01(k - 0.5), CAT_Y, 1.0, pose, t, floor_shadow=False)
        hx, hy = CAT.anchor('head_top', CAT_X0, CAT_Y, 1.0, pose, t)
        chars.icon(c.cv, 'exclaim', hx + 10, hy - 6, t, t0=0.35)
    c.front(WASH)


# ------------------------------------------------------------------ БИТЫ 3a/3b: кот затыкает кран лапой, его обрызгивает, он отпрыгивает
def _cat_plug_poses():
    FUR = dict(fur=1.0, tail_puff=1.0)
    arch = chars.cat_arch(1.0)
    prep = chars.cat_paw_reach(0.25).with_(ears=0.8, sy=0.88, pitch=0.5, head_pitch=0.5, tail_ang=-40, tail_curl=-8, **FUR)
    leap = chars.cat_paw_reach(1.0).with_(ears=0.6, bob=58, tail_ang=-50, tail_curl=-6, **FUR)
    blast = leap.with_(ears=1.0, head_pitch=0.9, head_turn=-0.8, bob=52, roll=-6)
    recoil = chars.cat_jump(0.35).with_(ears=1.0, roll=-22, bob=62, **FUR)
    return arch, prep, leap, blast, recoil


_ARCH, _PREP, _LEAP, _BLAST, _RECOIL = _cat_plug_poses()
_off = CAT.anchor('paw', 0, 0, 1.0, _LEAP, 0)
CAT_XP = P.NOZZLE_X + 6 - _off[0]           # x кота, при котором лапа закрывает носик


def cat_plug_pose(t):
    p = chars.cat_keys(t, [(0, _ARCH), (0.55, _ARCH), (0.95, _PREP), (1.2, _LEAP), (1.5, _BLAST), (2.0, _BLAST), (2.4, _RECOIL)])
    shake = clamp01((t - 1.3) / 0.2) * (1 - clamp01((t - 2.0) / 0.3))
    return p.with_(roll=p.roll + 2.5 * math.sin(t * 47) * shake)


def cat_plug_x(t):
    return pp.keys(t, [(0, CAT_X0), (0.9, CAT_X0), (1.2, CAT_XP), (2.0, CAT_XP), (2.4, 125)])


def b_plug(c):
    t = c.t
    c.back(WASH)
    blocked = clamp01((t - 1.15) / 0.12) * (1 - clamp01((t - 2.0) / 0.25))
    surge = 1.0 + 0.45 * math.exp(-max(0.0, t - 2.05) * 5.0) if t > 2.05 else 1.0
    with c.world():
        sink_scene(c, jet_w=36.0 * surge, cut_extra=blocked)
        pose = cat_plug_pose(t)
        x = cat_plug_x(t)
        CAT.draw(c.cv, x, CAT_Y, 1.0, pose, t, floor_shadow=False)
        P.fan_spray(c.cv, t + c.beat.t0, k=smoothstep(1.15, 1.35, t) * (1 - smoothstep(2.0, 2.3, t)) + 0.0)
        if 1.3 < t < 2.3:
            P.droplets(c.cv, c.T, x + 40, CAT_Y - 120, n=10, spread=200, up=90, period=0.4, scale=1.1, seed=3)
        hx, hy = CAT.anchor('head_top', x, CAT_Y, 1.0, pose, t)
        chars.icon(c.cv, 'exclaim', hx + 6, hy - 4, t, t0=1.35, t1=2.0)
    c.front(WASH)


def b_hop(c):
    t = c.t
    c.back(WASH)
    with c.world():
        sink_scene(c)
        FUR = dict(fur=1.0, tail_puff=1.0)
        k = clamp01(t / 0.55)
        if t < 0.55:
            y = lerp(CAT_Y, 1440, k * k)
            x = lerp(125, 120, k)
            pose = chars.cat_jump(0.5).with_(bob=62 * (1 - k) ** 1.2, ears=1.0, roll=-22 * (1 - k) + 6 * k, **FUR)
        elif t < 1.1:
            s = t - 0.55
            y, x = 1440, 120
            sq = pp.damped(s, amp=0.13, freq=3.5, decay=7.0)
            shake = math.sin(s * 52) * 11 * (1 - clamp01((s - 0.1) / 0.45))
            pose = chars.cat_sit(t).with_(ears=1.0, roll=shake, sy=1 - sq, sx=1 + sq * 0.7, head_pitch=0.35, tail_wag=1.0, tail_ang=-100)
        else:
            s = clamp01((t - 1.1) / 0.9)
            d = 1450.0 * s ** 1.5
            x, y = 120 + d, 1440
            pose = chars.cat_walk(chars.step_phase(d, 60.0), facing=1).with_(ears=0.7)
        CAT.draw(c.cv, x, y, 1.0, pose, t)
        if 0.5 < t < 1.1:
            P.droplets(c.cv, c.T, x + 10, y - 120, n=12, spread=260, up=110, period=0.42, scale=1.2, seed=5)
        if 0.55 < t < 1.2:
            hx, hy = CAT.anchor('head_top', x, y, 1.0, pose, t)
            chars.icon(c.cv, 'sweat', hx, hy, t, t0=0.6, t1=1.1)
    c.front(WASH)


CAT_RUN_STEPS = lambda: footfall_times(lambda t: 1450.0 * clamp01((t - 1.1) / 0.9) ** 1.5, 1450.0, 60.0, 1.1, 2.0)


# ------------------------------------------------------------------ БИТ 4: комната, кот прибегает и тянет Юсуфа за камис
DRAG_T0 = 1.25
Y_BITE_T = 0.85


def room_yx(t):
    return 640.0 - 500.0 * pp.ease_in_out(clamp01((t - DRAG_T0) / 2.7))


def hem_point(x, yg, f):
    return (x + f * 46.0, yg - 150.0)


def cat_to_hem(hem, facing, pose):
    """Положение кота (x,y_земли), чтобы центр головы был у подола (кот держит край камиса мордой)."""
    off = CAT.anchor('head', 0, 0, 1.0, pose, 0)
    hx = hem[0] - 40.0 + 20.0 * (1 - facing) / 2.0 * 1.0
    hy = hem[1] - 8.0
    return hx - off[0], hy - off[1], (hx + facing * 45.0, hy + 12.0)


def b_room(c):
    t = c.t
    c.back(ROOM)
    with c.world():
        amp = c.talk('yusuf')
        xY = room_yx(t)
        d = 640.0 - xY
        # ---- мяч: Юсуф подбрасывает, потом роняет
        bounce = abs(math.sin(math.pi * t / 0.62))
        if t < Y_BITE_T:
            bx, by, brot = 540.0, YR - 20 - 150 * bounce, 0.0
        else:
            s = t - Y_BITE_T
            bx, by, brot = 540.0 + 230 * (1 - math.exp(-s * 2.2)), YR - 20 - 24 * abs(math.sin(s * 5.0)) * math.exp(-s * 1.6), 420 * (1 - math.exp(-s * 2.2))
        sets.draw_prop(c.cv, 'ball', bx, by, brot, 1.9)
        # ---- Юсуф
        if t < Y_BITE_T:
            pose = chars.idle(t, facing=-1).with_(arm_a=(22 + 36 * bounce, 28), head_turn=0.4 * smoothstep(0.35, 0.8, t))
        elif t < DRAG_T0:
            s = clamp01((t - Y_BITE_T) / 0.3)
            pose = chars.idle(t, facing=-1).with_(lean=-5 * s, head_pitch=0.25 * s, arm_a=(52 * s, 40 * s), arm_b=(30 * s, 20))
        else:
            pose = chars.walk(chars.step_phase(d, 70.0), facing=-1, speed=0.9).with_(lean=-7, arm_a=(58 + 10 * amp, 24), head_tilt=-3 + 5 * amp, bob=2 * amp)
        # ---- кот (позади Юсуфа)
        hem = hem_point(xY, YR, -1)
        if t < Y_BITE_T:
            k = clamp01(t / Y_BITE_T)
            cpose = chars.cat_walk(chars.step_phase(1100.0 * k, 60.0), facing=1).with_(head_pitch=0.0)
            cx_t, cy_t, _m = cat_to_hem(hem_point(640.0, YR, -1), 1.0, cpose)
            cx = lerp(-230.0, cx_t, 1 - (1 - k) ** 2)
            cy = cy_t
            facing = 1.0
            mouth = None
        else:
            facing = chars.turn(1, -1, clamp01((t - 0.95) / 0.3))
            ph = chars.step_phase(d, 70.0) if t > DRAG_T0 else 0.0
            cpose = chars.cat_walk(ph, facing=facing).with_(head_pitch=0.45, ears=0.5)
            cx, cy, mouth = cat_to_hem(hem, facing, cpose)
        CAT.draw(c.cv, cx, cy, 1.0, cpose, t)
        YUS.draw(c.cv, xY, YR, 1.0, pose, t)
        if mouth is not None:
            P.cloth_flap(c.cv, hem, mouth, t)
        if t > Y_BITE_T:
            hx, hy = YUS.anchor('head_top', xY, YR, 1.0, pose, t)
            chars.icon(c.cv, 'exclaim', hx, hy - 6, t, t0=0.95, t1=1.9)
    c.front(ROOM)


# ------------------------------------------------------------------ БИТ 5: Юсуф видит лужу и открытый кран, хватается за голову
ENTER_END = 1.15
YX_CLOSE = 685.0


def enter_x(t):
    return lerp(1260.0, YX_CLOSE, pp.ease_out(clamp01(t / ENTER_END)))


def b_enter(c):
    t = c.t
    c.back(WASH, 'heavy', 0.18 * smoothstep(0.8, 1.6, t))
    with c.world():
        sink_scene(c)
        amp = c.talk('yusuf')
        xY = enter_x(t)
        d = 1260.0 - xY
        hem = hem_point(xY, YG, -1)
        if t < ENTER_END:
            pose = chars.walk(chars.step_phase(d, 70.0), facing=-1, speed=0.9).with_(lean=-6, arm_a=(55, 25))
        else:
            s = t - ENTER_END
            look = chars.idle(t, facing=-1).with_(head_pitch=0.5, lean=3)
            shock = chars.hands_on_head(facing=-1).with_(head_pitch=-0.05)
            pose = chars.pose_keys(s, [(0.0, look), (0.12, look), (0.38, shock)])
            pose = pose.with_(head_tilt=pose.head_tilt + 3 * amp + 1.5 * math.sin(t * 17) * smoothstep(0.4, 0.6, s), bob=pose.bob + 2.5 * amp)
        # кот: держит подол, потом отпускает и убегает вправо, садится и оглядывается
        if t < ENTER_END:
            cpose = chars.cat_walk(chars.step_phase(d, 70.0), facing=-1).with_(head_pitch=0.45, ears=0.5)
            cx, cy, mouth = cat_to_hem(hem, -1.0, cpose)
            CAT.draw(c.cv, cx, cy, 1.0, cpose, t)
            YUS.draw(c.cv, xY, YG, 1.0, pose, t)
            P.cloth_flap(c.cv, hem, mouth, t)
        else:
            s = t - ENTER_END
            cpose0 = chars.cat_walk(chars.step_phase(1260.0 - YX_CLOSE, 70.0), facing=-1).with_(head_pitch=0.45, ears=0.5)
            cx0, cy0, _m = cat_to_hem(hem_point(YX_CLOSE, YG, -1), -1.0, cpose0)
            k = clamp01(s / 0.6)
            cxx = lerp(cx0, 860.0, pp.ease_in_out(k))
            if s < 0.6:
                fac = chars.turn(-1, 1, clamp01(s / 0.14))
                cp = chars.cat_walk(chars.step_phase(cxx - cx0, 60.0), facing=fac)
            else:
                cp = chars.cat_look(-0.9, t, facing=1).with_(ears=-0.2)
            CAT.draw(c.cv, cxx, cy0, 1.0, cp, t)
            YUS.draw(c.cv, xY, YG, 1.0, pose, t)
        hx, hy = YUS.anchor('head_top', xY, YG, 1.0, pose, t)
        chars.icon(c.cv, 'exclaim', hx, hy - 8, t, t0=ENTER_END + 0.05, t1=ENTER_END + 1.5)
        chars.icon(c.cv, 'sweat', hx, hy, t, t0=ENTER_END + 0.6, side=-1)
    c.front(WASH)


# ------------------------------------------------------------------ БИТ 6: Юсуф закрывает кран. Тишина: скрип, капля
def b_close(c):
    t = c.t
    c.back(WASH, 'calm', 0.35 * smoothstep(0.3, 2.2, t))
    with c.world():
        ang = sink_scene(c)
        tip = P.lever_tip(ang)
        sx, sy = yus_shoulder(YX_CLOSE, YG, -1)
        sh, el = reach(sx, sy, -1, tip[0] - 4, tip[1] + 6)
        shock = chars.hands_on_head(facing=-1).with_(head_pitch=-0.05)
        base = chars.idle(t, facing=-1).with_(lean=4, head_pitch=-0.1)
        if t < 0.45:
            pose = chars.pose_keys(t, [(0.0, shock), (0.4, base.with_(arm_a=(sh, el), arm_b=(8, 10)))])
        elif t < 1.3:
            pose = base.with_(arm_a=(sh, el), arm_b=(8, 10))
        else:
            s = clamp01((t - 1.3) / 0.5)
            pose = chars.pose_keys(s, [(0.0, base.with_(arm_a=(sh, el), arm_b=(8, 10))), (1.0, chars.shoulders_drop(facing=-1).with_(head_pitch=0.35))])
        YUS.draw(c.cv, YX_CLOSE, YG, 1.0, pose, t)
        # капля с носика: набухает, падает, кольцо на воде
        dp = P._drop_sprite()
        t0 = 1.45
        if t0 <= t < t0 + 0.5:
            g = (t - t0) / 0.5
            dp.draw(c.cv, P.NOZZLE_X, P.NOZZLE_Y + 8 + 6 * g, 0, 0.5 + 0.9 * g, 0.5 + 1.1 * g, shadow=0.0)
        elif t0 + 0.5 <= t < t0 + 0.75:
            g = (t - t0 - 0.5) / 0.25
            yy = P.NOZZLE_Y + 14 + (P.WATER_Y - P.NOZZLE_Y - 14) * g * g
            dp.draw(c.cv, P.NOZZLE_X, yy, 0, 1.4 - 0.2 * g, 1.8 + 0.5 * g, shadow=0.0)
        if t >= t0 + 0.75 and t < t0 + 1.7:
            u = (t - t0 - 0.75) / 0.95
            rx, ry = 8 + 70 * u, 2 + 10 * u
            c.cv.drawOval(P.skia.Rect(P.NOZZLE_X - rx, P.WATER_Y - ry, P.NOZZLE_X + rx, P.WATER_Y + ry), pp.P('cream', 0.9 * (1 - u), w=2.6))
    c.front(WASH)


# ------------------------------------------------------------------ БИТ 7: дедушка в дверях с тряпкой
HAS_X = 880.0
HAS_Y = 1432.0
HAS_SC = 0.95
YX7 = 590.0


def has_walk_x(t):
    return lerp(1360.0, HAS_X, pp.ease_out(clamp01(t / 1.0)))


def b_grandpa(c):
    t = c.t
    c.back(WASH, 'calm', 0.35 + 0.1 * smoothstep(0.5, 3.0, t))
    with c.world():
        sink_scene(c)
        amp = c.talk('hasan')
        # дедушка
        hx = has_walk_x(t)
        give = smoothstep(1.3, 3.4, t) * (1 - smoothstep(6.2, 7.2, t) * 0.8)
        has_item = 'rag' if t < 6.0 else None
        if t < 1.0:
            hpose = chars.walk(chars.step_phase(1360.0 - hx, 120.0), facing=-1, speed=0.75).with_(item_a='rag', arm_a=(18, 48))
        else:
            hpose = chars.idle(t, facing=-1).with_(item_a=has_item, arm_a=(lerp(18, 58, give), lerp(48, 18, give)), arm_b=(6, 8),
                                                  bob=1.6 * amp, head_tilt=2 * amp)
        # Юсуф: оборачивается к дедушке, берёт тряпку
        f = chars.turn(-1, 1, clamp01((t - 0.9) / 0.4))
        ybase = chars.idle(t, facing=f).with_(head_pitch=0.15)
        hand = HAS.anchor('hand_a', hx, HAS_Y, HAS_SC, hpose, t)
        sx, sy = yus_shoulder(YX7, YG, 1)
        take = smoothstep(4.6, 5.8, t)
        sh, el = reach(sx, sy, 1, hand[0] - 8, hand[1] + 6)
        if t < 4.6:
            ypose = ybase
        elif t < 6.0:
            ypose = ybase.with_(arm_a=(lerp(6, sh, take), lerp(8, el, take)), head_pitch=0.15 - 0.1 * take)
        else:
            s = smoothstep(6.0, 6.9, t)
            ypose = ybase.with_(arm_a=(lerp(sh, 42, s), lerp(el, 78, s)), item_a='rag', head_pitch=0.3 * s, lean=2 * s)
        # кот сидит рядом и смотрит на дедушку
        cpose = chars.cat_look(0.7, t, facing=1).with_(ears=-0.1)
        CAT.draw(c.cv, 410.0, 1445.0, 1.0, cpose, t)
        YUS.draw(c.cv, YX7, YG, 1.0, ypose, t)
        HAS.draw(c.cv, hx, HAS_Y, HAS_SC, hpose, t)
    c.front(WASH)


# ------------------------------------------------------------------ БИТ 8: Юсуф вытирает лужу, кот гордо сидит рядом
def b_wipe(c):
    t = c.t
    c.back(WASH, 'warm', 0.22 * smoothstep(0.0, 1.2, t))
    wipe = pp.ease_in_out(clamp01((t - 0.1) / 2.3))
    with c.world():
        sink_scene(c, wipe=wipe)
        amp = c.talk('yusuf')
        sw = math.sin(2 * math.pi * 1.9 * t)
        ypose = chars.crouch(0.9, facing=1).with_(arm_a=(52 + 24 * sw, 32), arm_b=(28, 40), item_a='rag', item_a_rot=14 * sw,
                                                  lean=9, head_pitch=0.2, head_tilt=-2 + 4 * amp, bob=2 * amp)
        YUS.draw(c.cv, 560.0, 1440.0, 1.0, ypose, t)
        cpose = chars.cat_sit(t, facing=-1).with_(head_pitch=-0.45, ears=-0.5, tail_ang=-80, tail_curl=22, tail_wag=7, tail_freq=0.9, sy=1.03)
        CAT.draw(c.cv, 800.0, 1462.0, 1.0, cpose, t)
        hx, hy = CAT.anchor('head_top', 800.0, 1462.0, 1.0, cpose, t)
        chars.icon(c.cv, 'sparks', hx, hy, t, t0=0.5)
    c.front(WASH)


# ------------------------------------------------------------------ сборка
L_NARR = pl.Line('narrator', 'Юсуф помыл руки... а кран закрыть забыл.')
L_Y1 = pl.Line('yusuf', 'Финик, ты что? Куда ты меня тянешь?', 'surprised and puzzled, being tugged along')
L_Y2 = pl.Line('yusuf', 'Ой! Вода всё это время лилась!', 'shocked and alarmed, quick')
L_HAS = pl.Line('hasan', 'Вода — дар Аллаха. Аллах не любит расточительных.', 'serious, calm and respectful, clear short pause between the two sentences')
L_Y3 = pl.Line('yusuf', 'Спасибо, Финик!', 'warm, grateful and cheerful')

C = sets.Camera
BEATS = [
    pl.Beat('hook', b_hook, window=2.0, lead=0.1, pause=0.0,
            cam=[(0.0, C(P.CX - 20, 1215, 1.6)), (1.0, C(P.CX + 30, 1270, 1.34)), (2.0, C(P.CX + 130, 1330, 1.12))],
            sfx=lambda b: [(0.0, 'water_stream', 1.0, {'dur': 2.4}), (0.04, 'splash', 0.8), (0.34, 'splash', 0.55), (0.56, 'rustle_cloth', 0.6)]
            + [(t, 'step_stone', 0.9) for t in HOOK_STEPS]),
    pl.Beat('cat', b_cat, window=3.6, lead=0.25, pause=0.5, trans='cut', lines=[L_NARR],
            cam=[(0.0, C(P.CX + 40, 1300, 1.12)), (4.2, C(P.CX - 30, 1270, 1.36))],
            sfx=lambda b: [(0.0, 'water_stream', 0.8, {'dur': b.dur + 0.3}), (0.4, 'meow_short', 0.45), (b.line_end[0] + 0.05, 'meow_scared', 0.9)]),
    pl.Beat('plug', b_plug, window=2.4, lead=0.0, pause=0.0, trans='cut',
            cam=[(0.0, C(P.CX - 20, 1270, 1.4)), (1.2, C(P.CX - 10, 1250, 1.5)), (2.4, C(P.CX, 1290, 1.3))],
            sfx=lambda b: [(0.0, 'water_stream', 0.8, {'dur': 2.7}), (1.15, 'slap', 0.5), (1.2, 'splash', 0.95), (1.55, 'meow_grumpy', 0.9), (1.9, 'splash', 0.7), (2.15, 'splash', 0.6)]),
    pl.Beat('hop', b_hop, window=2.0, lead=0.0, pause=0.0, trans='cut',
            cam=[(0.0, C(430, 1340, 1.0)), (2.0, C(500, 1340, 1.05))],
            sfx=lambda b: [(0.0, 'water_stream', 0.8, {'dur': 2.3}), (0.1, 'splash', 0.5), (0.52, 'thump', 0.7), (0.75, 'meow_grumpy', 0.8), (0.7, 'rustle_cloth', 0.5)]
            + [(t, 'step_stone', 0.35) for t in CAT_RUN_STEPS()]),
    pl.Beat('room', b_room, window=3.8, lead=1.1, pause=0.3, trans='slide', lines=[L_Y1],
            cam=[(0.0, C(540, 1150, 1.0)), (1.2, C(520, 1170, 1.04)), (4.3, C(330, 1190, 1.08))],
            sfx=lambda b: [(0.0, 'ball_bounce', 0.7), (0.62, 'ball_bounce', 0.6), (0.86, 'ball_bounce', 0.4), (0.8, 'meow_short', 0.7), (0.95, 'rustle_cloth', 0.6)]
            + [(t, 'step_carpet', 0.3) for t in footfall_times(lambda t: 1100.0 * clamp01(t / 0.85), 1100.0, 60.0, 0.0, 0.85)]
            + [(t, 'step_carpet', 0.9) for t in footfall_times(lambda t: 640.0 - room_yx(t), 500.0, 70.0, DRAG_T0, 4.0)]),
    pl.Beat('enter', b_enter, window=3.6, lead=1.0, pause=0.5, trans='cut', lines=[L_Y2],
            cam=[(0.0, C(900, 1330, 1.0)), (1.2, C(700, 1310, 1.1)), (4.0, C(560, 1290, 1.3))],
            sfx=lambda b: [(0.0, 'water_stream', 0.8, {'dur': b.dur + 0.3}), (ENTER_END, 'splash', 0.5)]
            + [(t, 'step_stone', 0.9) for t in footfall_times(lambda t: 1260.0 - enter_x(t), 575.0, 70.0, 0.0, ENTER_END)]),
    pl.Beat('close', b_close, window=2.8, lead=0.0, pause=0.0, trans='cut',
            cam=[(0.0, C(620, 1270, 1.25)), (1.0, C(560, 1250, 1.4)), (1.6, C(460, 1215, 1.45)), (2.8, C(450, 1215, 1.55))],
            sfx=lambda b: [(0.0, 'water_stream', 0.8, {'dur': CLOSE_AT + 0.3}), (0.5, 'squeak', 0.9), (0.82, 'squeak', 0.8), (1.02, 'splash', 0.35),
                           (1.4, 'drop', 0.35), (2.2, 'drop', 0.9)]),
    pl.Beat('grandpa', b_grandpa, window=8.0, lead=0.9, pause=0.3, trans='fade', trans_dur=0.5, lines=[L_HAS],
            cam=[(0.0, C(720, 1300, 1.0)), (3.5, C(770, 1290, 1.22)), (6.0, C(740, 1300, 1.32)), (8.6, C(700, 1320, 1.25))],
            sfx=lambda b: [(0.2, 'rustle_cloth', 0.5), (6.0, 'rustle_cloth', 0.5)]
            + [(t, 'step_stone', 0.7) for t in footfall_times(lambda t: 1360.0 - has_walk_x(t), 480.0, 120.0, 0.0, 1.0)]),
    pl.Beat('wipe', b_wipe, window=2.6, lead=0.35, pause=0.8, trans='slide', lines=[L_Y3],
            cam=[(0.0, C(560, 1370, 1.2)), (2.8, C(620, 1380, 1.34))],
            sfx=lambda b: [(0.1, 'purr', 1.0, {'dur': b.dur + 0.1})] + [(t, 'rustle_cloth', 0.5) for t in (0.15, 0.68, 1.2, 1.73, 2.25)]),
]

SHORT = pl.Short('s07_open_tap', 'Как научить ребёнка беречь воду без лекций', BEATS, out_dir=os.path.join(HERE, 'out'))

if __name__ == '__main__':
    sys.exit(pl.main(SHORT))
