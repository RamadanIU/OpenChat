# -*- coding: utf-8 -*-
"""sets — кукольные декорации из войлока, дерева и ткани. Каждая рисуется один раз и кэшируется."""
from dolls import *
import sys
X0, Y0, PW, PH = -180, -180, 1440, 2280      # область плашки в мировых px
VER = 'v2'
def save_plate(name, img): p = os.path.join(CD, name + '.png'); cv2.imwrite(p + '.tmp.png', cv2.cvtColor(img, cv2.COLOR_RGBA2BGRA)); os.replace(p + '.tmp.png', p)
_PL = {}
def plate(name, fn=None, x=X0, y=Y0):
    if name not in _PL:
        p = os.path.join(CD, name + '.png')
        if not os.path.exists(p): save_plate(name, fn())
        _PL[name] = (to_img(cv2.cvtColor(cv2.imread(p, cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)), x, y, 1.)
    return _PL[name]
def newgb(): return GB(PW, PH, X0, Y0)
def out(g, L, bl=0., mask=None, amb=.72, warm=(1.32, 1.12, .78), fill=None):
    """свет + узор окна + боке декорации"""
    o, x, y = g.shade(L, bbox=False); a = o.astype(F)
    if mask is not None: m = mask[..., None]; rgb = a[..., :3]; e = 0 if g.em is None else np.clip(g.em.max(-1, keepdims=True) * 2.5, 0, 1); rgb = rgb * (amb + (1 - amb) * m * np.array(warm, F) * 1.55 + (1 - amb) * e + .12 * e) + rgb * m * np.array(warm, F) * .10; a[..., :3] = np.minimum(rgb, a[..., 3:] * 1.0)
    if bl: a = blur(a, bl)
    return np.clip(a + .5, 0, 255).astype(np.uint8)

# ------------------------------------------------------------ детали
def rect(x0, y0, x1, y1, r=6): return rrect(x0, y0, x1, y1, r)
def star8(cx, cy, r, r2=.54):
    return poly([(cx + (r if i % 2 == 0 else r * r2 * 1.18) * math.cos(i * math.pi / 8 - math.pi / 2), cy + (r if i % 2 == 0 else r * r2 * 1.18) * math.sin(i * math.pi / 8 - math.pi / 2)) for i in range(16)])
def wall(g, col, y1, pat=None, pcol=None, step=170):
    g.add(rect(X0 - 40, Y0 - 40, X0 + PW + 40, y1, 0), col, 4, None, mat(ta=.42, bk=2.6, hair=0), ao=0)
    if pat:
        ps = []
        for j in range(int((y1 - Y0) / step) + 1):
            for i in range(int(PW / step) + 2):
                x, y = X0 + i * step + (step / 2 if j % 2 else 0), Y0 + j * step
                if y > y1 - 60: continue
                if pat == 'star': ps.append(star8(x, y, 30))
                elif pat == 'leaf': ps += [arcp(x, y + 36, x + 6, y, x, y - 36), arcp(x, y + 10, x + 26, y + 2, x + 30, y - 22), arcp(x, y + 18, x - 26, y + 10, x - 30, y - 14)]
                elif pat == 'dia': ps.append(poly([(x, y - 34), (x + 24, y), (x, y + 34), (x - 24, y)]))
        if pat == 'stripe': [g.add(rect(X0 + i * 120, Y0 - 40, X0 + i * 120 + 58, y1, 0), pcol, 5, None, mat(ta=.42, bk=2.6, hair=.4), ao=.18, aos=6) for i in range(13)]
        elif ps: g.stitch(ps, pcol, 6, (13, 7))
def skirting(g, y, col='#f0dfbf'): g.add(rect(X0 - 40, y - 62, X0 + PW + 40, y + 6, 6), col, 10, None, mat('wood', 1.2, .25, 1.4, 0, .1), ao=.5, aos=14, aod=(0, 8))
def boards(g, y0, cols=('#c98a4b', '#bf7f42', '#d39655', '#b97a3e'), k0=44, gr=1.24, seed=1):
    y, h, j = y0, k0, 0; r = np.random.default_rng(seed)
    while y < Y0 + PH + 50:
        x = X0 - r.uniform(50, 600); sc = h / 60.
        while x < X0 + PW:
            w = r.uniform(620, 1000) * sc ** .8; q = rect(0, 0, w / sc - 2, h / sc - 2.4, 3); g.add(q, shadec(cols[int(r.integers(0, len(cols)))], r.uniform(.92, 1.05)), 5, mul(T(x, y), S(sc)), mat('wood', .9, .62, 2.2, 0, .1, .10), ao=.35, aos=3, aod=(0, 2)); x += w
        y += h; h *= gr; j += 1
def lattice(x0, y0, x1, y1, n=4):
    """решётка-мозаика: полоски, образующие восьмиконечные звёзды"""
    ps = []; w = (x1 - x0) / n; m = int((y1 - y0) / w) + 2
    for j in range(-1, m):
        for i in range(n):
            cx, cy = x0 + (i + .5) * w, y1 - (j + .5) * w; ps.append(star8(cx, cy, w * .47)); ps += [poly([(cx + w * .47 * a, cy + w * .47 * b), (cx + w * .5 * a, cy + w * .5 * b)], False) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    return ps
def arch(x0, y0, x1, y1):
    cx = (x0 + x1) / 2; r = (x1 - x0) / 2; p = skia.Path(); p.moveTo(x0, y1); p.lineTo(x0, y0 + r * 1.05); p.cubicTo(x0, y0 + r * .4, cx - r * .52, y0 + r * .12, cx, y0); p.cubicTo(cx + r * .52, y0 + r * .12, x1, y0 + r * .4, x1, y0 + r * 1.05); p.lineTo(x1, y1); p.close(); return p
def window(g, x0, y0, x1, y1, sky=('#fff3cf', '#ffdf9a'), frame='#8a5230', lat='#f8ead0', em=.95):
    g.add(arch(x0 - 34, y0 - 44, x1 + 34, y1 + 26), frame, 18, None, mat('wood', 1., .5, 2, 0, .2, .1), ao=.6, aos=22, aod=(8, 16))
    sh = skia.Paint(); sh.setShader(skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [sk(sky[0]), sk(sky[1])])); q = arch(x0, y0, x1, y1); g.add(q, sh, 6, None, PLAIN, ao=0, emis=shadec(sky[1], em)); g.em is not None
    ps = lattice(x0, y0, x1, y1); m8 = raster(g.w, g.h, lambda c: (c.clipPath(q, True), [c.drawPath(p, paint((1, 1, 1), 1, 11)) for p in ps]), 1, g.ox, g.oy)[..., 3] > 100
    g.em[m8] = 0; p2 = skia.Path(); [p2.addPath(p) for p in ps]; st = skia.Path(); pp = paint((1, 1, 1), 1, 12); r = skia.Path(); 
    m = m8.astype(F); g.alb = g.alb * (1 - m[..., None]) + np.array(hx(lat), F) * m[..., None]; d = blur(m, 2.); g.n[..., 0] += -cv2.Sobel(d, cv2.CV_32F, 1, 0, ksize=3) * .8 * m; g.n[..., 1] += -cv2.Sobel(d, cv2.CV_32F, 0, 1, ksize=3) * .8 * m
    g.add(rect(x0 - 60, y1 + 14, x1 + 60, y1 + 58, 10), frame, 14, None, mat('wood', 1., .5, 2, 0, .2, .1), ao=.6, aos=18, aod=(4, 16))
def gobo(x0, y0, x1, y1, M, bl=7, n=4):
    """пятно солнца с узором решётки -> маска 0..1"""
    q = arch(x0, y0, x1, y1); ps = lattice(x0, y0, x1, y1, n)
    def d(c): c.concat(M); c.drawPath(q, paint((1, 1, 1))); c.clipPath(q, True); [c.drawPath(p, paint((0, 0, 0), 1, 13, blend=skia.BlendMode.kDstOut)) for p in ps]
    return blur(raster(PW, PH, d, 1, X0, Y0)[..., 3].astype(F) / 255., bl)
def sofa(g, x, y, w, col='#c5544c', h=300, cush=('#eab54d', '#f3dfbd')):
    g.add(rect(x - w * .5, y - h, x + w * .5, y - 40, 70), col, 60, None, FELT, ao=.6, aos=30, aod=(8, 20)); g.stitch(arcp(x - w * .42, y - h + 40, x, y - h + 18, x + w * .42, y - h + 40), shadec(col, 1.5), 6, (16, 10))
    for k, c in ((-.24, cush[0]), (.10, cush[1])): g.add(curve([(x + w * k - 95, y - h * .86), (x + w * k + 95, y - h * .90), (x + w * k + 108, y - h * .36), (x + w * k - 100, y - h * .34)], True, .4), c, 46, None, KNIT if k < 0 else FELT, aos=14)
    g.add(rect(x - w * .48, y - h * .46, x + w * .48, y - 30, 40), shadec(col, .94), 40, None, FELT, aos=16)
    for s_ in (-1, 1): g.add(rect(x + s_ * w * .5 - 58, y - h * .72, x + s_ * w * .5 + 58, y - 24, 54), shadec(col, 1.04), 50, None, FELT, aos=18); g.add(rect(x + s_ * w * .42 - 18, y - 34, x + s_ * w * .42 + 18, y + 14, 6), '#6b3f22', 12, None, WOOD, ao=.5)
def plant(g, x, y, k=1., pot='#d98a4a', leaf='#4f8a4a', seed=1):
    r = np.random.default_rng(seed)
    for i in range(11): a = -90 + (i - 5) * 15 + r.uniform(-6, 6); l = r.uniform(210, 330) * k; b = r.uniform(-30, 30); ex, ey = x + math.cos(math.radians(a)) * l, y - 120 * k + math.sin(math.radians(a)) * l; mx, my = (x + ex) / 2 + b, (y - 120 * k + ey) / 2 - 20; nx, ny = -(ey - y + 120 * k) / l, (ex - x) / l; w = 34 * k; q = skia.Path(); q.moveTo(x, y - 120 * k); q.quadTo(mx + nx * w, my + ny * w, ex, ey); q.quadTo(mx - nx * w, my - ny * w, x, y - 120 * k); q.close(); g.add(q, shadec(leaf, r.uniform(.8, 1.3)), 14 * k, None, FELT, ao=.4, aos=10); g.stitch(arcp(x, y - 120 * k, mx, my, ex, ey), shadec(leaf, 1.5), 3.5, (10, 7))
    g.add(curve([(x - 80 * k, y - 150 * k), (x + 80 * k, y - 150 * k), (x + 62 * k, y), (x - 62 * k, y)], True, .25), pot, 40 * k, None, FELT, aos=16); g.add(rect(x - 90 * k, y - 170 * k, x + 90 * k, y - 126 * k, 12), shadec(pot, 1.1), 16, None, FELT); g.stitch(poly([(x - 60 * k, y - 70 * k), (x - 40 * k, y - 95 * k), (x - 20 * k, y - 70 * k), (x, y - 95 * k), (x + 20 * k, y - 70 * k), (x + 40 * k, y - 95 * k), (x + 60 * k, y - 70 * k)], False), '#fbeed3', 6, (0, 0))
def frame_orn(g, x, y, w, h, bg='#f4e4c4', col='#2f7d74', fr='#a86a38'):
    g.add(rect(x - w / 2 - 18, y - h / 2 - 18, x + w / 2 + 18, y + h / 2 + 18, 8), fr, 12, None, WOOD, ao=.6, aos=16, aod=(6, 14)); g.add(rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, 3), bg, 5, None, CLOTH, ao=.1); r = min(w, h) * .36; g.stitch([star8(x, y, r), star8(x, y, r * .62), oval(x, y, r * 1.12, r * 1.12)], col, 7, (12, 5)); g.stitch(star8(x, y, r * .30), '#e0a531', 6, (0, 0))
