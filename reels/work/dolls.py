# -*- coding: utf-8 -*-
"""dolls — войлочные куклы: семья, кошка, котята, вязаные носки. На лице только рот."""
from felt import *
from felt import _t
SKIN = '#e3a57c'; MAROON = '#5a1522'; TONG = '#d9636a'; THR = '#7a2f2c'

def rot2(x, y, a): a = math.radians(a); c, s = math.cos(a), math.sin(a); return x * c - y * s, x * s + y * c
def elbow(a, b, L, bend):
    """локоть по длине руки: bend ±1 — в какую сторону"""
    dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1e-6; h = math.sqrt(max(0, (L / 2) ** 2 - (min(d, L) / 2) ** 2)); mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; return mx - dy / d * h * bend, my + dx / d * h * bend
def tube(pts, w0, w1=None, wm=None, n=10):
    """мягкая набивная трубка с круглыми концами одним контуром"""
    w1 = w0 if w1 is None else w1; P = spline(pts, n) if len(pts) > 2 else [tuple(lerp(pts[0][d], pts[1][d], i / 8) for d in (0, 1)) for i in range(9)]; n = len(P); L, R = [], []; ang = []
    for i, (x, y) in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, n - 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy) or 1e-6; u = i / (n - 1); w = lerp(w0, w1, u) / 2
        if wm: w = (lerp(w0, wm, u * 2) if u < .5 else lerp(wm, w1, u * 2 - 1)) / 2
        L.append((x - dy / l * w, y + dx / l * w)); R.append((x + dy / l * w, y - dx / l * w)); ang.append((dx / l, dy / l))
    def capa(p, d, w, sg):
        o = []
        for k in range(1, 7): a = math.pi * k / 7; nx, ny = -d[1], d[0]; o.append((p[0] + (nx * math.cos(a) + d[0] * sg * math.sin(a)) * w * sg, p[1] + (ny * math.cos(a) + d[1] * sg * math.sin(a)) * w * sg))
        return o
    c1 = [(P[-1][0] + (-ang[-1][1] * math.cos(a) + ang[-1][0] * math.sin(a)) * w1 / 2, P[-1][1] + (ang[-1][0] * math.cos(a) + ang[-1][1] * math.sin(a)) * w1 / 2) for a in [math.pi * k / 7 for k in range(1, 7)]]
    c0 = [(P[0][0] + (ang[0][1] * math.cos(a) - ang[0][0] * math.sin(a)) * w0 / 2, P[0][1] + (-ang[0][0] * math.cos(a) - ang[0][1] * math.sin(a)) * w0 / 2) for a in [math.pi * k / 7 for k in range(1, 7)]]
    return poly(L + c1 + R[::-1] + c0)
def arcp(x0, y0, cx, cy, x1, y1): p = skia.Path(); p.moveTo(x0, y0); p.quadTo(cx, cy, x1, y1); return p

# ============================================================ НОСКИ
SW, SH_ = 560, 240       # плоская развёртка: x — от резинки к мыску, y — поперёк
SOCKS = dict(red=('#d23b34', '#f3e3c4', 'stripe'), navy=('#2d5d8f', '#f0b13c', 'zig'), mint=('#55b79b', '#fbf0d8', 'dots'), pink=('#e27a9a', '#8a5bb0', 'stripe2'), grey=('#a9a59c', '#8e2f3b', 'plain'))
@functools.lru_cache(None)
def sock_tex(name):
    A, B, kind = SOCKS[name]; ts = 1.15 if name == 'grey' else .8; yy, xx = np.mgrid[0:SH_, 0:SW].astype(F); a, b = np.array(hx(A), F), np.array(hx(B), F); m = np.zeros((SH_, SW), F)
    if kind == 'stripe': m[(np.floor((xx - 90) / 34) % 2 == 1) & (xx > 100) & (xx < 430)] = 1
    if kind == 'stripe2': m[(np.floor((xx - 90) / 22) % 2 == 1) & (xx > 100) & (xx < 430)] = 1
    if kind == 'zig': m[(np.abs(((yy + 12) % 60) - 30) < ((xx - 110) % 96) * .9 - 26) & (((xx - 110) % 96) < 64) & (xx > 110) & (xx < 420)] = 1
    if kind == 'dots':
        for i in range(8):
            for j in range(4): cx, cy = 130 + i * 40, 30 + j * 60 + (30 if i % 2 else 0); m[(xx - cx) ** 2 + (yy - cy) ** 2 < 120] = 1
    m[xx > 455] = 1; hq = ((xx - 300) / 70) ** 2 + ((yy - 262) / 86) ** 2 < 1; m[hq] = 1 ; m[xx < 78] = 1
    if kind == 'zig': m[xx < 78] = 1
    c = a * (1 - m[..., None]) + b * m[..., None]; k = cv2.resize(_t('knit')[..., :2], None, fx=ts, fy=ts, interpolation=cv2.INTER_AREA if ts < 1 else cv2.INTER_CUBIC); k = np.rot90(k)[:SH_, :SW].astype(F) / 255.; k = np.ascontiguousarray(k); h = k[..., 1].copy(); al = k[..., 0].copy()
    rib = xx < 78; r = np.abs(np.sin(yy * math.pi / 13)); h[rib] = (.2 + .6 * r)[rib]; al[rib] = (.36 + .22 * r)[rib]
    c = np.clip(c * (1 + (al[..., None] - .5) * 1.5), 0, 1); return to_img(np.dstack([(c * 255), np.full((SH_, SW), 255)]).astype(np.uint8)), to_img(np.dstack([np.full((SH_, SW), 128), h * 255, np.zeros((SH_, SW)), np.full((SH_, SW), 255)]).astype(np.uint8))
