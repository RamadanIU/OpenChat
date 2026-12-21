# -*- coding: utf-8 -*-
"""lum.places — остальные места фильма: долина, двор маяка, причал, комната лампы, башня в разрезе, холм."""
from .plates import *
from .things import *

def _pack(fr, seed=0): return pre8(np.clip(fr, 0, 1), seed)

# ---------------------------------------------------------------- долина светлячков
@cached
def valley(tod='twi'):
    L = TOD[tod]['L']; G = grc(L); hzc = hx(TOD[tod]['haze']); w, h = PW, H; out = {}
    # дальний план: холмы, тёмный маяк, туман
    far = np.zeros((760, w, 4), F)
    for i, (y0, amp, cell, k) in enumerate(((560, 60, 620, .62), (600, 44, 420, .42))): r, ln = ridge(w, 760, y0, amp, cell, 31 + i * 5, mixc('#0e2238', hzc, k), mixc('#0e2238', hzc, min(1, k + .3)), 90, rough=7); far = comp(far, r); out['ln%d' % i] = ln
    lx = 1640; ly = float(out['ln0'][lx]) + 8; b, inf = gb_layer(w, 760, L, lambda g: lighthouse(g, lx, ly, 210, 0., 0., bricks=0), .05); b[..., :3] = b[..., :3] * .62 + np.array(hzc, F) * .38
    far = comp(comp(np.zeros((760, w, 4), F), ridge(w, 760, 560, 60, 620, 31, mixc('#0e2238', hzc, .62), mixc('#0e2238', hzc, .9), 90, rough=7)[0]), np.zeros((760, w, 4), F)); far = comp(b, far) if False else comp(far, b); far = comp(far, ridge(w, 760, 604, 44, 420, 36, mixc('#0e2238', hzc, .42), mixc('#0e2238', hzc, .75), 90, rough=7)[0]); out['lamp'] = inf['lamp']
    arr, cv, _ = layer(w, 760); Ld = L.copy(kc=tuple(c * .8 for c in L.kc))
    rng = np.random.default_rng(2)
    for i in range(15): x = i * 165 + rng.random() * 90; tree(cv, x, 672 + rng.random() * 14, 150 + 90 * rng.random(), Ld, 100 + i, cols=('#17384a', '#2f6266', '#6f9a8a'), dabs=.5, dens=.8)
    tr = unpre(arr); tr[..., :3] = tr[..., :3] * .55 + np.array(hzc, F) * .45 * np.clip((np.arange(760, dtype=F) - 380) / 300, .35, 1)[:, None, None]; far = comp(far, tr)
    fog = np.zeros((760, w, 4), F); n = fbm(w, 760, 420, 4, 8, 2.4, .7); yy = np.arange(760, dtype=F)[:, None]; fog[..., :3] = np.array(mixc(hzc, '#cfe3e6', .25), F); fog[..., 3] = np.exp(-((yy - 664) / 52) ** 2) * (.25 + .6 * n); far = comp(far, fog); fk = np.broadcast_to(np.clip((yy - 585) / 45, 0, 1), (760, w))[..., None]; bgc = np.broadcast_to(np.array(mixc(hzc, G[1], .45), F), (760, w, 3)); far = comp(np.dstack([bgc, fk]).astype(F), far); out['far'] = _pack(far, 1)
    # луг
    base = 636; mh = h - base; arr, cv, _ = layer(w, mh); fa, fx, _ = layer(w, mh)
    q = skia.Paint(); q.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 30), skia.Point(0, mh)], [sk(mixc(G[1], hzc, .45)), sk(G[0])])); yl = lambda x: 40 + 14 * math.sin(x * .0031 + 1) + 7 * math.sin(x * .009); cv.drawPath(poly([(0, mh)] + [(x, yl(x)) for x in range(0, w + 20, 20)] + [(w, mh)]), q)
    for r in range(13):
        u = r / 12; y = lerp(6, mh - 40, u ** 1.25); k = 1 - u; cg = tuple(mixc(c, hzc, .42 * k) for c in G); hg = lerp(13, 60, u)
        grass(cv, 0, w, lambda x: yl(x) + y, int(lerp(1700, 620, u)), hg, cg, 200 + r, flex=fx, wd=lerp(2.2, 5.6, u), ydep=lerp(8, 34, u)); flowers(cv, 0, w, lambda x: yl(x) + y, int(lerp(60, 34, u)), lerp(4, 11, u), [mixc(lumc(c_, L, .9), hzc, .3 * k) for c_ in ('#e8d9f2', '#f6d46a', '#b98ae0', '#8fc0f0', '#f3ede0')], 300 + r, ydep=lerp(8, 30, u), hgt=hg * 1.05, flex=fx, stem=cg[0])
    # тропинка света — просвет
    out['mead'] = arr.copy(); out['flex'] = fa[..., 0].copy(); out['base'] = base
    # рамка: большие деревья по краям
    arr, cv, _ = layer(w, h); fa, fx, _ = layer(w, h); Lk = L.copy(kc=tuple(c * 1.15 for c in L.kc), sky=tuple(c * 1.05 for c in L.sky)); tree(cv, 90, 900, 1050, Lk, 71, cols=('#12303c', '#2c6470', '#74aaa4'), trunk='#4a3a3c', lean=.02, flex=fx, dabs=2.4, dens=1.5); tree(cv, 2290, 880, 980, Lk, 74, cols=('#12303c', '#2c6470', '#74aaa4'), trunk='#4a3a3c', lean=-.03, flex=fx, dabs=2.4, dens=1.5)
    out['frame'] = cv2.GaussianBlur(arr, (0, 0), 3.2); return out

