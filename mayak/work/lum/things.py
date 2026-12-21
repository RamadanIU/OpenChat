# -*- coding: utf-8 -*-
"""lum.things — кот Финик, коза, предметы, лодка. Все рисуются в G-буфер."""
from .base import *
from .gb import GB, Light

def T(x, y, s=1., rot=0., fx=1.):
    m = skia.Matrix(); m.preTranslate(x, y); m.preRotate(rot); m.preScale(s * fx, s); return m
def cat_m(M, *ops):
    m = skia.Matrix(); m.preConcat(M)
    for o in ops: getattr(m, o[0])(*o[1:])
    return m
def P(M, x, y): return tuple(M.mapXY(x, y))

def sprite(cv, x0, y0, x1, y1, L, fn, brush=.1, shadow=None):
    x0, y0, x1, y1 = max(x0, -60), max(y0, -60), min(x1, W + 60), min(y1, H + 60)
    if x1 - x0 < 6 or y1 - y0 < 6: return None
    g = GB(x1 - x0, y1 - y0, math.floor(x0), math.floor(y0)); fn(g)
    if shadow: cx, y, r, a = shadow; cv.drawOval(skia.Rect(cx - r, y - r * .13, cx + r, y + r * .14), paint('#0a1020', a, blur_=max(2, r * .09)))
    cv.drawImage(to_img(g.shade(L, brush)), g.ox, g.oy, samp_for(cv)); return g

# ============================================================ кот
OR, OR2, CR = '#e8893a', '#b9551f', '#f8e4c4'
def _fur(n=26, a=.5, w=.03):
    def f(cv):
        for i in range(n):
            x = -1.4 + i * 2.8 / n; cv.drawPath(curve([(x, -1.4), (x + .1 * math.sin(i * 1.7), 0), (x - .1, 1.5)], False), paint((.2, .2, .2), a, w, blur_=w * .5))
    return f
def _cat_tail(g, M, pts, w=.30):
    def st(cv):
        sp = spline(pts, 6)
        for k in (.25, .42, .59, .76): i = int(k * (len(sp) - 2)); a, b = sp[i], sp[i + 1]; dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy) or 1; cv.drawLine(a[0] - dy / l * .3, a[1] + dx / l * .3, a[0] + dy / l * .3, a[1] - dx / l * .3, paint(OR2, .85, .10))
        cv.drawCircle(*pts[-1], .17, paint(CR))
    g.add(ribbon(pts, w * .62, w * .72, wm=w * 1.25), OR, R=w * .55, M=M, deco=st, ao=.3, aos=.08)
def _cat_head(g, M, x, y, r, rot, mouth='line', back=False, open_=0.):
    m = cat_m(M, ('preTranslate', x, y), ('preRotate', rot), ('preScale', r, r))
    for sg in (-1, 1):
        g.add(curve([(sg * .30, -.72), (sg * .74, -1.42), (sg * .95, -.35)], True, .16), OR, R=.25, M=m, ao=.1)
        if not back: g.add(curve([(sg * .46, -.72), (sg * .71, -1.18), (sg * .82, -.5)], True, .15), '#c9705a', R=.2, M=m, ao=0)
    def st(cv):
        for i in (-1, 0, 1): cv.drawPath(curve([(i * .26, -1.1), (i * .24, -.78), (i * .19, -.52)], False), paint(OR2, .9, .11))
        for sg in (-1, 1):
            for j in (0, 1): cv.drawPath(curve([(sg * 1.2, -.02 + j * .28), (sg * .84, .06 + j * .24), (sg * .66, .1 + j * .18)], False), paint(OR2, .8, .08))
    g.add(union(oval(0, 0, 1.04, .88), oval(-.52, .3, .5, .42), oval(.52, .3, .5, .42)), OR, R=.8, M=m, deco=st, bump=_fur(), bk=1.2, ao=.35, aos=.12)
    if back: return
    g.add(union(oval(-.24, .36, .34, .27), oval(.24, .36, .34, .27), oval(0, .55, .22, .16)), CR, R=.28, M=m, ao=.12, aos=.05)
    def mo(cv):
        for sg in (-1, 1):
            for j in (-1, 0, 1): cv.drawPath(curve([(sg * .5, .36 + j * .07), (sg * .95, .3 + j * .14), (sg * 1.36, .34 + j * .24)], False), paint('#fff6e4', .75, .022))
        if open_ > .05: cv.drawPath(oval(0, .56, .15, .06 + .14 * open_), paint('#6b2420'))
        else:
            q = skia.Path(); q.moveTo(-.26, .43); q.quadTo(-.12, .57, 0, .43); q.quadTo(.12, .57, .26, .43); cv.drawPath(q, paint('#7a3a22', 1, .055))
    g.deco(mo, m)

