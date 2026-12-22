# -*- coding: utf-8 -*-
"""Мир 5. Вышивка: дети поливают росток, и вырастает дерево историй. «Много добрых, поучительных мультфильмов»"""
from .stitch import *
from .type import *
SKIN = '#eab188'
BR = [  # ветви: точки, толщина, момент роста
 ([(1330, 880), (1322, 760), (1336, 640), (1318, 520)], 46, 0.), ([(1328, 700), (1230, 610), (1130, 540), (1010, 500)], 24, .30), ([(1332, 670), (1440, 580), (1540, 520), (1660, 492)], 24, .34),
 ([(1322, 560), (1240, 450), (1160, 390), (1110, 330)], 20, .46), ([(1326, 560), (1420, 440), (1500, 380), (1560, 318)], 20, .50), ([(1318, 520), (1330, 400), (1318, 290), (1334, 210)], 22, .52)]
PATCH = [(1090, 330, 74, 'house', .60), (1330, 196, 80, 'sun', .70), (1570, 322, 74, 'fish', .66), (968, 486, 72, 'cup', .52), (1706, 478, 72, 'bird', .56), (1240, 440, 62, 'heart', .78), (1440, 430, 64, 'moon', .84)]
PC = ['#3d8fc4', '#5b4a9e', '#1f9a8a', '#e2574c', '#f0a52c', '#f7efe0', '#2a3f73']
def emblem(S, x, y, r, kind, k, m):
    a = lambda pts, col, g, kk=.5: S.satin(curve([(x + p[0] * r * k, y + p[1] * r * k) for p in pts], k=kk), col, g, h=2, m=m, rim=False, tex=.7)
    if kind == 'house': a([(-.45, .0), (.45, .0), (.45, .52), (-.45, .52)], '#fff1d2', 90, .12); a([(-.62, .04), (0, -.52), (.62, .04)], '#e2574c', 0, .1); a([(-.12, .2), (.12, .2), (.12, .52), (-.12, .52)], '#8a5533', 0, .1)
    elif kind == 'sun': a([(.34 * math.cos(q * .5236), .34 * math.sin(q * .5236)) for q in range(12)], '#ffc83a', 40); [a([(.44 * math.cos(q) - .07 * math.sin(q), .44 * math.sin(q) + .07 * math.cos(q)), (.74 * math.cos(q), .74 * math.sin(q)), (.44 * math.cos(q) + .07 * math.sin(q), .44 * math.sin(q) - .07 * math.cos(q))], '#ffb02e', math.degrees(q), .1) for q in [i * math.pi / 4 for i in range(8)]]
    elif kind == 'fish': a([(-.5, 0), (-.1, -.32), (.38, -.12), (.5, .04), (.36, .18), (-.1, .34)], '#ffb347', 90); a([(-.42, 0), (-.74, -.28), (-.66, 0), (-.74, .28)], '#ff8a4c', 0, .2)
    elif kind == 'cup': a([(-.42, -.3), (.34, -.3), (.26, .4), (-.32, .4)], '#fff1d2', 0, .25); S.rope([(x + r * .34 * k, y - r * .16 * k), (x + r * .62 * k, y - r * .02 * k), (x + r * .30 * k, y + r * .24 * k)], '#fff1d2', 8 * k)
    elif kind == 'bird': a([(-.46, .1), (-.1, -.24), (.3, -.26), (.46, -.04), (.16, .32), (-.2, .3)], '#fff1d2', 20); a([(-.42, .1), (-.76, -.12), (-.72, .24)], '#ffd28a', 0, .2); a([(-.12, -.06), (.2, .0), (-.08, .24), (-.36, .16)], '#7cc3e8', 60); a([(.42, -.12), (.68, -.02), (.42, .06)], '#e2574c', 0, .1)
    elif kind == 'heart': a([(0, .52), (-.52, .02), (-.44, -.36), (-.12, -.38), (0, -.16), (.12, -.38), (.44, -.36), (.52, .02)], '#e2574c', 35, .55)
    elif kind == 'moon': a([(.2, -.56), (-.32, -.42), (-.54, .04), (-.28, .46), (.24, .54), (-.06, .22), (-.14, -.12), (-.02, -.4)], '#ffd98a', 15, .6); a([(.36 + .17 * math.cos(q * .628 - 1.57) * (1 if q % 2 == 0 else .42), -.1 + .17 * math.sin(q * .628 - 1.57) * (1 if q % 2 == 0 else .42)) for q in range(10)], '#ffffff', 90, .05)