# ---------------------------------------------------------------- двор у подножия маяка
@cached
def yard(tod, lit=0.):
    L = TOD[tod]['L']; G = grc(L); w, h = PW, H; gy = 838; arr, cv, _ = layer(w, h); fa, fx, _ = layer(w, h)
    yl = lambda x: gy + 26 * sm(1 - x / 620) - 8 * math.sin(x * .004) + (60 * max(0, (330 - x) / 330) ** 2)
    c = cliff(w, h, [(-60, 930), (120, 905), (300, 880), (520, 900), (2400, 960), (2400, 1100), (-60, 1100)], L, tod, 91, 40, 8)
    q = skia.Paint(); q.setShader(skia.GradientShader.MakeLinear([skia.Point(0, gy), skia.Point(0, h)], [sk(G[1]), sk(mixc(G[0], G[1], .3))])); cv.drawPath(poly([(110, h)] + [(x, yl(x) + 6) for x in range(110, w + 20, 20)] + [(w, h)]), q)
    for r in range(4): grass(cv, 120, w, lambda x: yl(x) + 6 + r * 9, 900, 17 + r * 2, G, 400 + r, flex=fx, wd=2.8, ydep=9)
    flowers(cv, 130, 1280, lambda x: yl(x) + 14, 90, 8, [lumc(c_, L, .9) for c_ in FLW], 41, ydep=26, hgt=20, stem=G[0], flex=fx)
    back = comp(c, unpre(arr)); a0 = fa[..., 0].copy()
    # башня
    inf = {}; b, r_ = gb_layer(w, 900, L.copy(kc=tuple(c * .82 for c in L.kc)), lambda g: inf.update(lighthouse(g, 1640, gy + 14, 3300, 0., lit, 0., dk=1.45, only_base=True)), .05); b = np.vstack([b, np.zeros((h - 900, w, 4), F)]); back = comp(back, b)
    arr, cv, _ = layer(w, h); fa2, fx, _ = layer(w, h)
    q.setShader(skia.GradientShader.MakeLinear([skia.Point(0, gy + 20), skia.Point(0, h)], [sk(mixc(G[1], G[2], .25)), sk(G[0])])); cv.drawPath(poly([(0, h)] + [(x, yl(x) + 34 + 5 * math.sin(x * .02)) for x in range(0, w + 20, 20)] + [(w, h)]), q)
    # каменная дорожка к двери
    dx, dy = inf['door']; rng = np.random.default_rng(12)
    for i in range(46):
        u = rng.random(); x = lerp(dx, dx - 520, u ** .9) + (rng.random() - .5) * lerp(150, 330, u); y = lerp(gy + 40, h - 20, u) + rng.random() * 12; s_ = lerp(26, 62, u) * (.7 + .5 * rng.random()); c_ = lumc(mixc('#a89c90', '#c9b89e', rng.random()), L, .75)
        cv.drawPath(oval(x, y + 5, s_, s_ * .36, rng.random() * 8 - 4), paint(shadec(c_, .5), .9)); cv.drawPath(oval(x, y, s_, s_ * .34, rng.random() * 8 - 4), paint(c_)); cv.drawPath(oval(x - s_ * .15, y - s_ * .06, s_ * .7, s_ * .2), paint(shadec(c_, 1.18), .6, blur_=4))
    for r in range(6):
        u = r / 5; grass(cv, 0, w, lambda x: yl(x) + 40 + u * 190, 520, 20 + 26 * u, G, 440 + r, flex=fx, wd=3 + 2.4 * u, ydep=26)
    for x0, x1, n in ((0, 1180, 80), (2060, w, 40), (1360, 1690, 26)): flowers(cv, x0, x1, lambda x: yl(x) + 60, n, 10, [lumc(c_, L, .9) for c_ in FLW], 47 + n, ydep=130, hgt=34, stem=G[0], flex=fx)
    fr = unpre(arr)
    # деревянная бочка, лавка, горшки
    def stuff(g):
        M = T(1290, gy + 52, 1.25)
        g.add(rrect(-120, -58, 120, -44, 4), '#a8703f', R=6, M=M, ao=.3, spec=.1, bump=lambda c: [c.drawLine(-120, -54 + i * 4, 120, -53 + i * 4, paint((.2, .2, .2), .5, 1)) for i in range(3)])
        for q_ in (-96, 96): g.add(rrect(q_ - 9, -46, q_ + 9, 0, 2), '#8a5a34', R=6, M=M, ao=.3)
        M = T(2120, gy + 60, 1.35); g.add(curve([(-46, 0), (-56, -55), (-46, -112), (46, -112), (56, -55), (46, 0)], True, .4), '#9c6a3e', R=36, M=M, ao=.3, bump=lambda c: [c.drawPath(curve([(-60 + i * 15, 0), (-72 + i * 18, -55), (-60 + i * 15, -114)], False), paint((.1, .1, .1), .8, 2)) for i in range(9)])
        for yy in (-22, -92): g.add(ribbon([(-52, yy - 2), (0, yy + 7), (52, yy - 2)], 9, cap=False), '#59626a', R=5, M=M, ao=.25, spec=.5)
        for px, cc in ((1500, '#e9574a'), (2000, '#f6c04a')):
            M = T(px, gy + 48, 1.15); g.add(poly([(-26, -44), (26, -44), (19, 0), (-19, 0)]), '#c4683f', R=14, M=M, ao=.3); g.add(rrect(-30, -54, 30, -42, 3), '#d27a4c', R=6, M=M, ao=.25)
            for i in range(9): a = -1.2 + i * .3; g.add(ribbon([(0, -50), (math.sin(a) * 22, -78), (math.sin(a) * 42, -92 - 10 * math.cos(a))], 8, 4), '#5d8f4a', R=4, M=M, ao=.2, aos=3)
            for i in range(7): a = -1.1 + i * .37; g.add(oval(math.sin(a) * 40, -96 - 14 * math.cos(a), 10, 9), cc, R=8, M=M, ao=.25, aos=3)
    b, _ = gb_layer(w, h, L, stuff, .06); full = comp(comp(back, b), fr) if False else comp(back, fr); full = comp(full, b); f = np.maximum(a0 * (b[..., 3] < .5), fa2[..., 0]); f[:gy + 26, 1180:2110] = 0
    inf['img'] = _pack(full, 3); inf['flex'] = f[760:].astype(np.uint8); inf['gy'] = gy; return inf