def cat(cv, x, y, s, mode='sit', t=0., L=None, face=1., head=(0, 0), back=False, open_=0., shadow=.4, ph=None, held=None):
    """s — высота сидящего кота, px. mode: sit | walk | run | lie | hang(тянет, упёршись)"""
    L = L or Light()
    def fn(g):
        u = s / 3.35; M = T(x, y, u, 0, face); sw = math.sin(t * 1.7)
        if mode == 'sit':
            _cat_tail(g, M, [(-.75, -.28), (-1.35, -.35), (-1.75, -.9 - .15 * sw), (-1.55, -1.5 - .2 * sw), (-1.75 + .25 * sw, -2.0)])
            g.add(union(oval(-.28, -.72, 1.0, .74), oval(.1, -1.35, .72, .9)), OR, R=.75, M=M, bump=_fur(), bk=1.2, ao=.2, deco=lambda c: [c.drawPath(curve([(-1.4, -1.5 + j * .3), (-.9, -1.3 + j * .3), (-.6, -1.2 + j * .32)], False), paint(OR2, .8, .1)) for j in range(4)])
            if not back: g.add(union(oval(.36, -1.28, .42, .6), oval(.4, -.8, .34, .42)), CR, R=.4, M=M, bump=_fur(), bk=1.4, ao=.1)
            for dx in (.22, .56): g.add(union(ribbon([(dx, -1.1), (dx + .03, -.2)], .34, .28), oval(dx + .1, -.13, .24, .15)), OR if dx < .5 else shadec(OR, 1.05), R=.17, M=M, ao=.3, aos=.07)
            g.add(oval(-.55, -.42, .6, .46), OR, R=.45, M=M, ao=.3, aos=.12); g.add(oval(-.1, -.12, .36, .14), CR, R=.13, M=M, ao=.2, aos=.05)
            _cat_head(g, M, .22 + head[0] * .012, -2.52 + .03 * math.sin(t * 2.2), .78, head[0] * .6 + head[1], back=back, open_=open_)
        elif mode in ('walk', 'run', 'hang'):
            fr, am = (1.5, 28) if mode == 'walk' else (2.6, 52) if mode == 'run' else (0, 0); a = 2 * math.pi * (t * fr if ph is None else ph); bob = .06 * math.sin(2 * a)
            lean = 0 if mode != 'hang' else -16; M = cat_m(M, ('preRotate', lean))
            tl = [(-1.05, -1.3), (-1.6, -1.6), (-2.0, -2.1 + .1 * sw), (-1.9, -2.7 + .1 * sw), (-2.2 + .2 * sw, -3.0)] if mode != 'run' else [(-1.05, -1.35), (-1.7, -1.6), (-2.3, -1.7 + .2 * math.sin(a)), (-2.9, -1.9 + .3 * math.sin(a))]
            _cat_tail(g, M, tl)
            def leg(hx_, phs, k):
                if mode == 'hang': an, kn = (38, -10) if hx_ > 0 else (30, -20)
                else: an = am * math.sin(a + phs); kn = -38 * max(0, math.cos(a + phs))
                r1, r2 = math.radians(an), math.radians(an + kn); kx, ky = hx_ + math.sin(r1) * .5, -1.05 + bob + math.cos(r1) * .5; fx, fy = kx + math.sin(r2) * .46, ky + math.cos(r2) * .46
                g.add(union(ribbon([(hx_, -1.05 + bob), (kx, ky), (fx, fy)], .42, .26), oval(fx + .1, min(fy + .03, -.1), .2, .13)), shadec(OR, k), R=.18, M=M, ao=.25, aos=.06)
            leg(-.75, 2.4, .78); leg(.7, .0 + (math.pi if mode == 'walk' else .5), .78)
            g.add(union(oval(-.55, -1.28 + bob, .62, .56), oval(.05, -1.32 + bob, .85, .5), oval(.65, -1.4 + bob, .52, .52)), OR, R=.55, M=M, bump=_fur(), bk=1.2, ao=.25,
                  deco=lambda c: [c.drawPath(curve([(-.9 + j * .32, -2.0), (-.92 + j * .32, -1.6), (-.86 + j * .32, -1.3)], False), paint(OR2, .85, .11)) for j in range(5)])
            leg(-.62, 2.4 + (math.pi if mode == 'walk' else .5), 1.); leg(.8, 0, 1.)
            _cat_head(g, M, 1.18, -1.95 + bob * .5 + (0 if mode != 'run' else .1), .72, -4 + head[1], open_=open_)
            if held: held(g, P(M, 1.5, -1.62), s)
        elif mode == 'lie':
            br = .03 * math.sin(t * 1.8); _cat_tail(g, M, [(-1.2, -.3), (-1.9, -.25), (-2.2, -.5 - .1 * sw), (-2.0, -.95 - .12 * sw)])
            g.add(union(oval(-.55, -.62, .85, .6 + br), oval(.3, -.55, .8, .52 + br)), OR, R=.6, M=M, bump=_fur(), bk=1.2, ao=.2, deco=lambda c: [c.drawPath(curve([(-1.0 + j * .32, -1.4), (-1.02 + j * .32, -.95), (-.95 + j * .32, -.7)], False), paint(OR2, .85, .11)) for j in range(5)])
            g.add(ribbon([(.5, -.2), (1.35, -.13)], .28, .24), CR, R=.14, M=M, ao=.3, aos=.06)
            _cat_head(g, M, 1.02, -.95 + br, .72, 8 + head[1], open_=open_)
    w = s * 1.15; sprite(cv, x - w, y - s * 1.35, x + w, y + s * .14, L, fn, shadow=(x, y, s * .42, shadow) if shadow else None)