def patch(S, x, y, r, kind, col, k, t):
    if k <= .02: return
    r2 = r * k; sw = 2.5 * math.sin(t * 2.2 + x); m = (x, y); x += sw; S.rope([(x, y - r2 - 26), (x + 1, y - r2)], '#8a5533', 6)
    S.satin(oval(x, y, r2, r2), col, 18, h=8, m=m, tex=.9); emblem(S, x, y, r2, kind, 1., m); n = 30
    for i in range(n):                        # обмётка края
        a = i / n * 2 * math.pi; cx, cy = x + math.cos(a) * r2, y + math.sin(a) * r2; g = math.degrees(a) + 14; mt = xf(cx, cy, g); kk = S.sheen(g); S.c.drawPath(tr(oval(0, 0, 11 * k, r2 * .112), mt), paint(shadec('#ffe9bf' if col != '#f7efe0' else '#e2574c', kk * .86))); S.c.drawPath(tr(oval(-1, -r2 * .02, 8 * k, r2 * .05), mt), paint('#ffffff', .30))
def girl(S, x, y, t, joy):
    hop = abs(math.sin(t * 7)) * 26 * joy; y -= hop; m = (x, y); c = '#3c62b0'
    [S.satin(tr(curve([(-22, 8), (-20, -12), (12, -12), (26, 8)], k=.4), xf(x + sx * 26 - 4, y + 2)), '#8a4b2f', 0, h=3, m=m) for sx in (-1, 1)]
    S.satin(curve([(x - 40, y - 214), (x + 40, y - 214), (x + 78, y - 60), (x + 92, y - 6), (x, y + 6), (x - 92, y - 6), (x - 78, y - 60)], k=.4), c, 84, h=5, m=m, col2='#5b86d6'); S.satin(curve([(x - 92, y - 24), (x, y - 12), (x + 92, y - 24), (x + 92, y - 4), (x, y + 8), (x - 92, y - 4)], k=.4), '#ffd98a', 90, h=2, m=m, rim=False)
    # лейка в руках -> руки вверх
    pour = 1 - joy; hx_, hy = x + 112, y - 150 + 8 * math.sin(t * 5)
    if pour > .02:
        g = 24 * ss(.1, .4, t); mt = xf(hx_ + 40, hy + 10, g, 1.)
        if pour > .5: S.satin(tr(poly([(-40, -34), (40, -34), (46, 40), (-46, 40)]), mt), '#e2574c', 0 + g, h=6, m=m); S.satin(tr(poly([(40, 10), (110, -40), (116, -30), (46, 34)]), mt), '#c9473d', g - 36, h=4, m=m); S.satin(tr(poly([(100, -56), (128, -30), (118, -20), (92, -44)]), mt), '#ffd98a', g + 45, h=3, m=m); S.rope([mp(mt, -36, -30), mp(mt, -30, -76), mp(mt, 30, -76), mp(mt, 34, -30)], '#ffd98a', 8)
    for sx in (-1, 1):
        sh = (x + sx * 38, y - 196); up = (x + sx * 96, y - 318 + 10 * math.sin(t * 14 + sx)); dn = (hx_ - (6 if sx > 0 else 26), hy - (14 if sx > 0 else -26)); tg = tuple(lerp(np.array(dn), np.array(up), joy)); e, h = ik2(sh, tg, 74, 72, -1 if joy > .5 else 1); S.satin(limb(sh, e, h, 38, 34, 28), shadec(c, 1.12), math.degrees(math.atan2(h[1] - sh[1], h[0] - sh[0])) + 90, h=4, m=m); S.satin(oval(*h, 17, 16), SKIN, 30, h=3, m=m)
    head(S, x + 4, y - 266, True, '#f08a5d', 6 - 14 * joy, joy, m)