# ---------------------------------------------------------------- причал
@cached
def pier(tod, lit=0.):
    L = TOD[tod]['L']; w, h = PW, H; x1 = 1270; y = 806
    def fn(g):
        wood = ['#a87a52', '#96694a', '#b58a60', '#8a5f42']
        for px in (330, 640, 950):                        # дальние сваи
            g.add(rrect(px + 30, y - 6, px + 62, y + 210, 6), '#5f4635', R=15, ao=.1)
        rng = np.random.default_rng(5); x = -20
        while x < x1:                                            # доски настила (сверху)
            wd = 46 + rng.random() * 12; c = wood[int(rng.integers(4))]; g.add(poly([(x + 14, y - 26), (x + 14 + wd - 3, y - 26), (x + wd - 3, y + 24), (x, y + 24)]), shadec(c, .92 + .16 * rng.random()), R=5, ao=.25, aos=3, bump=lambda cc, x=x, wd=wd: [cc.drawLine(x + 5 + i * 9, y - 28, x - 6 + i * 9, y + 26, paint((.25, .25, .25), .5, 1.6)) for i in range(7)]); g.add(oval(x + 12, y + 14, 2.6, 2), '#4a3a30', R=2, ao=0); g.add(oval(x + wd - 8, y + 14, 2.6, 2), '#4a3a30', R=2, ao=0); x += wd
        g.add(rrect(-40, y + 22, x1 + 6, y + 50, 4), '#8a5f42', R=10, ao=.35, aos=6, bump=lambda c: [c.drawLine(-40, y + 28 + i * 6, x1, y + 29 + i * 6, paint((.2, .2, .2), .6, 1.4)) for i in range(4)])
        for px in (170, 480, 790, 1100, x1 - 14):
            top = y - 66 if px == x1 - 14 else y - 12; g.add(rrect(px - 19, top, px + 19, y + 250, 8), '#77543c', R=18, ao=.35, aos=8, bump=lambda c, px=px: [c.drawLine(px - 14 + i * 7, y - 70, px - 13 + i * 7, y + 250, paint((.15, .15, .15), .6, 1.8)) for i in range(5)])
            if top < y - 40:
                g.add(oval(px, top + 2, 21, 7), '#a07a58', R=6, ao=.1)
                for j in range(3): g.add(ribbon([(px - 23, top + 26 + j * 8), (px, top + 31 + j * 8), (px + 23, top + 26 + j * 8)], 8), '#d9c49a', R=4, ao=.3, aos=3)
        # фонарный столб, ящики, канат
        g.add(rrect(236, y - 390, 252, y + 2, 4), '#5a4334', R=8, ao=.2); g.add(ribbon([(244, y - 380), (300, y - 392), (322, y - 372)], 9, 7), '#5a4334', R=4, ao=.2)
        for bx, by, s_, c in ((90, y + 6, 104, '#b08253'), (62, y - 98, 78, '#a37547')):
            g.add(rrect(bx - s_ / 2, by - s_, bx + s_ / 2, by, 3), c, R=7, ao=.4, bump=lambda cc, bx=bx, by=by, s_=s_: [cc.drawLine(bx - s_, by - s_ + i * s_ / 4, bx + s_, by - s_ + i * s_ / 4, paint((.1, .1, .1), .8, 2.4)) for i in range(1, 4)]); g.add(ribbon([(bx - s_ * .42, by - s_ * .92), (bx + s_ * .42, by - s_ * .08)], s_ * .13, cap=False), shadec(c, .85), R=5, ao=.3, aos=3)
        for j in range(4): g.add(oval(394, y + 2 - j * 9, 46 - j * 3, 13), '#d0b482' if j % 2 else '#c2a472', R=8, ao=.4, aos=4)
        g.add(oval(394, y - 28, 20, 5), '#5a4334', R=4, ao=0)
    b, _ = gb_layer(w, h, L, fn, .08); yy = np.arange(h, dtype=F)[:, None]; bk = np.zeros((h, w), bool)
    m = sst(yy, y + 60, y + 160); b[..., :3] *= 1 - m[..., None] * .45
    piles = [(px + 46, y + 128, 16) for px in (330, 640, 950)] + [(px, y + 166, 19) for px in (170, 480, 790, 1100, x1 - 14)]
    for px, wy, r in piles: b[wy:, px - r - 3:px + r + 4, 3] = 0
    return dict(img=_pack(haze_over(b, tod, .03), 5), y=y, x1=x1, lamp=(322, y - 372), piles=piles)

@cached
def cape_small(tod, lamp=0, k=.55):
    """мыс вдали (зеркально), для причала и моря"""
    img, info = cape(tod, lamp); s_ = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)[:, ::-1].copy(); lx, ly = info['lamp']; f = s_.astype(F); a = f[..., 3:] / 255; hz = np.array(hx(TOD[tod]['haze']), F) * 255; f[..., :3] = f[..., :3] * .86 + hz * a * .14; s_ = np.clip(f, 0, 255).astype(np.uint8); return s_, ((img.shape[1] - lx) * k, ly * k)

