# -*- coding: utf-8 -*-
"""shots — сцены рилса «Кто ворует носки?». Каждая: f(t) -> кадр uint8 1920x1080x3 (t от начала плана)."""
import json
from sets import *
from text import *
TL = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timeline.json'))); PHR = {p['id']: p for p in TL['ph']}; SHT = {s['id']: s['t0'] for s in TL['shots']}; ENV = np.array(TL['env']); TOT = TL['total']; ORDER = [s['id'] for s in TL['shots']]
def pa(k): p = PHR[k]; return p['a'] - SHT[p['plan']]
def pb(k): p = PHR[k]; return p['b'] - SHT[p['plan']]
def voice(T): i = T * 30; a = int(i); return clamp01(lerp(ENV[min(a, len(ENV) - 1)], ENV[min(a + 1, len(ENV) - 1)], i - a) / .16) if 0 <= T < TOT else 0.
EA = dict(s=sm, l=clamp01, i=lambda u: clamp01(u) ** 2.4, o=lambda u: out_(u, 3), b=lambda u: back_(u, 1.9), b2=lambda u: back_(u, 3.2), e=lambda u: 1 - math.cos(clamp01(u) * 4.5 * math.pi) * (1 - clamp01(u)) ** 2.2, B=bounce)
def K(t, *ks):
    if t <= ks[0][0]: return ks[0][1]
    for a, b in zip(ks, ks[1:]):
        if t <= b[0]:
            u = EA[b[2] if len(b) > 2 else 's']((t - a[0]) / (b[0] - a[0])); return tuple(lerp(x, y, u) for x, y in zip(a[1], b[1])) if isinstance(b[1], tuple) else lerp(a[1], b[1], u)
    return ks[-1][1]
def bump(t, c, w): return math.exp(-((t - c) / w * 1.6) ** 2)
def punch(t, a=.05, d=.26): return 1 + a * (1 - out_(t / d))      # лёгкий наезд-толчок на склейке
def tailpts(x, y, l, t, sp=1., bend=1., dirn=-90, wob=26):
    """живой хвост: корень (x,y), длина l, волна бежит к кончику"""
    P = []; a = dirn; px, py = x, y; n = 6
    for i in range(n + 1): P.append((px, py)); u = (i + 1) / n; a_ = a + bend * u * 38 + math.sin(t * 4.2 * sp - u * 3.) * wob * u * 1.6; px += math.cos(math.radians(a_)) * l / n; py += math.sin(math.radians(a_)) * l / n
    return P
def bigtail(F_, C, x, y, l, t, d=1., bl=0., w=58, sp=1., bend=1., dirn=-90, sh=(14, 14, 14, .35), wob=26, L=DAY, clip=None):
    g = GB(); M = C.M(d); cat_tail(g, M, tailpts(x, y, l, t, sp, bend, dirn, wob), w, w * .86, seed=5); r = g.shade(L)
    if clip is not None and r is not None: # всё, что ниже линии, спрятано за предметом
        o, xx, yy = r; cy = int(ap(M, 0, clip)[1] - yy)
        if 0 < cy < o.shape[0]: o[cy:] = 0
    F_.put(r, sh, blur_=bl)
def motes(F_, t, n=22, seed=0, col=(1., .86, .55), k=.5, y=(300, 1700)):
    r = np.random.default_rng(seed)
    for i in range(n): x, yy, s_, p, v = r.uniform(-50, W + 50), r.uniform(*y), r.uniform(4, 15), r.uniform(0, 6.28), r.uniform(8, 26); F_.glow((x + 40 * math.sin(t * .6 + p) + t * v) % (W + 80) - 40, yy + 30 * math.cos(t * .5 + p * 2) - t * v * .4, s_, s_, col, k * (.4 + .6 * abs(math.sin(t * .9 + p))), 'bokeh' if s_ > 11 else 'soft')
def beams(F_, t, x, y, pts, col=(1., .85, .5), a=.10):
    """объёмные лучи из окна"""
    c = F_.cv
    for i, (dx0, dx1, ex0, ex1, ey) in enumerate(pts): p = skia.Path(); p.moveTo(x + dx0, y); p.lineTo(x + dx1, y); p.lineTo(ex1, ey); p.lineTo(ex0, ey); p.close(); q = skia.Paint(AntiAlias=True); q.setBlendMode(PLUS); q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 26)); q.setColor(sk(col, a * (.75 + .25 * math.sin(t * .8 + i * 2)))); c.drawPath(p, q)
def puff(F_, x, y, t, n=7, seed=0, k=1., col=(.98, .92, .82)):
    """клубочки ваты при ударе"""
    if not 0 <= t < .6: return
    r = np.random.default_rng(seed); g = GB(); u = out_(t / .5)
    for i in range(n): a = math.pi * (i + .5) / n + r.uniform(-.2, .2); d = (60 + 150 * u) * r.uniform(.7, 1.2) * k; s_ = r.uniform(16, 30) * k * (1 - t / .6) ** .7; g.add(oval(x - math.cos(a) * d * 1.5, y - math.sin(a) * d * .45, s_ * 1.15, s_), col, s_ * .9, None, mat(hair=2.2), ao=.2, aos=6, seed=i)
    F_.put(g.shade(DAY), (6, 8, 8, .25), a=.9)

def row(F_, ds, word, y, size, ts, tw, col='#fff3d9', back='#5b1f30', bc=(), rot=-2, r=82, mx=880):
    n = len(ds); bw = n * r * 2 - (n - 1) * 22
    while bw + 26 + width(word, size) > mx: size -= 2
    w = width(word, size); x = 505 - (bw + 26 + w) / 2
    for i, d in enumerate(ds): badge(F_, d, x + r + i * (r * 2 - 22), y + (16 if i % 2 else 0), ts[i], bc[i], r)
    put_word(F_, word, x + bw + 26 + w / 2, y, size, tw, col, back, rot)