def rug(g, x, y, w, h, col='#9b3340', c2='#f0d9a8', c3='#2f6b73', skew=.12):
    """ковёр в перспективе: трапеция с полосами и бахромой"""
    k = skew
    def P(u, v): s_ = 1 + k * (v - .5) * 2; return x + (u - .5) * w * s_, y + v * h
    for i in range(34): v = i / 33; xa, ya = P(0, v); xb, yb = P(1, v); g.add(tube([(xa, ya), (xa - 34, ya + 5)], 6), c2, 3, None, THREAD, ao=.25, aos=3); g.add(tube([(xb, yb), (xb + 34, yb + 5)], 6), c2, 3, None, THREAD, ao=.25, aos=3)
    def deco(c):
        for a, b, cc in ((.04, .10, c2), (.90, .96, c2), (.14, .22, c3), (.78, .86, c3)): c.drawPath(poly([P(0, a), P(1, a), P(1, b), P(0, b)]), paint(cc))
        for i in range(9): cx, cy = P((i + .5) / 9, .5); s_ = 1; q = star8(0, 0, w / 9 * .42); q.transform(mul(T(cx, cy), S(1, h / w * 2.6))); c.drawPath(q, paint(c2)); q = star8(0, 0, w / 9 * .24); q.transform(mul(T(cx, cy), S(1, h / w * 2.6))); c.drawPath(q, paint(col))
    g.add(poly([P(0, 0), P(1, 0), P(1, 1), P(0, 1)]), col, 7, None, mat('weave', 1.2, .6, 3., .5, .4), deco=deco, ao=.5, aos=8, aod=(2, 7))