@functools.lru_cache(None)
def _imp(name, which): p = skia.Paint(AntiAlias=False); p.setShader(sock_tex(name)[which].makeShader(skia.TileMode.kClamp, skia.TileMode.kClamp, LIN)); return p
def sock(g, M, name, spine, wf=None, R=46, open_=True, kit=None, flip=1):
    """spine — точки от резинки к мыску (локальные), wf(u) — ширина; flip=-1: пятка с другой стороны"""
    P = spline(spine, 12); n = len(P); d = [0.]
    for a, b in zip(P, P[1:]): d.append(d[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    wf = wf or (lambda u: 120); L, Rr, pos, tex = [], [], [], []
    for i, (x, y) in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, n - 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy) or 1e-6; u = d[i] / d[-1]; w = wf(u) / 2 * (math.sqrt(max(0, 1 - ((u - .86) / .14) ** 2)) if u > .86 else 1); nx, ny = -dy / l * flip, dx / l * flip
        L.append((x + nx * w, y + ny * w)); Rr.append((x - nx * w, y - ny * w))
        for k in range(7): v = k / 6; q = 1 - 2 * v; pos.append(skia.Point(x - nx * w * q * 1.06, y - ny * w * q * 1.06)); tex.append(skia.Point(u * (SW - 2) + 1, v * (SH_ - 2) + 1))
    ix = []
    for i in range(n - 1):
        for k in range(6): p = i * 7 + k; ix += [p, p + 1, p + 7, p + 1, p + 8, p + 7]
    V = skia.Vertices(skia.Vertices.VertexMode.kTriangles_VertexMode, pos, tex, None, ix)
    def warp(c, which): c.drawVertices(V, _imp(name, which), skia.BlendMode.kDst)
    path = poly(L + Rr[::-1]); (x0, y0), (x1, y1) = P[0], P[1]; an = math.degrees(math.atan2(y1 - y0, x1 - x0)); w0 = wf(0)
    if open_: g.add(oval(x0, y0, w0 * .20, w0 * .5, an), shadec(SOCKS[name][1], .35), 8, M, SMOOTH, ao=.3)
    g.add(path, None, R, M, mat('knit', 1, 0, 5.5, .8, .5), warp=warp, aos=14, aod=(4, 12))
    if open_ != 'low': g.add(tube([L[0], ((L[0][0] + Rr[0][0]) / 2 + math.cos(math.radians(an)) * w0 * .16, (L[0][1] + Rr[0][1]) / 2 + math.sin(math.radians(an)) * w0 * .16), Rr[0]], 20, 20), SOCKS[name][1], 9, M, KNITS, ao=.35, aos=5)
    return P

def crawl_sock(g, M, name, ph, L_=520, amp=1., tail=1., sq=1.):
    """носок ползёт гусеницей: ph — фаза шага 0..1 (сжался горбом → вытянулся)"""
    k = (.5 - .5 * math.cos(ph * 6.283)) * amp; l = L_ * (1 - .30 * k); hp = 26 + 150 * k; pts = [(-l * .5, -52 - 10 * k), (-l * .30, -56 - hp * .55), (-l * .06, -60 - hp), (l * .20, -56 - hp * .5), (l * .50, -46)]
    if tail:
        w = math.sin(ph * 6.283 * 1 + 1.) * 16; x, y = pts[0]; cat_tail(g, M, [(x + 50, y - 4), (x - 24, y - 14), (x - 70, y - 60 + w * .5), (x - 62 + w, y - 130)], 34, 26, seed=77)
    sock(g, M, name, pts, lambda u: (112 + 26 * math.exp(-((u - .42) / .22) ** 2) * (1 + .5 * k)) * sq, 44)

# ============================================================ КОШКА
ORG, ORD, WHT = '#e8903a', '#b85a1e', '#fbf0dc'
def cat_tail(g, M, pts, w0=60, w1=46, col=ORG, dk=ORD, tip=WHT, n=6, seed=5):
    P = spline(pts, 10); N_ = len(P)
    def deco(c):
        for k in range(n):
            u = (k + .7) / n * .80; i = min(N_ - 2, int(u * (N_ - 1))); (x, y), (x2, y2) = P[i], P[min(N_ - 1, i + 2)]; l = math.hypot(x2 - x, y2 - y) or 1; nx, ny = -(y2 - y) / l, (x2 - x) / l; c.drawLine(x + nx * w0, y + ny * w0, x - nx * w0, y - ny * w0, paint(dk, 1, w0 * .26))
        i = int(N_ * .86); q = skia.Path(); q.moveTo(*P[i]); [q.lineTo(*p) for p in P[i:]]; c.drawPath(q, paint(tip, 1, w0 * 2.2, cap='butt'))
    g.add(tube(pts, w0, w1), col, w0 * .5, M, mat(hair=1.7), deco=deco, seed=seed)
def cat_mouth(g, M, w=30, col='#6b2a24', open_=0., th=7):
    if open_ > .05:   # открытый рот: одна простая улыбка-лодочка, без «галочки» сверху
        ww = w * (.80 + .12 * open_); hh = 8 + open_ * 46; q = skia.Path(); q.moveTo(-ww, 2); q.quadTo(0, 11, ww, 2); q.cubicTo(ww * .94, hh * .95, ww * .46, hh * 1.22, 0, hh * 1.22); q.cubicTo(-ww * .46, hh * 1.22, -ww * .94, hh * .95, -ww, 2); q.close()
        g.add(q, MAROON, 5, M, SMOOTH, ao=0, deco=lambda c: c.drawOval(skia.Rect(-w * .5, hh * .66, w * .5, hh * 1.7), paint(TONG))); g.stitch(q, col, th * .8, (0, 0), M); return
    p = skia.Path(); p.moveTo(-w, -2); p.quadTo(-w * .85, w * .62, -w * .42, w * .56); p.quadTo(-w * .06, w * .5, 0, 0); p.quadTo(w * .06, w * .5, w * .42, w * .56); p.quadTo(w * .85, w * .62, w, -2); g.stitch(p, col, th, (0, 0), M)
def cat_head(g, M, r=130, col=ORG, dk=ORD, muz=WHT, lx=0., ly=0., mouth=0., ears=0., stripes=True, seed=11, nom=False):
    for sgn in (-1, 1):
        q = curve([(sgn * r * .42, -r * .74), (sgn * r * (.84 + .1 * ears), -r * (1.46 - .3 * ears)), (sgn * r * 1.0, -r * .28)], True, .22); g.add(q, col, r * .16, M, FELT, seed=seed + sgn); g.add(curve([(sgn * r * .56, -r * .78), (sgn * r * (.82 + .08 * ears), -r * (1.24 - .26 * ears)), (sgn * r * .90, -r * .46)], True, .22), '#efb39a', r * .1, M, SMOOTH, ao=.2)
    def deco(c):
        if stripes:
            for dx, l in ((0, .52),): c.drawLine(dx * r, -r * 1.05, dx * r, -r * (1.05 - l), paint(dk, 1, r * .17))
            for sgn in (-1, 1):
                for j in range(2): y = r * (.02 + j * .30); c.drawLine(sgn * r * 1.2, y - r * .02, sgn * r * (.84 - .04 * j), y + r * .05, paint(dk, 1, r * .12))
    g.add(curve([(0, -r * .90), (r * .72, -r * .70), (r * 1.08, 0), (r * .80, r * .66), (0, r * .84), (-r * .80, r * .66), (-r * 1.08, 0), (-r * .72, -r * .70)], True, .56), col, r * .62, M, mat(hair=1.4), deco=deco, seed=seed + 5)
    mx, my = lx * r * .34, r * .34 + ly * r * .22; Mm = mul(M, T(mx, my)); g.add(oval(0, r * .10, r * .56, r * .38), muz, r * .28, Mm, FELT, ao=.12, aos=6)
    if not nom: cat_mouth(g, mul(Mm, T(0, r * -.02)), r * .23, open_=mouth, th=max(4, r * .055))

def kitten(g, M, col, sockn, up=1., t=0., seed=0, h=300, lx=0., mouth=0., tilt=0.):
    """котёнок в носке-спальнике: up 0 — спрятан, 1 — высунулся (с перелётом)"""
    dk = {'#e8903a': '#b85a1e', '#8f8a86': '#5e5a58', '#fbf0dc': '#e0b27a', '#5a4a46': '#3a2e2c', '#eebf8a': '#c98f52'}.get(col, '#7a5a40'); r = 78; hy = -h - 14 + (1 - up) * 190; br = math.sin(t * 5 + seed) * 2
    g.add(oval(0, -h + 40, 82, 32), shadec(SOCKS[sockn][1], .32), 8, M, SMOOTH, ao=.3)
    if up > .02:
        yy = hy + br - 34; q = curve([(-46, yy + 40), (46, yy + 40), (62, -h + 90), (-62, -h + 90)], True, .3) if yy + 40 < -h + 80 else None
        if q is not None: g.add(q, col, 34, M, mat(hair=1.4), ao=.2, seed=30 + seed * 7)
        Mh = mul(M, T(lx * 6, yy), Ro(tilt + math.sin(t * 2.3 + seed * 1.7) * 4, 0, 60)); cat_head(g, Mh, r, col, dk, WHT if col != WHT else '#fffaf0', lx, .2, mouth, seed=31 + seed * 7, stripes=col != WHT)
    sock(g, M, sockn, [(0, -h + 40), (0, -h * .62), (-4, -h * .30), (26, -62), (110, -52)], lambda u: 168 - 26 * u, 60, open_=False, flip=1)
    g.add(tube([(-80, -h + 44), (0, -h + 60), (80, -h + 44)], 34, 34), SOCKS[sockn][1], 15, M, KNITS, ao=.4, aos=7)
    if up > .5:
        for sgn in (-1, 1): g.add(tube([(sgn * 50, -h + 26 + (1 - up) * 40), (sgn * 53, -h + 62 + br * .5)], 32, 36), shadec(col, .93), 15, M, FELT, ao=.4, aos=5, seed=90 + sgn); [g.stitch(arcp(sgn * 53 + dx, -h + 66, sgn * 53 + dx, -h + 71, sgn * 53 + dx, -h + 77), shadec(col, .6), 2.6, (0, 0), M) for dx in (-6, 6)]

def murka(g, M, p=None, t=0.):
    """кошка анфас, сидит. p: hx,hy,ht — голова; sock — носок в зубах; tail: 'up'|'curl'; puff"""
    p = dict(dict(hx=0, hy=0, ht=0, lx=0, ly=0, mouth=0., ears=0., sock=None, puff=0., tail=[(110, -40), (230, -70), (290, -220), (240, -380), (300, -500)]), **(p or {}))
    pf = p['puff']; cat_tail(g, M, p['tail'], 62 + 50 * pf, 48 + 60 * pf, seed=61)
    def dk(c):
        for sgn in (-1, 1):
            for j in range(3): c.drawLine(sgn * 200, -120 - j * 62, sgn * (112 - j * 10), -104 - j * 62, paint(ORD, 1, 24))
    g.add(curve([(0, -330), (96, -280), (148, -120), (128, -8), (0, 6), (-128, -8), (-148, -120), (-96, -280)], True, .56), ORG, 80, M, mat(hair=1.5), deco=dk, seed=62)
    g.add(curve([(0, -290), (60, -230), (66, -110), (0, -50), (-66, -110), (-60, -230)], True, .56), WHT, 40, M, mat(hair=1.3), ao=.1, seed=63)
    for sgn in (-1, 1): g.add(tube([(sgn * 46, -170), (sgn * 50, -80), (sgn * 52, -18)], 62, 66), ORG, 30, M, FELT, seed=64 + sgn); g.add(oval(sgn * 56, -12, 46, 30), WHT, 22, M, FELT, seed=67 + sgn)
    Mh = mul(M, T(p['hx'], -400 + p['hy']), Ro(p['ht'], 0, 90)); cat_head(g, Mh, 138, lx=p['lx'], ly=p['ly'], mouth=p['mouth'], ears=p['ears'], seed=70, nom=bool(p['sock']))
    if p['sock']:
        r = 138; mx, my = p['lx'] * r * .34, r * .34 + p['ly'] * r * .22; sw = math.sin(t * 7) * 10 * p.get('sway', 1); Ms = mul(Mh, T(mx, my + 34))
        sock(g, Ms, p['sock'], [(-10, -8), (-30 + sw * .2, 60), (-34 + sw * .5, 150), (-10 + sw * .8, 228), (76 + sw, 262)], lambda u: 58 + 74 * min(1, u * 3.2), 44, open_=False)
        g.add(oval(-2, -26, 52, 24), WHT, 16, Ms, FELT, ao=.45, aos=6, seed=88); pth = arcp(-46, -16, 0, 6, 46, -16); g.stitch(pth, '#6b2a24', 7, (0, 0), Ms)

# ============================================================ ЛЮДИ
def mouth(g, M, kind='smile', op=0., w=1., thr=THR):
    THR = thr
    """вышитый рот. op 0..1 — открытие (речь)"""
    def cav(path, tongue): g.add(path, MAROON, 7, M, SMOOTH, ao=0, hair=.2, deco=lambda c: (c.drawPath(path, paint('#2c0810', .6, 10, blur_=5)), c.drawOval(tongue, paint(TONG))) if tongue else None, flat=-.6); g.stitch(path, THR, 6.5, (0, 0), M)
    if kind in ('smile', 'grin') and (op > .08 or kind == 'grin'):
        h = 16 + 44 * max(op, .55 if kind == 'grin' else 0); ww = 46 * w; q = skia.Path(); q.moveTo(-ww, -6); q.quadTo(0, 8, ww, -6); q.cubicTo(ww * .96, h * .8, ww * .5, h * 1.05, 0, h * 1.05); q.cubicTo(-ww * .5, h * 1.05, -ww * .96, h * .8, -ww, -6); q.close(); cav(q, skia.Rect(-ww * .55, h * .55, ww * .55, h * 1.5))
    elif kind == 'smile': g.stitch(arcp(-44 * w, -6, 0, 30, 44 * w, -6), THR, 8.5, (0, 0), M); [g.stitch(arcp(s * 44 * w - s * 2, -13, s * 47 * w, -8, s * 40 * w, -1), THR, 7, (0, 0), M) for s in (-1, 1)]
    elif kind == 'o': r = 13 + 20 * op; cav(oval(0, 8, r * .9 * w, r * 1.12), skia.Rect(-r * .5, r * .7, r * .5, r * 1.7))
    elif kind == 'shout': h = 26 + 46 * op; ww = (34 + 12 * op) * w; q = curve([(0, -14), (ww * .9, -4), (ww, h * .5), (ww * .5, h), (-ww * .5, h), (-ww, h * .5), (-ww * .9, -4)], True, .56); cav(q, skia.Rect(-ww * .55, h * .5, ww * .55, h * 1.25))
    elif kind == 'frown': g.stitch(arcp(-38 * w, 16, 0, -16, 38 * w, 16), THR, 8.5, (0, 0), M)
    elif kind == 'flat': g.stitch(arcp(-32 * w, 4, 0, 2, 32 * w, 4), THR, 8.5, (0, 0), M)
    elif kind == 'wavy': q = skia.Path(); q.moveTo(-42, 6); q.quadTo(-28, -10, -14, 4); q.quadTo(0, 18, 14, 4); q.quadTo(28, -10, 42, 6); g.stitch(q, THR, 8.5, (0, 0), M)

def hand(g, M, x, y, ang, r=34, col=SKIN, point=0., thumb=1, seed=1, spread=0.):
    Mh = mul(M, T(x, y), Ro(ang)); parts = [curve([(0, -r * .75), (r * .9, -r * .82), (r * 1.55, -r * .3), (r * 1.55, r * .35), (r * .9, r * .8), (0, r * .7)], True, .56)]
    if thumb: g.add(tube([(r * .35, -thumb * r * .4), (r * .75, -thumb * r * 1.05), (r * 1.15, -thumb * r * 1.25)], r * .62, r * .5), col, r * .28, Mh, FELT2, seed=seed)
    if point: g.add(tube([(r * 1.0, -r * .15), (r * 2.5, -r * .2)], r * .6, r * .5), col, r * .28, Mh, FELT2, seed=seed + 1)
    g.add(parts, col, r * .6, Mh, FELT2, seed=seed + 2)
    if spread or not point: [g.stitch(arcp(r * .95, r * k, r * 1.2, r * (k + .02), r * 1.48, r * (k + .03)), shadec(col, .72), 3.2, (0, 0), Mh) for k in (-.18, .22)]
def bare_foot(g, M, r=44, wig=0., col=SKIN, seed=20):
    """босая ступня подошвой к нам, пальцы вверх"""
    g.add(curve([(0, -r * 1.35), (r * .82, -r * 1.05), (r * .72, 0), (r * .66, r * 1.05), (0, r * 1.5), (-r * .62, r * 1.05), (-r * .55, 0), (-r * .86, -r * 1.05)], True, .56), col, r * .6, M, FELT2, seed=seed, deco=lambda c: (c.drawOval(skia.Rect(-r * .62, -r * 1.15, r * .62, -r * .35), paint('#d98a66', .35, blur_=10)), c.drawOval(skia.Rect(-r * .45, r * .55, r * .45, r * 1.35), paint('#d98a66', .35, blur_=10))))
    for i, (x, y, q) in enumerate(((-.74, -1.42, .36), (-.24, -1.66, .29), (.16, -1.66, .26), (.52, -1.54, .235), (.82, -1.32, .21))): g.add(oval(x * r, y * r - math.sin(wig + i * 1.1) * r * .16, r * q, r * q * 1.2), col, r * q * .9, M, FELT2, ao=.3, aos=4, seed=seed + 1 + i)

ST = dict(
    boy=dict(top='#eaa928', top2='#f6e3b8', mat=KNIT, pants='#2f6b73', cap='#fbf4e4', capd='#1f8a70', hair='#4a2a1c', hr=(152, 142), neck=-420, hip=-178, sh=(88, -388), aL=214, aw=(64, 56), hand=33, body=(104, 150, 168), leg=74, skin=SKIN),
    girl=dict(top='#d9574a', top2='#fbe3c2', mat=FELT, scarf='#f7c9b4', scarfd='#d9574a', hr=(132, 124), neck=-352, hip=-150, sh=(70, -326), aL=176, aw=(56, 50), hand=29, body=(84, 130, 190), leg=60, skin='#ecb48e', dress=True),
    mom=dict(top='#5f8f78', top2='#f6e7c8', mat=FELT, scarf='#fbf1dc', scarfd='#c8873c', hr=(130, 126), neck=-640, hip=-330, sh=(96, -604), aL=290, aw=(72, 58), hand=33, body=(112, 150, 250), leg=60, skin='#e8ad86', dress=True),
    dad=dict(top='#e9dcc0', top2='#7a4a2c', mat=CLOTH, pants='#6b5a4a', cap='#fbf4e4', capd='#7a4a2c', hair='#3a241a', beard='#3f271b', hr=(136, 132), neck=-700, hip=-330, sh=(118, -660), aL=320, aw=(80, 64), hand=38, body=(136, 170, 184), leg=84, skin='#d99a70', long_=True),
)
def cap(g, M, st, lx=0.):
    rx, ry = st['hr']; A = lx * 14
    q = curve([(-rx * .97, -ry * .28), (-rx * .92, -ry * .80), (-rx * .50, -ry * 1.20), (0 + A * .4, -ry * 1.30), (rx * .50, -ry * 1.20), (rx * .92, -ry * .80), (rx * .97, -ry * .28), (rx * .5, -ry * .44), (0, -ry * .50), (-rx * .5, -ry * .44)], True, .54)
    def deco(c):
        d = st['capd']
        for i in range(-6, 7):
            x = i * rx * .19 + A * 1.4; y = -ry * (.66 - .16 * (abs(x) / rx) ** 2); z = skia.Path(); z.moveTo(x - 13, y + 11); z.lineTo(x, y - 13); z.lineTo(x + 13, y + 11); c.drawPath(z, paint(d, 1, 6))
        for off in (.52, .84): p = arcp(-rx * 1.05, -ry * (off - .20), A, -ry * (off + .06), rx * 1.05, -ry * (off - .20)); c.drawPath(p, paint(d, 1, 7 if off < .6 else 5))
        for i in range(-3, 4): x = i * rx * .27 + A * 1.2; c.drawPath(curve([(x, -ry * 1.10), (x + 9, -ry * .99), (x, -ry * .90), (x - 9, -ry * .99)], True, .3), paint('#e0a531'))
    g.add(q, st['cap'], rx * .34, M, FELT2, deco=deco, ao=.5, aos=10, aod=(3, 9), seed=41)

HANDS = {}
def doll(g, M, who, p=None, t=0.):
    """кукла анфас. Начало координат — между ступнями. p — поза (см. ниже)."""
    st = ST[who]; hx0, sh = st['hr'], st['sh']; sx, sy = sh; aL = st['aL']
    p = dict(dict(sq=1., lean=0., hx=0., hy=0., ht=0., lx=0., ly=0., mouth='smile', op=0., L=(-34, aL * .93), R=(34, aL * .93), bL=1, bR=-1, fL=(-52, 0), fR=(52, 0), kL=1, kR=-1, ftL='shoe', ftR='shoe', rfL=0., rfR=0., ptL=0, ptR=0, haL=None, haR=None, thL=1, thR=-1, over=(), wig=0., noarm=(), dy=0., swing=0., blush=1), **(p or {}))
    M = mul(M, T(0, p['dy']), S(1 / math.sqrt(p['sq']), p['sq'])); hip = st['hip']; Mb = mul(M, Ro(p['lean'], 0, hip)); skin = st['skin']; dress = st.get('dress'); neck = st['neck']; b0, b1, b2 = st['body']
    foot_front = []
    def foot(side, x, y, kind, rf):
        sg = -1 if side == 'L' else 1; Mf = mul(M, T(x, y), Ro(rf))
        if kind == 'shoe': c_ = '#8a4a2a' if who != 'girl' else '#a8323a'; g.add(curve([(-sg * 34, -34), (sg * 20, -42), (sg * 62, -22), (sg * 64, 6), (0, 12), (-sg * 38, 8)], True, .56), c_, 24, Mf, SMOOTH, ao=.4); g.stitch(arcp(-sg * 34, 1, sg * 10, 7, sg * 62, -1), '#f0d9a8', 4.5, (10, 7), Mf)
        elif kind == 'sock': g.add(curve([(-sg * 34, -40), (sg * 20, -44), (sg * 60, -24), (sg * 60, 4), (0, 10), (-sg * 38, 6)], True, .56), '#d23b34', 24, Mf, KNITS, ao=.4)
        elif kind == 'bare': g.add(curve([(-sg * 32, -36), (sg * 18, -38), (sg * 56, -20), (sg * 58, 4), (0, 9), (-sg * 34, 6)], True, .56), skin, 22, Mf, FELT2, ao=.4)
        elif kind == 'sole': bare_foot(g, mul(Mf, S(p.get('footk', 1.))), 46, p['wig'], skin)
        elif kind == 'mitt': oven_mitt(g, Mf, 1., p['wig'])
    def leg(side):
        fx, fy = p['f' + side]; sg = -1 if side == 'L' else 1; h = (sg * (46 if not dress else 40), hip + 20); kind = p['ft' + side]; ank = (fx, fy - 30) if kind != 'sole' else (fx + 8, fy + 34 * p.get('footk', 1.)); L_ = abs(hip) * 1.0; dd = math.hypot(ank[0] - h[0], ank[1] - h[1]); k = elbow(h, ank, max(abs(hip) * .80, dd * 1.004), p['k' + side] * 1.); c_ = st.get('pants', skin)
        g.add(tube([h, k, ank], st['leg'], st['leg'] * .86), c_, st['leg'] * .45, M, CLOTH if who == 'dad' else FELT, seed=44 if side == 'L' else 45, ao=.5); 
        if kind == 'sole': g.add(tube([(ank[0] - 40, ank[1] - 8), (ank[0], ank[1] - 2), (ank[0] + 40, ank[1] - 8)], 26), shadec(c_, .85), 12, M, FELT)
        foot(side, fx, fy, kind, p['rf' + side])
    def arm(side):
        sg = -1 if side == 'L' else 1; tx, ty = p[side]; a = (sg * sx, sy); hnd = (a[0] + tx, a[1] + ty); d = math.hypot(tx, ty); L_ = max(aL, d); e = elbow(a, hnd, L_, p['b' + side]); w0, w1 = st['aw']; ax, ay = hnd[0] - e[0], hnd[1] - e[1]; an = math.degrees(math.atan2(ay, ax)) if p['ha' + side] is None else p['ha' + side]; l = math.hypot(ax, ay) or 1; wr = (hnd[0] - ax / l * 6, hnd[1] - ay / l * 6); HANDS[side] = ap(Mb, hnd[0] + ax / l * 24, hnd[1] + ay / l * 24); hand(g, Mb, wr[0], wr[1], an, st['hand'], skin, p['pt' + side], p['th' + side], seed=50 if side == 'L' else 55)
        g.add(tube([a, ((a[0] + e[0]) / 2 + (e[0] - (a[0] + hnd[0]) / 2) * .12, (a[1] + e[1]) / 2 + (e[1] - (a[1] + hnd[1]) / 2) * .12), e, ((wr[0] + e[0]) / 2, (wr[1] + e[1]) / 2), wr], w0, w1), st['top'], w0 * .5, mul(Mb, T(0, 0)), st['mat'], aos=11, aod=(3, 9), seed=47 if side == 'L' else 48)
        nx, ny = -ay / l, ax / l; ww = w1 * .62; g.add(tube([(wr[0] - ax / l * 12 - nx * ww * .8, wr[1] - ay / l * 12 - ny * ww * .8), (wr[0] - ax / l * 9, wr[1] - ay / l * 9), (wr[0] - ax / l * 12 + nx * ww * .8, wr[1] - ay / l * 12 + ny * ww * .8)], 20), st['top2'], 9, Mb, KNITS if st['mat'] is KNIT else FELT2, ao=.3, aos=5)
    def body():
        sway = p['swing']
        if dress:
            hem = 14; q = curve([(-b0 * .74, neck + 6), (b0 * .74, neck + 6), (b1 * .74, (neck + hip) / 2), (b2 * .80 + sway, hip * .42), (b2 * 1.0 + sway * 1.6, -hem), (sway, -hem + 14), (-b2 * 1.0 + sway * 1.6, -hem), (-b2 * .80 + sway, hip * .42), (-b1 * .74, (neck + hip) / 2)], True, .56)
            def deco(c):
                for i in range(13):
                    x = -b2 + i * b2 / 6 + sway * 1.5; y = -52 - 10 * (1 - (x / b2) ** 2) * -1; c.drawPath(curve([(x, y - 15), (x + 11, y), (x, y + 15), (x - 11, y)], True, .4), paint(st['top2'], .95)); 
                if who == 'girl':
                    r = np.random.default_rng(3)
                    for i in range(22): x, y = r.uniform(-b2, b2), r.uniform(neck + 40, -90); [c.drawCircle(x + 7 * math.cos(a), y + 7 * math.sin(a), 5, paint('#fbe3c2')) for a in (0, 1.26, 2.51, 3.77, 5.03)]; c.drawCircle(x, y, 4, paint('#f0b13c'))
            g.add(q, st['top'], 62, Mb, st['mat'], deco=deco, aos=16, aod=(4, 14), seed=42); g.stitch(arcp(-b2 * .96 + sway * 1.6, -30, sway * 1.4, -12, b2 * .96 + sway * 1.6, -30), st['top2'], 5, (16, 10), Mb)
            for k in ((-.38, .5), (.30, .55), (-.05, .62)): x = b2 * k[0]; g.stitch(arcp(x * .7, hip * k[1] * 1.1, x * 1.0, hip * .3, x * 1.25 + sway, -70), shadec(st['top'], .72), 6, (0, 0), Mb, raised=.25)
        else:
            bot = hip + 34 if not st.get('long_') else -210; q = curve([(-b0 * .66, neck + 4), (b0 * .66, neck + 4), (b1 * .70, (neck * 1.6 + hip) / 2.6), (b2 * .64 + sway * .3, (hip + neck * .4) / 1.4), (b2 * .60 + sway, bot), (sway, bot + 12), (-b2 * .60 + sway, bot), (-b2 * .64 + sway * .3, (hip + neck * .4) / 1.4), (-b1 * .70, (neck * 1.6 + hip) / 2.6)], True, .56)
            def deco(c):
                if who == 'boy':
                    for y in (-330, -270): c.drawRect(skia.Rect(-200, y, 200, y + 24), paint(st['top2']))
                    c.drawRect(skia.Rect(-200, bot - 16, 200, bot + 40), paint('#c9821c'))
            g.add(q, st['top'], 52, Mb, st['mat'], deco=deco, aos=16, aod=(4, 14), seed=42)
            if who == 'dad':
                for sg in (-1, 1): g.add(curve([(sg * 24, neck + 10), (sg * b0 * .64, neck + 6), (sg * b1 * .74, (neck * 1.6 + hip) / 2.6), (sg * b2 * .68 + sway * .3, hip + 20), (sg * 40, hip + 34), (sg * 30, (neck + hip) / 2)], True, .54), '#7a5638', 30, Mb, FELT, aos=8, seed=46 + sg)
                g.stitch(arcp(0, neck + 60, 2, (neck + hip) / 2, 0, hip), shadec(st['top'], .75), 5, (12, 9), Mb)
    def head():
        rx, ry = hx0; Mh = mul(Mb, T(p['hx'], neck - ry * .80 + p['hy']), Ro(p['ht'], 0, ry * .8)); lx, ly = p['lx'], p['ly']; mx, my = lx * rx * .42, ry * .40 + ly * ry * .30
        blush = lambda c: c.drawOval(skia.Rect(mx - rx * .8, my - ry * .55, mx + rx * .8, my + ry * .62), paint('#d9705a', .20, blur_=34)) if p['blush'] else None
        if st.get('scarf'):
            sc, sd = st['scarf'], st['scarfd']; k = rx / 130.
            hood = curve([(-rx * 1.20, -ry * .10), (-rx * .98, -ry * .92), (0, -ry * 1.36), (rx * .98, -ry * .92), (rx * 1.20, -ry * .10), (rx * 1.10, ry * .75), (rx * .98, ry * 1.25), (0, ry * 1.42), (-rx * .98, ry * 1.25), (-rx * 1.10, ry * .75)], True, .56)
            g.add(hood, sc, 60 * k, Mh, FELT, aos=16, aod=(3, 14), seed=43)
            fc = oval(lx * rx * .10, ry * .02, rx * .92, ry * .88); g.add(fc, skin, 60 * k, Mh, FELT2, deco=blush, ao=.0, seed=49)
            ring = skia.Path(); ring.addPath(curve([(-rx * 1.16, -ry * .06), (-rx * .94, -ry * .88), (0, -ry * 1.31), (rx * .94, -ry * .88), (rx * 1.16, -ry * .06), (rx * .98, ry * .92), (0, ry * 1.26), (-rx * .98, ry * .92)], True, .56)); ring.addPath(oval(lx * rx * .12, ry * .05 + ly * 6, rx * .84, ry * .80)); ring.setFillType(skia.PathFillType.kEvenOdd); g.add(ring, sc, 24 * k, Mh, FELT, ao=.55, aos=9, aod=(2, 7), seed=52)
            inner = oval(lx * rx * .12, ry * .05 + ly * 6, rx * .93, ry * .89); g.stitch(inner, sd, 6.5 * k, (15 * k, 10 * k), Mh)
            if who == 'mom': g.stitch(oval(lx * rx * .12, ry * .05 + ly * 6, rx * 1.00, ry * .965), '#dba55c', 4.5 * k, (4 * k, 12 * k), Mh)
            g.add(curve([(-rx * 1.0, ry * .82), (-rx * .3, ry * 1.12), (rx * .5, ry * 1.02), (rx * 1.06, ry * .60), (rx * 1.16, ry * 1.05), (rx * .82, ry * 1.56), (0, ry * 1.72), (-rx * .86, ry * 1.5)], True, .54), sc, 26 * k, Mh, FELT, ao=.45, seed=53); g.stitch(arcp(-rx * .86, ry * 1.28, 0, ry * 1.66, rx * .98, ry * 1.12), sd, 5 * k, (14 * k, 9 * k), Mh)
        else:
            if st.get('hair'): g.add(curve([(-rx * 1.06, -ry * .5), (0, -ry * 1.14), (rx * 1.06, -ry * .5), (rx * 1.07, ry * .12), (rx * .8, ry * .55), (-rx * .8, ry * .55), (-rx * 1.07, ry * .12)], True, .56), st['hair'], 40, Mh, CURL, aos=14, aod=(3, 12), seed=57)
            for sg in (-1, 1): g.add(oval(sg * rx * 1.0 - lx * 8, ry * .06, rx * .17, ry * .21), skin, 14, Mh, FELT2, ao=.3, seed=58 + sg)
            if st.get('beard'): g.add(curve([(-rx * 1.02, ry * .0), (-rx * 1.08, ry * .5), (-rx * .74, ry * 1.18), (0, ry * 1.50), (rx * .74, ry * 1.18), (rx * 1.08, ry * .5), (rx * 1.02, ry * .0), (0, ry * .3)], True, .56), st['beard'], 44, Mh, CURL, aos=12, seed=59)
            fcp = curve([(0, -ry * .98), (rx * .76, -ry * .72), (rx * 1.0, 0), (rx * .78, ry * .70), (0, ry * .96), (-rx * .78, ry * .70), (-rx * 1.0, 0), (-rx * .76, -ry * .72)], True, .56); g.add(fcp, skin, rx * .55, Mh, FELT2, deco=blush, ao=.35 if not st.get('beard') else .15, aos=12, seed=49)
            if st.get('beard'):
                bd = curve([(-rx * 1.03, -ry * .22), (-rx * .84, ry * .22), (-rx * .52, ry * .13), (mx, my - ry * .20), (rx * .52, ry * .13), (rx * .84, ry * .22), (rx * 1.03, -ry * .22), (rx * 1.02, ry * .55), (rx * .66, ry * 1.12), (0, ry * 1.38), (-rx * .66, ry * 1.12), (-rx * 1.02, ry * .55)], True, .54); g.add(bd, st['beard'], 36, Mh, CURL, aos=8, ao=.35, seed=60)
            if who == 'boy': 
                pass      # чёлки нет: тёмные пряди у лба читались бы как брови
            cap(g, Mh, st, lx)
        mouth(g, mul(Mh, T(mx, my), S(1 - .12 * abs(lx), 1)), p['mouth'], p['op'], thr='#e79a86' if st.get('beard') else THR)
    ov = p['over']; na = p['noarm']
    if 'legsfront' not in ov: leg('L'); leg('R')
    for s_ in 'LR':
        if s_ + 'back' in ov and s_ not in na: arm(s_)
    body()
    if 'legsfront' in ov: leg('L'); leg('R')
    for s_ in 'LR':
        if s_ not in ov and s_ + 'back' not in ov and s_ not in na: arm(s_)
    head()
    for s_ in 'LR':
        if s_ in ov and s_ not in na: arm(s_)
    return Mb

def oven_mitt(g, M, k=1., wig=0.):
    """кухонная варежка вместо носка: клетка, большой палец торчит"""
    Mq = mul(M, S(k)); red, crm = '#cf3a3a', '#fbeed3'
    def deco(c):
        for i in range(-6, 8): c.drawLine(i * 30, -260, i * 30 + 60, 80, paint(crm, .55, 9)); c.drawLine(-160, -240 + i * 34, 200, -240 + i * 34, paint(crm, .55, 9))
    w = math.sin(wig) * 14
    g.add(tube([(8, -74), (32, -128 - w * .4), (64, -150 - w)], 46, 42), red, 20, Mq, CLOTH, deco=deco, seed=95)
    g.add(curve([(-52, -92), (28, -96), (78, -66), (128, -44), (146, -8), (96, 14), (-20, 14), (-56, 2)], True, .56), red, 34, Mq, CLOTH, deco=deco, seed=96); g.stitch(arcp(-46, 1, 40, 12, 134, -4), crm, 5, (12, 8), Mq)
    g.add(tube([(-58, -98), (-14, -104), (34, -100)], 34), crm, 15, Mq, KNITS, seed=97)

def sleeve_hand(g, M, a, e, h, col, m, cuff, skin=SKIN, w0=70, w1=58, r=36, ang=None, seed=150):
    """рука из-за кадра: плечо a, локоть e, кисть h"""
    ax, ay = h[0] - e[0], h[1] - e[1]; l = math.hypot(ax, ay) or 1; an = math.degrees(math.atan2(ay, ax)) if ang is None else ang; hand(g, M, h[0], h[1], an, r, skin, seed=seed); g.add(tube([a, ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2), e, ((h[0] + e[0]) / 2, (h[1] + e[1]) / 2), h], w0, w1), col, w0 * .5, M, m, aos=12, seed=seed + 3)
    nx, ny = -ay / l, ax / l; g.add(tube([(h[0] - nx * w1 * .5, h[1] - ny * w1 * .5), (h[0] - ax / l * -5, h[1] - ay / l * -5), (h[0] + nx * w1 * .5, h[1] + ny * w1 * .5)], 22), cuff, 10, M, KNITS, ao=.3, aos=5, seed=seed + 5)

