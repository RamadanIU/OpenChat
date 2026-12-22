# -*- coding: utf-8 -*-
"""Мир 4. Бумажный театр: «про разбитую чашку честно говорят: „Это я!“»"""
from .paper import *
from .type import *
from . import plane
SKIN = '#f3c19a'
def head_boy(P, x, y, rot, mouth_, sc=1.):
    m = xf(x, y, rot, sc); T = (rot, x, y); f = lambda p: tr(p, m)
    P.piece(f(oval(-70, 6, 15, 20)), SKIN, 3, m=T); P.piece(f(oval(0, 0, 72, 70)), SKIN, 6, m=T); P.piece(f(oval(68, 8, 15, 20)), SKIN, 3, m=T)
    P.piece(f(curve([(-76, 2), (-74, -44), (-40, -78), (6, -86), (52, -72), (76, -36), (76, 0), (60, -24), (30, -38), (2, -30), (-26, -40), (-56, -26)])), '#3b2418', 5, m=T)
    P.piece(f(skia.Path().addRRect(skia.RRect.MakeRectXY(skia.Rect(-58, -112, 58, -58), 22, 18))), '#2c6e8f', 5, pat='zig', pc='#ffd98a', pa=.8, ps=.42, m=T); P.piece(f(rrect(-64, -76, 64, -56, 8)), '#ffd98a', 3, m=T)
    if mouth_ > .2: P.piece(f(oval(4, 34, 19, 5 + 16 * mouth_)), '#7a2320', 0, m=T, edge=0); P.c.save(); P.c.clipPath(f(oval(4, 34, 19, 5 + 16 * mouth_)), True); P.piece(f(oval(4, 44 + 10 * mouth_, 14, 9)), '#e9746a', 0, m=T, edge=0); P.c.restore()
    else: P.c.drawPath(f(curve([(-16, 36), (4, 42 + 10 * mouth_), (24, 34)], False)), paint('#7a2320', w=5.5 * sc))
def head_mum(P, x, y, rot, mouth_, c='#f2b63c', sc=1.):
    m = xf(x, y, rot, sc); T = (rot, x, y); f = lambda p: tr(p, m)
    P.piece(f(curve([(-8, -98), (56, -84), (92, -28), (90, 44), (104, 118), (30, 146), (-50, 142), (-104, 112), (-88, 40), (-92, -30), (-62, -82)])), c, 7, pat='leaf', pc='#fff2c8', pa=.42, ps=.6, m=T)
    P.piece(f(curve([(-6, -58), (44, -44), (62, 4), (48, 50), (0, 72), (-48, 52), (-64, 6), (-50, -42)])), SKIN, 0, m=T, edge=.7); P.c.save(); hp = f(curve([(-6, -58), (44, -44), (62, 4), (48, 50), (0, 72), (-48, 52), (-64, 6), (-50, -42)])); P.c.clipPath(hp, True); P.c.drawPath(hp, paint('#2a1626', .34, w=16, blur_=7)); P.c.restore()
    P.piece(f(curve([(-92, 70), (-40, 96), (30, 92), (92, 62), (104, 118), (34, 150), (-52, 146), (-108, 114)])), shadec(c, .93), 5, pat='leaf', pc='#fff2c8', pa=.42, ps=.6, m=T)
    if mouth_ > .2: P.piece(f(oval(-4, 34, 17, 4 + 13 * mouth_)), '#7a2320', 0, m=T, edge=0)
    else: P.c.drawPath(f(curve([(-24, 32 - 6 * mouth_), (-4, 38 + 30 * mouth_), (16, 32 - 6 * mouth_)], False)), paint('#7a2320', w=5.5 * sc))
