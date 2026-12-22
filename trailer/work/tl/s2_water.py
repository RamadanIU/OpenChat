# -*- coding: utf-8 -*-
"""Мир 2. Акварель: весенняя улица, внуки забирают у бабушки сумки. «…где бабушке помогают донести сумки»"""
from .water import *
from .type import *
PW = 2700
SK = '#f0b48c'
@functools.lru_cache(None)
def street():
    f = os.path.join('cache', 'street.npy')
    if os.path.exists(f): return np.load(f)
    A = Water(PW, H); r = np.random.default_rng(4); nr_ = lambda s_, n: np.clip(r.normal(0, 1, n), -1.7, 1.7) * s_; L = lambda q, k=.5: curve(q, k=k)
    A.wash(rrect(-60, -60, PW + 60, 800, 0), '#8ec5e6', .62, edge=0, var=1.5, col2='#fbe3c4'); 
    for x, y, s in ((300, 180, 1.1), (900, 120, .9), (1560, 210, 1.2), (2250, 140, 1.)): A.lift([oval(x + a * s, y + b * s, rr * s, rr * .62 * s) for a, b, rr in ((-120, 14, 70), (-30, -16, 96), (80, 0, 84), (160, 22, 50))], .85, 16); A.wash([oval(x + a * s, y + 40 * s, 90 * s, 18 * s) for a in (-60, 60)], '#9fb4d8', .35, soft=18, ko=False)
    A.wash(L([(-60, 640), (200, 500), (520, 560), (820, 450), (1180, 560), (1560, 470), (1980, 560), (2360, 480), (PW + 60, 560), (PW + 60, 820), (-60, 820)]), '#8fb3cf', .55, col2='#c7dcc0', edge=.4); A.wash(L([(-60, 700), (340, 620), (760, 680), (1240, 600), (1800, 680), (2300, 620), (PW + 60, 680), (PW + 60, 840), (-60, 840)]), '#8fc29a', .6, edge=.4)
    hs = [(60, 250, 330, '#f3a88f', '#c4563f'), (330, 230, 410, '#f6d28a', '#a8573c'), (590, 210, 300, '#a9cfe0', '#8a4a55'), (1010, 270, 390, '#f4c3c4', '#b4503f'), (1300, 220, 320, '#fbe6b2', '#7f5a78'), (1720, 250, 420, '#b7dcc3', '#b4533e'), (1990, 230, 330, '#f6c59a', '#8d4a4a'), (2240, 270, 380, '#c3c6e8', '#b9603f'), (2520, 240, 340, '#f6b3a0', '#8a5a6a')]
    for i, (x, w, h, c, rc) in enumerate(hs):
        b = 800; A.wash(poly([(x, b), (x + 4, b - h), (x + w, b - h + 5), (x + w - 3, b)]), c, .80, col2=shadec(c, .90), var=.7); A.wash(poly([(x + w * .72, b), (x + w * .74, b - h), (x + w, b - h + 5), (x + w - 3, b)]), '#b08aa8', .28, ko=False, edge=.2)
        A.wash(L([(x - 22, b - h + 6), (x + w * .10, b - h - 76), (x + w * .9, b - h - 84), (x + w + 22, b - h + 8), (x + w * .5, b - h + 14)], .3), rc, .78, col2=shadec(rc, 1.25), var=.8)
        nr = 2 if h > 370 else 1; n = 3
        for rw in range(nr):
            for k in range(n): wx = x + w * (k + .5) / n; wy = b - h + 58 + rw * 130; A.wash(join([rrect(wx - 17, wy, wx + 17, wy + 56, 2), oval(wx, wy, 17, 18)]), '#6f93b8', .62, gap=4, col2='#d9e6ea'); A.wash([rrect(wx - 34, wy - 2, wx - 21, wy + 56, 2), rrect(wx + 21, wy - 2, wx + 34, wy + 56, 2)], ['#4f9a8a', '#c4563f', '#5d7fb8'][i % 3], .75, gap=1); A.dabs([(wx + a, wy + 68 + 5 * math.sin(a)) for a in range(-28, 32, 9)], ['#e8557a', '#f08a3c', '#b85fc0'][(i + k) % 3], 8, .8, i * 9 + k)
        dx = x + w * (.34 if i % 2 else .62); A.wash(join([rrect(dx - 30, b - 118, dx + 30, b, 2), oval(dx, b - 116, 30, 28)]), ['#7a4f3a', '#3f7c84', '#8a4a5a'][i % 3], .80, gap=4, col2='#c08a5c')
    # мостовая
    A.wash(poly([(-60, 796), (PW + 60, 796), (PW + 60, H + 60), (-60, H + 60)]), '#d9c3b4', .62, col2='#b79fb2', var=1.0, gap=3)
    for i in range(210): z = r.random() ** .7; y = 812 + 250 * z; x = r.uniform(0, PW); s = 14 + 34 * z; A.wash(oval(x, y, s * 1.5, s * .42), ['#a98f9c', '#c9a48f', '#9aa0b8'][i % 3], .30, ko=False, edge=.9, var=.4)
    A.wash(rrect(-60, 786, PW + 60, 812, 2), '#a58ea6', .5, gap=2)
    # цветущие деревья
    for x, s, c, c2 in ((835, 1.0, '#f49ab4', '#e0607f'), (1560, 1.12, '#f7b7c6', '#e8708e'), (2445, .95, '#f3a0b8', '#dd5f86'), (-20, 1.0, '#f7b7c6', '#e8708e')):
        A.wash(join(ribbon([(x, 830), (x + 8, 690), (x - 6, 560), (x + 14, 430)], 46 * s, 14)), '#7d5a58', .85, gap=2); [A.wash(join(ribbon(q, 18, 6)), '#7d5a58', .85, gap=1) for q in ([(x, 600), (x - 70, 500), (x - 130, 430)], [(x + 6, 570), (x + 80, 470), (x + 140, 410)])]
        P0 = [(x + a * s, 400 + b * s) for a, b in zip(nr_(105, 26), nr_(72, 26))]; A.wash([oval(a, b, r.uniform(38, 74), r.uniform(30, 58)) for a, b in P0], c, .52, ko=True, gap=0, var=1.3, edge=.5); A.dabs([(x + a * s, 400 + b * s) for a, b in zip(nr_(125, 120), nr_(86, 120))], c, 15, .5, 7, edge=.5); A.dabs([(x + a * s, 410 + b * s) for a, b in zip(nr_(120, 90), nr_(80, 90))], c2, 9, .7, 8); A.dabs([(x + a, 830 + b) for a, b in zip(r.normal(0, 120, 60), r.uniform(-8, 60, 60))], c, 7, .6, 9)
    D = wobble(A.D, 5., 34, 3, PW, H); os.makedirs('cache', exist_ok=True); np.save(f + '.%d.npy' % os.getpid(), D.astype(np.float32)); os.replace(f + '.%d.npy' % os.getpid(), f); return D