# ============================================================ коза
def goat(cv, x, y, s, mode='stand', t=0., L=None, face=1., neck=0., chew=0., ph=None, held=None, shadow=.4, tilt=0., mouth_o=0.):
    """s — рост в холке*~1.5 (вся коза), px. mode: stand | walk | sit"""
    L = L or Light(); WH, DK = '#f1ebdf', '#c8bca8'
    def wool(cv):
        for i in range(40):
            xx, yy = -1.9 + rnd(i, 3) * 3.4, -2.6 + rnd(i, 4) * 1.6; cv.drawPath(curve([(xx, yy), (xx + .05, yy + .22), (xx - .06, yy + .42)], False), paint((.2, .2, .2), .55, .05, blur_=.02))
    out_ = {}
    def fn(g):
        u = s / 3.3; M = T(x, y, u, tilt, face); a = 2 * math.pi * (t * 1.1 if ph is None else ph)
        if mode == 'sit': B = cat_m(M, ('preTranslate', -.3, -.05), ('preRotate', -38), ('preTranslate', .35, .62))
        else: B = M
        g.add(ribbon([(-1.25, -2.0), (-1.55, -2.3), (-1.5, -2.55 + .08 * math.sin(t * 9))], .34, .16), WH, R=.15, M=B, ao=.1)
        def leg(hx_, phs, k, hind):
            if mode == 'sit' and hind: pts = [(hx_, -1.3), (hx_ + .85, -1.0), (hx_ + 1.2, -.5)]
            elif mode == 'sit': pts = [(hx_, -1.3), (hx_ + .32, -.62), (hx_ + .62, .05)]
            else:
                an = (24 * math.sin(a + phs)) if mode == 'walk' else (3 if hind else -2); kn = -30 * max(0, math.cos(a + phs)) if mode == 'walk' else 0
                r1, r2 = math.radians(an), math.radians(an + kn); kx, ky = hx_ + math.sin(r1) * .62, -1.3 + math.cos(r1) * .62; pts = [(hx_, -1.3), (kx, ky), (kx + math.sin(r2) * .6, ky + math.cos(r2) * .6)]
            g.add(ribbon(pts, .42, .2), shadec(WH, k), R=.16, M=B, ao=.25, aos=.06, bump=wool); e, d = pts[-1], pts[-2]
            g.add(ribbon([e, _ext(d, e, .1)], .23, .26), '#4b3a30', R=.1, M=B, ao=.2)
        leg(-.95, 2.6, .8, True); leg(.72, .4, .8, False)
        g.add(union(oval(-.7, -1.85, .75, .68), oval(.05, -1.82, .9, .66), oval(.65, -1.88, .6, .64)), WH, R=.65, M=B, bump=wool, bk=2.2, ao=.25)
        g.add(union(*[oval(-1.0 + i * .33, -1.27 + .06 * (i % 2), .22, .2) for i in range(6)]), DK, R=.18, M=B, ao=.2, aos=.06)
        leg(-.8, 2.6 + math.pi, 1., True); leg(.85, .4 + math.pi, 1., False)
        # шея и голова
        q = P(B, .95, -2.15); inv_ = skia.Matrix(); M.invert(inv_); nx, ny = inv_.mapXY(*q); r = math.radians(35 + neck); hxp, hyp = nx + math.sin(r) * .98, ny - math.cos(r) * .98
        g.add(ribbon([(nx - .15, ny + .25), (lerp(nx, hxp, .5) - .02, lerp(ny, hyp, .5)), (hxp, hyp)], .85, .52), WH, R=.36, M=M, bump=wool, bk=2, ao=.25, aos=.1)
        Hm = cat_m(M, ('preTranslate', hxp, hyp), ('preRotate', 14 + neck * .75)); ch = chew * math.sin(t * 13)
        for sg, k in ((-.16, .8), (.06, 1.)): g.add(ribbon([(sg, -.3), (sg - .12, -.78), (sg - .5, -1.08), (sg - .8, -.98)], .2, .06), shadec('#8c7355', k), R=.09, M=Hm, ao=.25, aos=.04, bump=lambda c: [c.drawLine(-1 + i * .1, -1.3, -.9 + i * .1, 0, paint((.1, .1, .1), .6, .025, blur_=.01)) for i in range(16)])
        jaw = cat_m(Hm, ('preRotate', 5 + 9 * abs(ch) + 16 * mouth_o)); g.add(ribbon([(.2, .16), (.78, .3)], .34, .24), WH, R=.14, M=jaw, ao=.15)
        g.add(curve([(.5, .4), (.62, .95), (.8, .42)], True, .3), DK, R=.1, M=jaw, ao=.1, bump=wool)
        if mouth_o > .1: g.add(oval(.72, .22, .2, .1 + .06 * mouth_o), '#5b2a26', R=.05, M=Hm, ao=0)
        g.add(union(oval(0, -.04, .4, .38), ribbon([(.1, -.02), (.8, .1)], .62, .38)), WH, R=.3, M=Hm, ao=.3, aos=.07)
        g.add(ribbon([(-.12, -.16), (-.42, -.1), (-.62, .12 + .05 * math.sin(t * 2.3))], .2, .2, wm=.28), DK, R=.12, M=Hm, ao=.35, aos=.06)
        g.deco(lambda c: c.drawPath(curve([(.93, .2), (.75, .25), (.55, .22)], False), paint('#6d5244', 1, .035)), Hm)
        out_['mouth'] = P(Hm, .9, .24); out_['head'] = P(Hm, 0, 0); out_['top'] = P(Hm, -.1, -.45)
        if held: held(g, out_['mouth'], s)
    w = s * .95; sprite(cv, x - w, y - s * 1.35, x + w, y + s * .16, L, fn, shadow=(x, y, s * .5, shadow) if shadow else None)
    return out_