# ================================================================= A: носок уползает, Юсуф прыгает
FLOOR = 1450
def shotA(t):
    """t от -1.8 (хвост ролика) до 1.85; t=0 — первый кадр рилса"""
    F_ = Frame(); cx = K(t, (.30, 498), (.75, 580, 'o'), (1.9, 594)); z = K(t, (-1.8, 1.), (.4, 1.04), (.5, 1.0, 'o'), (1.9, 1.05)); C = Cam(cx, 960 + K(t, (.4, 0), (.46, 14, 'o'), (.7, 0)), z)
    F_.plate(living(3), C.M(.8)); motes(F_, t + 5, 20, 1); beams(F_, t, 210, 420, ((-130, -20, 330, 520, 1500), (20, 130, 600, 860, 1500)), a=.085)
    bigtail(F_, C, 800, 790, 250, t, .8, 2.4, 50, sp=1.1, clip=766)
    # носок
    sx = K(t, (-2, 0), (0, 610, 'l'), (.17, 662, 'l'), (.42, 1010, 'o'), (1.04, 1560, 'l')); fl = .17 < t < .42; up = 0 if not fl else math.sin((t - .17) / .25 * math.pi) * 130; rt = 0 if not fl else lerp(-20, 14, (t - .17) / .25); ph = (t / .46) % 1 if t < .17 else ((t - .42) / .30) % 1; am = 1 if not fl else .15
    if t > 1.06:      # пока Юсуф смотрит вправо, носок возвращается у него за спиной
        q = t - 1.06; bx_ = 1230 - 860 * q; F_.blob(*ap(C.M(.9), bx_, 1186), 190, 24, .45); g = GB(); crawl_sock(g, mul(C.M(.9), T(bx_, 1180), S(-.58, .58)), 'red', (q / .28) % 1, 540, 1); F_.put(g.shade(DAY), (6, 12, 8, .35), blur_=.8)
    # Юсуф
    if t > -1.05:
        jump = -.20; land = .44
        if t < jump:      # подбегает и приседает перед прыжком
            u = K(t, (-1.05, -260), (-.42, 90, 'o'), (jump, 56)); rn = t < -.42; ph2 = t * 2 * math.pi * 2.6; crouch = K(t, (-.42, 0), (-.28, 1), (jump, .8)); p = dict(sq=1 - .20 * crouch, lean=8 + 14 * crouch, lx=.9, ly=.35, mouth='shout', op=.45, fL=(-46 + (70 * math.sin(ph2) if rn else -10), -(70 * max(0, math.cos(ph2)) if rn else 0)), fR=(46 - (70 * math.sin(ph2) if rn else -10), -(70 * max(0, -math.cos(ph2)) if rn else 0)), L=(110, 40) if not rn else (60 + 60 * math.sin(ph2), 90), R=(150, 20) if not rn else (60 - 60 * math.sin(ph2), 90), bL=-1, bR=-1, ftL='bare', ftR='sock', over=('R',)); M = mul(C.M(), T(u, 1440), S(.90)); F_.blob(*ap(C.M(), u, 1444), 190, 40, .5)
        else:
            u = clamp01((t - jump) / (land - jump)); cx_ = lerp(70, 300, u) + K(t, (land, 0), (.72, 64, 'o')); cy_ = 1440 - 325 * lerp(1, .33, u ** 1.1) - 60 * math.sin(math.pi * u) * (1 - .35 * u); rot = K(t, (jump, 22), (land - .10, 90, 'o'), (land + .10, 84), (.75, 87)); s_ = 1 + .10 * math.sin(math.pi * u); sq = K(t, (land, s_), (land + .05, .86, 'o'), (land + .30, 1.0, 'e')) if t > land else s_
            slap = max(0, math.sin((t - .98) * 13)) if .98 < t < 1.46 else 0; look = K(t, (.62, -48), (.86, -78, 'b'), (1.42, -80), (1.60, -100, 'b')); wag = math.sin(t * 9) * 12 * ss(.7, .9, t)
            op = K(t, (jump, .5), (.3, .9), (land, .75), (.7, .2), (.9, .42), (1.46, .4), (1.6, .85, 'b')); p = dict(sq=sq, lean=0, ht=look, hx=0, hy=-10, lx=K(t, (.62, .35), (.86, .55), (1.40, .55), (1.58, -.55, 'b')), ly=K(t, (1.40, .1), (1.58, -.45, 'b')), mouth='shout' if t < .66 or t > 1.5 else 'o', op=op, L=(16, -aL_('boy') * .98), R=(-22, -aL_('boy') * lerp(1.02, .72, slap)), bL=1, bR=-1, over=('R',), fL=(-52 - 26 * u + wag, -10 - 24 * math.sin(t * 8)), fR=(52 + 30 * math.sin(math.pi * u) - wag * .5, 18 * math.sin(t * 7)), ftL='bare', ftR='sock', haL=-86, haR=-94)
            M = mul(C.M(), T(cx_, cy_), Ro(rot), S(.90), T(0, 390)); F_.blob(*ap(C.M(), cx_ + 40, 1462), 420 * (.7 + .3 * u), 46, .25 + .35 * u)
        g = GB(); doll(g, M, 'boy', p, t); F_.put(g.shade(DAY), (22, 26, 18, .32))
    if sx < 1500:
        F_.blob(*ap(C.M(), sx, FLOOR + 8), 330, 44, .55 * (1 - .5 * (up > 0))); g = GB(); crawl_sock(g, mul(C.M(), T(sx, FLOOR - up), Ro(rt), S(1.02)), 'red', ph, 540, am); F_.put(g.shade(DAY), (10, 20, 12, .38))
    puff(F_, *ap(C.M(), 610, 1450), t - .44, 9, 3); return F_
def aL_(w): return ST[w]['aL']
def hudA(F_, t):
    if t >= 0: put_word(F_, 'КТО ВОРУЕТ', 505, 664, 122, t + .30, rot=-2, amp=1 + .07 * bump(t, .74, .22)); put_word(F_, 'НОСКИ?', 505, 806, 164, t + .24, '#ffcf4a', rot=1.5 - 4 * bump(t, 1.14, .24), amp=1 + .13 * bump(t, 1.14, .26))
    else:
        q = t + (TOT - SHT['Z']); o = pa('opyat') - .03
        if q < o: put_word(F_, 'ПОДПИШИСЬ!', 505, 700, 114, q - pa('podp') + .02, '#ffcf4a', '#7a2030', -2, out=o - q); put_word(F_, 'Телеграм в профиле', 505, 816, 66, q - pa('podp') - .25, '#fff3d9', '#1d5a55', 0, out=o - q)
        else: put_word(F_, 'ОПЯТЬ?!', 505, 760, 166, q - o, '#ffcf4a', rot=-3)

# ================================================================= B1: раз — Юсуф босой
def shotB1(t):
    F_ = Frame(); s0 = pa('n1') - .06; z = punch(t) * K(t, (0, 1.42), (s0, 1.46), (s0 + .28, 1.0, 'b'), (2.4, 1.05)); C = Cam(505, K(t, (0, 1090), (s0, 1085), (s0 + .28, 960, 'b')), z); F_.plate(living(5), mul(C.M(.7), T(-330, -250), S(1.42))); motes(F_, t, 18, 2)
    bigtail(F_, C, 838, 1330, 330, t, .92, 1.6, 60, sp=1.2, bend=.8); g = GB(); g.add(rrect(690, 1290, 1300, 1700, 70), '#c5544c', 60, C.M(.92), FELT); g.stitch(arcp(720, 1330, 960, 1312, 1200, 1330), '#f0b9a4', 6, (16, 10), C.M(.92)); F_.put(g.shade(DAY), (16, 20, 20, .35), blur_=1.6)
    u = K(t, (s0, 0), (s0 + .26, 1, 'b2')); h = t - s0 - .30; hop = abs(math.sin(h * math.pi * 2.5)) if h > 0 else 0; land = 1 - hop; up = K(t, (0, 240), (.24, 0, 'b')); wob = math.sin(t * 7.8)
    fing = 1 - ss(s0, s0 + .1, t); p = dict(sq=(1 + .05 * math.sin(t * 9) * fing) * (1 if h < 0 else 1 - .09 * land ** 4 + .05 * hop), lean=lerp(3 * math.sin(t * 5), 5 * wob + 4, u), dy=up - 46 * hop, lx=lerp(.12, -.18, u), ly=lerp(-.1, .55, u), ht=lerp(-5 + 4 * math.sin(t * 6), 7 * wob, u), mouth='grin' if u < .3 else 'shout', op=.35 + .6 * voice(t + SHT['B1']) if u < .3 else .35 + .5 * hop, fL=(lerp(-52, -128, u), lerp(0, -196, u)), kL=1, ftL='sole' if u > .25 else 'bare', footk=lerp(.7, 2.0, u), wig=t * 13, rfL=lerp(0, -8 + 7 * wob, u), fR=(lerp(52, 20, u), 0), ftR='sock', R=(lerp(74, 150, u), lerp(-176, -92 - 46 * wob, u)), bR=lerp(1, 1, u), ptR=1 if fing > .5 else 0, L=(lerp(-40, -150, u), lerp(190, -60 + 46 * wob, u)), bL=1, over=('R', 'legsfront') if u > .25 else ('R',), haR=-88 if fing > .5 else None, swing=8 * wob * u)
    F_.blob(*ap(C.M(), 512, 1646), 220 - 60 * hop, 36, .55 - .25 * hop); g = GB(); doll(g, mul(C.M(), T(490, 1640), S(1.12)), 'boy', p, t); F_.put(g.shade(DAY), (24, 26, 20, .34)); return F_
def hudB1(F_, t):
    row(F_, '1', 'БОСОЙ!', 700, 150, [t - pa('n1') + .03], t - pa('bos') - .42, '#fff3d9', '#1d5a55', ['#c5383a'])