# ---------------------------------------------------------------- комната лампы
WX = [(-150, 170), (215, 535), (580, 900), (945, 1265), (1310, 1630), (1675, 1995), (2040, 2360)]
@cached
def lamproom(tod, lamp=0.):
    L0 = TOD[tod]['L']; w, h = PW, H; warm = (1.5 * lamp, 1.05 * lamp, .5 * lamp); L = L0.copy(points=[(1160, 470, 260, (2.6 * lamp, 1.8 * lamp, .8 * lamp), 420)] if lamp else [], sky=tuple(a * 1.12 + .05 + .10 * b for a, b in zip(L0.sky, warm)), gnd=tuple(a + .08 * b for a, b in zip(L0.gnd, warm)))
    def fn(g):
        # стена с окнами
        fr = skia.Path(); fr.addRect(skia.Rect(-10, -10, w + 10, 790)); holes = skia.Path()
        for a, b in WX: q = skia.Path(); q.moveTo(a, 742); q.lineTo(a, 260); q.arcTo(skia.Rect(a, 110, b, 110 + (b - a)), 180, 180, False); q.lineTo(b, 742); q.close(); holes.addPath(q)
        wall = skia.Op(fr, holes, skia.PathOp.kDifference_PathOp)
        def planks(c):
            for i in range(0, 40): c.drawLine(i * 62, 0, i * 62, 800, paint((.2, .2, .2), .4, 2))
        g.add(wall, '#efe3cd', R=16, ao=0, bump=planks)
        for a, b in WX:
            q = skia.Path(); q.moveTo(a - 9, 748); q.lineTo(a - 9, 260); q.arcTo(skia.Rect(a - 9, 101, b + 9, 119 + (b - a)), 180, 180, False); q.lineTo(b + 9, 748)
            st = skia.Paint(); st.setStyle(skia.Paint.kStroke_Style); st.setStrokeWidth(20); r_ = skia.Path(); st.getFillPath(q, r_); g.add(r_, '#2f7f86', R=9, ao=.35, aos=5, spec=.3)
            m = (a + b) / 2; g.add(ribbon([(m, 110), (m, 745)], 9, cap=False), '#2f7f86', R=4, ao=0, spec=.3); g.add(ribbon([(a, 420), (b, 420)], 9, cap=False), '#2f7f86', R=4, ao=0, spec=.3)
        g.add(rrect(-20, 742, w + 20, 772, 4), '#b9804f', R=10, ao=.5, aos=10, spec=.25)
        def pan(c):
            for i in range(0, 30): x = i * 84; c.drawRect(skia.Rect(x + 12, 790, x + 72, 880), paint((.3, .3, .3), .7, 3)); c.drawRect(skia.Rect(x + 15, 793, x + 75, 883), paint((.75, .75, .75), .6, 2))
        g.add(poly([(-20, 770), (w + 20, 770), (w + 20, 905), (-20, 905)]), '#d9c7a8', R=20, ao=.4, aos=10, bump=pan)
        # пол
        def boards(c):
            for i in range(-16, 17): c.drawLine(1160 + i * 84, 890, 1160 + i * 190, 1100, paint((.05, .05, .05), .8, 3))
            for i in range(60): j = i % 8; yy = 905 + j * 24; xx = rnd(i, 3) * w; c.drawLine(xx, yy, xx + 60, yy, paint((.2, .2, .2), .6, 2))
        g.add(poly([(-20, 902), (w + 20, 902), (w + 20, 1100), (-20, 1100)]), '#a26b41', R=6, ao=.3, bump=boards, tilt=(0, -.35), spec=.15)
        # купол
        g.add(curve([(-60, -40), (w + 60, -40), (w + 60, 66), (1160, 118), (-60, 66)], True, .5), '#c08a58', R=60, ao=.4, bump=lambda c: [c.drawLine(1160 + i * 60, 130, 1160 + i * 150, -40, paint((.9, .9, .9), .9, 7, blur_=1.5)) for i in range(-16, 17)])
        # ковёр
        g.add(oval(1160, 1000, 560, 74), '#a83c30', R=12, ao=.3, tilt=(0, -.3), deco=lambda c: [c.drawPath(oval(1160, 1000, 520, 64), paint('#f0d9a0', 1, 7)), c.drawPath(oval(1160, 1000, 440, 50), paint('#2f7f86', 1, 13)), c.drawPath(oval(1160, 1000, 360, 38), paint('#f0d9a0', 1, 5))])
    b, _ = gb_layer(w, h, L, fn, .06)
    def lens(g):
        cx = 1160; g.add(curve([(cx - 96, 962), (cx - 66, 930), (cx - 46, 800), (cx - 74, 742), (cx + 74, 742), (cx + 46, 800), (cx + 66, 930), (cx + 96, 962)], True, .3), '#b98a3c', R=46, ao=.45, aos=16, spec=.8)
        g.add(rrect(cx - 128, 716, cx + 128, 746, 6), '#c99a48', R=12, ao=.4, spec=.9)
        body = curve([(cx - 104, 716), (cx - 142, 590), (cx - 142, 450), (cx - 96, 316), (cx + 96, 316), (cx + 142, 450), (cx + 142, 590), (cx + 104, 716)], True, .45)
        g.add(body, mixc('#8fc3c4', '#ffeab0', lamp), R=120, alpha=.72 + .2 * lamp, spec=1., emis=mixc('#1c3238', '#ffd675', lamp), ao=.2, bump=lambda c: [c.drawLine(cx - 170, 330 + i * 24, cx + 170, 330 + i * 24, paint((.95, .95, .95), .9, 9, blur_=2)) for i in range(17)], bk=2.2)
        for i, r in enumerate((104, 80, 56, 34)): g.add([oval(cx, 520, r, r)], mixc('#a9d6d4', '#fff3cc', lamp), R=r * .5, alpha=.55, spec=1., emis=mixc('#24444a', '#ffe9a6', lamp), ao=.12, aos=5)
        for q in (-1, 1): g.add(ribbon([(cx + q * 96, 316), (cx + q * 142, 450), (cx + q * 142, 590), (cx + q * 104, 716)], 10), '#b98a3c', R=5, ao=.2, spec=.8)
        g.add(rrect(cx - 112, 296, cx + 112, 322, 6), '#c99a48', R=10, ao=.3, spec=.9); g.add(curve([(cx - 80, 298), (cx - 40, 262), (cx + 40, 262), (cx + 80, 298)], True, .3), '#b98a3c', R=20, ao=.2, spec=.8)
    l, _ = gb_layer(w, h, L.copy(points=[]), lens, .03); return dict(room=_pack(b, 2), lens=_pack(l, 4)[250:980, 960:1360].copy(), lxy=(960, 250), cx=1160, fy=960)