# ------------------------------------------------------------ декорации
def _living(night=False):
    g = newgb(); wall(g, '#4f918c', 1010, 'star', '#82bcb0'); window(g, 60, 230, 440, 800, *((('#fff6d8', '#ffe0a0'),) if not night else (('#33508f', '#7fa3dc'),))); frame_orn(g, 640, 420, 190, 240); frame_orn(g, 905, 360, 150, 180, '#f4e4c4', '#c5544c'); skirting(g, 1012); boards(g, 1016); sofa(g, 900, 1060, 620); plant(g, -60, 1090, 1.0); rug(g, 540, 1180, 1300, 330)
    if night: 
        L = Light(key=(-.3, -.75, .5), kc=(.30, .36, .62), sky=(.15, .19, .34), gnd=(.07, .07, .13), rim=(-.8, -.5), rc=(.2, .3, .5), sheen=.7); return out(g, L, 5.5, gobo(60, 230, 440, 800, mul(T(330, 1250), Sk(-.85, 0), S(1.5, .62), T(-60, -230)), 9), .78, (.75, .95, 1.5))
    return out(g, DAY, 0, gobo(60, 230, 440, 800, mul(T(420, 1130), Sk(-.80, 0), S(1.6, .72), T(-60, -230)), 6), .74)
def living(bl=0): return plate(f'living_{VER}_{bl}', lambda: np.clip(blur(cv2.cvtColor(cv2.imread(_need(f'living_{VER}_0', _living)), cv2.COLOR_BGR2RGBA).astype(F), bl), 0, 255).astype(np.uint8) if bl else _living())
def _need(name, fn):
    p = os.path.join(CD, name + '.png')
    if not os.path.exists(p): save_plate(name, fn())
    return p