# ================================================================= B2: два — папа в варежке
def bag(g, M, x, y, a=0): Mb = mul(M, T(x, y), Ro(a)); g.add(tube([(-34, 26), (-24, -6), (24, -6), (34, 26)], 15), '#5a3420', 7, Mb, SMOOTH, ao=.4); g.add(rrect(-92, 20, 92, 146, 22), '#8a4a2a', 26, Mb, FELT, aos=12); g.stitch(rrect(-78, 34, 78, 132, 14), '#f0d9a8', 5, (12, 8), Mb); g.add(rrect(-18, 50, 18, 84, 8), '#e8b45a', 8, Mb, mat('felt', 1, .1, .4, 0, .2, .7))
def shotB2(t):
    v = pa('papa') + .44; F_ = Frame(); x = K(t, (0, 250), (v + .25, 500, 'l'), (v + .5, 520, 'o')); C = Cam(K(t, (0, x + 30), (v - .05, x + 30), (v + .16, x + 60, 'o'), (v + .40, x + 60), (v + .60, 540, 'b')), K(t, (0, 862), (v - .05, 866), (v + .16, 1385, 'b'), (v + .40, 1395), (v + .60, 962, 'b')), punch(t) * K(t, (0, 1.70), (v - .05, 1.76), (v + .16, 1.84, 'o'), (v + .40, 1.94), (v + .60, 1.10, 'b')))
    F_.plate(hall(), C.M(.86)); motes(F_, t, 12, 3); bigtail(F_, C, 432, 560, 285, t, .86, 1.2, 50, dirn=90, bend=-.5, sp=1.1)
    # Мурка прячется за стопкой вязаного на полке: видны только ушки и хвост
    g = GB(); Mb = C.M(.86); ew = 5 * math.sin(t * 7) * (1 if (t % 1.1) < .4 else 0); [g.add(curve([(432 + sg * 62 - 30, 500), (432 + sg * 70 + ew, 432), (432 + sg * 62 + 30, 500)], True, .2), ORG, 16, Mb, mat(hair=1.2), ao=.2, seed=700 + sg) for sg in (-1, 1)]
    for j, (c_b, wb) in enumerate((('#7c3a6d', 226), ('#d9a441', 206))): g.add(rect(432 - wb / 2, 536 - j * 44, 432 + wb / 2, 582 - j * 44, 22), c_b, 18, Mb, KNITS if j else FELT, ao=.35, seed=710 + j)
    F_.put(g.shade(DAY), (8, 14, 12, .4), blur_=1.0); beams(F_, t, 0, 300, ((-100, 20, 260, 420, 1500), (60, 170, 460, 620, 1500)), a=.06)
    walk = 1 - ss(v + .22, v + .42, t); ph = t * 2 * math.pi * 1.55; s_, c_ = math.sin(ph), math.cos(ph); st = ss(v + .40, v + .56, t); lift = 74 * max(0, c_) * walk
    p = dict(sq=1 + .018 * math.cos(2 * ph) * walk, dy=-10 * abs(c_) * walk, lean=3 + 2.4 * s_ * walk, lx=lerp(.45, .2, st), ly=lerp(-.1, .7, st), ht=lerp(2.5 * s_, 9, st), mouth='smile' if st < .4 else 'wavy', fL=(-58 + 66 * s_ * walk, -60 * max(0, -c_) * walk), fR=(40 - 60 * s_ * walk, -lift), rfR=-lift * .32, ftL='shoe', ftR='mitt', wig=t * 11, L=(-20 + 30 * s_ * walk, aL_('dad') * .93), R=(lerp(24 - 60 * s_ * walk, 170, st), lerp(aL_('dad') * .9, 70, st)), bR=lerp(-1, 1, st), bL=1, haR=lerp(80, -30, st) if st > .02 else None)
    M = mul(C.M(), T(x, 1552), S(.80)); F_.blob(*ap(C.M(), x + 14, 1556), 250 * C.z, 40 * C.z, .5); g = GB(); doll(g, M, 'dad', p, t); hx_, hy_ = HANDS['L']; inv_ = MX(); M.invert(inv_); lx_, ly_ = ap(inv_, hx_, hy_); bag(g, M, lx_ - 2, ly_ - 4, 5 * c_ * walk); F_.put(g.shade(DAY), (-20, 24, 20, .32)); return F_
def hudB2(F_, t):
    v = pa('papa') + .44; row(F_, '2', 'В ВАРЕЖКЕ!', 700, 112, [t - pa('n2') + .03], t - v - .10, '#fff3d9', '#5b1f30', ['#2d5d8f'])

# ================================================================= B3: три, четыре — прямо с верёвки
def peg(g, M, x, y, a=0): Mp = mul(M, T(x, y), Ro(a)); [g.add(rrect(sx, -30, sx + 13, 34, 5), c, 6, Mp, WOOD, ao=.4, aos=4) for sx, c in ((-14, '#d9a86a'), (1, '#c89455'))]; g.add(rrect(-17, -6, 17, 3, 3), '#a7a7a0', 3, Mp, PLAIN, ao=.3, aos=3)
def shotB3(t):
    a3, a4 = pa('n34') + .06, pa('n34') + .40; F_ = Frame(); C = Cam(540, K(t, (0, 980), (a3, 975), (1.8, 950)), punch(t) * K(t, (0, 1.05), (1.8, 1.0))); F_.plate(yard(), C.M(.6)); motes(F_, t, 12, 4, k=.35); L = DAY.cp(sky=(.48, .54, .62))
    q = damp(t - a3 - .12, 1, 3.4, 4.5) + damp(t - a4 - .12, 1, 3.4, 4.5)
    def rope(x): return 842 + 52 * (1 - ((x - 540) / 640) ** 2) + q * 26 * math.sin((x + 100) / 1280 * math.pi) - 60 * (K(t, (a3 - .10, 0), (a3 + .10, 1), (a3 + .16, 0)) * math.exp(-((x - 400) / 110) ** 2) + K(t, (a4 - .10, 0), (a4 + .10, 1), (a4 + .16, 0)) * math.exp(-((x - 640) / 110) ** 2))
    g = GB(); g.add(tube([(x, rope(x)) for x in range(-60, 1200, 60)], 11), '#f3e3c4', 5, C.M(), THREAD, ao=0, seed=1); wd = math.sin(t * 2.6)
    # полотенце и рубашка по краям
    for x0, w_, h_, c_, mt, c2 in ((900, 250, 300, '#fbeed3', CLOTH, '#5b9fc0'),):
        ps = [(x0 - w_ / 2, rope(x0 - w_ / 2) - 6), (x0 + w_ / 2, rope(x0 + w_ / 2) - 6), (x0 + w_ / 2 + 12 * wd, rope(x0) + h_), (x0 + 16 * wd, rope(x0) + h_ + 14), (x0 - w_ / 2 + 14 * wd, rope(x0) + h_)]; g.add(curve(ps, True, .1), c_, 16, C.M(), mt, deco=lambda c: [c.drawRect(skia.Rect(x0 - 300, rope(x0) + h_ - y, x0 + 300, rope(x0) + h_ - y + 16), paint(c2)) for y in (86, 54)], aos=14, seed=3); [peg(g, C.M(), x0 + dx, rope(x0 + dx) + 6) for dx in (-w_ * .4, w_ * .4)]
    F_.put(g.shade(L), (16, 26, 16, .25))
    # балка с хвостом
    g = GB(); cat_tail(g, C.M(), tailpts(806, 330, 290, t, 1.2, -.35, 90, 22), 58, 50); g.add(rrect(560, 190, 1300, 350, 14), '#a86a38', 26, C.M(), mat('wood', 1.2, .6, 2.6, 0, .12, .1), aos=14, aod=(0, 16)); F_.put(g.shade(L), (10, 24, 16, .3), blur_=.8)
    # герои
    m_up = K(t, (a3 - .02, 0), (a3 + .22, 1, 'b')); look = K(t, (1.32, 0), (1.5, 1)); j = K(t, (a4 + .02, 0), (a4 + .14, -1), (a4 + .20, -1)); jt = (t - a4 - .20) / .42; hop = 4 * jt * (1 - jt) if 0 < jt < 1 else 0; cr = 1 if a4 + .02 < t < a4 + .20 else 0
    g = GB(); doll(g, mul(C.M(), T(196, 1690), S(.86)), 'mom', dict(sq=1 + .02 * math.sin(t * 8) - .03 * damp(t - a3 - .2, 1, 3, 5), lx=lerp(.35, .7, m_up) , ly=lerp(.1, -1.1, m_up) + .9 * look, ht=lerp(2, -7, m_up) + 10 * look, mouth='smile' if m_up < .3 else ('o' if look < .4 else 'wavy'), op=.7, L=(lerp(-34, -96, m_up), lerp(250, -190, m_up) + 200 * look), R=(lerp(70, 150, m_up), lerp(200, -170, m_up) + 190 * look), bL=1, bR=-1 if m_up < .5 else 1, over=('R',), swing=10 * math.sin(t * 3)), t)
    doll(g, mul(C.M(), T(782, 1640 - 130 * hop), S(1.02)), 'girl', dict(sq=(1 + .02 * math.sin(t * 7)) * K(t, (a4 + .02, 1), (a4 + .13, .84), (a4 + .22, 1.10), (a4 + .5, 1), (a4 + .62, .88), (a4 + .8, 1)), lx=-.35, ly=-1.0 + .9 * look, ht=6 - 8 * look, mouth='shout' if look < .4 else 'wavy', op=.35 + .5 * hop, L=(-116, -118 - 26 * hop + 170 * look), R=(112, -124 - 22 * hop + 170 * look), bL=1, bR=-1, over=(), swing=14 * math.sin(t * 6)), t); F_.put(g.shade(L), (26, 30, 20, .28))
    # носки
    for nm, x0, a in (('mint', 400, a3), ('pink', 640, a4)):
        s_ = K(t, (a - .10, 0), (a + .10, 1, 'i')); f = t - a - .10; y0 = rope(x0) + 10; g = GB()
        if f < 0: sw = 8 * math.sin(t * 3 + x0); ln = 1 + .42 * s_; sock(g, mul(C.M(), T(x0, y0)), nm, [(0, -6), (sw * .2, 80 * ln - 90 * s_), (sw * .5, 160 * ln - 60 * s_), (14 + sw, 226 * ln - 50 * s_), (96 + sw, 246 * ln - 40 * s_)], lambda u: 100 - 14 * s_, 40)
        elif f < .5: yy = y0 - 60 - f * 3300; sock(g, mul(C.M(), T(x0 + (806 - x0) * clamp01(f / .30), yy), Ro(150 * f), S(1 - .3 * f, 1 + .25 * f)), nm, [(0, -6), (0, 90), (0, 175), (14, 236), (92, 250)], lambda u: 98, 40)
        F_.put(g.shade(L), (10, 20, 12, .28)); g = GB()
        for sg in (-1, 1):
            if f < 0: peg(g, C.M(), x0 + sg * 30, y0 - 4 - 26 * s_)
            elif f < .9: peg(g, C.M(), x0 + sg * (30 + 420 * f), y0 - 20 - 560 * f + 1500 * f * f, sg * 900 * f)
        F_.put(g.shade(L), (8, 12, 8, .25))
    return F_