def cup_piece(P, m, i, T=(0, 0, 0), h=5):
    S = [curve([(-46, -40), (40, -44), (30, 6), (4, -8), (-14, 14), (-40, 4)]), poly([(-30, -20), (24, -30), (10, 26), (-22, 18)]), poly([(-22, -16), (20, -20), (30, 14), (-8, 22)]), poly([(-14, -18), (18, -6), (6, 18), (-18, 10)])]
    P.piece(tr(S[i % 4], m), '#2f7fc1', h, pat='hstripe', pc='#ffffff', pa=.9, ps=.5, m=T, sh=.3)
def cat(P, x, y, guilt, flop, t, hat=True):
    """толстый серый кот: на голове половина чашки"""
    c = '#8a93a3'; d = '#5c6577'; base = xf(x, y, 0); r = 0
    if flop: base = xf(x - 70 * flop, y - 6 * flop, 84 * flop); r = 84 * flop
    f = lambda p: tr(p, base); T = (r, x, y); sh = 3 * math.sin(t * 38) * guilt; tl = 16 * math.sin(t * 5)
    P.piece(f(join(ribbon([(70, -26), (124, -34), (150, -86 + tl), (128, -128 + tl)], 30, 20))), d, 5, m=T)
    P.piece(f(curve([(-70, 0), (-78, -60), (-52, -122), (0, -138), (54, -120), (88, -56), (84, 0)])), c, 7, m=T)
    for k in range(3): P.piece(f(curve([(88 - k * 3, -40 - k * 26), (52 - k * 4, -48 - k * 25), (86 - k * 6, -56 - k * 25)])), d, 1.5, m=T, edge=.5)
    P.piece(f(curve([(-38, -6), (-44, -56), (-6, -92), (28, -56), (26, -6)])), '#e9e4dc', 2, m=T)
    for sx in (-1, 1): P.piece(f(oval(-6 + sx * 34, -8, 26, 14)), c, 4, m=T)
    hx_, hy = -10 + sh, -156 + 16 * guilt; hm = mcp(base); hm.preTranslate(hx_, hy); hm.preRotate(-12 * guilt + 10 * math.sin(t * 7) * (1 - guilt) * .4); g = lambda p: tr(p, hm)
    for sx in (-1, 1): P.piece(g(curve([(sx * 66, -14), (sx * (66 + 10 * guilt), -84 + 34 * guilt), (sx * 18, -50)], k=.18)), d, 4, m=T)
    P.piece(g(curve([(-76, 4), (-62, -44), (0, -60), (62, -44), (76, 4), (54, 44), (0, 56), (-54, 44)])), c, 6, m=T); P.piece(g(curve([(-36, 22), (0, 10), (36, 22), (28, 46), (0, 53), (-28, 46)])), '#e9e4dc', 1.5, m=T, edge=.6)
    k = (.8 - guilt); P.c.drawPath(g(curve([(-14, 34 - 5 * k), (0, 34 + 5 * k), (14, 34 - 5 * k)], False)), paint('#5b2a2a', w=5))
    for sx in (-1, 1): [P.c.drawPath(g(poly([(sx * 40, 26 + j * 8), (sx * 92, 18 + j * 15)], False)), paint('#f6f2ea', .95, w=2.6)) for j in (0, 1)]
    if hat: hh = mcp(hm); hh.preTranslate(6, -62 + 4 * math.sin(t * 9)); hh.preRotate(192 + 5 * math.sin(t * 6)); hh.preScale(1.02, 1.02); P.piece(tr(curve([(-52, -30), (52, -30), (40, 28), (16, 16), (-6, 34), (-36, 20)], k=.25), hh), '#2f7fc1', 5, pat='hstripe', pc='#ffffff', pa=.9, ps=.5, m=(r + 192, x, y)); P.piece(tr(_ring(), hh), '#2f7fc1', 4, m=T)