def night(): return plate(f'night_{VER}', lambda: _living(True))

def _hall():
    g = newgb(); wall(g, '#a8b56a', 1370, 'stripe', '#b9c47e'); g.add(rect(X0 - 40, 940, X0 + PW + 40, 1372, 0), '#7f8f52', 5, None, FELT, ao=.3); g.add(rect(X0 - 40, 915, X0 + PW + 40, 960, 8), '#f0dfbf', 12, None, WOOD, ao=.5); [g.stitch(rect(X0 + 40 + i * 200, 1000, X0 + 200 + i * 200, 1270, 10), '#a5b472', 6, (14, 8)) for i in range(8)]
    # дверь
    g.add(arch(720, 420, 1120, 1372), '#f0dfbf', 20, None, WOOD, ao=.6, aos=26, aod=(-6, 14)); g.add(arch(756, 470, 1084, 1372), '#8c4f2c', 22, None, mat('wood', 1.1, .6, 2.4, 0, .15, .12), ao=.5); g.stitch([arch(800, 540, 1040, 900), rect(800, 950, 1040, 1300, 14)], '#c98a4b', 9, (0, 0)); g.stitch(star8(920, 760, 74), '#e8b45a', 8, (0, 0)); g.add(oval(792, 990, 20, 20), '#e8b45a', 14, None, mat('felt', 1, .1, .4, 0, .2, .7))
    # полка с крючками: шарф, сумка
    g.add(rect(40, 560, 560, 604, 8), '#a86a38', 12, None, WOOD, ao=.6, aos=20, aod=(6, 18)); 
    for x in (110, 250, 390, 500): g.add(tube([(x, 610), (x, 650), (x + 16, 664)], 15), '#e8b45a', 7, None, mat('felt', 1, .1, .4, 0, .2, .6), ao=.5)
    g.add(curve([(84, 650), (150, 655), (170, 900), (110, 930), (66, 900)], True, .4), '#c5544c', 34, None, KNIT, aos=14); g.add(curve([(212, 655), (300, 655), (330, 980), (250, 1010), (180, 980)], True, .4), '#2f5f73', 44, None, FELT, aos=16); g.stitch(arcp(256, 690, 262, 840, 254, 985), '#5f93a5', 5, (12, 8))
    g.add(curve([(60, 556), (110, 470), (230, 470), (280, 556)], True, .35), '#d9a441', 40, None, KNIT, aos=14); g.add(rect(330, 480, 470, 558, 14), '#8e4b6a', 26, None, FELT, aos=12); g.stitch(rect(344, 494, 456, 546, 8), '#e6b7c8', 5, (12, 7))
    skirting(g, 1374); boards(g, 1378, ('#a9693a', '#9d5f33', '#b57342')); rug(g, 420, 1440, 900, 250, '#2f6b73', '#f0d9a8', '#c5544c')
    return out(g, DAY.cp(key=(.45, -.65, .6)), 3.2, gobo(0, 0, 380, 560, mul(T(180, 640), Sk(-.28, .10), S(1.15, 1.2)), 9), .76)