def hudB3(F_, t):
    a3, a4 = pa('n34') + .06, pa('n34') + .40; row(F_, '34', 'С ВЕРЁВКИ!', 690, 100, [t - a3 + .05, t - a4 + .05], t - pa('ver') - .28, '#fff3d9', '#1d4a6a', ['#1f8a70', '#a24f86'], r=76)

# ================================================================= B4: пятый — с дедушкиной ноги
def shotB4(t):
    d0 = pa('ded'); sn = d0 + .62; F_ = Frame(); st = K(t, (.10, 0), (d0, .22, 'l'), (d0 + .30, .55), (sn, 1.0, 'i')); off = t > sn; f = t - sn; C = Cam(K(t, (sn, 540), (sn + .1, 530), (sn + .3, 540)), 960, punch(t) * K(t, (0, 1.0), (sn, 1.10), (sn + .16, 1.0, 'b'), (2, 1.02))); F_.plate(den(), C.M(.75)); motes(F_, t, 14, 5); L = DAY.cp(points=[(900, 900, 220, (.75, .48, .22), 330)])
    br = .5 - .5 * math.cos(t * 2 * math.pi * .72); kk = damp(f, 1, 3.2, 4.) if off else st * .55; F_.blob(*ap(C.M(), 520, 1560), 480, 70, .5)
    g = GB(); cat_tail(g, C.M(.95), tailpts(730, 1400, 430, t, 1.5 if not off else .9, -1.15, -30, 22), 62, 54); F_.put(g.shade(L), (14, 18, 14, .35))
    g = GB(); grandpa(g, mul(C.M(), T(500, 1486), S(.94)), dict(br=br, op=.25 + .55 * br if not .0 < f < .35 else .05, ht=8 + (10 * damp(f, 1, 2.5, 5) if off else 0), hy=-10 * damp(f, 1, 3, 6) if off else 0), t); F_.put(g.shade(L), (24, 28, 22, .34))
    g = GB(); pouf_feet(g, mul(C.M(), T(476, 1512), S(.98)), dict(st=st if not off else 0, off=off, kick=kk, wig=t * 15 * (1 if off else .25)), t); F_.put(g.shade(L), (16, 26, 20, .36))
    if off and f < .5: g = GB(); sock(g, mul(C.M(), T(900 + 1500 * f, 1230 - 900 * f + 1900 * f * f), Ro(-60 + 700 * f)), 'grey', [(-120, 0), (-40, -6), (40, 0), (104, 26), (120, 90)], lambda u: 112, 44); F_.put(g.shade(L), (10, 16, 10, .3))
    return F_
def hudB4(F_, t): row(F_, '5', 'С НОГИ!', 676, 134, [t - pa('n5') - .14], t - pa('ded') - .62, '#ffcf4a', '#3b1f3f', ['#8e2f3b'])

# ================================================================= C: это ты! — нет, ты!
def shotC(t):
    a, b = pa('ty1'), pa('ty2'); F_ = Frame(); y = K(t, (a - .06, 0), (a + .08, 1, 'b'), (b, .75), (b + .10, .1, 'b')); m = K(t, (b - .06, 0), (b + .10, 1, 'b')); C = Cam(540 + 12 * m - 22 * y, 960, punch(t, .08) * (1.02 + .02 * y + .03 * m)); F_.plate(plain(), C.M(.7)); motes(F_, t, 12, 6); L = DAY
    bigtail(F_, C, 505, 1700, 760, t, .94, 1.5, 78, sp=1.5, bend=.25, wob=40); vo = voice(t + SHT['C']); talkY = t < b - .02
    g = GB(); doll(g, mul(C.M(), T(232 + 40 * y - 8 * m, 1830), S(1.32)), 'boy', dict(sq=1 + .04 * y - .03 * m, lean=9 * y - 8 * m, lx=.62, ly=.1, ht=7 * y - 8 * m, mouth='shout' if talkY else 'flat', op=.15 + .85 * vo, R=(120 + 62 * y - 40 * m, 6 - 10 * y + 90 * m), bR=1, ptR=1, haR=-3 + 20 * m, thR=1, over=('R',), L=(-70, 150), ftL='bare', ftR='sock'), t); F_.put(g.shade(L), (30, 30, 24, .32))
    g = GB(); doll(g, mul(C.M(), T(778 - 40 * m + 26 * y, 1790), S(1.44)), 'girl', dict(sq=1 + .05 * m - .03 * y, lean=-10 * m + 6 * y, lx=-.62, ly=.1, ht=-8 * m + 7 * y, mouth='shout' if not talkY else 'frown', op=.15 + .85 * vo, L=(-104 - 70 * m + 20 * y, 24 - 24 * m + 60 * (1 - m)), bL=-1, ptL=1, haL=183 - 14 * (1 - m), thL=-1, over=('L',), R=(66, 120)), t); F_.put(g.shade(L), (26, 30, 24, .32)); return F_
def hudC(F_, t): put_word(F_, 'ЭТО ТЫ!', 330, 700, 124, t - pa('ty1') - .02, '#ffcf4a', '#1d5a55', -7); put_word(F_, 'НЕТ, ТЫ!', 652, 846, 124, t - pa('ty2') - .02, '#fff3d9', '#a8323a', 6)

# ================================================================= D: засада
def nightmap(cx, cy, rx, ry, k=1., amb=(.24, .29, .50), hot=(1.12, .98, .74), rot=0.):
    yy, xx = np.mgrid[0:240, 0:135].astype(F); x, y = (xx + .5) * 8 - cx, (yy + .5) * 8 - cy; c, s_ = math.cos(rot), math.sin(rot); d = np.sqrt(((x * c + y * s_) / rx) ** 2 + ((-x * s_ + y * c) / ry) ** 2); m = np.clip((1.12 - d) / .30, 0, 1); m = m * m * (3 - 2 * m) * (.86 + .14 * np.exp(-d * d)) + .16 * np.exp(-(d / 1.9) ** 2); m = np.clip(m * k, 0, 1.05)[..., None]; return np.array(amb, F) * (1 - np.minimum(m, 1)) + np.array(hot, F) * m