def _ext(a, b, d): dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy) or 1; return (b[0] + dx / l * d, b[1] + dy / l * d)

# ============================================================ предметы (в GB; s — масштаб, единица ~ 1px при s=1)
def lantern(g, x, y, s, lit=1., rot=0.):
    """(x,y) — кольцо (ручка), висит вниз; высота ≈ 100*s"""
    M = T(x, y, s, rot); g.add(ribbon([(-14, 26), (-16, 6), (0, 0), (16, 6), (14, 26)], 3.4, 3.4), '#b98a3c', R=2, M=M, ao=.1)
    g.add(curve([(-24, 40), (-10, 22), (10, 22), (24, 40)], True, .3), '#a87a30', R=7, M=M, spec=.6, ao=.2)
    g.add(rrect(-17, 38, 17, 84, 5), mixc('#c9d6d0', '#ffd98a', lit), R=9, M=M, emis=mixc('#000000', '#ffcf6a', .95 * lit), ao=0)
    if lit > 0: g.add(curve([(0, 48), (7, 64), (0, 74), (-7, 64)], True, .5), '#fff6d0', R=6, M=M, emis=mixc('#000000', '#fffbe6', lit), ao=0)
    for q in (-17, 0, 17): g.add(ribbon([(q, 38), (q, 84)], 2.6), '#8f6526', R=1.5, M=M, ao=0)
    g.add(rrect(-24, 82, 24, 95, 4), '#a87a30', R=6, M=M, spec=.6, ao=.2)

