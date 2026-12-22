# -*- coding: utf-8 -*-
"""Мир 6. Цветной мел: зимний вечер, дети смотрят мультфильм, родителям спокойно."""
from .chalk import *
SK = '#eeb48d'; WH = '#f6f1e4'
def face_mouth(C, m, w, k, col='#8f3230'):
    if k > .4: C.fill(tr(curve([(-w / 2, 0), (0, -w * .05), (w / 2, 0), (w * .28, w * .44 * k), (-w * .28, w * .44 * k)], k=.6), m), col, 1., 0, .1); 
    else: C.line([mp(m, -w / 2, 0), mp(m, 0, w * .24), mp(m, w / 2, 0)], col, 6.5, 1., False, amp=.8)
def father(C, x, y, t):
    br = 3 * math.sin(t * 2.4); c = '#3f7fa8'
    for sx in (-1, 1): sh = (x + sx * 74, y - 200 + br); h = (x + sx * 62, y - 372 + br); e = (x + sx * 168, y - 296 + br); C.shape(limb(sh, e, h, 66, 54, 40), c, .82, 60 * sx, .5)         # руки за головой
    C.shape(curve([(x - 92, y - 222 + br), (x, y - 244 + br), (x + 92, y - 222 + br), (x + 112, y - 40), (x + 116, y + 70), (x - 116, y + 70), (x - 112, y - 40)], k=.4), c, .85, 78, .5); C.line([(x, y - 226 + br), (x + 2, y - 20)], '#cfe6f2', 5); 
    m = xf(x, y - 330 + br, -5 + 2.5 * math.sin(t * 1.8)); q = lambda p: tr(p, m); C.shape(q(oval(0, 0, 80, 82)), SK, .92, 20, .35); C.fill(q(curve([(-82, 6), (-70, 40), (-34, 34), (0, 24), (34, 34), (70, 40), (82, 6), (72, 76), (0, 112), (-72, 76)], k=.55)), '#4a2f22', .95, 85, .4, ko=False); face_mouth(C, xf(*mp(m, 0, 48), -4), 48, .55 if t < 0 else .3, '#d9685c'); C.fill(q(curve([(-84, -6), (-78, -50), (0, -88), (78, -50), (84, -6), (60, -34), (0, -46), (-60, -34)], k=.5)), '#4a2f22', .95, 10, .3, ko=False); C.shape(q(curve([(-74, -44), (-66, -92), (0, -106), (66, -92), (74, -44), (0, -60)], k=.4)), WH, .9, 80, .5, '#ffd98a')
def mother(C, x, y, t):
    br = 3 * math.sin(t * 2.4 + 1); c = '#b0589a'; C.shape(curve([(x - 78, y - 216 + br), (x, y - 240 + br), (x + 78, y - 216 + br), (x + 110, y - 60), (x + 128, y + 70), (x - 128, y + 70), (x - 110, y - 60)], k=.4), c, .85, 96, .5)
    sip = ss(.9, 1.35, t) * (1 - ss(2.1, 2.5, t)); m = xf(x, y - 320 + br, 5 + 5 * sip + 2 * math.sin(t * 1.6)); q = lambda p: tr(p, m); C.shape(q(curve([(0, -100), (66, -82), (94, -10), (84, 58), (96, 118), (0, 142), (-96, 118), (-84, 58), (-94, -10), (-66, -82)], k=.5)), '#58b8a6', .88, 70, .45); C.shape(q(curve([(-4, -58), (46, -42), (62, 6), (42, 52), (-4, 66), (-50, 50), (-66, 4), (-48, -44)], k=.5)), SK, .95, 20, .25, '#d7f2ea', 4); face_mouth(C, xf(*mp(m, -4, 28), 4), 40, .3)
    cx, cy = lerp(x - 40, x - 6, sip), lerp(y - 96, y - 232, sip); cx += -8; ch = xf(cx, cy, 14 * sip)
    for sx in (-1, 1): sh = (x + sx * 72, y - 190 + br); h = (cx + sx * 34, cy + 6); e, h = ik2(sh, h, 92, 88, -sx); C.shape(limb(sh, e, h, 58, 48, 36), '#c26cad', .85, 50 * sx, .5); C.shape(oval(*h, 20, 18), SK, .95, 0, .2, w=4)
    C.shape(tr(curve([(-36, -30), (36, -30), (28, 30), (0, 38), (-28, 30)], k=.35), ch), '#ffd98a', .95, 0, .3)
    for i in range(2): u = [(cx - 12 + i * 24 + 9 * math.sin(t * 5 + j * 1.1 + i), cy - 46 - j * 17) for j in range(5)]; C.line(u, WH, 5, .5 * (1 - sip * .6), False)