# ---------------------------------------------------------------- башня изнутри: винтовая лестница, период PER по вертикали
PER, TR, TCX, SKY_ = 756, 430, 1160, .17
def stair_pt(th, r=TR): return TCX + r * math.cos(th), -th / 6.28318 * PER + r * math.sin(th) * SKY_
@cached
def tower(tod='night'):
    L = TOD[tod]['L'].copy(kc=(.42, .40, .52), sky=(.20, .22, .36), gnd=(.12, .10, .12), points=[]); w, n = PW, 3; h = PER * n
    def wall(g):
        def br(c):
            rng = np.random.default_rng(1)
            for j in range(-1, h // 28 + 1):
                for i in range(-14, 15):
                    a = i / 14 * 1.45; x = TCX + 1010 * math.sin(a) + (20 if j % 2 else 0) * math.cos(a); ww = 104 * math.cos(a); yy = j * 28; c.drawRect(skia.Rect(x, yy, x + max(3, ww - 4), yy + 24), paint(shadec('#c9b8a4', .74 + .34 * rnd(i * 31 + (j % (PER // 28)) * 7, 5))))
        g.add(poly([(-20, -40), (w + 20, -40), (w + 20, h + 40), (-20, h + 40)]), '#8f8174', R=10, deco=br, ao=0, bump=lambda c: [c.drawLine(0, j * 28 - 2, w, j * 28 - 2, paint((.1, .1, .1), .6, 3)) for j in range(h // 28 + 1)])
        for k in range(n):
            for wx, wy, sc_ in ((TCX - 700, 240, 1.35), (TCX + 700, 560, 1.35), (TCX + 235, 330, .9), (TCX - 230, 640, .9)):
                y = k * PER + wy; a = skia.Path(); a.moveTo(wx - 62 * sc_, y + 80); a.lineTo(wx - 62 * sc_, y - 30); a.arcTo(skia.Rect(wx - 62 * sc_, y - 95, wx + 62 * sc_, y + 35), 180, 180, False); a.lineTo(wx + 62 * sc_, y + 80); a.close(); g.add(a, '#a39484', R=16, ao=.3)
                a = skia.Path(); a.moveTo(wx - 44 * sc_, y + 68); a.lineTo(wx - 44 * sc_, y - 30); a.arcTo(skia.Rect(wx - 44 * sc_, y - 75, wx + 44 * sc_, y + 15), 180, 180, False); a.lineTo(wx + 44 * sc_, y + 68); a.close()
                g.add(a, '#0a1638', R=4, ao=0, emis='#0d2350', deco=lambda c, wx=wx, y=y: [c.drawCircle(wx - 34 + rnd(i, 3) * 68, y - 66 + rnd(i, 4) * 124, 1 + 1.4 * rnd(i, 5), paint('#ffffff', .5 + .5 * rnd(i, 6))) for i in range(12)])
                g.add(ribbon([(wx, y - 74), (wx, y + 68)], 5, cap=False), '#4a3c34', R=2, ao=0); g.add(ribbon([(wx - 44 * sc_, y), (wx + 44 * sc_, y)], 5, cap=False), '#4a3c34', R=2, ao=0)
    b, _ = gb_layer(w, h, L, wall, .08); xx = np.arange(w, dtype=F); cyl = np.clip(1 - np.abs((xx - TCX) / 1080) ** 2.4, 0, 1) * .85 + .15; b[..., :3] *= cyl[None, :, None]
    N = 24
    def steps(front):
        def f(g):
            for i in range(-N, N * (n + 1)):
                th = i / N * 6.28318; mid = th + 3.14159 / N; s_ = math.sin(mid)
                if (s_ > 0) != front: continue
                y0 = h; p = lambda r, a: (TCX + r * math.cos(a), y0 - th / 6.28318 * PER + r * math.sin(a) * SKY_); a0, a1 = th - .02, th + 6.28318 / N + .02; A, B, C_, D = p(70, a0), p(TR + 60, a0), p(TR + 60, a1), p(70, a1)
                if B[1] < -80 or B[1] > h + 120: continue
                k = .80 + .20 * abs(s_) if front else .62; r_ = 24
                g.add(poly([A, B, C_, D, (D[0], D[1] + r_), (C_[0], C_[1] + r_), (B[0], B[1] + r_), (A[0], A[1] + r_)]) if False else [poly([B, C_, (C_[0], C_[1] + r_), (B[0], B[1] + r_)]), poly([A, B, (B[0], B[1] + r_), (A[0], A[1] + r_)])], shadec('#7a5138', k), R=5, ao=.35, aos=10, aod=(0, 14))
                g.add(poly([A, B, C_, D]), shadec('#b98357', k), R=5, ao=.1, tilt=(0, -.45), bump=lambda c, A=A, B=B, C_=C_, D=D: [c.drawLine(lerp(A[0], D[0], u), lerp(A[1], D[1], u), lerp(B[0], C_[0], u), lerp(B[1], C_[1], u), paint((.2, .2, .2), .5, 1.6)) for u in (.3, .6)])
        return f
    bs, _ = gb_layer(w, h, L, steps(False), .06); fs, _ = gb_layer(w, h, L, lambda g: (g.add(poly([(TCX - 48, -40), (TCX + 48, -40), (TCX + 48, h + 40), (TCX - 48, h + 40)]), '#8a5a3c', R=46, ao=0, bump=lambda c: [c.drawLine(TCX - 50, j * PER / 4, TCX + 50, j * PER / 4, paint((.1, .1, .1), .8, 4)) for j in range(4 * n)]), steps(True)(g)), .06)
    mid = slice(PER, PER * 2); return dict(wall=_pack(b[mid], 1), back=_pack(bs[mid], 2), front=_pack(fs[mid], 3), h=PER)

# ---------------------------------------------------------------- холм над морем (передний план для сцен с мысом)
@cached
def hill(tod, kind='left'):
    L = TOD[tod]['L']; G = grc(L); w, h = PW, 560; arr, cv, _ = layer(w, h); fa, fx, _ = layer(w, h)
    yl = (lambda x: 150 + 330 * sm((x - 700) / 1150) + 16 * math.sin(x * .006) - 40 * math.exp(-((x - 560) / 260) ** 2)) if kind == 'left' else (lambda x: 170 + 26 * math.sin(x * .0032 + 1.2) + 9 * math.sin(x * .011))
    q = skia.Paint(); q.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 120), skia.Point(0, h)], [sk(mixc(G[1], G[2], .2)), sk(G[0])])); cv.drawPath(poly([(0, h)] + [(x, yl(x) + 4) for x in range(0, w + 20, 20)] + [(w, h)]), q)
    for r in range(11): u = r / 10; grass(cv, 0, w, lambda x: yl(x) + 4 + u * 400, int(lerp(1300, 420, u)), lerp(20, 60, u), G, 500 + r, flex=fx, wd=lerp(2.8, 6, u), ydep=36); flowers(cv, 0, w, lambda x: yl(x) + 6 + u * 330, int(lerp(46, 22, u)), lerp(6.5, 14, u), [lumc(c_, L, .9) for c_ in FLW], 520 + r, ydep=36, hgt=lerp(22, 62, u), flex=fx, stem=G[0])
    return dict(img=arr.copy(), flex=fa[..., 0].copy(), yl=[yl(x) for x in range(0, w, 10)])
@cached
def boulder(tod, s_=1.0, seed=3):
    L = TOD[tod]['L']; w, h = int(420 * s_), int(230 * s_); r = cliff(w, h, [(x * s_, y * s_) for x, y in ((22, 218), (40, 130), (96, 78), (170, 52), (262, 58), (332, 104), (380, 168), (398, 218))], L, tod, 300 + seed, int(50 * s_), 6 * s_, moss='#6f8a55'); arr, cv, _ = layer(w, h); grass(cv, 14 * s_, 404 * s_, lambda x: 224 * s_, 90, 34 * s_, grc(L), 9, wd=3.4); return _pack(comp(r, unpre(arr)), 6)

# ---------------------------------------------------------------- кладовая в основании башни
@cached
def store():
    L = Light((-.35, -.75, .55), (.62, .52, .44), (.26, .26, .38), (.16, .12, .10)) if False else TOD['night']['L'].copy(kc=(.60, .50, .44), sky=(.26, .27, .42), gnd=(.18, .14, .13), points=[(1500, 330, 150, (.85, .56, .24), 620)]); w, h = PW, H; fy = 860
    def fn(g):
        def br(c):
            for j in range(0, 32):
                for i in range(-13, 14): a = i / 13 * 1.4; x = TCX + 1180 * math.sin(a) + (40 if j % 2 else 0) * math.cos(a); c.drawRect(skia.Rect(x, j * 29, x + 104 * math.cos(a), j * 29 + 25), paint(shadec('#c4b09a', .72 + .36 * rnd(i * 13 + j * 7, 2))))
        g.add(poly([(-20, -20), (w + 20, -20), (w + 20, fy + 10), (-20, fy + 10)]), '#857668', R=10, deco=br, ao=0, bump=lambda c: [c.drawLine(0, j * 29 - 2, w, j * 29 - 2, paint((.1, .1, .1), .6, 3)) for j in range(32)])
        def fl(c):
            for i in range(-14, 15): c.drawLine(TCX + i * 110, fy, TCX + i * 230, 1100, paint((.1, .1, .1), .7, 3))
            for j, yy in enumerate((fy + 26, fy + 66, fy + 126, fy + 200)): c.drawLine(0, yy, w, yy, paint((.1, .1, .1), .7, 3))
        g.add(poly([(-20, fy), (w + 20, fy), (w + 20, 1100), (-20, 1100)]), '#8d8078', R=8, ao=.45, aos=14, tilt=(0, -.35), bump=fl)
        # арка с лестницей
        ax = 470; a = skia.Path(); a.moveTo(ax - 190, fy + 4); a.lineTo(ax - 190, 420); a.arcTo(skia.Rect(ax - 190, 230, ax + 190, 610), 180, 180, False); a.lineTo(ax + 190, fy + 4); a.close(); g.add(a, '#a08f7e', R=18, ao=.4, aos=12)
        a = skia.Path(); a.moveTo(ax - 152, fy + 4); a.lineTo(ax - 152, 420); a.arcTo(skia.Rect(ax - 152, 268, ax + 152, 572), 180, 180, False); a.lineTo(ax + 152, fy + 4); a.close(); g.add(a, '#2c2630', R=6, ao=0)
        for i in range(9): yy = fy - i * 46; x0 = ax - 150 + i * 14; g.add(rrect(x0, yy - 46, ax + 152, yy, 3), shadec('#a87850', 1.05 - i * .07), R=6, ao=.35, aos=8)
        # большая бочка на козлах
        cx, cy = 1500, 640
        for q in (-150, 150): g.add(poly([(cx + q - 34, fy + 14), (cx + q + 34, fy + 14), (cx + q + 22, cy + 120), (cx + q - 22, cy + 120)]), '#6a4630', R=10, ao=.3)
        g.add(rrect(cx - 250, cy + 128, cx + 250, cy + 158, 5), '#7a5238', R=9, ao=.4, aos=9)
        def staves(c):
            for i in range(-8, 9): c.drawLine(cx + i * 24, cy - 240, cx + i * 24, cy + 240, paint((.1, .1, .1), .8, 3))
        g.add(oval(cx, cy - 26, 216, 206), '#59626a', R=18, ao=.4, aos=14, spec=.4); g.add(oval(cx, cy - 26, 196, 186), '#b07a48', R=14, ao=.3, bump=staves, deco=lambda c: [c.drawPath(oval(cx - 30 + rnd(i, 1) * 60, cy - 26 + (rnd(i, 2) - .5) * 300, 60, 3), paint('#8a5a34', .4)) for i in range(16)])
        g.add(rrect(cx - 170, cy - 60, cx + 170, cy - 20, 4), '#9c6a3e', R=8, ao=.4, aos=5)
        g.add(ribbon([(cx - 4, cy + 86), (cx - 4, cy + 108), (cx - 40, cy + 118), (cx - 44, cy + 142)], 22, 16), '#c99a48', R=9, ao=.4, spec=.9); g.add(ribbon([(cx - 26, cy + 82), (cx + 22, cy + 82)], 12), '#c99a48', R=5, ao=.3, spec=.9)
        # полка, верёвки, корзинка на крюке, фонарь
        g.add(rrect(1840, 470, 2130, 490, 3), '#8a5a36', R=6, ao=.5, aos=8)
        for i, (px, c_, s_) in enumerate(((1880, '#b8563c', 1.), (1960, '#3f8d97', 1.25), (2050, '#c9a35a', .95))): g.add(curve([(px - 26 * s_, 470), (px - 34 * s_, 440), (px - 20 * s_, 470 - 66 * s_), (px + 20 * s_, 470 - 66 * s_), (px + 34 * s_, 440), (px + 26 * s_, 470)], True, .4), c_, R=20, ao=.35, spec=.5); g.add(rrect(px - 22 * s_, 470 - 76 * s_, px + 22 * s_, 470 - 62 * s_, 4), shadec(c_, .8), R=5, ao=.3)
        for i in range(4): g.add(oval(840, 420 + i * 5, 52 - i * 2, 84 - i * 6), '#cdb07c' if i % 2 else '#b99a64', R=9, ao=.35, aos=5)
        g.add(oval(840, 428, 26, 52), '#8a7a6a', R=8, ao=.2); g.add(ribbon([(840, 330), (840, 346)], 12), '#59626a', R=5, ao=.3)
        g.add(rrect(1494, 0, 1506, 210, 2), '#59626a', R=3, ao=.1); lantern(g, 1500, 200, 1.35, 1.)
    b, _ = gb_layer(w, h, L, fn, .07); xx = np.arange(w, dtype=F); b[..., :3] *= (np.clip(1 - np.abs((xx - TCX) / 1200) ** 2.4, 0, 1) * .75 + .25)[None, :, None]; return dict(img=_pack(b, 9), tap=(1456, 786), fy=930, lamp=(1500, 290))

# ---------------------------------------------------------------- вид на долину из окна: берег справа
@cached
def landview(tod, hz=640):
    L = TOD[tod]['L']; hzc = hx(TOD[tod]['haze']); w = PW; c = TOD[tod]['cl'][0]; o = np.zeros((900, w, 4), F); xx = np.arange(w)
    for i, (y0, amp, cell, k, x0) in enumerate(((hz - 60, 60, 460, .55, 900), (hz - 14, 40, 360, .34, 1080), (hz + 44, 26, 420, .14, 1240))):
        r, _ = ridge(w, 900, y0, amp, cell, 61 + i * 7, mixc(shadec(c, .6), hzc, k), mixc(shadec(c, .6), hzc, min(1, k + .2)), 80, rough=6); env = sst(xx, x0, x0 + 420); M_ = np.float32([[1, 0, 0], [0, 1, 0]]); sh = ((1 - env) * 260).astype(F); yy = np.arange(900, dtype=F)[:, None]; r = cv2.remap(r, np.broadcast_to(xx.astype(F)[None], (900, w)).copy(), (yy - sh[None]).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); o = comp(o, r)
        arr, cv, _ = layer(w, 900); rng = np.random.default_rng(i)
        for j in range(12): x = x0 + 430 + rng.random() * (w - x0 - 430); a = np.where(o[:, int(min(w - 1, x)), 3] > .5)[0]; tree(cv, x, (a[0] if len(a) else 700) + 10 + rng.random() * 26, 50 + 36 * i + 20 * rng.random(), L, 140 + i * 20 + j, dabs=.4, dens=.7)
        t_ = unpre(arr); t_[..., :3] = t_[..., :3] * (1 - k) * .8 + np.array(hzc, F) * k * .8; o = comp(o, t_)
    return _pack(o, 4)

# ---------------------------------------------------------------- чёрные скалы в открытом море
@cached
def searocks(tod='night'):
    L = TOD[tod]['L']; w, h = 1500, 760; o = np.zeros((h, w, 4), F); rng = np.random.default_rng(8)
    for i, (x, b, wd, ht) in enumerate(((980, 560, 330, 420), (1330, 590, 380, 540), (640, 600, 250, 250), (420, 640, 170, 130), (1120, 660, 330, 220), (800, 690, 200, 110))):
        pts = [(x - wd / 2, b + 24), (x - wd * .42, b - ht * .28), (x - wd * .26, b - ht * .5), (x - wd * .14, b - ht * .86), (x - .02 * wd, b - ht), (x + wd * .1, b - ht * .74), (x + wd * .24, b - ht * .55), (x + wd * .38, b - ht * .25), (x + wd / 2, b + 24)]
        r = cliff(w, h, pts, L, tod, 210 + i, 48, 9, moss=None, cols=('#6a6a78', '#2c2c3a'), foot=b); xx_ = np.arange(w, dtype=F); wl = b + 13 + 3.5 * np.sin(xx_ / 23 + i * 2) + 2.2 * np.sin(xx_ / 9.1 + i) - 9 * np.abs((xx_ - x) / (wd / 2)).clip(0, 1) ** 3; r[..., 3] *= np.clip(wl[None] - np.arange(h, dtype=F)[:, None] + .5, 0, 1); d_ = np.hypot(np.maximum(np.abs(xx_ - x) - wd * .47, 0)[None], (np.arange(h, dtype=F)[:, None] - b - 8) * 2.6); dd = d_ if i == 0 else np.minimum(dd, d_); o = comp(o, haze_over(r, tod, .10 if i < 2 else .02))
    return dict(img=_pack(o, 8), dist=np.clip(dd - 6, .6, 200).astype(F))

# ---------------------------------------------------------------- отдельные кустик, пенёк, мостик
@cached
def bushimg(tod='twi', seed=5, s_=170):
    L = TOD[tod]['L'].copy(kc=tuple(c * 1.25 for c in TOD[tod]['L'].kc)); w, h = int(s_ * 3.4), int(s_ * 2.0); arr, cv, _ = layer(w, h); cx, by = s_ * 1.7, s_ * 1.86; cv.drawPath(curve([(cx - s_ * .8, by), (cx - s_ * .75, by - s_ * .5), (cx, by - s_ * .9), (cx + s_ * .75, by - s_ * .5), (cx + s_ * .8, by)], True, .5), paint(lumc('#1f4a34', L, .5)))
    bush(cv, cx, by - s_ * .34, s_, L, seed, berries='#e98ab0'); bush(cv, cx - s_ * .3, by - s_ * .06, s_ * .72, L, seed + 1, berries='#e98ab0'); bush(cv, cx + s_ * .34, by, s_ * .74, L, seed + 2, berries='#e98ab0'); return arr.copy(), (cx, by)
@cached
def stump(tod='twi', s_=1.):
    def fn(g):
        M = T(150, 176, 1.); bark = lambda c: [c.drawPath(curve([(-90 + i * 13, -120), (-94 + i * 13.4, -50), (-104 + i * 15, 6)], False), paint((.1, .1, .1), .8, 3.4)) for i in range(15)]
        g.add(curve([(-104, 0), (-78, -26), (-68, -104), (68, -104), (80, -28), (108, 0), (60, 8), (0, 2), (-56, 9)], True, .35), '#8a6446', R=40, M=M, bump=bark, ao=.3); g.add(oval(0, -104, 69, 19), '#d9b07c', R=8, M=M, ao=.2, deco=lambda c: [c.drawPath(oval(2, -104, 58 - i * 11, 15 - i * 3), paint('#a87a48', .8, 2)) for i in range(5)])
        g.add(ribbon([(48, -30), (104, -66), (112, -92)], 15, 9), '#7a573c', R=6, M=M, ao=.3)
        for a in (-.4, .3): g.add(curve([(112, -92), (112 + 26 * math.sin(a), -118), (112 + 40 * math.sin(a), -134)], True, .5), '#7fae52', R=6, M=M, ao=.1)
    b, _ = gb_layer(320, 200, TOD[tod]['L'], fn, .06); return _pack(b, 3), (150, 178)
@cached
def bridge(tod='night'):
    def fn(g):
        y = 210
        g.add(ribbon([(20, y - 16), (200, y - 74), (380, y - 92), (560, y - 74), (740, y - 16)], 26, cap=False), '#6a4632', R=10, ao=.2)
        for i in range(22): u = i / 21; x = 26 + u * 708; yy = y - 22 - 76 * math.sin(math.pi * u) ** .9; a = math.degrees(math.atan2(-76 * math.cos(math.pi * u) * math.pi / 708 * 1.0, 1)); M = T(x, yy, 1, a); g.add(poly([(-15, -13), (17, -13), (13, 13), (-19, 13)]), shadec('#b28257', .9 + .2 * rnd(i, 3)), R=5, M=M, ao=.3, aos=4)
        for u in (.06, .28, .5, .72, .94): x = 26 + u * 708; yy = y - 22 - 76 * math.sin(math.pi * u) ** .9; g.add(rrect(x - 7, yy - 92, x + 7, yy + 14, 3), '#7a5238', R=6, ao=.3)
        g.add(ribbon([(26 + u * 708, y - 108 - 76 * math.sin(math.pi * u) ** .9) for u in (.03, .2, .4, .6, .8, .97)], 11), '#8a5f42', R=5, ao=.3)
    b, _ = gb_layer(760, 260, TOD[tod]['L'], fn, .07); return _pack(b, 3)