import os
def legs(A, x, y, ph, L_, w, col, shoe, off, st=.55, sk_=False, lift_=.30):
    for s in (math.pi, 0): a = L_ * st * math.cos(ph + s); up = L_ * lift_ * max(0, math.sin(ph + s)); f = (x + a, y - up - 8); k, e = ik2((x, y - L_), f, L_ * .52, L_ * .52, -1); A.wash(limb((x, y - L_), k, e, w, w * .8, w * .62), shadec(col, .86 if s else 1), .85, off=off); A.wash(tr(curve([(-w * .4, -w * .36), (-w * .42, w * .28), (w * .9, w * .28), (w * .86, 0), (w * .3, -w * .38)]), xf(e[0], e[1] + 2, 18 * math.sin(ph + s))), shoe, .9, off=off)
def smile(A, m, w, k, off, col='#a2433a'):
    if k > .35: A.wash(tr(curve([(-w * .5, 0), (0, -w * .06), (w * .5, 0), (w * .28, w * .42 * k + 4), (-w * .28, w * .42 * k + 4)], k=.6), m), col, 1., gap=0, off=off, edge=.3)
    else: A.wash(tr(join(ribbon([(-w * .5, 0), (0, w * .20), (w * .5, -w * .02)], w * .10, w * .10, w * .2)), m), col, 1., gap=0, off=off, edge=.2)