def grandpa(g, M, p=None, t=0.):
    """дедушка спит в кресле; ноги на пуфе, подошвы к нам. p: br — вдох 0..1, op — рот, st — натяжение носка 0..1, off — носок снят, wig — пальцы, kick — дёрнул ногой"""
    p = dict(dict(br=.5, op=.3, st=0., off=0, wig=0., kick=0., hy=0., ht=8.), **(p or {})); ch = '#3f7f6d'; b = p['br']
    g.add(curve([(-250, -120), (-262, -560), (-170, -760), (0, -800), (170, -760), (262, -560), (250, -120)], True, .5), ch, 80, M, FELT, aos=26, aod=(8, 20), seed=201); g.stitch(arcp(-205, -600, 0, -830, 205, -600), shadec(ch, 1.5), 6, (16, 10), M)
    # тело
    g.add(curve([(-130, -470), (0, -500), (130, -470), (178 + 6 * b, -260), (170, -60), (0, -30), (-170, -60), (-178 - 6 * b, -260)], True, .56), '#8e5a3a', 80, mul(M, T(0, -6 * b), S(1 + .015 * b, 1 + .02 * b)), KNIT, aos=16, seed=202)
    g.add(curve([(-46, -480), (46, -480), (22, -250), (0, -220), (-22, -250)], True, .4), '#f3e7cd', 26, mul(M, T(0, -6 * b)), CLOTH, aos=8, seed=203)
    # подлокотники и руки
    for s_ in (-1, 1): g.add(rrect(min(s_ * 178, s_ * 300), -330, max(s_ * 178, s_ * 300), 20, 54), shadec(ch, 1.08), 52, M, FELT, aos=22, aod=(4, 16), seed=204 + s_); sleeve_hand(g, M, (s_ * 138, -420 - 5 * b), (s_ * 214, -300), (s_ * 236, -330 + 46), '#8e5a3a', KNIT, '#f3e7cd', '#dba079', 76, 62, 38, ang=90 + s_ * 14, seed=210 + s_ * 20)
    # плед на коленях
    def pl(c):
        for i in range(-6, 7): c.drawRect(skia.Rect(i * 74 - 14, -400, i * 74 + 14, 300), paint('#f0b13c', .75)); c.drawRect(skia.Rect(-420, i * 74 - 114, 420, i * 74 - 88), paint('#fbeed3', .7))
    g.add(curve([(-196, -190), (0, -214), (196, -190), (226, -20), (214, 110), (120, 128), (0, 116), (-120, 128), (-214, 110), (-226, -20)], True, .5), '#b8434a', 64, M, KNIT, deco=pl, aos=18, aod=(4, 16), seed=230)
    # голова
    rx, ry = 122, 116; Mh = mul(M, T(0, -590 - 8 * b + p['hy']), Ro(p['ht'], 0, 90)); wh = '#f4eee2'
    g.add(curve([(-rx * 1.08, -ry * .4), (0, -ry * 1.1), (rx * 1.08, -ry * .4), (rx * 1.12, ry * .4), (rx * .7, ry * .9), (-rx * .7, ry * .9), (-rx * 1.12, ry * .4)], True, .56), wh, 36, Mh, CURL, aos=14, seed=240)
    for sg in (-1, 1): g.add(oval(sg * rx * 1.02, ry * .06, rx * .18, ry * .22), '#dba079', 14, Mh, FELT2, ao=.3, seed=241 + sg)
    g.add(curve([(0, -ry * .98), (rx * .76, -ry * .72), (rx, 0), (rx * .78, ry * .70), (0, ry * .96), (-rx * .78, ry * .70), (-rx, 0), (-rx * .76, -ry * .72)], True, .56), '#dba079', rx * .55, Mh, FELT2, seed=244)
    my = ry * .42; pf = p['op'] * 8; g.add(curve([(-rx * 1.04, -ry * .16), (-rx * .84, ry * .24), (-rx * .5, ry * .15), (0, my - ry * .22), (rx * .5, ry * .15), (rx * .84, ry * .24), (rx * 1.04, -ry * .16), (rx * 1.06, ry * .62), (rx * .72, ry * 1.42 + pf), (0, ry * 1.86 + pf), (-rx * .72, ry * 1.42 + pf), (-rx * 1.06, ry * .62)], True, .54), wh, 38, Mh, CURL, aos=9, ao=.35, seed=245); mouth(g, mul(Mh, T(0, my)), 'o', p['op'], thr='#c98a78')
    cap(g, Mh, dict(hr=(rx, ry), cap='#5a6f8f', capd='#f0d9a8'), 0)