def jar(g, x, y, s, lid=1., glow=0., t=0., n=0, oil=0., rot=0., seed=0):
    """стеклянная банка, (x,y) — низ по центру; высота ≈ 120*s; n — светлячков внутри, oil 0..1"""
    M = T(x, y, s, rot); body = curve([(-34, -2), (-40, -20), (-40, -74), (-27, -94), (27, -94), (40, -74), (40, -20), (34, -2)], True, .45)
    g.add(body, mixc('#9fd0d6', '#ffd98a', .75 * glow), R=16, M=M, alpha=.46 + .14 * glow, emis=mixc('#1d3d4a', '#f0a93a', .75 * glow), spec=1., ao=.15)
    if oil > 0:
        top = lerp(-6, -84, oil); g.add(curve([(-33, -4), (-37, -20), (-37, top), (37, top), (37, -20), (33, -4)], True, .3), '#d99a2b', R=14, M=M, alpha=.88, ao=0, spec=.8, emis='#5a3806')
        g.add(oval(0, top, 37, 6), '#f3c766', R=4, M=M, ao=0)
    k = int(n) if n < 6 else int(n * 1.7); fl_ = []      # рой: восходящая спираль, ближние крупнее дальних
    for i in range(k):
        a = t * (1.5 + .35 * rnd(i, 5)) + i * 2.39996; v = ((i + .5) / max(k, 1) + t * .045 + .05 * rnd(i, 6)) % 1; z = math.sin(a); e = min(1, 7 * v, 7 * (1 - v)); fl_.append((z, 27 * math.cos(a), -15 - 68 * v + 2.5 * math.sin(t * 2.1 + i * 1.3), e, .6 + .4 * math.sin(t * 3 + i * 1.9), math.degrees(math.atan2(-6, -27 * z * 1.5))))
    for z, px, py, e, b, an in sorted(fl_):
        r = (3.1 + 1.5 * z) * (.35 + .65 * e); g.add(oval(0, 0, r * 1.35, r * .85), '#fff2b0', R=4, M=cat_m(M, ('preTranslate', px, py), ('preRotate', an)), emis=mixc('#d8961c', '#fffce0', clamp01(b * (.62 + .38 * z))), ao=0)
    g.add(ribbon([(-27, -76), (-29, -30)], 5, 4), '#ffffff', R=3, M=M, alpha=.5, ao=0, emis='#7f9aa5')
    g.add(rrect(-29, -101, 29, -91, 4), '#cfe3e2', R=4, M=M, alpha=.6, spec=1, ao=0)
    if lid > 0:
        L_ = cat_m(M, ('preTranslate', 60 * (1 - lid), -40 * math.sin(math.pi * (1 - lid)) + (0 if lid > .5 else 0)), ('preRotate', 70 * (1 - lid)))
        g.add(rrect(-31, -112, 31, -95, 5), '#c24a35', R=7, M=L_, spec=.4, ao=.2, bump=lambda c: [c.drawLine(i * 6, -114, i * 6, -92, paint((.2, .2, .2), .7, 1.6)) for i in range(-5, 6)])