def bag(A, x, y, s, rot, off, big=True, c='#d98a3c', stuff=True):
    m = xf(x, y, rot, s); f = lambda p: tr(p, m)
    if stuff:
        if big: A.wash(f(join(ribbon([(-40, -80), (-58, -170), (-66, -236)], 30, 26))), '#e9c07a', .8, off=off); [A.wash(f(join(ribbon([(28 + i * 9, -70), (34 + i * 16, -150), (30 + i * 30, -232)], 18, 9))), ['#6fae5a', '#4f9a4f', '#8cc46a'][i], .85, off=off) for i in range(3)]; A.wash(f(oval(-6, -92, 30, 28)), '#f0503c', .9, off=off); A.wash(f(oval(44, -86, 26, 25)), '#f7b733', .9, off=off)
        else: [A.wash(f(join(ribbon([(-10 + i * 12, -60), (-14 + i * 20, -110), (-22 + i * 36, -150)], 13, 8))), ['#6fae5a', '#4f9a4f', '#8cc46a'][i], .85, off=off) for i in range(3)]
    A.wash(f(curve([(-88, -86), (0, -78), (88, -86), (82, 20), (64, 66), (-64, 66), (-82, 20)], k=.35)), c, .85, off=off, col2=shadec(c, .82)); [A.wash(f(join(ribbon([(-78, -40 + i * 34), (0, -33 + i * 34), (78, -40 + i * 34)], 7, 7))), '#fff0cf' if False else '#a8432e', .55, ko=False, off=off, edge=.2) for i in range(3)]
def handle(A, a, b, h, off, c='#8a4a2c', w=9): A.wash(join(ribbon([a, ((a[0] + b[0]) / 2 + (a[0] - b[0]) * .24, h), ((a[0] + b[0]) / 2 - (a[0] - b[0]) * .24, h), b], w, w)), c, .9, off=off)
def granny(A, x, y, ph, bent, t, hb, hs, mth):
    """бабушка: наклон bent 0..1, кисти в hb (большая сумка) и hs (малая)"""
    o = (x, y); lean = 20 * bent + 2 * math.sin(ph * 2); m = xf(x, y - 60, lean); f = lambda p: tr(p, m); P = lambda a, b: mp(m, a, b); c = '#6d5ba8'
    for s in (0, math.pi): a = 46 * math.cos(ph + s); A.wash(tr(curve([(-20, -16), (-20, 10), (34, 10), (30, -4), (10, -18)]), xf(x + a, y - 4 - 16 * max(0, math.sin(ph + s)))), '#5a4038', .9, off=o)
    sw = 12 * math.sin(ph); A.wash([f(curve([(-62, -330), (10, -350), (66, -318), (82, -190), (100 + sw, -40), (108 + sw, 32), (10, 46), (-104 + sw, 32), (-96 + sw * .5, -60), (-84, -200)], k=.45))], c, .85, off=o, col2='#8f7cc6'); A.dabs([P(-60 + (i * 37) % 130, -290 + i * 21) for i in range(15)], '#fbe0a0', 7, .01, 3, off=o); A.wash([f(oval(-56 + (i * 41) % 122, -286 + i * 20, 7, 7)) for i in range(15)], '#4b3a86', .55, ko=False, off=o, edge=.2)
    A.wash(f(curve([(-104 + sw, 14), (10, 28), (108 + sw, 14), (110 + sw, 36), (10, 50), (-106 + sw, 36)], k=.4)), '#f2b84b', .85, off=o)
    s1 = P(34, -290); e, h = ik2(s1, hs, 104, 104, -1); A.wash(limb(s1, e, h, 56, 46, 36), shadec(c, .9), .85, off=o); A.wash(oval(*h, 20, 19), SK, .85, off=o)
    hd = P(10, -398); g = xf(hd[0], hd[1], lean * .5 - 3); q = lambda p: tr(p, g); A.wash(q(curve([(-6, -92), (56, -76), (88, -16), (76, 44), (96, 104), (20, 132), (-72, 118), (-88, 40), (-94, -20), (-62, -76)], k=.5)), '#e9738a', .85, off=o, col2='#c94f74'); A.wash(q(curve([(20, -58), (62, -42), (78, 2), (62, 48), (22, 66), (-20, 44), (-30, 0), (-16, -44)], k=.5)), SK, .72, off=o, gap=3); A.wash(q(join(ribbon([(-60, 78), (10, 98), (78, 74)], 16, 14))), '#a83a62', .5, ko=False, off=o); g2 = xf(*mp(g, 40, 26), lean * .5 + 4); smile(A, g2, 36, mth, o)
    s0 = P(-30, -292); e, h = ik2(s0, hb, 108, 106, 1 if bent > .5 else -1); A.wash(limb(s0, e, h, 60, 50, 38), shadec(c, 1.12), .85, off=o); A.wash(oval(*h, 21, 20), SK, .85, off=o)