@functools.lru_cache(None)
def _ring(): return skia.Op(oval(66, -6, 26, 24), oval(66, -6, 14, 12), skia.PathOp.kDifference_PathOp)
@functools.lru_cache(None)
def room():
    P = Paper('#f7d9a8'); c = P.c
    P.piece(rrect(-40, -40, W + 40, 860, 0), '#f5c98b', 0, pat='leaf', pc='#ffffff', pa=.34, ps=1.25, edge=0)
    P.piece(rrect(-40, 640, W + 40, 872, 0), '#7fb6a4', 8, pat='stripe', pc='#ffffff', pa=.20, ps=1.6); P.piece(rrect(-40, 626, W + 40, 650, 4), '#fbf3e2', 6)
    P.piece(rrect(-60, 850, W + 60, H + 60, 0), '#c98255', 10, pat='grain', pc='#5a2a16', pa=.35, ps=1.4)
    [c.drawLine(x0, 852, x1, H, paint('#5a2a16', .35, w=3)) for x0, x1 in [(960 + (i - 7) * 150, 960 + (i - 7) * 236) for i in range(15)]]
    P.piece(oval(1010, 985, 640, 78), '#fdf1dc', 4); P.piece(oval(1010, 983, 596, 66), '#e2574c', 2, pat='flower', pc='#ffe2b8', pa=.5, ps=.7); P.piece(oval(1010, 981, 430, 44), '#fdf1dc', 2)
    # окно
    P.piece(rrect(690, 120, 1130, 560, 26), '#fff8ea', 14); win = rrect(720, 150, 1100, 530, 12); P.piece(win, '#9fdcf0', 0, grad=((0, 150), (0, 530), '#7cc9ee', '#d9f3f2')); c.save(); c.clipPath(win, True)
    P.piece(oval(1010, 235, 46, 46), '#ffc83a', 6); P.piece(curve([(700, 470), (800, 400), (900, 440), (1010, 386), (1120, 440), (1120, 560), (700, 560)]), '#8ccf74', 8); P.piece(curve([(700, 500), (840, 460), (980, 500), (1120, 470), (1120, 560), (700, 560)]), '#5cae62', 8); P.piece(join([oval(800, 260, 52, 24), oval(842, 244, 40, 28), oval(880, 262, 40, 20)]), '#ffffff', 8)
    c.drawPath(win, paint('#2a1626', .35, w=18, blur_=9)); c.restore(); P.piece(rrect(902, 140, 918, 540, 3), '#fff8ea', 7); P.piece(rrect(710, 330, 1110, 345, 3), '#fff8ea', 7)
    for sx, x in ((1, 672), (-1, 1148)): P.piece(curve([(x, 108), (x + sx * 170, 108), (x + sx * 128, 260), (x + sx * 40, 400), (x + sx * 58, 566), (x - sx * 14, 566)], k=.45), '#e8604f', 12, pat='check', pc='#ffffff', pa=.5, ps=.9); P.piece(rrect(min(x - sx * 10, x + sx * 74), 388, max(x - sx * 10, x + sx * 74), 412, 10), '#ffd98a', 5)
    P.piece(rrect(640, 92, 1180, 114, 10), '#7a4a2e', 10); P.piece(join([curve([(690 + i * 90 - 46, 560), (690 + i * 90 + 46, 560), (690 + i * 90 + 38, 590), (690 + i * 90, 604), (690 + i * 90 - 38, 590)]) for i in range(1, 5)] + [rrect(660, 548, 1160, 566, 4)]), '#fff8ea', 8)
    # полка: ряд чашек, на одном крючке пусто
    P.piece(rrect(1290, 330, 1800, 356, 6), '#8a5533', 14, pat='grain', pc='#ffffff', pa=.2); 
    for i, x in enumerate((1345, 1465, 1625, 1745)): P.piece(oval(x, 292, 48, 52), ['#ffd98a', '#7fb6a4', '#e8604f', '#fdf1dc'][i], 6, pat=['flower', 'check', 'zig', 'leaf'][i], pc=['#e8604f', '#ffffff', '#ffffff', '#7fb6a4'][i], pa=.6, ps=.5)
    for i, x in enumerate((1360, 1455, 1550, 1645, 1740)):
        P.piece(join(ribbon([(x, 352), (x, 380), (x + 12, 392)], 6)), '#4b2b1c', 3)
        if i != 2: P.piece(_mug(x + 4, 432), '#2f7fc1', 8, pat='hstripe', pc='#ffffff', pa=.9, ps=.5, m=(0, x, 410))
    P.piece(poly([(1290, 356), (1290, 430), (1330, 356)]), '#6d4026', 6); P.piece(poly([(1800, 356), (1800, 430), (1760, 356)]), '#6d4026', 6)
    # часы не рисуем; картина-аппликация слева
    P.piece(rrect(150, 170, 470, 420, 14), '#7a4a2e', 12); P.piece(rrect(172, 192, 448, 398, 6), '#fdf1dc', 0); P.piece(curve([(180, 390), (230, 320), (300, 350), (370, 300), (440, 390)], k=.7), '#8ccf74', 5); [P.piece(tr(curve([(0, 0), (26, -14), (52, 0), (26, 14)]), xf(310, 300, a)), '#e8604f' if a % 90 == 0 else '#f2b63c', 3) for a in range(0, 360, 45)]
    return P.fr.copy()