def hall(): return plate(f'hall_{VER}', _hall)

def _yard():
    g = newgb(); sh = skia.Paint(); sh.setShader(skia.GradientShader.MakeLinear([skia.Point(0, Y0), skia.Point(0, 1300)], [sk('#5fb2d8'), sk('#d5ecdf')])); g.add(rect(X0 - 40, Y0 - 40, X0 + PW + 40, Y0 + PH + 40, 0), sh, 4, None, mat(ta=.30, bk=2.2, hair=0), ao=0, emis='#33454a')
    for x, y, k in ((180, 330, 1.2), (640, 470, .9), (1000, 200, 1.1), (330, 60, .8)): g.add([oval(x + dx * k, y + dy * k, r * k, r * k * .8) for dx, dy, r in ((-90, 14, 60), (-20, -20, 84), (70, 0, 72), (130, 20, 46))], '#fdf6e6', 46 * k, None, mat(hair=2.), ao=.25, aos=18, aod=(4, 14))
    for pts, c in (((( -200, 1150), (60, 960), (300, 1060), (560, 900), (820, 1040), (1100, 920), (1300, 1050), (1300, 1500), (-200, 1500)), '#7fb59a'), (((-200, 1260), (120, 1130), (430, 1210), (760, 1100), (1040, 1200), (1300, 1120), (1300, 1600), (-200, 1600)), '#5f9c74')): g.add(curve(list(pts), True, .5), c, 40, None, FELT, ao=.35, aos=20, aod=(0, -10))
    for x, y, w, h, c, rf in ((60, 1180, 150, 170, '#f1dcb4', '#c5544c'), (240, 1200, 120, 130, '#e9b98c', '#8e4b3a'), (930, 1160, 170, 170, '#f1dcb4', '#d9843a')): g.add(rect(x, y, x + w, y + h, 6), c, 16, None, FELT, aos=14); g.add(curve([(x - 22, y + 8), (x + w / 2, y - 74), (x + w + 22, y + 8)], True, .15), rf, 16, None, FELT, aos=10); g.add(arch(x + w * .36, y + h * .42, x + w * .64, y + h), '#7a4a2c', 8, None, WOOD)
    g.add(rect(X0 - 40, 1335, X0 + PW + 40, Y0 + PH + 40, 0), '#7fae5a', 20, None, mat(ta=.6, bk=4, hair=2.4, ts=1.3), ao=.4, aos=20, aod=(0, -10)); r = np.random.default_rng(4)
    for i in range(46): x, y = r.uniform(X0, X0 + PW), r.uniform(1400, 2060); k = .5 + (y - 1340) / 700; [g.add(oval(x + 11 * k * math.cos(a), y + 9 * k * math.sin(a), 8 * k, 7 * k), ('#fbeed3', '#f2b6a4', '#f3c64f')[i % 3], 5, None, FELT2, ao=.2, aos=3) for a in (0, 1.26, 2.51, 3.77, 5.03)]
    return out(g, DAY.cp(sky=(.46, .52, .60)), 5.)