def pouf_feet(g, M, p, t=0.):
    """пуф и две ступни крупно; координаты: центр пуфа (0,0)"""
    k = p.get('kick', 0.)
    g.add(curve([(-290, -60), (0, -92), (290, -60), (312, 60), (280, 190), (0, 214), (-280, 190), (-312, 60)], True, .56), '#d9843a', 80, M, FELT, aos=26, aod=(6, 18), seed=250); g.stitch(arcp(-296, 40, 0, 74, 296, 40), '#fbe3c2', 7, (18, 11), M)
    for s_ in (-1, 1):
        kk = k if s_ > 0 else k * .25; Mf = mul(M, T(s_ * 128 + kk * 16, -150 - kk * 34), Ro(s_ * 8 + kk * 14, 0, 110), S(1.62)); g.add(tube([(0, 120), (0, 52)], 112, 100), '#5b6b7a', 44, Mf, CLOTH, aos=14, seed=252 + s_)
        if s_ < 0: # левая — в сером носке
            sock_foot(g, Mf, 0., 0., seed=260)
        else:
            bare_foot(g, Mf, 48, p.get('wig', 0.), '#dba079', seed=262)
            if not p.get('off'): sock_foot(g, Mf, p.get('st', 0.), p.get('dirn', 0.), seed=270)
def sock_foot(g, M, st, d, seed=0):
    """толстый серый носок на ступне, st 0..1 — стягивают вправо-вверх (тянется резиной)"""
    gy, rd = SOCKS['grey'][0], SOCKS['grey'][1]; ex, ey = 60 + 330 * st, -84 - 70 * st; w = 118 - 52 * st
    if st < .03: g.add(curve([(0, -98), (46, -84), (52, -20), (46, 50), (0, 76), (-44, 50), (-50, -20), (-46, -84)], True, .56), gy, 34, M, KNIT, seed=seed, deco=lambda c: c.drawRect(skia.Rect(-90, -130, 90, -56), paint(rd)))
    else:
        dn = lambda c: c.drawPath(tube([(ex - 40 - 60 * st, ey + 8), (ex + 30, ey - 8)], w * 1.3), paint(rd)); g.add(tube([(-6, 14), (20 + 50 * st, -30 - 14 * st), (60 + 170 * st, -62 - 40 * st), (ex, ey)], 106 - 10 * st, w * .8, 96 - 40 * st), gy, 34, M, KNIT, seed=seed, deco=dn)
    g.add(tube([(-52, 44), (0, 58), (52, 44)], 28), rd, 13, M, KNITS, ao=.35, seed=seed + 1)
