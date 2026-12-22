# -*- coding: utf-8 -*-
"""Мир 1. Тушь и перо: мальчик несётся по холму за бумажным самолётиком. «Что сегодня посмотрит ваш ребёнок?»"""
from .ink import *
from .type import *
def cloud(I, x, y, s, sd, bo):
    B = [(-150, 10, 70), (-80, -40, 92), (20, -64, 112), (120, -22, 88), (190, 20, 60)]; base = join([oval(x + a * s, y + b * s, r * s, r * s * .92) for a, b, r in B] + [rrect(x - 200 * s, y + 6 * s, x + 236 * s, y + 74 * s, 34 * s)]); I.shape(base, .90, 3, .16, 4.2)
    for a, b, r in B[1:4]: I.stroke([(x + (a - r * .5) * s, y + (b + r * .30) * s), (x + (a - r * .1) * s, y + (b + r * .62) * s), (x + (a + r * .45) * s, y + (b + r * .38) * s)], 4 * s); I.stroke([(x + (a - r * .2) * s, y + (b + r * .1) * s), (x + (a + r * .12) * s, y + (b + r * .30) * s), (x + (a + r * .5) * s, y + (b + r * .02) * s)], 3 * s)
def house(I, x, y, w, h, r, ang=2, ch=True):
    I.shape(poly([(x, y), (x, y - h), (x + w, y - h), (x + w, y)]), .86, ang, .10, 3); I.shape(poly([(x + w, y), (x + w, y - h), (x + w * 1.34, y - h * .92), (x + w * 1.34, y)]), .52, 4, .05, 3); 
    I.shape(poly([(x - 10, y - h), (x + w * .16, y - h - r), (x + w * 1.18, y - h - r), (x + w + 8, y - h)]), .50, 5, .12, 3.4); I.shape(poly([(x + w + 8, y - h), (x + w * 1.18, y - h - r), (x + w * 1.38, y - h * .92)]), .34, 1, 0, 3)
    if ch: I.shape(rrect(x + w * .66, y - h - r - 26, x + w * .66 + 17, y - h - r * .55, 1), .6, 5, .1, 2.6)
    n = 3 if w > 105 else 1; I.shape(rrect(x + w * .5 - 11, y - h * .36, x + w * .5 + 11, y, 3), .3, 5, .1, 2.6)      # дверь и окна с переплётом: одно или три, чтобы дом не был похож на лицо
    for i in range(n): xx = x + w * (i + .5) / n; yy = y - h * .74; I.shape(rrect(xx - 11, yy, xx + 11, yy + 25, 2), .70, 5, .1, 2.6); I.stroke([(xx, yy), (xx, yy + 25)], 2.6, smooth=False, taper=(0, 0)); I.stroke([(xx - 11, yy + 12), (xx + 11, yy + 12)], 2.6, smooth=False, taper=(0, 0))
def tree(I, x, y, s, sw, ang=0, tone=.62):
    I.shape([limb((x, y), (x + 6 * s, y - 90 * s), (x + sw * .5, y - 190 * s), 34 * s, 22 * s, 16 * s)], .45, 5, .2, 3.6)
    for a, b, r in ((-86, -200, 72), (84, -206, 76), (0, -300, 88), (-52, -262, 78), (56, -270, 78), (6, -214, 84)): cx, cy = x + a * s + sw * (.6 + (-b) / 500), y + b * s; I.shape(curve([(cx + math.cos(g) * r * s * (1 + .10 * math.sin(g * 5 + a)), cy + math.sin(g) * r * s * .92 * (1 + .10 * math.sin(g * 5 + a))) for g in [k / 14 * 6.283 for k in range(14)]]), tone, ang, .34, 3.8)