def yard(): return plate(f'yard_{VER}', _yard)

def _den():
    g = newgb(); wall(g, '#8a4256', 1330, 'dia', '#b06b7c', 190); window(g, -110, 330, 150, 830); frame_orn(g, 860, 520, 200, 250, '#f4e4c4', '#2f7d74')
    g.add(rect(880, 1180, 910, 1340, 8), '#a86a38', 12, None, WOOD); g.add(tube([(900, 760), (900, 1000), (900, 1330)], 18), '#e8b45a', 8, None, mat('felt', 1, .1, .4, 0, .2, .6)); g.add(oval(900, 1340, 92, 20), '#e8b45a', 10, None, mat('felt', 1, .1, .4, 0, .2, .5)); 
    g.add(curve([(830, 700), (970, 700), (1020, 860), (780, 860)], True, .16), '#ffe2a2', 26, None, CLOTH, emis='#c98a3a', ao=.4, aos=20)
    skirting(g, 1334); boards(g, 1338, ('#9a5f3a', '#8f5633', '#a66a42')); rug(g, 540, 1450, 1180, 380, '#2f6b73', '#f0d9a8', '#d9843a')
    L = DAY.cp(points=[(900, 860, 160, (.95, .62, .28), 330)], kc=(1.05, .90, .70)); return out(g, L, 5., gobo(0, 0, 380, 560, mul(T(150, 760), Sk(-.35, .12), S(1.2, 1.1)), 10), .80)
def den(): return plate(f'den_{VER}', _den)

def _plain():
    g = newgb(); wall(g, '#e2a23c', Y0 + PH + 60, 'leaf', '#f3cd84', 200); frame_orn(g, 540, 430, 300, 330, '#f4e4c4', '#2f7d74'); return out(g, DAY, 7., gobo(0, 0, 380, 560, mul(T(250, 640), Sk(-.35, .12), S(1.7, 1.6)), 14), .76)
def plain(): return plate(f'plain_{VER}', _plain)

def _ward_in():
    """внутренность шкафа: доски, одежда на вешалках сверху, полка с пледом"""
    g = newgb()
    for i in range(9): x = X0 + i * 165; g.add(rect(0, 0, PH + 80, 160, 4), shadec('#a5642f', .84 + .10 * (i % 3)), 7, mul(T(x + 160, Y0 - 40), Ro(90)), mat('wood', 1.2, .7, 2.6, 0, .1, .08), ao=.4, aos=5)
    g.add(rect(X0 - 40, 300, X0 + PW + 40, 326, 10), '#e8b45a', 12, None, mat('felt', 1, .1, .4, 0, .2, .6), ao=.6, aos=16, aod=(0, 14))
    for x, c, w, l, mt in ((60, '#5f8f78', 220, 620, FELT), (300, '#c5544c', 200, 540, FELT), (520, '#eaa928', 210, 480, KNIT), (740, '#2f5f73', 220, 600, FELT), (960, '#e9dcc0', 210, 560, CLOTH), (1150, '#8e4b6a', 200, 620, FELT)): g.stitch(arcp(x, 330, x + 14, 290, x + 4, 300), '#c9c2b4', 7, (0, 0)); g.add(curve([(x - w * .5, 420), (x - 30, 350), (x + 30, 350), (x + w * .5, 420), (x + w * .46, 350 + l), (x, 362 + l), (x - w * .46, 350 + l)], True, .32), c, 52, None, mt, ao=.6, aos=24, aod=(8, 16)); [g.stitch(arcp(x + dx, 500, x + dx * 1.2, 350 + l * .7, x + dx * 1.1, 330 + l), shadec(c, .72), 7, (0, 0), raised=.2) for dx in (-40, 30)]
    g.add(rect(X0 - 40, 1580, X0 + PW + 40, Y0 + PH + 40, 0), '#b87238', 14, None, mat('wood', 1.4, .6, 2.4, 0, .1, .1), ao=.6, aos=40, aod=(0, -24))
    L = Light(key=(0, -.35, .8), kc=(1.0, .80, .52), sky=(.34, .28, .24), gnd=(.30, .19, .11), rim=(0, -1), rc=(.5, .3, .15), points=[(505, 1150, 420, (.95, .62, .30), 520)]); return out(g, L, 6.)