def _mug(x, y): return skia.Op(join([rrect(x - 34, y - 34, x + 34, y + 36, 12), oval(x + 40, y, 20, 22)]), oval(x + 42, y, 10, 12), skia.PathOp.kDifference_PathOp)
def table(P, x, y):
    for dx in (-190, 190): P.piece(rrect(x + dx - 14, y, x + dx + 14, y + 262, 5), '#7a4a2e', 7, pat='grain', pc='#ffffff', pa=.2)
    P.piece(rrect(x - 262, y - 14, x + 262, y + 14, 12), '#8f5836', 12); 
    P.piece(curve([(x - 236, y - 18)] + [(x + 236, y - 18)] + [p for i in range(7, -1, -1) for p in ((x - 236 + (i + .5) * 59 + 26, y + 236), (x - 236 + (i + .5) * 59 - 26, y + 236))], k=.32), '#fff8ea', 9, pat='flower', pc='#7fb6a4', pa=.75, ps=.6, m=(0, x, y)); P.piece(rrect(x - 244, y - 28, x + 244, y - 6, 10), '#fff8ea', 5)
def scene(t, T=None):
    q = math.floor(t * 15 + 1e-6) / 15.; P = Paper(); P.fr[:] = room()
    cam = xf(W / 2, H / 2, 0, 1.0 + .035 * ss(0, 3.6, t)); cam.preTranslate(-W / 2 - 30 * ss(0, 3.6, t), -H / 2 - 10 * ss(2, 3.6, t))
    base = P.fr.copy(); P.c.clear(sk('#000000')); P.c.save(); P.c.concat(cam); P.c.drawImage(to_img(base), 0, 0, skia.SamplingOptions(skia.CubicResampler.Mitchell()))
    peek = back(inv(.55, .85, q)) * (1 - ss(1.42, 1.52, q)); go = ss(1.62, 2.15, q); hand = back(inv(2.42, 2.62, q), 2.2); hug = ss(2.86, 3.3, q); look = ss(.9, 1.15, q) * (1 - ss(1.75, 2.0, q)); flop = ss(2.85, 3.12, q); fl = flop if flop < 1 else 1 + .06 * math.sin((q - 3.12) * 30) * math.exp(-(q - 3.12) * 7); cl = lambda x: x
    # --- самолётик за окном / в комнате — рисует film через plane
    # --- мама
    mx_, my = 1130 - 40 * hug, 884; lean = -5 * look - 8 * hug + 2 * math.sin(q * 3) * (1 - hug); bm = xf(mx_, my, lean); fm = lambda p: tr(p, bm); TM = (lean, mx_, my); pt = lambda x, y: mp(bm, x, y)
    hipR = 1 - ss(2.55, 2.85, q); hr = pt(118, -300); 
    armc = '#1f7d83'; sR = pt(74, -424); tgt = pt(lerp(200, 96, hipR), lerp(-330, -262, hipR)); e, h_ = ik2(sR, tgt, 96, 92, -1 if hipR > .5 else 1); P.piece(limb(sR, e, h_, 62, 52, 46), armc, 6, pat='flower', pc='#bfe8df', pa=.5, ps=.5, m=TM); P.piece(oval(*h_, 25, 23), SKIN, 5)
    P.piece(fm(curve([(-66, -452), (0, -470), (70, -452), (96, -330), (128, -130), (150, 6), (60, 22), (-60, 22), (-150, 6), (-122, -130), (-92, -330)], k=.45)), '#23878c', 11, pat='flower', pc='#bfe8df', pa=.55, ps=.72, m=TM)
    P.piece(fm(curve([(-150, 2), (-60, 20), (60, 20), (150, 2), (146, -22), (60, -6), (-60, -6), (-146, -22)], k=.4)), '#f2b63c', 3, m=TM)
    headr = lean + 16 * look * (1 if math.sin(q * 5) > -2 else 1) - 8 * go * (1 - look); hxy = pt(-6 + 22 * look - 14 * go, -520); surprise = pulse(q, 2.5, 2.8, .1); head_mum(P, *hxy, headr - 6 * hug, .9 * surprise if surprise > .22 else (-.5 if q < 2.3 else .15 + 0 * hug))
    sL = pt(-78, -420); a0 = pt(-200, -240 + 20 * math.sin(q * 9) * look); 
    # рука мамы: сперва показывает на осколки, потом раскрывается к мальчику
    b0 = pt(lerp(-190, -250, ss(2.6, 2.95, q)), lerp(-232, -318, ss(2.6, 2.95, q))); b1 = pt(-196, -212); tg = lerp(np.array(b0), np.array(b1), hug); e, h_ = ik2(sL, tuple(tg), 104, 100, 1); P.piece(limb(sL, e, h_, 64, 54, 46), armc, 8, pat='flower', pc='#bfe8df', pa=.5, ps=.5, m=TM); P.piece(oval(*h_, 26, 24), SKIN, 5)
    # --- осколки
    for i, (x, y, r) in enumerate([(905, 932, 12), (985, 962, 100), (842, 966, -40), (930, 992, 200), (1040, 938, 150)]): cup_piece(P, xf(x, y, r, .8), i, (r, x, y), 5)
    # --- кот
    cat(P, 1440, 958, max(.15, .9 * look + .55 * (1 - ss(2.4, 2.6, q)) * (1 - look)) * (1 - flop), fl, q)
    # --- мальчик: прячется за столом, выходит, поднимает руку
    bx = lerp(430, 800, go) - 0 * hug + 60 * hug; by = 905 + 26 * go; hop = abs(math.sin(go * math.pi * 3)) * 26 * (0 < go < 1); hid = lerp(250, 0, max(peek * .55, ss(1.48, 1.62, q))) if q < 1.62 else 0
    if go <= .02: hy = by - 380 + hid * .98; tremble = 3 * math.sin(q * 50) * (1 - ss(1.4, 1.5, q)); P.c.save(); P.c.clipRect(skia.Rect(0, 0, W, 712)); _boy(P, bx + tremble, by + hid * .98, 0, 0, q, go, hop, 0, .0, -10 + 6 * math.sin(q * 6)); P.c.restore(); table(P, 420, 700)
    else: table(P, 420, 700); _boy(P, bx, by, hand, hug, q, go, hop, 1, .85 * pulse(q, 2.5, 2.95, .1) + .15, lerp(6, 12, hug))
    # --- «Это я!»
    if q > 2.44:
        k = back(inv(2.44, 2.68, q), 2.4); wob = 2 * math.sin(q * 11); m = xf(560, 330, -4 + wob, max(.01, k)); f = lambda p: tr(p, m); b = join([curve([(-270, 10), (-236, -100), (-90, -138), (90, -138), (238, -100), (272, 10), (230, 104), (80, 134), (-90, 134), (-236, 106)], k=.6), poly([(110, 90), (250, 236), (210, 70)])]); P.piece(f(b), '#fffaf0', 20, m=(0, 560, 330)); f0 = font('NunitoBlack.ttf', 158); w = twidth('Это я!', f0)
        for i, (ch, p, _, _) in enumerate(glyphs('Это я!', f0, -w / 2, 52)): P.piece(f(p), ['#e8604f', '#f2a52c', '#23878c', '#2f7fc1', '#e8604f'][i % 5], 6, m=(0, 0, 0), edge=1.4)
    P.c.restore()
    # --- рамы бумажной коробки, параллакс
    for i, (c, z) in enumerate((('#f6a75c', 1.0), ('#e8604f', 1.03), ('#7d2f55', 1.07))):
        z += .05 * ss(0, 3.6, t) * (i + 1) * .5; hole = curve(scallop(W / 2, H / 2, (918 + i * 26) * z, (500 + i * 22) * z, 34, 13, i * 1.6)); o = skia.Path(); o.addRect(skia.Rect(-80, -80, W + 80, H + 80)); fr = skia.Op(o, hole, skia.PathOp.kDifference_PathOp); P.piece(fr, c, 26, pat=['leaf', 'zig', None][i], pc='#ffffff', pa=.16, sh=.55)
    return P