def boy(I, x, y, ph, air, t, sc=1., look=0.):
    """бегущий мальчик. (x, y) — точка земли под тазом; ph — фаза бега; air 0..1 — в прыжке"""
    f = lambda a, b: (x + a * sc, y + b * sc); bob = -14 * abs(math.sin(ph)) * (1 - air); lean = lerp(13, 4, air); hip = np.array([0, -196 + bob]); cs, sn = math.cos(math.radians(lean)), math.sin(math.radians(lean)); up = lambda a, b: (hip[0] + a * cs - b * sn, hip[1] + a * sn + b * cs)
    def foot(p):
        s_, c_ = math.sin(p), math.cos(p); run = (118 * c_, -6 - 92 * max(0, s_) - (34 * max(0, s_) * (c_ < 0)))
        return run
    def leg(p, far, jump):
        a = foot(p); tg = (lerp(a[0], jump[0], air), lerp(a[1], jump[1], air)); h = (hip[0] + (8 if far else -4), hip[1] + 8); k, e = ik2(h, tg, 102, 106, -1); I.shape(limb(f(*h), f(*k), f(*e), 62 * sc, 48 * sc, 38 * sc), .62 if not far else .42, 1, .22, 4.2 * sc); g = math.atan2(e[1] - k[1], e[0] - k[0]) - math.pi / 2; m = xf(*f(*e), math.degrees(g) + (-14 if not far else 10)); I.shape(tr(curve([(-22 * sc, -24 * sc), (-24 * sc, 14 * sc), (20 * sc, 18 * sc), (62 * sc, 14 * sc), (52 * sc, -6 * sc), (20 * sc, -26 * sc)], k=.55), m), .16, 5, .1, 4 * sc)
    def arm(p, far, jump, tone):
        s0 = up(10 if far else -10, -148); tg = (s0[0] + 84 * math.cos(p) + 14, s0[1] + 104 - 22 * math.cos(p)); tg = tuple(lerp(np.array(tg), np.array(jump), max(air, look if far else 0))); e, h = ik2(s0, tg, 84, 84, -1 if air < .4 else 1); I.shape(limb(f(*s0), f(*e), f(*h), 52 * sc, 42 * sc, 34 * sc), tone, 0, .16, 4.2 * sc); I.shape(oval(*f(*(np.array(h) + (np.array(h) - np.array(e)) * .16)), 20 * sc, 18 * sc), .97, 0, .06, 3.8 * sc)
    fl = 10 * math.sin(t * 21)
    arm(ph + math.pi, True, (232, -446 + 8 * math.sin(t * 9)), .74); leg(ph + math.pi, True, (128, -96)); 
    # рубаха с развевающимся подолом
    leg(ph, False, (-142, -58))
    I.shape(curve([f(*up(-46, -168)), f(*up(0, -180)), f(*up(46, -166)), f(*up(58, -90)), f(*up(60, 2)), f(*up(52, 26)), f(*up(-8, 34)), f(*up(-66 - 14 * air, 30 + fl)), f(*up(-84 - 20 * air, 4 + fl * 1.2)), f(*up(-62, -40)), f(*up(-56, -96))], k=.5), .93, 0, .20, 4.8 * sc)
    for i in range(2): I.stroke([f(*up(-10 + i * 26, -30)), f(*up(-22 + i * 26, 6)), f(*up(-36 + i * 28, 28 + fl * .4))], 4 * sc, taper=(.6, .15))
    # жилет — почти чёрный, ради силуэта
    I.shape(curve([f(*up(-50, -170)), f(*up(-14, -180)), f(*up(-6, -96)), f(*up(-12, -26)), f(*up(-70, -22)), f(*up(-62, -96))], k=.5), .10, 1, .10, 4.4 * sc); I.shape(curve([f(*up(26, -178)), f(*up(50, -166)), f(*up(60, -92)), f(*up(62, -30)), f(*up(40, -30)), f(*up(34, -100))], k=.5), .14, 1, .08, 4.4 * sc)
    # голова
    hx_, hy = up(16, -238); hr = lerp(2, -16, max(air, look)) + 3 * math.sin(ph * 2); m = xf(*f(hx_, hy), hr, sc); g = lambda p: tr(p, m)
    I.shape(g(curve([(-62, -8), (-48, -56), (2, -70), (50, -52), (64, -6), (56, 38), (24, 64), (-18, 62), (-52, 38)])), .99, 0, .10, 4.6 * sc)
    mo = lerp(.55, 1., max(air, look)); I.shape(g(curve([(16, 24), (34, 25), (52, 18), (48, 28 + 18 * mo), (32, 34 + 20 * mo), (19, 30 + 9 * mo)], k=.6)), .02, 5, 0, 3.6 * sc)
    I.shape(g(curve([(-64, 6), (-70, -40), (-40, -72), (10, -78), (54, -60), (62, -34), (30, -44), (-8, -40), (-26, -22), (-30, 10), (-44, 30)], k=.6)), .06, 1, .06, 4 * sc)
    I.shape(g(curve([(-54, -56), (-50, -98), (0, -114), (46, -100), (54, -58), (0, -72)], k=.4)), .55, 4, .22, 4.4 * sc); [I.stroke([mp(m, -40 + i * 20, -64 - 7 * math.sin(i)), mp(m, -32 + i * 20, -84), mp(m, -24 + i * 20, -66 - 7 * math.sin(i + 1))], 4 * sc) for i in range(4)]
    arm(ph, False, (196, -400 + 10 * math.sin(t * 8 + 1)), .80)