def kid(C, x, y, t, girl, tb):
    b = 5 * math.sin(t * 6 + girl * 2) + 10 * abs(math.sin(t * 8.5 + girl)) * pulse(t, 1.7, 2.6, .2); y0 = y; y -= b * .6; c = '#f0b23c' if girl else '#e8694a'
    C.shape(curve([(x - 116, y0 + 4), (x - 96, y0 - 44), (x, y0 - 58), (x + 96, y0 - 44), (x + 116, y0 + 4), (x, y0 + 18)], k=.45), shadec(c, .8) if girl else '#4f6fa8', .88, 6, .45); C.shape(curve([(x - 52, y - 176), (x, y - 188), (x + 52, y - 176), (x + 66, y - 90), (x + 64, y - 34), (x - 64, y - 34), (x - 66, y - 90)], k=.4), c, .88, 84, .45)
    hr = (7 if girl else -7) + 3 * math.sin(t * 5 + girl); m = xf(x + (-8 if girl else 8), y - 244, hr); q = lambda p: tr(p, m); lk = .75 + .25 * math.sin(t * 9 + girl)
    if girl: C.shape(q(curve([(0, -84), (56, -68), (78, -8), (70, 50), (80, 92), (0, 110), (-80, 92), (-70, 50), (-78, -8), (-56, -68)], k=.5)), '#ff8fa3', .9, 75, .4); C.shape(q(curve([(0, -48), (38, -36), (52, 6), (36, 42), (0, 54), (-36, 42), (-52, 6), (-38, -36)], k=.5)), SK, .97, 20, .2, '#ffe1e4', 4); face_mouth(C, xf(*mp(m, 0, 20), hr), 36, lk)
    else: C.shape(q(oval(0, 0, 68, 67)), SK, .97, 20, .2); C.fill(q(curve([(-70, 4), (-64, -46), (-18, -72), (30, -70), (64, -42), (70, 4), (46, -24), (0, -32), (-46, -24)], k=.55)), '#5a3826', .97, 80, .3, ko=False); C.shape(q(curve([(-56, -46), (-48, -86), (0, -96), (48, -86), (56, -46), (0, -58)], k=.4)), '#7fc4e8', .9, 85, .4); face_mouth(C, xf(*mp(m, 0, 26), hr), 40, lk)
    sg = -1 if girl else 1; sh = (x + sg * 44, y - 158); e, h = ik2(sh, (tb[0] - sg * 92, tb[1] + 10), 66, 64, sg); C.shape(limb(sh, e, h, 42, 36, 30), shadec(c, 1.12), .88, 40, .4); 
    return h