def lad(A, x, y, ph, run, hold, t):
    o = (x, y); lean = 12 * run * (1 - hold) - 13 * hold + 3 * math.sin(ph * 2) * hold; legs(A, x, y, ph, 128, 44, '#5b6f9c', '#b5543a', o, .60 if hold < .5 else .42); m = xf(x, y - 112, lean); f = lambda p: tr(p, m); P = lambda a, b: mp(m, a, b)
    A.wash(f(curve([(-52, -138), (0, -152), (52, -138), (60, -40), (64, 26), (0, 34), (-64, 26), (-62, -40)], k=.4)), '#3fa48c', .85, off=o, col2='#2f8a86'); A.wash(f(rrect(-6, -146, 6, 26, 3)), '#f7e2a6', .7, off=o, gap=0)
    hd = P(6, -212); g = xf(*hd, lean * .3 + (-10 * hold) + 3 * math.sin(t * 9)); q = lambda p: tr(p, g)
    A.wash(q(oval(0, 0, 62, 60)), SK, .72, off=o); A.wash(q(curve([(-66, 6), (-66, -40), (-20, -66), (40, -58), (62, -28), (30, -30), (-6, -34), (-30, -14), (-40, 18), (-54, 26)], k=.6)), '#4a342e', .9, off=o, gap=1); A.wash(q(curve([(-52, -44), (-46, -88), (4, -98), (52, -80), (56, -42), (2, -58)], k=.4)), '#e4572e', .85, off=o); A.wash(q(join(ribbon([(-52, -48), (2, -62), (56, -46)], 13, 13))), '#f7d070', .85, off=o, gap=0); g2 = xf(*mp(g, 26, 22), 0); smile(A, g2, 34, .8, o)
    return m
def lad_arms(A, m, b, off, x, y):
    for s, c in ((-1, '#2f8a86'), (1, '#46ae96')): s0 = mp(m, s * 40, -124); e, h = ik2(s0, b, 74, 74, -1 if s < 0 else 1); A.wash(limb(s0, e, h, 42, 36, 30), c, .85, off=off); A.wash(oval(*h, 17, 16), SK, .85, off=off)
def sis(A, x, y, ph, up, t, hb):
    """маленькая сестрёнка несёт сумку на голове"""
    o = (x, y); bob = 7 * abs(math.sin(ph)); y -= bob; [A.wash(tr(curve([(-15, -12), (-15, 9), (26, 9), (22, -4), (6, -13)]), xf(x + 24 * math.cos(ph + s), y + bob - 4 - 12 * max(0, math.sin(ph + s)))), '#8a5a3a', .9, off=o) for s in (0, math.pi)]
    A.wash(curve([(x - 30, y - 146), (x + 30, y - 146), (x + 50, y - 60), (x + 62, y - 8), (x, y + 2), (x - 62, y - 8), (x - 50, y - 60)], k=.4), '#f0a33c', .85, off=o, col2='#ea7f3a'); g = xf(x + 4, y - 184, 3 * math.sin(ph)); q = lambda p: tr(p, g); A.wash(q(curve([(-4, -64), (44, -48), (58, 0), (52, 40), (60, 66), (0, 78), (-58, 66), (-54, 34), (-62, -6), (-44, -50)], k=.5)), '#58a6d6', .85, off=o, col2='#3b82c0'); A.wash(q(curve([(10, -38), (40, -26), (48, 6), (34, 34), (8, 42), (-20, 28), (-26, 0), (-14, -28)], k=.5)), SK, .72, off=o); g2 = xf(*mp(g, 16, 16), 0); smile(A, g2, 26, .7, o)
    for s in (-1, 1): s0 = (x + s * 28, y - 134); tg = (hb[0] + s * 44, hb[1] + 28) if up > .5 else (x + s * 60 + 20, y - 100 - 50 * up); e, h = ik2(s0, tg, 72, 74, s); A.wash(limb(s0, e, h, 27, 23, 19), '#f0a33c', .85, off=o); A.wash(oval(*h, 12, 12), SK, .85, off=o)
def lettering(A, t):
    f = font('Pacifico.ttf', 208); x = 120; cs = ['#e4506e', '#ee7a3e', '#e9a92e', '#53a95a', '#3a9cb0', '#4b78c8', '#7c5bc0', '#c2509a']
    for i, (ch, p, gx, gw) in enumerate(glyphs('Помогают', f, x, 262)):
        k = inv(1.95 + i * .055, 2.35 + i * .055, t)
        if k > 0: A.wash(tr(p, xf(0, 0)), cs[i % 8], .95 * sm(k), soft=(1 - k) * 16 if k < .97 else 0, edge=.8, gap=5, off=(gx, 0), var=.9, col2=cs[(i + 1) % 8], vert=False)