def boy(S, x, y, t, joy):
    hop = abs(math.sin(t * 7 + 1.1)) * 34 * joy; y -= hop; m = (x, y); kneel = 0
    for sx in (-1, 1): S.satin(limb((x + sx * 24, y - 96), (x + sx * 28, y - 50), (x + sx * 28, y - 6), 46, 42, 36), '#6b4a8f', 90, h=4, m=m); S.satin(tr(curve([(-22, 10), (-20, -12), (12, -12), (26, 10)], k=.4), xf(x + sx * 28 - 4, y + 2)), '#c9473d', 0, h=3, m=m)
    S.satin(curve([(x - 44, y - 206), (x + 44, y - 206), (x + 62, y - 80), (x, y - 72), (x - 62, y - 80)], k=.35), '#49a35a', 86, h=5, m=m, col2='#6cc07a'); S.dash([(x, y - 200), (x, y - 84)], '#fff1d2', 5, 14, 10)
    dig = 1 - joy; a = 12 * math.sin(t * 10) * dig
    if dig > .5: hx0, hy0 = x - 96, y - 150 + a; S.rope([(hx0 + 26, hy0 - 70), (hx0 - 34, hy0 + 110)], '#a06a3a', 13); S.satin(tr(curve([(-24, -30), (24, -30), (22, 24), (0, 48), (-22, 24)], k=.4), xf(hx0 - 46, hy0 + 140, 18)), '#9fb0bd', 18, h=4, m=m)
    for sx in (-1, 1):
        sh = (x + sx * 42, y - 188); up = (x + sx * 98, y - 306 + 10 * math.sin(t * 13 + sx)); dn = (x - 96 + (4 if sx > 0 else 14), y - 150 + a + (26 if sx > 0 else -30)); tg = tuple(lerp(np.array(dn), np.array(up), joy)); e, h = ik2(sh, tg, 74, 72, -1 if (sx > 0) == (joy > .5) else 1); S.satin(limb(sh, e, h, 38, 34, 28), '#57b368', math.degrees(math.atan2(h[1] - sh[1], h[0] - sh[0])) + 90, h=4, m=m); S.satin(oval(*h, 17, 16), SKIN, 30, h=3, m=m)
    head(S, x - 4, y - 256, False, '#ffd23f', -6 + 12 * joy, joy, m)
def head(S, x, y, g_, c, rot, joy, m):
    mt = xf(x, y, rot); f = lambda p: tr(p, mt)
    if g_: S.satin(f(curve([(-8, -80), (48, -66), (74, -10), (66, 50), (72, 84), (0, 100), (-74, 84), (-66, 50), (-74, -10), (-54, -66)])), c, 78 + rot, h=6, m=m); S.satin(f(curve([(0, -48), (38, -34), (50, 6), (34, 44), (0, 56), (-34, 44), (-50, 6), (-38, -34)])), SKIN, 8 + rot, h=0, m=m, plain=True); S.satin(f(curve([(-70, 58), (0, 74), (70, 58), (74, 86), (0, 104), (-76, 86)])), shadec(c, .92), 14 + rot, h=3, m=m)
    else: S.satin(f(oval(-58, 6, 13, 17)), SKIN, 0, h=3, m=m); S.satin(f(oval(58, 6, 13, 17)), SKIN, 0, h=3, m=m); S.satin(f(oval(0, 0, 60, 60)), SKIN, 8 + rot, h=5, m=m, plain=True); S.satin(f(curve([(-62, 0), (-58, -40), (-20, -66), (24, -66), (58, -40), (62, 0), (40, -22), (0, -30), (-40, -22)])), '#3b2418', 80 + rot, h=3, m=m); S.satin(f(curve([(-50, -44), (-44, -84), (0, -94), (44, -84), (50, -44), (0, -54)], k=.4)), c, 88 + rot, h=4, m=m); S.satin(f(curve([(-54, -40), (0, -52), (54, -40), (54, -54), (0, -66), (-54, -54)], k=.4)), '#c9473d', 0 + rot, h=2, m=m, rim=False)
    if joy > .3: S.satin(f(oval(0, 26, 15, 6 + 9 * joy)), '#8a2c2a', 90 + rot, h=0, m=m, rim=False)
    else: S.rope([mp(mt, -16, 24), mp(mt, 0, 32), mp(mt, 16, 24)], '#8a2c2a', 6, h=0)
