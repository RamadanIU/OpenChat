# -*- coding: utf-8 -*-
"""lum.cast — герои фильма: Салим и дедушка Мурад. Свой рисунок, объём и ткань.
Кинематика (углы позы) — общая с motionkit.anim; лицо — только рот."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from motionkit.character import Character as _K, pose, ik2
from motionkit import anim
from .base import *
from .gb import GB, Light

def _add(a, b, k=1.): return (a[0] + b[0] * k, a[1] + b[1] * k)
def _mid(a, b, k=.5): return (lerp(a[0], b[0], k), lerp(a[1], b[1], k))
def _rot(x, y, d): r = math.radians(d); c, s = math.cos(r), math.sin(r); return x * c - y * s, x * s + y * c

BOY = dict(head=.138, neck=.016, torso=.225, uarm=.122, farm=.115, thigh=.165, shin=.165, foot=.092, arm_w=.082, leg_w=.082, body_w=.128, hand=.036, pelvis=.06, posture=0)
OLD = dict(head=.095, neck=.022, torso=.285, uarm=.16, farm=.145, thigh=.205, shin=.205, foot=.088, arm_w=.078, leg_w=.075, body_w=.135, hand=.031, pelvis=.06, posture=4)

class Hero(_K):
    def __init__(s, kind):
        super().__init__(name=kind, build='child' if kind == 'boy' else 'adult')
        s.kind = kind; s.b = dict(BOY if kind == 'boy' else OLD); s.robe_len = 1.0
        if kind == 'boy':
            s.c = dict(skin='#dc9f70', coat='#e9a62f', coat2='#c07a1c', scarf='#d5402f', scarf2='#f0d9b0', cap='#f4ecd8', cap2='#2d7f86', hair='#2b1a14', pants='#33416b', boot='#7a4527', sole='#3a2318')
            s.coat_len = 1.02
        else:
            s.c = dict(skin='#c98a62', coat='#2c5566', coat2='#1f3d4c', scarf='#efe6d2', scarf2='#d9ccb0', cap='#f6f2e8', cap2='#8a9aa0', hair='#ece7dc', pants='#4a4038', boot='#4b3427', sole='#2a1c14')
            s.coat_len = 1.28

    # ------------------------------------------------------------------ позиция
    def place(s, x, y, h, p=None, face=1., reach=None):
        p = pose(**(p or {})); M, J, ylow = s.matrix(x, y, h, p, face)
        if reach:
            inv_ = skia.Matrix(); M.invert(inv_)
            J = s.skeleton(p, {k: tuple(inv_.mapXY(*v)) for k, v in reach.items()})
        mp = lambda q: tuple(M.mapXY(q[0], q[1])); b = s.b
        o = dict(hf=mp(J['haf']), hb=mp(J['hab']), head=mp(J['Hc']), pelvis=mp(J['P']), neck=mp(J['N']), sh=mp(J['S']), ff=mp(J['anf']), fb=mp(J['anb']),
                 top=mp(_add(J['Hc'], (math.sin(math.radians(180 - J['HL'])), math.cos(math.radians(180 - J['HL']))), b['head'] * 1.15)), M=M, J=J, p=p, ylow=ylow, h=h, x=x, y=y, face=face)
        return o

    def draw(s, cv, x, y, h, p=None, L=None, face=1., t=0., held=None, heldb=None, reach=None, flow=.15, tail=None, over=None, shadow=.45, brush=.1, wrap=None, behind=None, scol='#0a1020', pre=None):
        """held(gb, (hx,hy), h) — предмет в передней руке, heldb — в задней; tail — мировая точка конца шарфа;
        over(gb, o) — поверх героя (ведро, ветки), behind(gb,o) — позади. Возвращает точки суставов (px)."""
        o = s.place(x, y, h, p, face, reach); J, M, p = o['J'], o['M'], o['p']
        pts = [o[k] for k in ('hf', 'hb', 'head', 'pelvis', 'ff', 'fb', 'top')]
        if tail: pts.append(tail)
        m = .34 * h; x0 = min(q[0] for q in pts) - m; x1 = max(q[0] for q in pts) + m; y0 = min(q[1] for q in pts) - m; y1 = max(q[1] for q in pts) + m * .8
        x0, y0, x1, y1 = max(x0, -80), max(y0, -80), min(x1, W + 80), min(y1, H + 80)
        if x1 - x0 < 8 or y1 - y0 < 8: return o
        g = GB(x1 - x0, y1 - y0, math.floor(x0), math.floor(y0)); s.g = g
        if shadow:
            lift = max(0., (y - o['ylow']) / h); q = paint(scol, shadow * (1 - min(.7, lift * 2)), blur_=h * .018)
            cx = (o['ff'][0] + o['fb'][0] + o['pelvis'][0]) / 3; cv.drawOval(skia.Rect(cx - h * .2, y - h * .025, cx + h * .2, y + h * .028), q)
        if pre: pre(cv, o)
        if behind: behind(g, o)
        s._arm(g, J, M, 'b', p, .78)
        if heldb: heldb(g, o['hb'], h)
        s._leg(g, J, M, 'b', .8); s._leg(g, J, M, 'f', 1.)
        if s.kind == 'boy': s._tail(g, J, M, p, t, flow, tail)
        s._coat(g, J, M, p, t); s._head(g, J, M, p, t)
        if held: held(g, o['hf'], h)
        s._arm(g, J, M, 'f', p, 1.); s._neckwear(g, J, M, p, t)
        if over: over(g, o)
        im = to_img(g.shade(L or Light(), brush)); cv.drawImage(im, g.ox, g.oy); o['gb'] = g
        return o

    # ------------------------------------------------------------------ части
    def _arm(s, g, J, M, sd, p, k):
        b, c = s.b, s.c; sh, el, ha = J['sh' + sd], J['el' + sd], J['ha' + sd]; w = b['arm_w']; col = shadec(c['coat'], k)
        dx, dy = ha[0] - el[0], ha[1] - el[1]; l = math.hypot(dx, dy) or 1e-6; ux, uy = dx / l, dy / l
        hc = _add(ha, (ux, uy), b['hand'] * .15); r = b['hand']
        # кисть: ладонь + пальцы + большой палец
        px, py = (-uy, ux) if (-uy) * 1 + ux * -.6 > 0 else (uy, -ux)           # сторона большого пальца
        hand = union(oval(hc[0], hc[1], r * .98, r * .98), ribbon([hc, _add(_add(hc, (ux, uy), r * .95), (px, py), -r * .1)], r * 1.75, r * 1.25),
                     ribbon([_add(hc, (px, py), r * .4), _add(_add(hc, (px, py), r * .95), (ux, uy), r * .62)], r * .72, r * .6))
        g.add(hand, shadec(c['skin'], k), R=r * .9, M=M, ao=.3, aos=.018)
        wr = _mid(el, ha, .82)
        sl = ribbon([sh, _mid(sh, el, .55), el, _mid(el, ha, .45), wr], w * 1.12, w * 1.12, cap=True)
        def fold(cv):
            q = paint((.2, .2, .2), .6, w * .10, blur_=w * .05); q2 = paint((.85, .85, .85), .5, w * .09, blur_=w * .05)
            for u, a in ((-.25, .5), (.05, .7), (.3, .4)):
                cx, cy = el[0] + ux * u * w * 2, el[1] + uy * u * w * 2
                cv.drawLine(cx - uy * w * .5, cy + ux * w * .5, cx + uy * w * a * .5, cy - ux * w * a * .5 + w * .1, q)
                cv.drawLine(cx - uy * w * .5 + ux * w * .12, cy + ux * w * .5 + uy * w * .12, cx + uy * w * a * .4 + ux * w * .12, cy - ux * w * a * .4 + uy * w * .12, q2)
        g.add(sl, col, R=w * .56, M=M, bump=fold, bk=1.5, ao=.42 if sd == 'f' else .1, aos=.022, aod=(0, .012))
        # манжета
        a0 = _mid(el, ha, .64); g.add(ribbon([a0, wr], w * 1.2, w * 1.26, cap=False), shadec(c['coat2'], k), R=w * .55, M=M, ao=.25, aos=.012)

    def _leg(s, g, J, M, sd, k):
        b, c = s.b, s.c; hp, kn, an = J['hp' + sd], J['kn' + sd], J['an' + sd]; w = b['leg_w']
        g.add(ribbon([hp, _mid(hp, kn), kn, _mid(kn, an, .5), _mid(kn, an, .8)], w * 1.15, w * 1.0), shadec(c['pants'], k), R=w * .55, M=M, ao=.25, aos=.02)
        he, to = J['heel' + sd], J['toe' + sd]; fx, fy = to[0] - he[0], to[1] - he[1]; fl = math.hypot(fx, fy) or 1e-6; fx, fy = fx / fl, fy / fl
        ux, uy = an[0] - kn[0], an[1] - kn[1]; ul = math.hypot(ux, uy) or 1e-6; ux, uy = ux / ul, uy / ul
        top = _mid(kn, an, .52); ft = b['foot']
        shaft = ribbon([top, _mid(top, an, .6), an], w * 1.05, w * .98)
        heel = _add(he, (ux, uy), .002); toe = _add(to, (-fx, -fy), ft * .12)
        foot = ribbon([heel, _mid(heel, toe, .5), toe], .062, .066)
        g.add(ribbon([_add(heel, (-fy, fx), .016), _add(toe, (-fy, fx), .014)], .044, .046), shadec(c['sole'], k), R=.012, M=M, ao=.1)
        def crease(cv):
            q = paint((.25, .25, .25), .6, .010, blur_=.005)
            m = an; cv.drawLine(m[0] - fx * .03, m[1] - fy * .03 - .004, m[0] + fx * .035, m[1] + fy * .035 + .004, q)
            m = _mid(top, an, .55); cv.drawLine(m[0] - fx * .03, m[1] - fy * .03, m[0] + fx * .03, m[1] + fy * .03 + .006, q)
        g.add(union(shaft, foot), shadec(c['boot'], k), R=.034, M=M, bump=crease, bk=1.4, ao=.3, aos=.02, spec=.12)
        g.add(ribbon([_add(top, (ux, uy), -.008), _add(top, (ux, uy), .016)], w * 1.16, w * 1.16, cap=False), shadec(c['boot'], k * 1.25), R=.014, M=M, ao=.2, aos=.01)

    def _coat(s, g, J, M, p, t):
        b, c = s.b, s.c; up, n = J['up'], J['n']; P, S, N = J['P'], J['S'], J['N']; bw = b['body_w']; bk = p['back']; lk = p['look']
        rl = s.coat_len; old = s.kind != 'boy'; fl = .02 + .035 * rl
        hf, hb = s._leg_point(J, 'f', rl), s._leg_point(J, 'b', rl)
        F_, B_ = (hf, hb) if hf[0] >= hb[0] else (hb, hf)
        fw = 1.18 if old else 1.12
        SF, SB = _add(S, n, bw * .74), _add(S, n, -bw * .76); mid = _mid(P, S)
        CF, CB = _add(mid, n, bw * (1.06 if old else 1.0)), _add(mid, n, -bw * .95)
        WF, WB = _add(P, n, bw * fw), _add(P, n, -bw * 1.05)
        stand = min(J['knf'][1], J['knb'][1]) > P[1] + b['thigh'] * .5
        HF, HB = (F_[0] + bw * .52 + fl, F_[1] + .012), (B_[0] - bw * .52 - fl, B_[1] + .012)
        if stand:
            mw = bw * 1.62; HF = (min(HF[0], P[0] + mw + J['L'] * .0004), HF[1]); HB = (max(HB[0], P[0] - mw), HB[1])
        if HF[0] - HB[0] < bw * 2.1: q = (HF[0] + HB[0]) / 2; HF = (q + bw * 1.05, HF[1]); HB = (q - bw * 1.05, HB[1])
        sw = .008 * math.sin(t * 2.1) + p['wind'] * .03; HB = (HB[0] - abs(p['wind']) * .05, HB[1] - abs(p['wind']) * .012)
        hm = _mid(HF, HB); HM = (hm[0] + sw, max(HF[1], HB[1]) + .014)
        side = lambda A, W_, u: _add(_mid(W_, A, u), n, 0)
        pts = [SB, _add(N, up, .008), SF, CF, WF, _mid(WF, HF, .55), HF, _add(_mid(HF, HM), (0, .006)), HM, _add(_mid(HM, HB), (0, .006)), HB, _mid(WB, HB, .55), WB, CB]
        path = curve(pts, True, .52); s.coat_path = path; s.hem = (HF, HB)
        fx = bw * (.18 + .62 * lk)              # линия застёжки
        def bump(cv):
            d = paint((.16, .16, .16), .55, .016, blur_=.009); l = paint((.9, .9, .9), .45, .014, blur_=.009)
            for u, v, a in ((-.55, -.35, .9), (-.15, .1, 1.), (.35, .5, .9), (.75, .85, .7)):
                x0 = _add(P, n, bw * u); x1 = (lerp(HB[0], HF[0], .5 + v * .5), HM[1]); m = _mid(x0, x1, .3)
                cv.drawPath(curve([m, _mid(m, x1, .5), x1], False), d); cv.drawPath(curve([_add(m, (.014, 0)), _add(_mid(m, x1, .5), (.014, 0)), _add(x1, (.014, 0))], False), l)
            for q in (.22, .5):                   # складки у локтя/подмышки
                a = _add(_add(S, up, -.05 - q * .16), n, bw * .1); cv.drawPath(curve([a, _add(a, n, bw * .4), _add(_add(a, n, bw * .8), up, .02)], False), d)
        def deco(cv):
            hem = curve([_add(HB, (-.06, -.006)), _add(HM, (0, -.012)), _add(HF, (.06, -.006))], False); cv.drawPath(hem, paint(c['coat2'], .95, .03))
            cv.drawPath(curve([_add(HB, (-.06, -.03)), _add(HM, (0, -.036)), _add(HF, (.06, -.03))], False), paint(shadec(c['coat'], 1.35), .8, .0045))
            if not bk:
                a = _add(N, n, fx * .55); d_ = _add(P, n, fx); e = (lerp(HB[0], HF[0], .5 + .32 * lk + .1), HM[1])
                cv.drawPath(curve([a, _mid(a, d_), d_, e], False), paint(c['coat2'], .85, .007))
                if old:                              # латунные пуговицы двубортного бушлата
                    for i in range(4):
                        q = _mid(_add(S, n, fx * .8), _add(P, n, fx), .22 + i * .27)
                        for sg in (-.036, .03): cv.drawCircle(q[0] + n[0] * sg, q[1] + n[1] * sg, .0115, paint('#6d4a16')); cv.drawCircle(q[0] + n[0] * sg - .002, q[1] + n[1] * sg - .003, .009, paint('#e8bd5c'))
                else:                                # клеванты
                    for i in range(3):
                        q = _mid(_add(S, n, fx * .8), _add(P, n, fx), .2 + i * .36); a1, a2 = _add(q, n, -.034), _add(q, n, .034)
                        cv.drawLine(*a1, *a2, paint('#8a531c', 1, .007)); cv.drawLine(*_add(q, up, .012), *_add(q, up, -.012), paint('#fbeccb', 1, .013))
                pk = _add(_add(P, up, -.045), n, bw * (-.15 + .1 * lk)); pp = _add(pk, n, -bw * .62)
                cv.drawPath(curve([pp, _add(_mid(pp, pk), up, -.012), pk], False), paint(c['coat2'], .9, .009))
            else: cv.drawLine(*_add(N, up, -.02), *_add(P, up, -.1), paint(c['coat2'], .5, .005))
        g.add(path, c['coat'], R=bw * .8, M=M, deco=deco, bump=bump, bk=2.0, ao=.35, aos=.025, soft=.35, flat=.95)
        # капюшон за спиной
        if s.kind == 'boy':
            a = _add(S, n, -bw * (.62 if not bk else .0)); hd = curve([_add(a, up, .055), _add(_add(a, n, -.055 if not bk else -.1), up, .02), _add(_add(a, n, -.05 if not bk else -.075), up, -.055), _add(_add(a, n, .03), up, -.075 if not bk else -.1), _add(_add(a, n, .06 if not bk else .09), up, .01)])
            g.add(hd, shadec(c['coat'], .92), R=.05, M=M, ao=.35, aos=.018, bump=lambda cv: cv.drawPath(curve([_add(a, n, -.04), _add(_add(a, up, -.03), n, 0), _add(a, n, .04)], False), paint((.15, .15, .15), .6, .012, blur_=.006)), bk=1.5)

    def _neckwear(s, g, J, M, p, t):
        b, c = s.b, s.c; up, n = J['up'], J['n']; N = _add(J['N'], up, -.012); bw = b['body_w']
        def knit(cv):
            for i in range(-14, 15):
                q = _add(N, n, i * .0125); cv.drawLine(q[0] - up[0] * .06, q[1] - up[1] * .06, q[0] + up[0] * .06 + .006, q[1] + up[1] * .06, paint((.12, .12, .12), .6, .0042, blur_=.0015))
        if s.kind == 'boy':
            r = bw * .72; a, d = _add(N, n, -r), _add(N, n, r * 1.02)
            g.add(ribbon([_add(a, up, .012), _add(N, up, -.022), _add(d, up, .004)], .058, .058), c['scarf'], R=.03, M=M, bump=knit, bk=1.6, ao=.45, aos=.018)
            g.add(ribbon([_add(a, up, .036), _add(_add(N, up, .008), n, .01), _add(_add(d, up, .03), n, -.012)], .05, .05), c['scarf'], R=.026, M=M, bump=knit, bk=1.6, ao=.4, aos=.012)
        elif not p['back']:
            pass

    def _tail(s, g, J, M, p, t, flow, tail):
        b, c = s.b, s.c; N = _add(_add(J['N'], J['up'], -.0), J['n'], -b['body_w'] * .5); L = .40
        if tail is not None:
            inv_ = skia.Matrix(); M.invert(inv_); T = tuple(inv_.mapXY(*tail)); d = math.hypot(T[0] - N[0], T[1] - N[1]); sag = max(0, L * 1.05 - d) * .5
            pts = [N] + [_add(_mid(N, T, i / 6), (0, sag * math.sin(math.pi * i / 6) + .004 * math.sin(t * 9 + i))) for i in range(1, 7)]
        else:
            pts = [N]; a = -8 - 78 * min(flow, 1.25)       # угол от вертикали вниз, минус — назад
            for i in range(1, 7):
                w = math.sin(t * (3.2 + 5 * flow) - i * .95) * (5 + 17 * min(1, flow)) * (i / 6 + .25)
                r = math.radians(a + w - (6 - i) * 2 * (1 - flow)) - math.radians(p['rot']); pts.append(_add(pts[-1], (math.sin(r) * L / 6, math.cos(r) * L / 6)))
        sp = spline(pts, 5); nn = len(sp)
        def deco(cv):
            for k in (.74, .86):
                i = int(k * (nn - 1)); a, d = sp[i], sp[i + 1]; dx, dy = d[0] - a[0], d[1] - a[1]; l = math.hypot(dx, dy) or 1e-6
                cv.drawLine(a[0] - dy / l * .04, a[1] + dx / l * .04, a[0] + dy / l * .04, a[1] - dx / l * .04, paint(c['scarf2'], 1, .014))
        def knit(cv):
            for i in range(0, nn - 1):
                a, d = sp[i], sp[i + 1]; dx, dy = d[0] - a[0], d[1] - a[1]; l = math.hypot(dx, dy) or 1e-6
                cv.drawLine(a[0] - dy / l * .03, a[1] + dx / l * .03, d[0] + dy / l * .03, d[1] - dx / l * .03, paint((.15, .15, .15), .6, .004, blur_=.002))
        g.add(ribbon(pts, .042, .062, cap=False), c['scarf'], R=.026, M=M, deco=deco, bump=knit, bk=1.4, ao=.25, aos=.015)
        e, e0 = sp[-1], sp[-3]; dx, dy = e[0] - e0[0], e[1] - e0[1]; l = math.hypot(dx, dy) or 1e-6; dx, dy = dx / l, dy / l
        for i in range(-2, 3):
            q = (e[0] - dy * i * .013, e[1] + dx * i * .013); g.add(ribbon([q, _add(q, (dx, dy), .03 + .004 * (i % 2))], .009, .006), c['scarf2'], R=.005, M=M, ao=0)

    def _head(s, g, J, M0, p, t):
        b, c = s.b, s.c; R = b['head']; Hc = J['Hc']; lk = clamp01(p['look']); bk = p['back']; old = s.kind != 'boy'
        M = skia.Matrix(); M.preConcat(M0); M.preTranslate(*Hc); M.preRotate(J['HL']); M.preScale(R, R)      # далее единица = радиус головы
        nk = ribbon([(-.05, .6), (-.12, 1.25)], .62, .66, cap=False); g.add(nk, shadec(c['skin'], .82), R=.3, M=M, ao=.2)
        if old: g.add(ribbon([(-.62, 1.12), (0, 1.3), (.66, 1.1)], .42, .42), c['scarf'], R=.2, M=M, ao=.45, aos=.12, bk=1.5,
                      bump=lambda cv: [cv.drawLine(i * .1, .8, i * .1 + .02, 1.6, paint((.15, .15, .15), .6, .03, blur_=.012)) for i in range(-9, 10)])
        def strands(cv, sd=0):
            for i in range(16):
                x = -1.3 + i * .17 + rnd(i, sd) * .1; cv.drawPath(curve([(x, -1.2), (x + .12 * math.sin(i), -.2), (x - .1 + .2 * rnd(i, sd + 1), 1.2)], False), paint((.2, .2, .2), .5, .035, blur_=.02))
        # волосы сзади (кудри/седина)
        n_ = 8; hb = oval(-.18 - .1 * lk, .02, .98, .92)
        if not old:
            for i in range(n_):
                a = math.radians(108 + i * 22 if not bk else 20 + i * 20); rr = .26 + .06 * rnd(i, 4); hb = union(hb, oval(math.cos(a) * .88 - .12, math.sin(a) * .8 + .08, rr, rr))
        else: hb = union(hb, oval(-.62, .42, .42, .5), oval(-.4, .72, .4, .34))
        g.add(hb, c['hair'], R=.55, M=M, bump=strands, bk=1.7, ao=.35, aos=.14)
        if not bk:
            face = union(oval(.02, .02, .93, .95), oval(.12 + .2 * lk, .34, .74, .62))
            g.add(face, c['skin'], R=1.05, M=M, ao=.2, aos=.1, soft=.4, flat=.9)
            # ухо
            ex = -.52 - .30 * (1 - lk) + .02; g.add(oval(ex - .12 * lk, .16, .17, .23, 8), c['skin'], R=.13, M=M, ao=.3, aos=.05,
                bump=lambda cv: cv.drawPath(oval(ex - .12 * lk + .02, .17, .07, .12), paint((.1, .1, .1), .7, blur_=.02)), bk=2)
        if old and not bk: s._beard(g, M, lk, t, p)
        if not bk: s._mouth(g, M, p, t, old)
        # пряди надо лбом и у виска
        if not bk:
            sh = .3 * (lk - .45)
            if not old:       # рваная чёлка из-под шапочки и клинышек виска
                tf = [(-1.0, -.5), (-.98, .02), (-.8, .12), (-.72, -.06), (-.60, .04), (-.5, -.18), (-.36, -.1), (-.24, -.26), (-.06, -.14), (.08, -.3), (.26, -.2), (.38, -.36), (.56, -.28), (.68, -.42), (.95, -.5), (.4, -.8), (-.5, -.8)]
                fr = curve([(x + (sh if x > -.9 else 0), y) for x, y in tf], True, .28)
            else: fr = curve([(-1.0, -.5), (-.98, .3), (-.78, .5), (-.6, .3), (-.58, -.1), (-.4, -.2), (-.3, -.6)], True, .4)
            g.add(fr, c['hair'], R=.16, M=M, bump=lambda cv: strands(cv, 7), bk=1.6, ao=.4, aos=.09)
        # шапочка
        def pat(cv):
            cv.drawPath(curve([(-1.3, -.27), (0, -.33), (1.3, -.47)], False), paint(c['cap2'], 1, .10))
            if not old:
                for i in range(-9, 10):
                    x = i * .15 + .05 * lk; y = -.52 - .06 * x - .12 * (1 - (x) ** 2) * .3
                    q = skia.Path(); q.addPoly([skia.Point(x, y - .085), skia.Point(x + .055, y), skia.Point(x, y + .085), skia.Point(x - .055, y)], True); cv.drawPath(q, paint(c['cap2'] if i % 2 else '#d5402f'))
                    cv.drawCircle(x + .075, y - .15, .022, paint('#e0a93a'))
                cv.drawPath(curve([(-1.2, -.72), (0, -.86), (1.2, -.86)], False), paint(c['cap2'], .9, .035))
            else:
                for i in range(-10, 11): cv.drawLine(i * .13, -.42 - i * .008, i * .13 + .06, -.6 - i * .008, paint(c['cap2'], .8, .03)); cv.drawLine(i * .13 + .06, -.6 - i * .008, i * .13 + .13, -.42 - i * .008, paint(c['cap2'], .8, .03))
        cap = skia.Path(); cap.moveTo(-1.08, -.16); cap.cubicTo(-1.16, -.86, -.62, -1.3, -.02, -1.3); cap.cubicTo(.62, -1.3, 1.08, -.95, 1.03, -.36)
        cap.cubicTo(.6, -.22, -.4, -.14, -1.08, -.16); cap.close()
        g.add(cap, c['cap'], R=.72, M=M, deco=pat, ao=.45, aos=.1, bk=1.,
              bump=lambda cv: [cv.drawPath(curve([(i * .2, -.3), (i * .17, -.8), (i * .06, -1.3)], False), paint((.25, .25, .25), .4, .02, blur_=.01)) for i in range(-6, 7)])
        s.Mh = M

    def _beard(s, g, M, lk, t, p):
        x = .16 + .42 * lk; sw = .03 * math.sin(t * 1.6); bd = None
        for bx, by, r in ((-.42, .4, .3), (-.3, .72, .34), (-.02, .98, .4), (.3, .98, .38), (.55, .72, .3), (.02, 1.3, .36), (.24, 1.36, .3), (.12 + sw, 1.62, .24), (.1, .85, .45)):
            q = oval(bx + (x - .16) * .55, by, r, r); bd = q if bd is None else union(bd, q)
        def st(cv):
            for i in range(20): a = -.7 + i * .085; cv.drawPath(curve([(a + (x - .16) * .5, .3), (a * .9 + .1 + .06 * math.sin(i * 2.1), 1.), (a * .45 + .15, 1.9)], False), paint((.18, .18, .18), .55, .035, blur_=.018))
        g.add(bd, s.c['hair'], R=.36, M=M, bump=st, bk=1.8, ao=.4, aos=.12)
        ms = None
        for sg in (-1, 1): q = ribbon([(x, .40), (x + sg * .24, .42), (x + sg * .42, .56)], .2, .08); ms = q if ms is None else union(ms, q)
        g.add(ms, shadec(s.c['hair'], 1.3), R=.1, M=M, ao=.35, aos=.06)

    def _mouth(s, g, M, p, t, old):
        lk = clamp01(p['look']); mx = .12 + .5 * lk + (0 if not old else .02); my = .5 if not old else .62; w = .27 * (1 - .3 * lk); m = p['mouth']; talk = p['talk']
        op = 0
        if talk > 0:
            op = talk * clamp01(.5 + .55 * n1(t * 9, 7) + .25 * math.sin(t * 17))
            if op > .14: m = 'open'
        dark, line = '#5b1f1c', '#7a3426'
        def ln(cv, pa, wd=.075): cv.drawPath(pa, paint(line, 1, wd))
        def d(cv):
            if m in ('smile', 'smirk'):
                pa = skia.Path(); pa.moveTo(mx - w, my - .05); pa.quadTo(mx, my + .2 * (1 if m == 'smile' else .5), mx + w * .95, my - .08); ln(cv, pa)
            elif m == 'grin':
                pa = skia.Path(); pa.moveTo(mx - w * 1.05, my - .09); pa.quadTo(mx, my - .03, mx + w * 1.05, my - .11); pa.quadTo(mx + w * .5, my + .3, mx, my + .28); pa.quadTo(mx - w * .8, my + .24, mx - w * 1.05, my - .09); pa.close()
                cv.drawPath(pa, paint(dark)); cv.save(); cv.clipPath(pa, doAntiAlias=True); cv.drawPath(oval(mx, my + .3, w * .7, .13), paint('#d8685c')); cv.restore()
            elif m in ('o', 'open'):
                k = (.35 + .65 * op) if m == 'open' and talk else .8; ry = .05 + .13 * k; rx = w * (.62 if m == 'open' else .45)
                pa = oval(mx, my + .04, rx, ry); cv.drawPath(pa, paint(dark)); cv.save(); cv.clipPath(pa, doAntiAlias=True); cv.drawPath(oval(mx, my + .04 + ry * .9, rx * .8, ry * .55), paint('#d8685c')); cv.restore()
            elif m == 'frown':
                pa = skia.Path(); pa.moveTo(mx - w * .85, my + .09); pa.quadTo(mx, my - .1, mx + w * .85, my + .07); ln(cv, pa)
            elif m == 'wavy':
                pa = skia.Path(); pa.moveTo(mx - w, my); pa.cubicTo(mx - w * .5, my - .14, mx - w * .1, my + .14, mx + w * .25, my); pa.quadTo(mx + w * .6, my - .12, mx + w, my + .02); ln(cv, pa, .065)
            else: cv.drawLine(mx - w * .6, my, mx + w * .6, my - .01, paint(line, 1, .07))
        g.deco(d, M)

boy = Hero('boy'); ded = Hero('old')