def lettering(I, t):
    f1, f2 = font('CaveatB.ttf', 176), font('CaveatB.ttf', 206); x1 = 92 + twidth('Что ', f1) + 14; x2 = 92 + twidth('ваш ', f2) + 14; ws = [('Что', f1, 92, 176, .06), ('сегодня', f1, x1, 176, .28), ('посмотрит', f1, 92, 322, .68), ('ваш', f2, 92, 520, 1.20), ('ребёнок?', f2, x2, 520, 1.38)]
    for s_, f, x, y, t0 in ws:
        k = inv(t0, t0 + .26, t)
        if k <= 0: continue
        w = twidth(s_, f); gl = glyphs(s_, f, x, y); I.lc.save()
        if k < 1: I.lc.clipRect(skia.Rect(x - 20, y - 230, x - 20 + (w + 50) * k, y + 90))
        [I.lc.drawPath(p, paint('#f6eedd', 1, w=20)) for ch, p, gx, gw in gl]
        for i, (ch, p, gx, gw) in enumerate(gl): j = xf(1.1 * n1(i * 3.1, I.b), 1.1 * n1(i * 2.3, I.b + 9)); I.lc.drawPath(tr(p, j), paint('#17151f')); I.lc.drawPath(tr(p, j), paint('#17151f', 1, w=3.2))
        I.lc.restore()