def socks_cat(C, x, y, t):
    """папины ноги на пуфике: большой палец шевелится в дырке носка, котёнок его ловит"""
    C.shape(curve([(x - 118, y + 26), (x - 108, y - 26), (x, y - 40), (x + 108, y - 26), (x + 118, y + 26), (x + 96, y + 92), (x - 96, y + 92)], k=.4), '#8a5fb0', .85, 5, .5)
    for i, (dx, r) in enumerate(((-22, -24), (40, -10))):
        wg = 9 * math.sin(t * 9 + i * 1.3) * ss(.7, .9, t); m = xf(x + dx, y - 34, r + wg); q = lambda p: tr(p, m); C.shape(q(curve([(-26, 10), (-30, -70), (-22, -118), (4, -128), (26, -112), (30, -60), (26, 10)], k=.5)), '#e9e3d2', .92, 80, .35); [C.fill(q(rrect(-29, -28 - k * 30, 29, -16 - k * 30, 4)), '#e0554a', .9, 0, .3, ko=False) for k in range(2)]
        if i == 0: C.shape(q(tr(curve([(-13, 12), (-14, -14), (0, -26), (14, -14), (13, 12)], k=.6), xf(-4, -118, 14 * math.sin(t * 13) * ss(.7, .9, t)))), SK, 1., 0, .1, w=4)
    # котёнок
    pn = inv(1.05, 1.35, t); up = math.sin(pn * math.pi); kx = x - 178 + 34 * sm(pn); ky = y + 86 - 52 * up; sq = 1 + .10 * math.sin(t * 20) * pulse(t, 1.35, 1.6, .1); c = '#f3efe6'; tl = 20 * math.sin(t * 7); C.shape(ribbon([(kx - 44, ky - 20), (kx - 86, ky - 44), (kx - 84 + tl, ky - 98)], 18, 13), '#c9c4bb', .92, 40, .3, w=4); C.shape(curve([(kx - 56, ky), (kx - 52, ky - 52), (kx - 6, ky - 78 * sq), (kx + 40, ky - 52), (kx + 44, ky)], k=.6), c, .95, 70, .3, w=4)
    paw = pulse(t, 1.3, 2.9, .1) * (.5 + .5 * math.sin(t * 15)); a0 = (kx + 26, ky - 46); a1 = (kx + 74 + 10 * paw, ky - 74 - 44 * paw); C.shape(limb(a0, (kx + 60, ky - 48), a1, 22, 19, 20), c, .95, 30, .2, w=4)
    m = xf(kx + 14, ky - 100 - 6 * paw, 8 - 14 * paw); q = lambda p: tr(p, m); [C.shape(q(curve([(sx * 38, -14), (sx * 42, -58), (sx * 8, -36)], k=.2)), '#f4b8b0' if False else c, .95, 60, .2, w=4) for sx in (-1, 1)]; C.shape(q(curve([(-46, 2), (-36, -30), (0, -40), (36, -30), (46, 2), (30, 28), (0, 36), (-30, 28)], k=.55)), c, .96, 10, .2, w=4); face_mouth(C, xf(*mp(m, 6, 12), 0), 18, .5); [C.line([mp(m, sx * 24, 12 + j * 6), mp(m, sx * 60, 6 + j * 13)], '#c9c4bb', 3, .9, False) for sx in (-1, 1) for j in (0, 1)]