def scene(t, T=None):
    q = math.floor(t * 15 + 1e-6) / 15.; cam = 60 + 150 * t; x0 = int(cam); D = street()[:, x0:x0 + W].copy(); A = Water(od=D); gx = 1010 + 40 * q; gy = 985; take = ss(1.72, 2.10, q); bent = 1 - ss(1.95, 2.35, q); ph = q * 6.2
    run = 1 - ss(1.5, 1.75, q); bx = lerp(-260, gx - 236, 1 - (1 - inv(.55, 1.72, q)) ** 1.6) - 40 * take; by = 1000
    # большая сумка: у бабушки -> у внука
    carry = np.array([bx + 86, by - 200 - 8 * abs(math.sin(q * 9))]); atg = np.array([gx - 118 + 5 * math.sin(ph), gy - 128 + 4 * math.sin(ph * 2)]); bb = lerp(atg, carry, take) + np.array([0, -60 * math.sin(math.pi * take)]); br = 3 * math.sin(ph) * (1 - take) + 7 * math.sin(q * 8) * take
    # малая сумка: у бабушки -> сестрёнке на голову
    t2 = ss(2.05, 2.45, q); sx = lerp(W + 180, gx + 330, 1 - (1 - inv(1.25, 2.15, q)) ** 1.7); sy = 1010; ats = np.array([gx + 150, gy - 170 + 4 * math.sin(ph)]); ah = np.array([sx + 6, sy - 290 - 7 * abs(math.sin(q * 11))]); bs = lerp(ats, ah, t2) + np.array([0, -70 * math.sin(math.pi * t2)])
    # лепестки
    pp = [((rnd(i, 1) * 2300 - 120 * q * (1 + rnd(i, 2)) - 40 * math.sin(q * 3 + i)) % 2200 - 140, (rnd(i, 3) * 1100 + 190 * q * (.6 + rnd(i, 4))) % 1150 - 40) for i in range(26)]; A.wash([oval(a, b, 10 + 6 * rnd(i, 5), 6, q * 200 + i * 40) for i, (a, b) in enumerate(pp)], '#ee7d9c', .72, off=(q * 50, 0))
    # тени на мостовой
    for x, y, w in ((gx, gy + 14, 150), (bx + 20, by + 14, 120), (sx, sy + 10, 80)): A.wash(oval(x - 26, y, w, 17), '#6a5a92', .42, soft=5, ko=False)
    fr = q * 11 if run > .05 else q * 8.4
    if take < .5: bag(A, *bb, 1.0, br, tuple(bb)); 
    granny(A, gx, gy, ph, bent, q, tuple(lerp(atg + [0, -128], np.array([gx + 30, gy - 262 + 5 * math.sin(q * 9)]), ss(1.95, 2.25, q))), tuple(lerp(ats + [0, -88], np.array([gx + 178, gy - 330 + 8 * math.sin(q * 8)]), ss(2.42, 2.7, q))) if t2 >= .5 else (float(bs[0]), float(bs[1]) - 88), .2 if bent > .5 else .85)
    if take < .5: handle(A, (bb[0] - 50, bb[1] - 74), (bb[0] + 50, bb[1] - 74), bb[1] - 150, tuple(bb))
    if t2 < .5: bag(A, *bs, .62, -br, tuple(bs), False, '#4f9ab0'); handle(A, (bs[0] - 30, bs[1] - 46), (bs[0] + 30, bs[1] - 46), bs[1] - 96, tuple(bs), w=7)
    m = lad(A, bx, by, fr, run, take, q)
    if take >= .5: bag(A, *bb, 1.0, br, tuple(bb)); lad_arms(A, m, (bb[0] + 6, bb[1] + 26), (bx, by), bx, by)
    else: lad_arms(A, m, tuple(lerp(np.array(mp(m, 70 + 30 * math.sin(fr), -70)), np.array([bb[0], bb[1] - 100]), ss(1.4, 1.72, q))), (bx, by), bx, by)
    if q > 1.2: sis(A, sx, sy, q * 11, t2, q, bs)
    if t2 >= .5: bag(A, *bs, .62, 6 * math.sin(q * 11), tuple(bs), False, '#4f9ab0')
    lettering(A, q); D = wobble(A.D, 3.4, 22, int(q * 7.5) % 3) * border(); return D
def frame(t, T=None): return develop(scene(t, T))