@functools.lru_cache(None)
def ground():
    S = Stitch(linen()[20:20 + H, 20:20 + W])
    # солнце и облака контуром, холмы полосами глади
    for i in range(3): S.dash([(760 + 110 * math.cos(a) * (.5 + .28 * i), 150 + 110 * math.sin(a) * (.5 + .28 * i)) for a in [j / 24 * 2 * math.pi for j in range(25)]], ['#f0a52c', '#f4b94e', '#f7cf80'][i], 9, 26, 15, raw=False)
    hs = [('#a8cf8e', 838, 40, 0), ('#86bd74', 880, 34, 1.7), ('#67a85e', 930, 28, 3.1), ('#4d9150', 985, 22, 4.4), ('#3b7d49', 1040, 16, .6)]
    for i, (c, y, a, ph) in enumerate(hs): S.satin(curve([(-40, H + 60)] + [(x, y - 34 * math.exp(-((x - 1330) / 420) ** 2) + a * math.sin(x * .0042 + ph)) for x in range(-40, W + 80, 120)] + [(W + 40, H + 60)], k=.5), c, 76 - i * 9, h=5, seed=i, tex=1.15)
    for i in range(46): x = rnd(i, 1, 10, W - 10); y = rnd(i, 2, 930, 1060); S.leaf(x, y, 34, 15, -100 + rnd(i, 3, -26, 30), ['#2f6b3f', '#7cc36b', '#58a45a'][i % 3], 1, h=2)
    for i in range(15):
        x = rnd(i, 4, 60, W - 60); y = rnd(i, 5, 945, 1050)
        if 1080 < x < 1580 and y < 985: continue
        c = ['#f08a5d', '#f7efe0', '#e2574c', '#ffd23f', '#b58be0'][i % 5]; [S.leaf(x, y, 17, 12, a, c, 1, h=2) for a in range(0, 360, 60)]; S.knot(x, y, 5, '#ffd23f' if c != '#ffd23f' else '#e2574c')
    return S.fr.copy()
LV = None
def leaves():
    global LV
    if LV is None:
        LV = []; r = np.random.default_rng(11)
        for bi, (pts, w, t0) in enumerate(BR):
            if bi == 0: continue
            q = spline(pts, 10); n = len(q)
            for j in range(4, n, 1):
                for sd in (-1, 0, 1): x, y = q[j]; a = math.degrees(math.atan2(q[j][1] - q[j - 1][1], q[j][0] - q[j - 1][0])); LV.append((x + r.uniform(-14, 14), y + r.uniform(-14, 14), r.uniform(56, 92), r.uniform(24, 36), a + sd * r.uniform(35, 95), ['#4d9f57', '#6fb75f', '#2f8353', '#93c65e', '#3f9468'][r.integers(5)], t0 + .10 + .32 * j / n + r.uniform(0, .10)))
        LV.sort(key=lambda a: a[6])
    return LV