def bucket(g, x, y, s, rot=0., bite=0.):
    """(x,y) — центр дна (при rot=180 дно сверху). высота ≈ 100*s"""
    M = T(x, y, s, rot); g.add(ribbon([(-47, -92), (-40, -128), (0, -142), (40, -128), (47, -92)], 4.5), '#6f7f88', R=2.5, M=M, ao=0)
    pts = [(-36, 0), (36, 0), (50, -98)]
    if bite: pts += [(40, -97), (34, -80), (22, -78), (17, -66), (4, -70), (-4, -84), (-12, -97)]
    pts += [(-50, -98)]
    g.add(poly(pts), '#8fa6ae', R=20, M=M, spec=.7, ao=.3, deco=lambda c: [c.drawLine(-60, yy, 60, yy, paint('#6d838c', 1, 6)) for yy in (-22, -74)] + [c.drawLine(-60, -99, 60, -99, paint('#b9cbd0', 1, 7))],
          bump=lambda c: [c.drawLine(-60, yy, 60, yy, paint((.95, .95, .95), .8, 7, blur_=2)) for yy in (-22, -74, -97)])
    for sg in (-1, 1): g.add(oval(sg * 46, -90, 5, 6), '#5c6c74', R=4, M=M, ao=.2)

def basket(g, x, y, s, rot=0.):
    """корзинка: (x,y) — центр дна, ручка вверх"""
    M = T(x, y, s, rot); g.add(ribbon([(-46, -56), (-38, -104), (0, -122), (38, -104), (46, -56)], 8), '#b07a3c', R=4, M=M, ao=.1, bump=lambda c: [c.drawLine(-60 + i * 8, -130, -50 + i * 8, -50, paint((.1, .1, .1), .6, 2)) for i in range(16)])
    g.add(oval(0, -60, 50, 12), '#6b4522', R=6, M=M, ao=.1)
    def w(c):
        for j in range(7):
            for i in range(-6, 7):
                xx = i * 9 + (4.5 if j % 2 else 0); yy = -4 - j * 9; c.drawPath(oval(xx, yy, 5.4, 3.6), paint((.95, .95, .95), .95, blur_=1.2)); c.drawLine(xx + 4.6, yy - 4, xx + 4.6, yy + 4, paint((.05, .05, .05), .7, 1.6))
    def holes(c):
        for j in range(6):
            for i in range(-5, 6): c.drawPath(oval(i * 9 + (4.5 if j % 2 else 0) + 4.5, -8 - j * 9, 1.8, 2.6), paint('#4a2c12', .9))
    g.add(curve([(-34, 0), (34, 0), (50, -58), (-50, -58)], True, .2), '#c9924c', R=20, M=M, bump=w, bk=2.2, deco=holes, ao=.3)
    g.add(ribbon([(-50, -58), (0, -48), (50, -58)], 9), '#b07a3c', R=5, M=M, ao=.3, aos=5)

def oilcan(g, x, y, s, rot=0.):
    """кувшин для масла, (x,y) — низ"""
    M = T(x, y, s, rot); g.add(ribbon([(30, -78), (58, -70), (54, -34), (32, -22)], 9), '#9a6a2c', R=5, M=M, ao=.1); g.add(ribbon([(-26, -30), (-52, -62), (-66, -92)], 17, 9), '#c08a3e', R=6, M=M, spec=.8, ao=.1)
    g.add(curve([(-32, 0), (-38, -36), (-24, -76), (-13, -92), (13, -92), (24, -76), (38, -36), (32, 0)], True, .5), '#c9954a', R=24, M=M, spec=.9, ao=.3); g.add(rrect(-16, -102, 16, -90, 4), '#a87a30', R=5, M=M, spec=.6, ao=.2)