def cone(F_, x, y, cx, cy, r, a=.13, col=(1., .86, .55)):
    an = math.atan2(cy - y, cx - x); nx, ny = -math.sin(an), math.cos(an); p = skia.Path(); p.moveTo(x + nx * 16, y + ny * 16); p.lineTo(cx + nx * r, cy + ny * r); p.lineTo(cx - nx * r, cy - ny * r); p.lineTo(x - nx * 16, y - ny * 16); p.close(); q = skia.Paint(AntiAlias=True); q.setBlendMode(PLUS); q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18)); f = lambda k: sk(col, a * k); q.setShader(skia.GradientShader.MakeLinear([skia.Point(x, y), skia.Point(cx, cy)], [f(1), f(.45), f(0)], [0, .55, 1])); F_.cv.drawPath(p, q)
def torch(g, M, x, y, a): Mt = mul(M, T(x, y), Ro(a)); g.add(tube([(-60, 0), (30, 0)], 34), '#c5383a', 16, Mt, SMOOTH, ao=.4); g.add(curve([(24, -20), (64, -34), (64, 34), (24, 20)], True, .1), '#e8b45a', 14, Mt, mat('felt', 1, .1, .4, 0, .2, .7), ao=.4); g.add(oval(66, 0, 9, 32), '#fff6d8', 5, Mt, PLAIN, ao=0, emis='#fff0c0')
def shotD(t):
    z0, h0 = pa('zas'), pa('hvat'); F_ = Frame(); C = Cam(K(t, (0, 540), (h0 - .2, 560), (h0, 580, 'i'), (h0 + .25, 620, 'o')), K(t, (0, 960), (h0 - .2, 975), (h0 + .2, 960, 'o')), punch(t) * K(t, (0, 1.0), (h0 - .2, 1.07), (h0 - .04, 1.03), (h0 + .3, 1.16, 'o'))); F_.plate(living(3), mul(C.M(.8), T(0, 60)))
    j = K(t, (h0 - .16, 0), (h0 - .03, 1)); lp = clamp01((t - h0 + .03) / .36); sh = .8 * n1(t * 13, 2) * (1 - j); tug = K(t, (z0 + .30, 0), (z0 + .36, 1), (z0 + .44, 0), (z0 + .62, 0), (z0 + .68, 1.3), (z0 + .8, .5), (h0, 2.2)); bx, by = 770 + tug * 26 + 420 * ss(h0 - .02, h0 + .3, t), 1505
    # хвост и носок-приманка
    bigtail(F_, C, 1010 - 70 * ss(z0, z0 + .4, t) + 300 * ss(h0, h0 + .3, t), 1500, 300, t, 1., .8, 56, sp=1.6, bend=-1.0, dirn=-70)
    g = GB(); M = C.M(); hx_, hy_ = 330, 1205; g.stitch(arcp(hx_, hy_ + 10, (hx_ + bx) / 2 - 60, 1540 - 60 * tug, bx - 150, by - 40), '#f3e3c4', 6, (0, 0), M)
    F_.blob(*ap(M, bx, by + 10), 260, 36, .5); g2 = GB(); sock(g2, mul(M, T(bx, by), S(.95)), 'grey', [(-190, -50), (-90, -54 - 8 * tug), (20, -58 - 14 * tug), (110, -60), (196, -48)], lambda u: 124, 46); 
    yarn = skia.Path(); yarn.moveTo(hx_, hy_ + 14); yarn.quadTo((hx_ + bx) / 2 - 80, 1560 - 80 * min(tug, 1.2), bx - 176, by - 52); st_ = GB(); st_.a[:] = 1; st_.stitch(yarn, '#f7ecd4', 7, (0, 0), M); y0, x0, y1, x1 = 0, 0, H, W
    F_.cv.save(); F_.cv.concat(M); F_.cv.drawPath(yarn, paint('#2a1a20', .35, 8, blur_=4)); F_.cv.drawPath(yarn, paint('#efe0c0', 1, 6.5)); F_.cv.drawPath(yarn, paint('#c9b48a', .8, 2)); F_.cv.restore(); F_.put(g2.shade(DAY), (12, 20, 12, .4))
    # дети под пледом
    jx, jy = 250 * lp, -150 * math.sin(lp * math.pi * .7); cr = 1 - .10 * j * (1 - lp) + .10 * math.sin(lp * math.pi); Mk = mul(M, T(300 + jx, 1440 + jy + K(t, (0, 230), (.34, 0, 'b')) + 5 * sh), Ro(26 * lp), S(1 / cr ** .5, cr)); g = GB()
    def pl(c):
        for i in range(-6, 7):
            for k in range(-9, 3): c.drawRect(skia.Rect(i * 92, k * 92, i * 92 + 92, k * 92 + 92), paint(('#3f7f6d', '#d9843a', '#8e4b6a', '#e9dcc0')[(i * 3 + k * 5) % 4]))
    if lp < .02: g.add(curve([(-340, 20), (-336, -210), (-230, -380), (0, -420), (200, -390), (316, -200), (336, 20), (0, 40)], True, .5), '#8e4b6a', 90, Mk, KNIT, deco=pl, aos=24, seed=300)
    ky = -36 * 0
    doll(g, mul(Mk, T(-168, 60), S(.98)), 'girl', dict(lx=.75, ly=.25, ht=3 + 3 * sh, hx=2 * sh, mouth='wavy' if t < h0 - .05 else 'shout', op=.7, noarm=() if lp > .02 else ('L', 'R'), L=(-96, -120), R=(168, 26), bL=1, bR=-1, over=()), t)
    doll(g, mul(Mk, T(140, 100), S(.98)), 'boy', dict(ftL='bare', ftR='sock', lx=.7, ly=.3, ht=2 + 3 * sh, hx=3 * sh, mouth='flat' if t < h0 - .05 else 'shout', op=.9, noarm=() if lp > .02 else ('L', 'R'), L=(-110, -150), R=(190, -70), bL=1, bR=-1, over=('R',)), t)
    if lp < .02:      # плед закрывает всё ниже подбородков
        g.add(curve([(-348, 40), (-346, -150), (-256, -262), (-150, -268), (-20, -284), (120, -318), (236, -296), (322, -160), (340, 40), (0, 64)], True, .5), '#8e4b6a', 70, Mk, KNIT, deco=pl, aos=20, ao=.6, aod=(0, -10), seed=301); q = sh * 2; hand(g, Mk, 40 + q, -236, 74, 34, SKIN, seed=310); torch(g, Mk, 54 + q, -224, 36)
    F_.put(g.shade(DAY), (20, 26, 22, .4)); sw_ = K(t, (.10, 0), (.62, 1.12), (.80, 1)); wx, wy = ap(M, 300 + 104, 1440 - 186); tx, ty = ap(M, lerp(lerp(380, bx, sw_) + 16 * n1(t * 3.1, 7), 640, lp), lerp(1462 - 130 * math.sin(clamp01(sw_) * math.pi) + 8 * n1(t * 2.7, 8), 1250, lp))
    if lp < .02: cone(F_, wx, wy, tx, ty, 250)
    F_.lm = nightmap(tx, ty + 10, lerp(345, 620, lp) * C.z, lerp(225, 560, lp) * C.z, 1, rot=.12); 
    if lp < .02: # отсвет на лицах
        F_.lm = np.maximum(F_.lm, nightmap(*ap(M, 300, 1080), 380 * C.z, 260 * C.z, .62, hot=(.95, .78, .58)))
    F_.grade = 1; return F_
def hudD(F_, t): h0 = pa('hvat'); put_word(F_, 'ЗАСАДА…', 505, 712, 128, t - pa('zas') + .02, '#bcd3ff', '#1c2450', 0, out=h0 - t, kind='whisper', jit=1.); put_word(F_, 'ХВАТЬ!', 505, 700, 190, t - h0, '#ffcf4a', '#7a2030', -5)