def scene(t, T=None):
    q = math.floor(t * 15 + 1e-6) / 15.; I = Ink(int(q * 7.5 + 1e-6)); cam = 980 * q; air = pulse(q, 1.36, 1.86, .16); jy = -300 * math.sin(math.pi * inv(1.24, 2.10, q)) if 1.24 < q < 2.10 else 0; cy = jy * .42      # камера чуть поднимается за прыжком
    # небо
    I.layer(0, cam * .05, 0); sx, sy = 1640, 210 - cy * .1
    for i in range(26): a = i / 26 * 6.283 + .1 * q; r0 = 128 + 16 * (i % 2); I.stroke([(sx + math.cos(a) * r0, sy + math.sin(a) * r0), (sx + math.cos(a) * (r0 + 70 + 50 * (i % 2)), sy + math.sin(a) * (r0 + 70 + 50 * (i % 2)))], 6.5, smooth=False, taper=(.1, .8))
    I.shape(oval(sx, sy, 104, 104), .99, 0, .05, 5)
    for x, y, s_, sd in ((1230, 420, 1.0, 1), (2120, 250, .9, 2), (420, 470, .8, 3), (2900, 380, 1.1, 4)): cloud(I, x - cam * .10, y - cy * .12, s_, sd, 0)
    for i in range(5): x = 1750 - cam * .55 + i * 320; y = 120 + 90 * math.sin(i * 2.1); I.stroke([(x, y), (x + 120, y - 14), (x + 230, y + 8), (x + 262, y + 40), (x + 232, y + 56), (x + 212, y + 34)], 5, taper=(.5, .15))
    # дальние горы и городок
    I.layer(1, cam * .16, 0); bx = -cam * .16; by = 740 - cy * .3
    I.shape(poly([(bx - 100, 900)] + [(bx + x, by - 60 - h) for x, h in ((-100, 60), (180, 170), (330, 110), (560, 250), (760, 130), (960, 200), (1200, 90), (1480, 230), (1700, 120), (1950, 210), (2300, 80), (2700, 160))] + [(bx + 2700, 900)]), .78, 1, .10, 3.4)
    I.layer(2, cam * .3, 0); bx = -cam * .30; by = 800 - cy * .38
    I.shape(rrect(bx + 1010, by - 330, bx + 1042, by, 2), .84, 5, .16, 3.2); I.shape(rrect(bx + 1000, by - 268, bx + 1052, by - 254, 2), .6, 3, .1, 3); I.shape(poly([(bx + 1006, by - 330), (bx + 1026, by - 408), (bx + 1046, by - 330)]), .30, 5, .1, 3.2)
    I.shape(join([oval(bx + 1130, by - 170, 70, 74), rrect(bx + 1060, by - 168, bx + 1200, by, 2)]), .80, 2, .18, 3.4); I.shape(curve([(bx + 1054, by - 164), (bx + 1070, by - 236), (bx + 1130, by - 270), (bx + 1190, by - 236), (bx + 1206, by - 164)], k=.6), .42, 0, .24, 3.6)
    for x, w, h, r, a in ((300, 110, 90, 54, 2), (440, 92, 120, 46, 2), (590, 130, 84, 58, 2), (780, 96, 128, 50, 2), (900, 84, 86, 46, 2), (1260, 120, 100, 56, 2), (1430, 100, 134, 50, 2), (1590, 136, 92, 60, 2), (1800, 100, 120, 48, 2), (1960, 120, 88, 56, 2), (2140, 100, 116, 52, 2), (2300, 130, 90, 56, 2)): house(I, bx + x, by + 6, w, h, r, a)
    # ближний холм с деревьями
    I.layer(3, cam * .55, 0); bx = -cam * .55; by = 850 - cy * .6; I.shape(curve([(bx - 200, 1200)] + [(bx + x, by - 30 + 34 * math.sin(x * .006)) for x in range(-200, 3400, 200)] + [(bx + 3400, 1200)], k=.5), .80, 6, .06, 4)
    for x, s_, a in ((160, .8, 0), (1180, .95, 0), (1920, .72, 0), (2560, 1.0, 0)): tree(I, bx + x, by + 10, s_, 22 * math.sin(q * 3 + x) + 26, a)
    # передний холм
    I.layer(4, cam, 0); bx = -cam; gy = 985 - cy; hill = lambda x: gy - 62 * math.exp(-((x - 1500) / 330.) ** 2) + 16 * math.sin(x * .005); I.shape(poly([(-20, 1200)] + [(x, hill(x + cam)) for x in range(-20, W + 60, 40)] + [(W + 40, 1200)]), .84, 7, .0, 5)
    I.tone(poly([(-20, 1200)] + [(x, hill(x + cam) + 74 + 12 * math.sin((x + cam) * .02)) for x in range(-20, W + 60, 40)] + [(W + 40, 1200)]), .62)
    for i in range(int(cam // 23) - 2, int((cam + W) // 23) + 3):
        x = i * 23 - cam + rnd(i, 1, -9, 9); y = hill(x + cam) + 4; h = rnd(i, 2, 22, 64); b = 16 + 10 * math.sin(q * 9 + i) + rnd(i, 3, 0, 14); I.stroke([(x, y), (x + b * .3, y - h * .6), (x + b * 1.5, y - h)], rnd(i, 4, 4, 7.5), taper=(0, .75))
        if i % 3 == 0: yy = y + rnd(i, 6, 40, 110); I.stroke([(x, yy), (x + 8, yy - 22), (x + 22, yy - 36)], 5, taper=(0, .7)); I.stroke([(x + 4, yy), (x + 2, yy - 20), (x - 4, yy - 32)], 4, taper=(0, .7))
        if i % 11 == 0: [I.shape(oval(x + b * 1.4 + 9 * math.cos(g), y - h - 10 + 9 * math.sin(g), 7, 7), .99, 0, 0, 2.6) for g in [k * 1.2566 for k in range(5)]]
    # мальчик
    px = 1215 + 70 * math.sin(q * 1.6); py = hill(px + cam) + 4 + (jy - cy if False else 0) + jy * .8; ph = -q * 14.2 + .9
    I.tone(oval(px + 10, hill(px + cam) + 16, 150 * (1 + jy / 700), 16), .30, blur_=9); 
    for i in range(7): x = (rnd(i, 21) * 2600 - cam * 1.9 * (1 + .3 * rnd(i, 22))) % 2700 - 380; y = 250 + 560 * rnd(i, 23); I.stroke([(x, y), (x + 260 + 160 * rnd(i, 24), y - 10)], 4.6, .8, smooth=False, taper=(.7, .3))
    for i in range(11): x = (rnd(i, 31) * 2300 - cam * (1.25 + .5 * rnd(i, 32))) % 2300 - 180; y = 180 + 700 * rnd(i, 33) + 40 * math.sin(q * 4 + i); m = xf(x, y, q * 260 * (1 if i % 2 else -1) + i * 50, .8 + .9 * rnd(i, 34)); I.shape(tr(curve([(-22, 0), (-4, -12), (24, 0), (-2, 11)], k=.8), m), .55, 0, .3, 3.2); I.stroke([mp(m, -30, 2), mp(m, 0, 0), mp(m, 20, 0)], 2.6)
    boy(I, px, py, -ph, air, q, 1.34, ss(.7, 1.2, q) * .8)
    # пыль из-под ног, скоростные штрихи, листья
    if jy == 0: [I.stroke([(px - 170 - 60 * (k + (q * 7) % 1), hill(px - 200 + cam) - 8 - 22 * k * ((q * 7) % 1)), (px - 210 - 60 * (k + (q * 7) % 1), hill(px - 200 + cam) - 26 - 26 * k), (px - 180 - 60 * (k + (q * 7) % 1), hill(px - 200 + cam) - 40 - 20 * k)], 5) for k in range(3)]
    # крупный передний план — смазанная трава
    I.layer(5, cam * 1.8, 0)
    for i in range(int(cam * 1.9 // 210) - 1, int((cam * 1.9 + W) // 210) + 2): x = i * 210 - cam * 1.9 + rnd(i, 41, -90, 90); [] if rnd(i, 42) < .5 else [I.stroke([(x + j * 26, H + 20), (x + j * 26 + 24, H - 70 - 26 * (j % 3)), (x + j * 26 + 96 + 20 * j, H - 120 - 46 * ((j * 2) % 3) + cy * -.5)], 17 - 2 * j, taper=(0, .8)) for j in range(4)]
    lettering(I, q); return I
def frame(t, T=None): return scene(t, T).out()