def bowl_fish(g, x, y, s, fish=1., rot=0.):
    M = T(x, y, s, rot)
    if fish > 0:
        for i, a in ((0, -8), (1, 10)):
            if i < fish: fishy(g, *P(M, -6 + i * 12, -30 - i * 5), s * .9, a)
    g.add(curve([(-44, -30), (-34, -4), (-18, 0), (18, 0), (34, -4), (44, -30)], True, .3), '#3f8d97', R=14, M=M, spec=.6, ao=.2, deco=lambda c: c.drawLine(-60, -24, 60, -24, paint('#f3e6c8', 1, 5)))
def fishy(g, x, y, s, rot=0., fx=1.):
    M = T(x, y, s, rot, fx); g.add(curve([(-34, 0), (-54, -13), (-50, 0), (-54, 13)], True, .3), '#5c93a8', R=5, M=M, ao=.1)
    g.add(curve([(-38, 0), (-10, -13), (22, -10), (38, 1), (22, 11), (-10, 12)], True, .5), '#82b8c9', R=11, M=M, spec=1., ao=.2, deco=lambda c: [c.drawPath(curve([(-40, 6), (0, 9), (40, 5)], False), paint('#e6f2ee', .8, 7)), c.drawPath(curve([(20, -9), (15, 0), (20, 9)], False), paint('#4d8296', .8, 1.8))])

def branches(g, x, y, s, t=0., n=9, spread=1., seed=0, eaten=0.):
    """ветки-маскировка вокруг точки: сначала прутья, потом листья; у корня — пучок листвы"""
    lv = lambda lx, ly, la, k, c: g.add(curve([(-s * .15 * k, 0), (0, -s * .075 * k), (s * .17 * k, 0), (0, s * .075 * k)], True, .6), c, R=s * .06, M=T(lx, ly, 1, math.degrees(la)), ao=.2, aos=s * .02, bump=lambda c_: c_.drawLine(-s * .15 * k, 0, s * .17 * k, 0, paint((.1, .1, .1), .8, s * .012)))
    B = []
    for i in range(n):
        if (i + .5) / n < eaten: continue
        a = math.radians(-90 + (i - (n - 1) / 2) * 150 / n * spread + 4 * math.sin(t * 2 + i)); L_ = s * (.85 + .4 * rnd(i, seed)); x0, y0 = x + (i - (n - 1) / 2) / n * s * .7, y + s * .06 * (i % 2); e = (x0 + math.cos(a) * L_, y0 + math.sin(a) * L_); m = (x0 + math.cos(a + .14) * L_ * .55, y0 + math.sin(a + .14) * L_ * .55); B.append((i, a, L_, x0, y0, e)); g.add(ribbon([(x0, y0), m, e], s * .035, s * .018), '#5b4327', R=2, ao=.15, aos=3)
    for i, a, L_, x0, y0, e in B:
        for j in range(8):
            u = .10 + j * .118; q = (lerp(x0, e[0], u), lerp(y0, e[1], u)); la = a + (.8 if j % 2 else -.8) * (1 - .7 * (j == 7)); lv(q[0] + math.cos(la) * s * .15, q[1] + math.sin(la) * s * .15, la, .8 + .45 * rnd(i * 5 + j, seed), mixc('#3f7a3c', '#9cc452', rnd(i * 7 + j, seed)))
    for i, a, L_, x0, y0, e in B: lv(x0, y0 + s * .02, -1.57 + (rnd(i, seed + 2) - .5) * 2.2, 1.3, mixc('#4d8a42', '#86b04a', rnd(i, seed + 3)))