# ================================================================= E: Мурка?!
def shotE(t):
    v = pa('vor'); F_ = Frame(); C = Cam(505, K(t, (0, 985), (v, 975), (v + .2, 975, 'b')), punch(t, .22, .22) * K(t, (0, 1.36), (v - .04, 1.40), (v + .18, 1.08, 'b'), (1.5, 1.12))); F_.plate(living(3), mul(C.M(.8), T(60, 40), S(1.1))); motes(F_, t, 14, 7, y=(900, 1500)); trem = n1(t * 24, 4) * 5 * (1 - ss(v, v + .3, t)); back = K(t, (v + .05, 0), (v + .25, 1, 'b')); pf = K(t, (0, .2), (.10, 1, 'o'), (v, .75), (1.4, .35))
    F_.blob(*ap(C.M(), 505, 1530), 320 * C.z, 60 * C.z, .55); g = GB(); w = math.sin(t * 6); murka(g, mul(C.M(), T(500 + trem, 1530), S(1.08, 1.08 * (1 + .05 * math.exp(-t * 9) * math.cos(t * 30)))), dict(sock='grey', hx=0 + trem * .4, ht=2 + 9 * back + 2 * w, hy=8 * back, lx=-.15 * back, ly=.15, ears=.15 + .7 * back, puff=pf, tail=[(108, -46), (196, -60), (262, -170), (258 + 10 * w, -330), (292 + 20 * w, -470)], sway=.35 + .65 * back), t); F_.put(g.shade(DAY), (30, 30, 22, .5))
    cx, cy = ap(C.M(), 512 + 10 * math.sin(t * 5), 1230); F_.lm = nightmap(cx, cy, 455 * C.z * (1 + .5 * math.exp(-t * 12)), 480 * C.z, 1, (.17, .20, .38), (1.14, 1.0, .78)); return F_
def hudE(F_, t): v = pa('vor'); put_word(F_, 'МУРКА?!', 505, 692, 160, t - pa('murka') - .02, '#ffcf4a', '#1c2450', -3, out=v - t); put_word(F_, 'ВОРИШКА!', 505, 700, 140, t - v, '#fff3d9', '#7a2030', 3)

# ================================================================= F: а в шкафу…
KIT = (('#8f8a86', 'navy', 344, 1292, .92), ('#5a4a46', 'pink', 664, 1292, .92), ('#e8903a', 'red', 196, 1530, 1.06), ('#fbf0dc', 'mint', 505, 1545, 1.06), ('#eebf8a', 'grey', 806, 1530, 1.06)); POP = (.0, .17, .31, .47, .62)
WL = Light(key=(-.25, -.5, .75), kc=(1.12, .90, .60), sky=(.38, .33, .30), gnd=(.34, .22, .14), rim=(.4, -.8), rc=(.55, .36, .18))
def nest(g, M):
    g.add(curve([(-500, 60), (-520, -70), (-400, -150), (0, -170), (400, -150), (520, -70), (500, 60), (0, 110)], True, .5), '#c9973f', 60, M, mat('weave', 2.2, .7, 5., .8, .4), aos=26, seed=400)
def nestf(g, M, y=0): 
    g.add(curve([(-540, 40), (-300, 6), (0, -6), (300, 6), (540, 40), (520, 210), (300, 250), (0, 262), (-300, 250), (-520, 210)], True, .56), '#d8a94f', 60, mul(M, T(0, y)), mat('weave', 2.6, .8, 6., .8, .4), aos=20, ao=.55, aod=(0, -8), seed=401); g.stitch([arcp(-500, 70 + k * 56, 0, 30 + k * 60, 500, 70 + k * 56) for k in range(3)], '#a8772c', 9, (26, 16), mul(M, T(0, y)))
def kittens(g, M, t, up, order=(0, 1, 2, 3, 4), look=None, mouth=None):
    for i in order: c, s_, x, y, k = KIT[i]; u = up(i); kitten(g, mul(M, T(x, y), S(k * (1 + .06 * (1 - min(u, 1))), k * lerp(.86, 1, min(1.1, u)))), c, s_, u, t, i, lx=(look(i) if look else .5 * math.sin(t * 1.3 + i * 2)), mouth=mouth(i) if mouth else 0., tilt=6 * math.sin(t * 1.1 + i * 1.9))
def doors(F_, C, o):
    """створки: o 0 — закрыто, 1 — распахнуты"""
    for side, sg in (('L', -1), ('R', 1)):
        im = ward_door(side)[0]; c = F_.cv; w = 700 * (1 - .86 * o); c.save(); c.concat(C.M(1.12)); x0 = 540 + sg * 0; e = 1 - .0
        if side == 'L': xh = -160; c.translate(xh, 0); c.scale((1 - .87 * o), 1)
        else: xh = 1240; c.translate(xh, 0); c.scale((1 - .87 * o), 1); c.translate(-700, 0)
        c.drawImageRect(im, skia.Rect.MakeWH(700, 2280), skia.Rect.MakeXYWH(0, Y0, 700, 2280), LIN, skia.Paint()); c.drawRect(skia.Rect(0, Y0, 700, 2280), paint((.08, .03, .04), .15 + .45 * o)); c.restore()
def shotF(t):
    p0 = pa('pyat'); F_ = Frame(); o = K(t, (.06, .02), (.16, .06), (p0 - .10, 1, 's')); C = Cam(505, K(t, (0, 1000), (p0, 1040), (pa('kazh') + .50, 1060), (pa('kazh') + .72, 1088, 'b'), (3.2, 1094)), punch(t) * K(t, (0, 1.0), (p0 + .7, 1.06), (pa('kazh') + .50, 1.09), (pa('kazh') + .72, 1.30, 'b'), (3.2, 1.36))); F_.plate(ward_in(), C.M(.8)); motes(F_, t, 26, 8, (1., .8, .5), .6); M = C.M()
    def up(i): u = (t - p0 + .03 - POP[i]) / .34; return 0 if u <= 0 else back_(u, 2.6)
    g = GB(); nest(g, mul(M, T(505, 1330))); F_.put(g.shade(WL), (0, 20, 30, .5)); g = GB(); kittens(g, M, t, up, look=lambda i: .55 * math.sin(t * 1.7 + i * 2.1), mouth=lambda i: .5 * max(0, math.sin((t - p0 - POP[i]) * 5)) if 0 < t - p0 - POP[i] < .62 else .55 * max(0, math.sin((t - pa('kazh') - .5) * 6 - i * 1.9)) if t > pa('kazh') + .5 else 0.); nestf(g, mul(M, T(505, 1492))); F_.put(g.shade(WL), (14, 22, 18, .42))
    if t < p0 + .4: doors(F_, C, o)
    F_.lm = np.full((4, 4), 1.) * lerp(.40, 1.0, ss(.15, p0, t))
    return F_
def hudF(F_, t): p0, k0 = pa('pyat'), pa('kazh') + .55; put_word(F_, 'А В ШКАФУ…', 505, 716, 118, t - pa('shk'), '#fff3d9', '#5b1f30', 0, out=p0 - .03 - t, kind='whisper'); badge(F_, '5', 214, 676, t - p0 + .02, '#c5383a') if t < k0 else None; put_word(F_, 'КОТЯТ!', 600, 676, 150, t - p0 - .34, '#ffcf4a', '#5b1f30', -2, out=k0 - t); put_word(F_, 'В НОСОЧКАХ!', 505, 634, 114, t - k0, '#fff3d9', '#1f6b60', -2)