def ward_in(): return plate(f'wardin_{VER}', _ward_in)

def _cork():
    g = newgb(); sh = mat(ta=.9, bk=4., hair=0, ts=.55, sheen=.2); g.add(rect(X0 - 40, Y0 - 40, X0 + PW + 40, Y0 + PH + 40, 0), '#c08a52', 4, None, sh, ao=0); r = np.random.default_rng(8)
    for i in range(900): x, y = r.uniform(X0, X0 + PW), r.uniform(Y0, Y0 + PH); g.add(oval(x, y, r.uniform(3, 9), r.uniform(2, 6), r.uniform(0, 180)), ('#8f5f30', '#d8a56a', '#a87440')[i % 3], 3, None, PLAIN, ao=0)
    return out(g, DAY, 1.2)
def cork(): return plate(f'cork_{VER}', _cork)

def ward_door(side):
    """створка резного шкафа (рисуется отдельно, складывается по ширине)"""
    def fn():
        g = GB(700, 2280, 0, Y0); g.add(rect(6, Y0 - 30, 694, Y0 + PH + 30, 4), '#8c4f2c', 16, None, mat('wood', 1.2, .6, 2.6, 0, .12, .1), ao=0)
        for y0, y1 in ((40, 760), (860, 1560)): g.add(rect(90, y0, 610, y1, 26), '#7a4224', 26, None, mat('wood', 1.2, .6, 2.6, 0, .12, .1), ao=.5, flat=-.8); g.add(rect(130, y0 + 40, 570, y1 - 40, 20), '#9a5a33', 24, None, mat('wood', 1.2, .6, 2.6, 0, .12, .1), ao=.4); cy = (y0 + y1) / 2; g.stitch([star8(350, cy, 170), star8(350, cy, 108), oval(350, cy, 188, 188)], '#e0a552', 10, (0, 0)); g.stitch(rect(156, y0 + 66, 544, y1 - 66, 14), '#e0a552', 6, (18, 10))
        g.add(oval(640 if side == 'L' else 60, 880, 28, 28), '#e8b45a', 22, None, mat('felt', 1, .1, .4, 0, .2, .8), ao=.6); return g.shade(DAY.cp(kc=(.95, .74, .50), sky=(.30, .30, .38)), bbox=False)[0]
    return plate(f'door{side}_{VER}', fn, 0, Y0)
ALL = dict(living=lambda: (living(0), living(3), living(5)), night=night, hall=hall, yard=yard, den=den, plain=plain, ward=ward_in, cork=cork, doors=lambda: (ward_door('L'), ward_door('R')))
if __name__ == '__main__':
    import time
    ims = []
    for k in (sys.argv[1:] or ALL):
        t = time.time(); r = ALL[k](); print(k, round(time.time() - t, 1), flush=True); r = r[-1] if isinstance(r, tuple) and isinstance(r[0], tuple) else r; ims.append(cv2.resize(r[0].toarray(colorType=skia.kRGBA_8888_ColorType)[..., 2::-1], (360, 570), interpolation=cv2.INTER_AREA))
    while len(ims) % 5: ims.append(np.zeros_like(ims[0]))
    cv2.imwrite('test/sets.png', np.vstack([np.hstack(ims[i:i + 5]) for i in range(0, len(ims), 5)]))