def boat(cv, x, y, s, t=0., L=None, face=1., sail=1., lamp=1., rock=1., ded_fn=None, front=True, parts='all', wet=.6):
    """парусная лодка; (x,y) — ватерлиния по центру; s — длина корпуса px. ded_fn(cv, x, y, unit) рисует героя внутри лодки между бортами."""
    L = L or Light(); rot = rock * (2.6 * math.sin(t * 1.15) + 1.1 * math.sin(t * 2.1 + 1)); y = y + rock * s * .012 * math.sin(t * 1.4); u = s / 200.; M = T(x, y, u, rot, face)
    pos = {}
    pos['seat'] = P(M, -34, -14); pos['lamp'] = P(M, 88, -74); pos['bow'] = P(M, 100, -46); pos['rot'] = rot
    WD, WD2 = '#9c5a34', '#e9dcc0'
    def back(g):
        g.add(curve([(-92, -34), (0, -26), (102, -46), (60, -8), (-70, -6)], True, .3), '#5b3320', R=10, M=M, ao=.1)       # внутренность
        if sail > 0:
            g.add(ribbon([(20, -20), (20, -232)], 6, 4), '#7a4a2a', R=3, M=M, ao=.1)
            bl = 16 + 5 * math.sin(t * 1.3); pa = skia.Path(); pa.moveTo(24, -226); pa.cubicTo(24 - bl * 4.2, -170, -78 - bl, -110, -84, -52); pa.quadTo(-30, -40 - bl * .6, 24, -52); pa.close()
            def stripes(c):
                for i in range(1, 6): c.drawPath(curve([(-110, -52 - i * 34 + 8), (-20, -44 - i * 34 - 6), (40, -52 - i * 34)], False), paint('#b7452f' if i in (2,) else '#cbb48a', .95 if i == 2 else .5, 12 if i == 2 else 1.4))
            g.add(pa, '#f1e4c6', R=58, M=M, deco=stripes, ao=.2, flat=.8, bump=lambda c: [c.drawPath(curve([(24, -226), (-20 - i * 11, -130), (-70 + i * 22, -46)], False), paint((.3, .3, .3), .5, 3.5, blur_=2)) for i in range(5)], bk=1.6)
            pa2 = skia.Path(); pa2.moveTo(27, -214); pa2.quadTo(52, -120, 98, -52); pa2.quadTo(56, -52, 28, -60); pa2.close(); g.add(pa2, '#e9d7b2', R=34, M=M, ao=.2, flat=.8)
            g.add(ribbon([(-88, -50), (26, -46)], 4.5), '#7a4a2a', R=2, M=M, ao=.2)
    def frontp(g):
        hull = curve([(-100, -38), (-92, -6), (-66, 16), (50, 16), (88, -8), (108, -50), (60, -30), (0, -24), (-60, -28)], True, .3)
        g.add(hull, WD, R=26, M=M, ao=.2, spec=.25, deco=lambda c: [c.drawPath(curve([(-120, -20 + i * 11), (0, -11 + i * 11), (80, -18 + i * 9), (125, -46 + i * 9)], False), paint('#6d3a20', .8, 1.6)) for i in range(0, 4)] + [c.drawPath(curve([(-112, -36), (-60, -26), (0, -21), (60, -27), (114, -50)], False), paint(WD2, 1, 7.5))],
              bump=lambda c: [c.drawPath(curve([(-120, -20 + i * 11), (0, -11 + i * 11), (80, -18 + i * 9), (125, -46 + i * 9)], False), paint((.1, .1, .1), .8, 2.4, blur_=.8)) for i in range(0, 4)], bk=2)
        g.add(ribbon([(88, -40), (88, -84)], 4), '#5b3a22', R=2, M=M, ao=.1)
        lx, ly = P(M, 88, -90); lantern(g, lx, ly, u * .42, lamp, rot * .6)
    bx = (x - s * .75, y - s * 1.35, x + s * .75, y + s * .2)
    if parts in ('all', 'back'): sprite(cv, *bx, L, back)
    if ded_fn: ded_fn(cv, *pos['seat'], u)
    if parts in ('all', 'front'): sprite(cv, x - s * .75, y - s * .6, x + s * .75, y + s * .2, L, frontp)
    return pos