# ================================================================= G: Мурка — мама
KG = ((320, 1650), (690, 1650), (128, 1520), (505, 1705), (882, 1520))
def shotG(t):
    m0 = pa('mama'); F_ = Frame(); C = Cam(505, K(t, (0, 1040), (2.3, 1050)), punch(t, .03) * K(t, (0, 1.03), (m0, 1.06), (2.3, 1.15))); F_.plate(ward_in(), C.M(.8)); motes(F_, t, 26, 9, (1., .8, .5), .6); M = C.M(); en = K(t, (0, 0), (.42, 1, 'b')); lick = max(0, math.sin((t - .55) * 7.5)) if .55 < t < m0 + .1 else 0; nz_ = K(t, (m0 - .1, 0), (m0 + .35, 1))
    g = GB(); nest(g, mul(M, T(505, 1400))); F_.put(g.shade(WL), (0, 20, 30, .5))
    hx_, hy_ = lerp(-150, 0, en) + 46 * lick, lerp(-60, 0, en) + 34 * lick + 16 * nz_; Mc = mul(M, T(505 + hx_ * .4, 1560)); g = GB(); cat_tail(g, M, [(830, 1560), (960, 1480), (1000, 1330), (930, 1200 + 14 * math.sin(t * 3)), (960 + 18 * math.sin(t * 3), 1070)], 66, 56, seed=61)
    F_.put(g.shade(WL), (12, 20, 18, .4)); g = GB()
    g.add(curve([(-170, -390), (0, -420), (170, -390), (290, -150), (280, 60), (-280, 60), (-290, -150)], True, .56), ORG, 90, Mc, mat(hair=1.5), aos=24, seed=62, deco=lambda c: [c.drawLine(sg * 330, -110 - j * 84, sg * (214 - j * 18), -90 - j * 84, paint(ORD, 1, 26)) for sg in (-1, 1) for j in range(3)]); g.add(curve([(0, -390), (84, -300), (86, -60), (0, 0), (-86, -60), (-84, -300)], True, .56), '#f4bd78', 50, Mc, mat(hair=1.3), ao=.1, seed=63)
    Mh = mul(M, T(505 + hx_, 1090 + hy_), Ro(7 * lick - 7 * nz_ + 2 * math.sin(t * 2), 0, 90)); lx_, ly_ = .45 * (1 - nz_), .30 + .30 * lick; cat_head(g, Mh, 156, lx=lx_, ly=ly_, seed=70, ears=.25 * nz_)
    if lick > .1: Mt = mul(Mh, T(lx_ * 156 * .34, 156 * .34 + ly_ * 34 - 3)); g.add(tube([(0, 16), (3, 26 + 26 * lick)], 30, 34), TONG, 12, Mt, SMOOTH, ao=.3, seed=99); cat_mouth(g, Mt, 36, th=8)
    pawY = 1478 + 4 * math.sin(t * 3)
    for sg in (-1, 1): g.add(tube([(505 + sg * 215, 1330), (505 + sg * 262, 1400), (505 + sg * lerp(300, 272, nz_), pawY)], 80, 72), ORG, 34, M, mat(hair=1.4), aos=14, seed=420 + sg); g.add(oval(505 + sg * lerp(300, 272, nz_), pawY + 6, 44, 38), WHT, 24, M, FELT, seed=424 + sg)
    for i in (2, 4, 0, 1, 3): c, s_, *_ = KIT[i]; x, y = KG[i]; near = math.exp(-((x - 690) / 120) ** 2) * lick; kitten(g, mul(M, T(x, y), S(.86)), c, s_, 1 - .05 * near, t, i, lx=clamp01(abs(505 - x) / 300) * (1 if x < 505 else -1) * .8, tilt=(505 - x) * .016 + 4 * math.sin(t * 1.3 + i * 1.9) + 6 * near)
    nestf(g, mul(M, T(505, 1560))); F_.put(g.shade(WL), (14, 22, 18, .42))
    # ладошка Юсуфа гладит Мурку по голове
    s_ = K(t, (m0 - .25, 0), (m0 + .15, 1, 's')); px = 1040 - 430 * s_ + 26 * math.sin((t - m0) * 5.2) * s_; py = 950 + 24 * s_ + 8 * math.cos((t - m0) * 5.2)
    if s_ > 0: g = GB(); sleeve_hand(g, M, (1330, 1230), (px + 190, 1040), (px + 34, py + 6), '#eaa928', KNIT, '#f6e3b8', w0=96, w1=80, r=46, ang=186, seed=440); F_.put(g.shade(WL), (10, 30, 14, .42))
    return F_
def hudG(F_, t): m0 = pa('mama'); put_word(F_, 'НЕ ВОРИШКА', 505, 680, 116, t - pa('nev') - .30, '#fff3d9', '#5b1f30', -2, out=m0 + .30 - t); put_word(F_, 'МАМА', 505, 690, 196, t - m0 - .33, '#ffcf4a', '#a8323a', -2)

# ================================================================= G2: взгляд из шкафа — не спеши обвинять
def shotG2(t):
    u0 = pa('uzn'); F_ = Frame(); C = Cam(505, K(t, (0, 1000), (2.8, 985)), punch(t, .03) * K(t, (0, 1.0), (2.8, 1.10))); F_.plate(living(5), mul(C.M(.7), T(-220, 120), S(1.25))); motes(F_, t, 22, 10, (1., .8, .5), .5); F_.cv.drawColor(sk((.03, .04, .12), .42)); M = C.M()
    turn = K(t, (.42, 0), (.66, 1, 'b')); hug = K(t, (1.02, 0), (1.42, 1, 'b')); nod = math.sin(t * 5) * 2; L = WL.cp(key=(0, .35, .9), kc=(.90, .74, .54), sky=(.26, .28, .40), gnd=(.55, .36, .20), rim=(-.8, -.4), rc=(.30, .36, .60), sheen=.9)
    g = GB(); doll(g, mul(M, T(500, 1800), S(1.12)), 'mom', dict(ly=.72, ht=nod * .8 + 3, lx=.15 * math.sin(t * 1.4), mouth='smile', L=(-150, 250), R=(150, 250), bL=1, bR=-1), t); F_.put(g.shade(L.cp(gain=.86)), (20, 26, 24, .4), blur_=1.1)
    g = GB(); doll(g, mul(M, T(762 - 26 * hug, 1950 + 62 * hug), S(1.40)), 'girl', dict(lean=-6 * hug, lx=lerp(.05, -.75, turn) + .35 * hug, ly=lerp(.95, .1, turn), ht=lerp(nod, -4, turn) - 5 * hug, mouth='o' if t < .5 else 'smile', op=.55, L=(-60 - 60 * hug, 130 - 20 * hug), R=(20, 150), bL=1), t)
    doll(g, mul(M, T(254 + 22 * hug, 2030 + 66 * hug), S(1.34)), 'boy', dict(lean=6 * hug, lx=lerp(.1, .78, turn) - .35 * hug, ly=lerp(.95, .15, turn), ht=lerp(-nod, 3 + 5 * math.sin(clamp01((t - .62) / .5) * math.pi) * 2.2, turn) + 5 * hug, mouth='o' if t < .5 else ('smile' if t > 1.05 else 'wavy'), op=.5, R=(90 + 126 * hug, 130 - 104 * hug), L=(-20, 190), bR=1 if hug > .3 else -1, over=('R',), haR=lerp(60, 14, hug)), t); F_.put(g.shade(L), (22, 28, 24, .4))
    kt = K(t, (u0 - .02, 0), (u0 + .28, 1, 'b2'))
    if kt > 0: g = GB(); kitten(g, mul(M, T(512 + 5 * math.sin(t * 5), lerp(2120, 1838, kt)), S(.94)), '#fbf0dc', 'mint', 1, t, 3, lx=.4 * math.sin(t * 3.4), mouth=.6 * max(0, math.sin((t - u0) * 7)), tilt=8 * math.sin(t * 4)); F_.put(g.shade(L), (12, 20, 16, .42))
    # передний план: край шкафа, корзина, ушки котят — не в фокусе
    Mf = C.M(1.35); g = GB(); g.add(rect(-200, 1700, 1280, 2300, 0), '#7a4224', 40, Mf, WOOD, ao=0); F_.put(g.shade(WL.cp(gain=.5)), (0, -20, 30, .5), blur_=8); g = GB(); nestf(g, mul(Mf, T(505, 1660)))
    for i, (c, x, y) in enumerate((('#e8903a', 170, 1650), ('#8f8a86', 700, 1712), ('#eebf8a', 905, 1652))): cat_head(g, mul(Mf, T(x + 8 * math.sin(t * 2 + i * 2), y + 6 * math.sin(t * 3 + i)), Ro(6 * math.sin(t * 1.7 + i * 2))), 96, c, ORD if i == 0 else shadec(c, .8), c, seed=500 + i * 9, nom=True, stripes=i != 1)
    cat_tail(g, Mf, tailpts(330, 1760, 205, t, 1., .3, -96, 20), 70, 60, seed=61); F_.put(g.shade(WL.cp(gain=.62)), (0, -14, 26, .4), blur_=7)
    g = GB(); [g.add(rect(x0, -300, x1, 2300, 0), '#7a4224', 40, C.M(1.2), WOOD, ao=0) for x0, x1 in ((-260, 26), (1000, 1340))]; F_.put(g.shade(WL.cp(gain=.55)), (0, 0, 34, .5), blur_=8); return F_