def _boy(P, x, y, hand, hug, q, go, hop, legs, mth, hr):
    y -= hop; ph = go * 3 * math.pi; T = (0, x, y); mv = 1 if 0 < go < 1 else 0; lean = 5 * mv + 5 * hug
    if legs:
        for s in (-1, 1): hx_, hy = x + s * 24, y - 128; fx = x + s * 26 + 40 * math.sin(ph + (s > 0) * math.pi) * mv; fy = y + 26 + hop * .5 - 30 * max(0, math.cos(ph + (s > 0) * math.pi)) * mv; k, f = ik2((hx_, hy), (fx, fy), 78, 80, -1); P.piece(limb((hx_, hy), k, f, 52, 44, 38), '#3c4f78', 5); P.piece(tr(curve([(-24, 14), (-22, -14), (10, -14), (42, 4), (42, 14)], k=.4), xf(f[0] + 4, f[1] + 2)), '#b5482f', 5)
    bm = xf(x, y - 110, lean); f = lambda p: tr(p, bm); pt = lambda a, b: mp(bm, a, b); s0 = pt(-54, -130); tgb = pt(-92, -10 + 10 * math.sin(ph) * mv); e, h = ik2(s0, tgb, 70, 66, 1); P.piece(limb(s0, e, h, 46, 40, 36), '#d94f43', 5, pat='hstripe', pc='#ffffff', pa=.8, ps=.55, m=(20, x, y)); P.piece(oval(*h, 20, 19), SKIN, 4)
    P.piece(f(curve([(-58, -152), (0, -166), (58, -152), (74, -60), (76, 26), (0, 38), (-76, 26), (-74, -60)], k=.4)), '#e25a4d', 9, pat='hstripe', pc='#ffffff', pa=.85, ps=.75, m=(lean, x, y))
    hd = pt(2, -236); head_boy(P, *hd, hr + 4 * math.sin(q * 5), mth)
    s1 = pt(56, -128); up = pt(98, -292 + 8 * math.sin(q * 20) * (hug < .1)); dn = pt(92, -12 - 10 * math.sin(ph) * mv); hu = pt(150, -120); tg = np.array(dn) * (1 - hand) + np.array(up) * hand; tg = tg * (1 - hug) + np.array(hu) * hug; e, h = ik2(s1, tuple(tg), 78, 74, -1 if hand > .3 and hug < .5 else 1); P.piece(limb(s1, e, h, 48, 42, 37), '#d94f43', 9, pat='hstripe', pc='#ffffff', pa=.8, ps=.55, m=(-20, x, y)); P.piece(oval(*h, 22, 21), SKIN, 5)
def frame(t, T=None): return scene(t, T).out()