def lettering(S, t):
    """вышитая надпись: гладь ложится слева направо"""
    rows = [('Много', 'Lobster.ttf', 218, 78, 330, '#d9443a', .55), ('добрых', 'Lobster.ttf', 172, 82, 500, '#e58a1f', 1.10), ('мультфильмов', 'Lobster.ttf', 108, 86, 626, '#2467a8', 2.14)]
    for tx, fn, sz, x, y, col, t0 in rows:
        f = font(fn, sz)
        for i, (ch, p, gx, gw) in enumerate(glyphs(tx, f, x, y)):
            k = inv(t0 + i * .042, t0 + .30 + i * .042, t)
            if k > 0: S.satin(p, col, 62, grow=sm(k), gdir=0, h=5, m=(x, y), tex=.86, seed=i)
    f = font('Lobster.ttf', 74); 
    for i, (ch, p, gx, gw) in enumerate(glyphs('для детей мусульман', f, 90, 730)):
        k = inv(2.95 + i * .028, 3.05 + i * .028, t)
        if k > 0: S.satin(p, '#1f7d5a', 62, grow=sm(k), gdir=0, h=3, m=(90, 730), tex=.62, seed=i, rim=False)
def scene(t, T=None):
    q = math.floor(t * 15 + 1e-6) / 15.; S = Stitch(np.zeros((H, W, 3), F)); z = 1.0 + .02 * ss(0, 4.4, t); S.c.save(); cm = xf(W / 2, H / 2, 0, z); cm.preTranslate(-W / 2, -H / 2); S.c.concat(cm); S.c.drawImage(to_img(ground()), 0, 0, skia.SamplingOptions(skia.CubicResampler.Mitchell()))
    g = inv(.62, 2.7, q); joy = ss(1.55, 1.85, q)
    # росток
    sp = back(inv(.42, .66, q)) * (1 - ss(.08, .2, g)); 
    if sp > .02: S.rope([(1330, 880), (1328, 880 - 70 * sp)], '#5aa04f', 9); S.leaf(1328, 880 - 66 * sp, 62, 30, -148, '#6fb75f', sp); S.leaf(1328, 880 - 66 * sp, 66, 32, -34, '#8fd06a', sp)
    # вода из лейки
    if .22 < q < 1.6:
        for i in range(5): S.dash([(1236 + 2 * i, 700 + i * 5), (1262 + i * 6, 744), (1286 + i * 13, 870 + (i % 2) * 8)], '#4f9ed8', 6, 17, 13, ph=-q * 330 - i * 11, a=ss(.22, .32, q) * (1 - ss(1.45, 1.6, q)))
    # дерево растёт
    for bi, (pts, w, t0) in enumerate(BR):
        k = ss(t0 * .9, t0 * .9 + .30, g)
        if k <= .01: continue
        n = 5 if bi == 0 else 3
        for j in range(n): o = (j - (n - 1) / 2) * w / n * 1.05; fl = 1 if bi == 0 else .4; S.rope([(p[0] + o * (1 + (.7 * (1 - i / 3) if bi == 0 else -i * .22)), p[1] + abs(o) * .06 * (bi > 0) + (o * .9 if bi else 0) * (1 - i / 3.4)) for i, p in enumerate(pts)], ['#8a5a34', '#a06c40', '#7a4c2b', '#95643a', '#6f4427'][j], w / n * 1.45, upto=k)
    for i, (x, y, L_, w, a, c, t0) in enumerate(leaves()):
        k = back(inv(t0, t0 + .10, g), 2.)
        if k > .02: S.leaf(x, y, L_, w, a + 3 * math.sin(q * 2.6 + x * .01), c, k, m=(x, y), seed=i % 3)
    for (x, y, r, kind, t0), c in zip(PATCH, PC): patch(S, x, y, r, kind, c, max(0, back(inv(t0 + .04, t0 + .17, g), 2.6)), q)
    girl(S, 1066, 915, q, joy); boy(S, 1626, 932, q, joy); lettering(S, q); S.c.restore(); return S
def frame(t, T=None): return scene(t, T).out()