def hudG2(F_, t): u0 = pa('uzn'); put_word(F_, 'НЕ СПЕШИ', 505, 652, 108, t - pa('nesp') - .02, '#fff3d9', '#5b1f30', -2, out=u0 - .02 - t); put_word(F_, 'ОБВИНЯТЬ', 505, 772, 122, t - pa('nesp') - .55, '#ff9d7a', '#5b1f30', 1, out=u0 - .02 - t); put_word(F_, 'СНАЧАЛА', 505, 632, 106, t - u0, '#fff3d9', '#1f6b60', -2); put_word(F_, 'УЗНАЙ!', 505, 756, 146, t - u0 - .38, '#ffcf4a', '#1f6b60', 1)

# ================================================================= H: улики — хвост был в каждом кадре
def photo(i):
    nm = f'photo{i}_v2'; fn = os.path.join(CD, nm + '.png')
    if not os.path.exists(fn):
        sid, tt, box = PH_[i]; im = SH[sid][0](tt).finish(seed=1); x, y, w, h = box; c = cv2.resize(im[y:y + h, x:x + w], (330, 385), interpolation=cv2.INTER_AREA); g = GB(420, 520); g.add(rect(12, 12, 408, 508, 5), '#f8f0de', 7, None, mat(ta=.2, bk=1., hair=0), ao=0); o = g.shade(DAY, bbox=False)[0]; o[45:430, 45:375, :3] = c; save_plate(nm, o)
    return to_img(cv2.cvtColor(cv2.imread(fn, cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA))
PH_ = (('B1', 1.60, (640, 860, 440, 513)), ('B2', .30, (440, 240, 540, 630)), ('B4', .60, (640, 960, 440, 513))); RING = ((252, 262), (206, 292), (276, 246))
POSH = ((268, 1056, -7), (752, 1092, 6), (508, 1438, -3))
def shotH(t):
    F_ = Frame(); C = Cam(540, 1000, punch(t) * K(t, (0, 1.0), (1.7, 1.07)), K(t, (0, -1.), (1.7, 1.))); F_.plate(cork(), C.M()); M = C.M()
    # красная нить между уликами
    F_.cv.save(); F_.cv.concat(M); pr = K(t, (.1, 0), (.75, 1)); q = spline([(272, 858), (500, 910), (738, 894), (650, 1060), (500, 1198)], 14); q = q[:max(2, int(len(q) * pr))]
    tht = lambda: [F_.cv.drawPath(curve(q, False), paint('#3a1010', .35, 9, blur_=5)), F_.cv.drawPath(curve(q, False), paint('#d23b34', 1, 7)), F_.cv.drawPath(curve(q, False), paint('#f08a7a', .7, 2))]
    for i, (x, y, a) in enumerate(POSH):
        ti = t - (.02, .20, .40)[i]
        if ti < 0: continue
        k = 1.07 * lerp(1.7, 1, out_(ti / .16)) ; al = clamp01(ti / .06); im = photo(i); F_.cv.save(); F_.cv.translate(x, y); F_.cv.rotate(a + 10 * (1 - out_(ti / .2))); F_.cv.scale(k, k); F_.cv.drawRect(skia.Rect(-200, -245, 208, 262), paint((.12, .04, .03), .5 * al, blur_=16)); p = skia.Paint(); p.setAlphaf(al); F_.cv.drawImageRect(im, skia.Rect.MakeWH(420, 520), skia.Rect(-210, -260, 210, 260), CUB, p)
        # обводим хвост ниткой
        rr = clamp01((ti - .22) / .30)
        if rr > 0: rx, ry = RING[i]; rx, ry = rx - 210, ry - 260; pth = skia.Path(); pth.addArc(skia.Rect(rx - 112, ry - 146, rx + 112, ry + 146), -100, 359.5 * rr); F_.cv.drawPath(pth, paint('#3a1010', .6, 19, blur_=5)); F_.cv.drawPath(pth, paint('#fff3d9', 1, 14)); F_.cv.drawPath(pth, paint('#ffcf2e', 1, 9))
        F_.cv.restore()
    F_.cv.restore(); g = GB()
    for i, (x, y, a) in enumerate(POSH):
        ti = t - (.02, .20, .40)[i]
        if ti > .05: g.add(oval(x, y - 262, 20, 20), ('#ffcf4a', '#1f8a70', '#2d5d8f')[i], 18, M, mat('felt', 1, .1, .5, 0, .3, .8), ao=0)
    F_.put(g.shade(DAY), (8, 14, 8, .5)); return F_
def hudH(F_, t): put_word(F_, 'ХВОСТ', 330, 586, 124, t - .30, '#ffcf4a', '#7a2030', -3); put_word(F_, 'ЗАМЕТИЛИ?', 600, 694, 100, t - .85, '#fff3d9', '#7a2030', 2)

SH = dict(A=(shotA, hudA, {}), B1=(shotB1, hudB1, {}), B2=(shotB2, hudB2, {}), B3=(shotB3, hudB3, {}), B4=(shotB4, hudB4, {}), C=(shotC, hudC, {}), D=(shotD, hudD, {}), E=(shotE, hudE, {}), F=(shotF, hudF, {}), G=(shotG, hudG, {}), G2=(shotG2, hudG2, {}), H=(shotH, hudH, {}), Z=(lambda t: shotA(t - (TOT - SHT['Z'])), lambda F_, t: hudA(F_, t - (TOT - SHT['Z'])), {}))
def which(T): k = max(i for i, s in enumerate(TL['shots']) if s['t0'] <= T + 1e-6); return ORDER[k], T - TL['shots'][k]['t0']
def frame(f, hud=True, seed=None):
    T = f / 30.; sid, t = which(T); fn, hd, kw = SH[sid]; F_ = fn(t); lm = getattr(F_, 'lm', None); dark = sid in ('D', 'E')
    im = F_.finish(seed=int(f) if seed is None else seed, lightmul=lm, gobo=.0 if dark or sid in ('F', 'G', 'G2', 'H') else .10, t=T - (TOT if sid == 'Z' else 0), expo=1.09 if not dark else 1.12, grade=((.0, .006, .02), (1.02, 1., .97)) if not dark else ((.0, .006, .028), (1.03, 1., .95)), vig=.42)
    return hud_on(im, f) if hud else im
def hud_on(im, f):
    """надписи поверх, свет сцены их не трогает"""
    sid, t = which(f / 30.); b = np.ascontiguousarray(np.dstack([im, np.full((H, W), 255, np.uint8)])); X = Frame.__new__(Frame); X.fr = b; X._s = surf(b); X.cv = X._s.getCanvas(); SH[sid][1](X, t); return b[..., :3]
# окна быстрых движений: там кадр усредняется из трёх подкадров (смаз как у камеры)
FAST = [(SHT['A'] + .02, SHT['A'] + .50), (SHT['B1'] + pa('n1') - .06, SHT['B1'] + pa('n1') + .16), (SHT['B2'] + pa('papa') + .38, SHT['B2'] + pa('papa') + .62), (SHT['B2'] + pa('papa') + .82, SHT['B2'] + pa('papa') + 1.0), (SHT['B3'] + pa('n34') - .02, SHT['B3'] + pa('n34') + .80), (SHT['B4'] + pa('ded') + .52, SHT['B4'] + pa('ded') + .90), (SHT['D'] + pa('hvat') - .10, SHT['D'] + pa('hvat') + .36), (SHT['E'] + pa('vor') - .02, SHT['E'] + pa('vor') + .16), (TOT - .24, TOT)]
def frame_mb(f):
    T = f / 30.
    if not any(a <= T <= b for a, b in FAST): return frame(f)
    sid = which(T)[0]; acc = 0; n = 0
    m = 9 if sid == 'B2' else 5
    for d in np.linspace(-.34, .34, m).tolist():
        if f + d < 0 or which((f + d) / 30.)[0] != sid: continue
        acc = acc + frame(f + d, hud=False, seed=f).astype(np.float32); n += 1
    return hud_on(np.clip(acc / n + .5, 0, 255).astype(np.uint8), f)
if __name__ == '__main__':
    import time
    for a in sys.argv[1:]:
        t0 = time.time(); T_ = float(a) if ':' not in a else SHT[a.split(':')[0]] + float(a.split(':')[1]); im = frame(round(T_ * 30)); cv2.imwrite(f'test/f{T_:06.2f}.jpg', im[..., ::-1], [1, 92]); print(a, round(time.time() - t0, 2), flush=True)