def scene(t, T=None):
    q = math.floor(t * 15 + 1e-6) / 15.; C = Chalk(int(q * 7.5 + 1e-6)); C.lk = 1.; C.fk = ss(.35, 1.0, q)
    # стена растушёвкой, пол
    C.fill(rrect(-40, 330, W + 40, 850, 0), '#33506e', .30, 8, .75, ko=False, soft=60); C.fill(rrect(-40, 842, W + 40, H + 40, 0), '#6d4a4a', .50, 3, .6, ko=False, soft=14); C.line([(-20, 846), (700, 842), (1300, 848), (W + 20, 843)], '#cbb9a8', 6)
    # окно с метелью
    wx, wy = 96, 372; w_ = rrect(wx, wy, wx + 330, wy + 370, 10); C.fill(w_, '#27457a', .75, 60, .45); C.c.save(); C.c.clipPath(w_, True); C.fill(oval(wx + 232, wy + 88, 50, 50), '#ffe9a8', .98, 20, .2); C.fill(oval(wx + 210, wy + 76, 46, 46), '#27457a', 1., 20, .1); 
    for i, (dx, s) in enumerate(((60, 1.), (150, .75), (285, .9))): [C.fill(poly([(wx + dx - (62 - k * 13) * s, wy + 330 - k * 52 * s), (wx + dx, wy + 236 - k * 62 * s), (wx + dx + (62 - k * 13) * s, wy + 330 - k * 52 * s)]), '#5f9a8a', .8, 20, .4) for k in range(3)]
    C.fill(curve([(wx - 20, wy + 330), (wx + 100, wy + 312), (wx + 230, wy + 334), (wx + 350, wy + 312), (wx + 350, wy + 400), (wx - 20, wy + 400)]), WH, .92, 5, .3)
    for i in range(30): C.c.drawCircle(wx + (rnd(i, 1) * 360 + 26 * math.sin(q * 1.7 + i) - 30 * q) % 350 - 10, wy + (rnd(i, 2) * 390 + (70 + 50 * rnd(i, 3)) * q) % 385 - 8, 2.8 + 3 * rnd(i, 4), paint(WH, .95))
    C.c.restore(); C.edge(w_, WH, 9); C.line([(wx + 165, wy), (wx + 165, wy + 370)], WH, 7); C.line([(wx, wy + 175), (wx + 330, wy + 175)], WH, 7); C.line([(wx - 26, wy + 378), (wx + 356, wy + 378)], WH, 12)
    # торшер
    lx, ly = 1700, 420; C.fill(poly([(lx - 70, ly + 40), (lx + 70, ly + 40), (lx + 260, 900), (lx - 330, 900)]), '#ffcf70', .26, 78, .6, ko=False, soft=26); C.line([(lx, ly + 40), (lx + 3, 900)], '#d9b48a', 10); C.shape(oval(lx, 905, 66, 15), '#b98a5a', .8, 0, .4); C.shape(poly([(lx - 52, ly - 88), (lx + 52, ly - 88), (lx + 96, ly + 44), (lx - 96, ly + 44)]), '#ffb84d', .95, 82, .4, '#ffe9b0', 6); C.glow(lx, ly + 40, 560, '#ffb050', .5 * C.fk + .05); C.glow(1097, 830, 420, '#ffc070', .30 * C.fk)
    # полка с книгами и цветком
    C.line([(1470, 372), (1580, 372)], '#d9b48a', 1, .01)
    # ковёр, диван
    C.shape(oval(1040, 985, 640, 86), '#a8455a', .70, 4, .5, '#ffd98a', 6); C.edge(oval(1040, 983, 560, 64), '#ffd98a', 5, .6, False)
    C.shape(curve([(560, 800), (548, 560), (610, 490), (1040, 470), (1470, 490), (1532, 560), (1520, 800)], k=.45), '#d9805a', .82, 88, .5); C.line([(1040, 482), (1040, 700)], '#f7c9a4', 5, .7)
    father(C, 835, 828, q); mother(C, 1258, 828, q)
    C.shape(curve([(548, 902), (556, 742), (640, 716), (1040, 726), (1440, 716), (1524, 742), (1532, 902), (1040, 912)], k=.4), '#5e8fc9', .86, 12, .45)       # плед на коленях
    C.c.save(); bl = curve([(548, 902), (556, 742), (640, 716), (1040, 726), (1440, 716), (1524, 742), (1532, 902), (1040, 912)], k=.4); C.c.clipPath(bl, True); [C.line([(x, 700), (x + 10, 920)], '#f2d79a', 11, .62, False) for x in range(590, 1540, 104)]; [C.line([(540, y), (1040, y + 8), (1540, y)], '#f2d79a', 11, .62, False) for y in (772, 846)]; C.c.restore()
    for sx, x in ((-1, 540), (1, 1540)): C.shape(curve([(x - 56, 902), (x - 64, 690), (x, 640), (x + 64, 690), (x + 56, 902)], k=.5), '#c96f4c', .86, 80, .5)
    socks_cat(C, 690, 925, q)
    tb = (1097, 868 + 4 * math.sin(q * 5)); h1 = kid(C, 960, 1010, q, 0, tb); h2 = kid(C, 1235, 1014, q, 1, tb)
    C.glow(tb[0], tb[1] - 70, 250, '#ffdc9a', (.26 + .04 * math.sin(q * 5)) * C.fk); m = xf(*tb, 1.5 * math.sin(q * 4)); C.shape(tr(rrect(-100, -58, 100, 66, 14), m), '#c9d3df', .95, 40, .4, '#ffffff', 5); C.fill(tr(poly([(-34, 14), (40, -26), (6, 34), (0, 14)]), m), '#f0573d', .9, 30, .2)
    for h in (h1, h2): C.shape(oval(*h, 16, 17), SK, 1., 0, .1, w=4)
    # надпись
    f = font('ShantellX.ttf', 172); w = twidth('Без харама', f); x = (W - w) / 2
    for i, (ch, p, gx, gw) in enumerate(glyphs('Без харама', f, x, 196)):
        k = inv(.42 + i * .045, .62 + i * .045, q)
        if k > 0: C.c.save(); C.c.clipRect(skia.Rect(gx - 10, 0, gx - 10 + (gw + 24) * k, 330)); o = C.fk; C.fk = 1; C.fill(p, '#ffe27a', .98, -35, .35); C.edge(p, '#fff6cf', 3.5, .8, False); C.fk = o; C.c.restore()
    C.line([(x + 6, 238), (x + w * .5, 228), (x + w - 4, 240)], '#7fe0b0', 11, prog=ss(.95, 1.25, q))
    f = font('ShantellX.ttf', 96); w = twidth('Родителям спокойно', f); x = (W - w) / 2
    for i, (ch, p, gx, gw) in enumerate(glyphs('Родителям спокойно', f, x, 338)):
        k = inv(1.98 + i * .028, 2.1 + i * .028, q)
        if k > 0: o = C.fk; C.fk = 1; C.fill(p, WH, .98 * k, -35, .2); C.fk = o
    return C
def frame(t, T=None): return scene(t, T).out()
