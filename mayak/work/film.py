# -*- coding: utf-8 -*-
"""Постановка всех сцен. Каждая функция sNN(t) -> кадр RGB; t — время от начала сцены (может быть чуть < 0 в переходе)."""
from stage import *
TITLE, END = TL['title'], TL['end']

def rays_(td, k=.45, x=None): sx = TOD[td]['sun'][0] * PW - PAD if x is None else x; return (sx, TOD[td]['sun'][1] * 640 if TOD[td]['sun'][1] < 2 else TOD[td]['sun'][1], k, '#ffcf90')
def jarfn(s=.55, lid=1., glow=1., n=7, oil=0., dy=36, t=0., dx=0): return lambda g, hh, h: jar(g, hh[0] + dx, hh[1] + dy, s, lid, glow, t, n, oil)
def look2(F, a, b): return math.atan2(b[1] - a[1], b[0] - a[0])

# ================================================================ заставка
TLINES = (('Маяк', 130, 330, 235), ('и светлячки', 190, 520, 178))
def title(t):
    F = Frame(t); cam = lerp(-70, 10, sm((t + 1) / 9))
    cape_stage(F, t, 'night', cam, 1., None, az=.2 + t * .62, bk=.85); letters(F, t, TLINES, .35, 5.5); VF(120, 9).draw(F, t, .8 * ss(-.2, 1.5, t), cam, (.5, 1.6), light=.3, over=lambda i, x, y: (x, y + 190))
    return F.finish(bloom=.75, zoom=1.05 - .04 * sm(t / 7), focus=(1000, 540), fade=ss(-.1, .9, t))

# ================================================================ 0. мыс
def s00(t):
    def part(td, **k):
        F = Frame(t); cam = lerp(-150, 40, sm((t + 1) / 13)); 
        if td == 'gold': cape_stage(F, t, td, cam, gull=5, boats=[dict(x=520 + t * 9 - cam * .5, y=742, S=120, sail=1.)])
        elif td == 'dusk': cape_stage(F, t, td, cam, w_=1)
        else:
            off = ss(15.7, 16.9, t); lit = ss(9.4, 10.4, t) * (1 - off); az = .35 + (t - 9) * .55; w_ = None if off < .5 else None
            def mid(F, l, x0):
                if off > 0: F.img(cape('night', 0, 0)[0], x0, 0, off)
            fk = ss(18.4, 20.6, t); up = 260 * (1 - ss(18.4, 21.5, t))
            cape_stage(F, t, td, cam, lit, None, az=az if lit > 0 else None, bk=lit, mid=mid, fg=None)
            if fk > 0: VF(150, 5).draw(F, t, fk, cam, (.35, 1.0), light=.5 * fk, over=lambda i, x, y: (x, y + 60 + up * (1 + rnd(i, 3))))
            if t > 21.6:       # «почти светлячки»: из травы выглядывает мальчик с банкой
                k = back(clamp01((t - 22.0) / .42), 2.2) * (1 - ss(24.3, 24.75, t)); yb = lerp(1500, 1150, k); p = tl(t, [(21, still(sf=62, ef=50, sb=40, eb=60, neck=-4, look=.5, mouth='smile')), (22.9, still(sf=62, ef=50, sb=40, eb=60, neck=4, look=.05, mouth='o'), .16), (23.7, still(sf=56, ef=70, sb=40, eb=60, neck=12, look=.3, mouth='wavy', lean=8), .2)])
                boy.draw(F.cv, 470, yb, 500, p, LT('night', pt(620, yb - 290, .6, 240)), t=t, held=jarfn(.95, 1, 1, 9, dy=46, t=t), shadow=0); F.light(620, yb - 300, 220, (1, .75, .35), .9 * k)
            foreg(F, t, td, 'left', cam, 10)
            if fk > 0: VF(150, 5).draw(F, t, fk, cam, (1.0, 9), light=.4 * fk, over=lambda i, x, y: (x, y + 60 + up * (1 + rnd(i, 3))))
            return F.finish(bloom=.75, fade=1 - .22 * off * (1 - fk), sat=1.06 - .2 * off * (1 - fk), zoom=1 + .06 * ss(20, 24, t), focus=(560, 700))
        return F.finish(rays=rays_(td, .5) if td == 'gold' else rays_(td, .25), bloom=.6)
    a, b = ss(7.9, 9.0, t), ss(9.1, 10.3, t)
    if b >= 1: return part('night')
    if b > 0: return mix(part('dusk'), part('night'), b)
    if a >= 1: return part('dusk')
    if a > 0: return mix(part('gold'), part('dusk'), a)
    return part('gold')

# ================================================================ 1. на маяке жили трое
def s01(t):
    F = Frame(t); L = LT('morn'); td = 'morn'; bx = 1016; bank = 818
    st1, back1, st2 = 11.35, 13.1, 14.35        # кража, возвращение, вторая кража
    def mid(F):
        # дедушка протирает фонарь
        rub = math.sin(t * 7) * (1 if t < 11.2 else 0); lk = ss(11.5, 11.9, t)
        pd = tl(t, [(-1, lambda q: anim.layer(anim.idle(t), sf=40, ef=50, sb=46, eb=36, neck=12, mouth='smile', look=.7)), (11.5, still(sf=30, ef=40, sb=46, eb=34, neck=2, look=.95, mouth='o'), .2), (13.0, still(sf=30, ef=40, sb=46, eb=34, neck=9, look=.8, mouth='smile')), (14.45, still(sf=60, ef=70, sb=46, eb=34, neck=-4, look=.95, mouth='grin'), .2)])
        cv = F.cv; o = ded.place(1370, 926, 455, pd, -1); lx, ly = o['hb'][0] - 26, o['hb'][1] - 10
        ded.draw(cv, 1370, 926, 455, pd, L, face=-1, t=t, heldb=lambda g, hh, h: lantern(g, hh[0], hh[1] - 6, 1.05, .15), reach={'f': (lx - 6 + 6 * rub, ly + 62 + 14 * rub)} if t < 11.4 else None)
        # миска на лавке
        fish = 2 if t < st1 else 1 if t < st2 else 0; sprite(cv, bx - 80, bank - 90, bx + 80, bank + 10, L, lambda g: bowl_fish(g, bx, bank, .95, fish))
        # Салим несёт кувшин с маслом
        x = mv((-1, 40), (.4, 150), (6.9, 610), e='linear')(t); w = t < 6.9
        pb = tl(t, [(-1, lambda q: anim.layer(anim.walk(t, .92, 20), sf=40, ef=70, sb=34, eb=78, lean=-3 + 4 * math.sin(t * 5.8), mouth='smile')), (6.9, still(sf=38, ef=60, sb=30, eb=70, lean=16, neck=8, hf=20, kf=34, hb=14, kb=34, mouth='smile'), .3), (7.7, P_(anim.proud, mouth='smile'), .35), (11.5, P_(anim.surprise, look=.9, mouth='o'), .15), (12.4, still(look=.6, mouth='smile', neck=-3)), (13.2, still(look=.95, neck=6, lean=8, mouth='o')), (14.45, P_(anim.laugh, mouth='grin'), .2)])
        jugdown = t > 7.35
        o = boy.draw(cv, x, 938, 322, pb, L, t=t, flow=.3 if w else .12, held=None if jugdown else lambda g, hh, h: oilcan(g, hh[0] - 4, hh[1] + 44, .92, 6 * math.sin(t * 5.8)), shadow=.4)
        if jugdown: u = ss(7.35, 7.6, t); jx, jy = 702, lerp(884, 946, u); sprite(cv, jx - 90, jy - 120, jx + 90, jy + 10, L, lambda g: oilcan(g, jx, jy, .92, 0), shadow=(jx, jy, 40, .3)); puff(F, jx, jy, (t - 7.55) / .7, 30)
        # Финик
        gf = lambda g, q, s: (fishy(g, q[0] + 12, q[1] + 4, .95, 6 * math.sin(t * 14), 1))
        gfl = lambda g, q, s: (fishy(g, q[0] - 12, q[1] + 4, .95, 6 * math.sin(t * 14), -1))
        cy = 952
        if t < 10.9: cat(cv, 950, cy, 124, 'sit', t, L, head=(10 * n1(t * .6, 3) + (16 * math.sin((t - 9.3) * 4.2) if 9.3 < t < 10.6 else 0), -4), shadow=.35)
        elif t < st1: u = (t - 10.9) / (st1 - 10.9); cat(cv, lerp(950, 990, sm(u)), cy - 74 * math.sin(math.pi * .5 * sm(u)), 124, 'hang', t, L, head=(0, 10), shadow=0)
        elif t < 12.7: u = t - st1; cat(cv, 985 - 760 * (u ** 1.15), cy - 70 * max(0, 1 - u / .28) ** 1.0, 124, 'run', t, L, face=-1, held=gfl, shadow=.3); puff(F, 960, cy, (t - st1 - .25) / .7, 40)
        elif t < st2 - .5: u = (t - 12.7) / (st2 - .5 - 12.7); xx = lerp(-90, 930, u); cat(cv, xx, cy, 124, 'run', t, L, face=1, shadow=.3)
        elif t < st2: u = (t - st2 + .5) / .5; cat(cv, lerp(930, 990, sm(u)), cy - 74 * math.sin(math.pi * .5 * sm(u)), 124, 'hang', t, L, head=(0, 10), shadow=0)
        else: u = t - st2; cat(cv, 985 - 760 * (u ** 1.15), cy - 70 * max(0, 1 - u / .28), 124, 'run', t, L, face=-1, held=gfl, shadow=.3); puff(F, 960, cy, (t - st2 - .25) / .7, 40)
        for ts in (st1, st2):          # миска подпрыгивает
            pass
    cam = lerp(-60, 20, sm((t + 1) / 10)); F.cv.save(); F.cv.translate(0, 0)
    yard_stage(F, t, td, 0, mid=mid, cl=1, gull=3); F.cv.restore()
    return F.finish(rays=rays_(td, .35, 330), bloom=.5, zoom=1.02 + .13 * ss(8.6, 10.2, t), focus=(lerp(900, 960, ss(8.6, 10, t)), 930))

# ================================================================ 2–3. причал днём
BX, BY, BS = 1450, 905, 540
def ded_in_boat(t, pd, L, face=-1, held=None, x=0, y=0):
    return lambda cv, sx, sy, u: ded.draw(cv, sx + x, sy + 26 + y, 415, pd, L, face=face, t=t, shadow=0, held=held)
def boy_pier(F, t, p, x=905, face=1, L=None, h=305, **k): return boy.draw(F.cv, x, 812, h, p, L or LT('day'), face=face, t=t, **k)
def s02(t):
    F = Frame(t); td = 'day'; L = LT(td); ph = SC['pier_trust']['ph']; on = talkin(ph, (2, 3, 4, 5))
    hb = lambda g, hh, h: basket(g, hh[0], hh[1] + 122 * .62, .62)
    in_boat = t >= 5.0
    # в лодку: шаг с причала
    if not in_boat: bd = None
    def boatf(F, s):
        sq = 9 * damp(t - 6.25, 1, .8, 1.4); u = clamp01((t - 5.0) / 1.25); px = lerp(1035 - BX, -34 / 200 * BS, sm(u)); 
        if in_boat:
            if u < 1: pd = anim.layer(anim.walk(t, .8, 26), look=.6); xx = px - (-34 / 200 * BS); yy = lerp(-70, 0, sm(u)) - 58 * math.sin(math.pi * u); f = 1; held = None
            else:
                pt_ = ss(11.9, 12.4, t) * (1 - ss(14.1, 14.6, t)); pd = tl(t, [(6, lambda q: gest(t, 1. if on(t) else 0., mouth='smile')), (11.9, lambda q: anim.layer(gest(t, 1. if on(t) else 0.), sf=96, ef=8, look=.9), .4), (14.4, lambda q: gest(t, 1. if on(t) else 0., mouth='smile'), .4), (21.3, lambda q: anim.layer(gest(t, 1. if on(t) else 0.), sf=62, ef=100, lean=5), .4)]); xx = yy = 0; f = lerp(1, -1, sm((t - 6.3) / .4)); f = f if abs(f) > .15 else .15; held = None
        sboat(F, s, BX, BY, BS, t, L, dy=sq, rock=.55, lamp=.2, ded_fn=ded_in_boat(t, pd, L, f, held, xx, yy) if in_boat else None)
    def mid(F, s):
        xb = mv((-1, 40), (4.6, 800), e='linear')(t) + 105 * ss(4.6, 5.6, t); pb = tl(t, [(-1, lambda q: anim.walk(t, 1.0, 22, mouth='smile')), (5.4, still(mouth='smile', neck=-7, look=.8)), (12.2, still(mouth='o', neck=-4, look=.3)), (13.1, still(mouth='smile', neck=-7, look=.8)), (15.6, lambda q: anim.add(still(mouth='smile', look=.8)(q), neck=9 * abs(math.sin(q * 4)) if q < 1.6 else -6)), (20.6, lambda q: anim.add(still(mouth='smile', look=.8)(q), neck=9 * abs(math.sin(q * 4)) if q < 1.5 else -6)), (22.4, still(mouth='line', neck=-6, look=.8))])
        cat(F.cv, mv((.8, -80), (5.8, 715), e='linear')(t), 815, 96, 'walk' if t < 5.8 else 'sit', t, L, head=(6 * n1(t * .5, 2), 0)); boy_pier(F, t, pb, xb, L=L, flow=.25 + .15 * math.sin(t * .8))
        if not in_boat:
            xd = mv((-1, 190), (5.0, 1035), e='linear')(t); ded.draw(F.cv, xd, 812, 425, anim.layer(anim.walk(t, .85, 21), sb=10, eb=8, mouth='smile'), L, t=t, held=hb)
    pier_stage(F, t, td, 0, mid=mid, boat_=boatf, gull=5)
    # картинки-мысли
    def b1(cv, x, y, r):
        bstars(cv, 14, r); u = clamp01((t - 15.2) / 1.6); LL = LT('night', pt(x, y, .5, 200)); sprite(cv, x - r, y - r, x + r, y + r, LL, lambda g: (g.add(curve([(x - 34, y + r * .84), (x - 40, y + r * .3), (x - 62, y + r * .12), (x + 62, y + r * .12), (x + 40, y + r * .3), (x + 34, y + r * .84)], True, .3), '#b98a3c', R=26, spec=.8, ao=.3), g.add(rrect(x - 74, y + r * .06, x + 74, y + r * .18, 5), '#c99a48', R=8, spec=.8, ao=.3), oilcan(g, x + 62, y - 26, .95, -48 + 6 * math.sin(t * 3))))
        q = paint('#f0bb4a', 1., 8); 
        if t > 15.3: cv.drawPath(curve([(x - 22, y - 50), (x - 30, y - 30), (x - 30, y + r * .08)], False), q)
    def b2(cv, x, y, r):
        u = ss(16.7, 18.6, t); q = skia.Paint(); q.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, y + 30)], [sk(mixc('#5b3f86', '#0a1638', u)), sk(mixc('#ff9a5c', '#1f3a70', u))])); cv.drawRect(skia.Rect.MakeWH(2 * r + 10, y + 30), q); cv.drawCircle(x - 60, y + 6 + 90 * u, 30, paint('#ffe2a0', 1, blur_=2)); 
        if u > .5: bstars(cv, 16, r)
        cv.drawRect(skia.Rect(0, y + 30, 2 * r + 10, 2 * r + 10), paint(mixc('#7a4a80', '#0c2142', u))); lit = ss(18.9, 19.6, t); sprite(cv, x - 60, y - r, x + r, y + r, LT('night') if u > .5 else LT('dusk'), lambda g: lighthouse(g, x + 48, y + 60, 178, lit, lit)); 
        if lit > 0: q = paint('#ffd88a', .45 * lit, blur_=9); q.setBlendMode(PLUS); cv.drawPath(poly([(x + 44, y - 84), (x - r * 1.1, y - 130 + 10 * math.sin(t)), (x - r * 1.1, y - 60 + 10 * math.sin(t))]), q); cv.drawCircle(x + 48, y - 83, 24, q)
    def b3(cv, x, y, r):
        bstars(cv, 18, r); cv.drawRect(skia.Rect(0, y + 20, 2 * r + 10, 2 * r + 10), paint('#0a1c3a')); [cv.drawPath(curve([(-10, y + 34 + i * 18), (x * .5, y + 30 + i * 18 + 4 * math.sin(t * 2 + i)), (x, y + 35 + i * 18), (x * 1.5, y + 30 + i * 18), (2 * r + 10, y + 34 + i * 18)], False), paint('#3b629a', .5, 2)) for i in range(5)]; boat(cv, x, y + 44, 150, t, LT('night'), -1, lamp=1)
    a1, a2, a3 = pulse(t, 15.0, 16.35, .35), pulse(t, 16.9, 20.6, .4), pulse(t, 21.7, 24.4, .4); q = (1240, 470)
    for a, fn in ((a1, b1), (a2, b2), (a3, b3)): bubble(F, 960, 300, 168, a, fn, tail=q)
    z = 1 + .12 * ss(6.2, 9, t) * (1 - ss(14.3, 15.4, t)) + .03 * ss(14.4, 16, t); return F.finish(rays=rays_(td, .25, 1470), bloom=.5, zoom=z, focus=(1080, 700))

def s03(t):
    F = Frame(t); td = 'day'; L = LT(td); ph = SC['pier_promise']['ph']; on = talkin(ph, (3, 4)); X0 = 985
    grab, saved = 8.75, 11.0
    # Салим: клятва -> гордость -> качнулся -> кот -> спасён
    tip = 0.
    if 4.6 < t < grab: k = (t - 4.6) / (grab - 4.6); tip = -7 * ss(4.6, 5.6, t) + 9 * math.sin((t - 5.6) * 6.2) * ss(5.6, 6.4, t) + 34 * sm((t - 7.0) / 1.7) ** 1.3
    elif grab <= t < saved: tip = 38 + 5 * damp(t - grab, 1, 1.5, 2.2) - 38 * sm((t - 9.9) / 1.0)
    tip = tip if t < saved else 0; xb = X0 + 50 * ss(5.2, 7.8, t) - 60 * ss(9.9, 11.0, t)
    flail = lambda q: anim.pose(sf=120 + 60 * math.sin(t * 15), sb=-120 + 60 * math.sin(t * 15 + 1.4), ef=8, eb=8, lean=0, neck=-8, hf=6 + 16 * math.sin(t * 11), kf=10, hb=-10, kb=20, mouth='o', look=.7, ff=-18, fb=-18)
    pb = tl(t, [(-1, still(sf=62, ef=118, neck=-3, mouth='open', talk=1 if .5 < t < 1.9 else 0, look=.8)), (2.2, P_(anim.proud, mouth='smile'), .5), (4.4, lambda q: anim.layer(anim.proud(q), lean=-14, neck=-22, ff=-22, fb=-22, sq=1.05, mouth='smirk'), .8), (6.0, flail, .35), (grab, lambda q: anim.pose(sf=70 + 18 * math.sin(t * 8), sb=-60, ef=10, eb=12, neck=6, mouth='wavy', look=.6, hf=-4, hb=-14, kf=4, kb=6), .2), (saved, P_(anim.oops_freeze, mouth='wavy'), .2), (11.8, still(mouth='smile', neck=-5, look=.8), .4), (13.9, still(sf=66, ef=30, sb=48, eb=44, mouth='smile', neck=-4, look=.9), .5), (16.2, still(sf=54, ef=78, sb=42, eb=84, neck=14, mouth='smile', look=.8), .5), (18.3, lambda q: anim.pose(sf=40, ef=50, sb=168, eb=-18 + 26 * math.sin(q * 8), neck=-6, mouth='smile', look=.75), .4)])
    jarred = 14.7
    def boatf(F, s):
        gx = BX + 640 * ss(18.2, 23.2, t) * 1.0 + 20 * ss(17.8, 18.4, t); pd = tl(t, [(-1, still(mouth='smile', look=.8, neck=3)), (5.6, still(sf=70, ef=20, sb=50, eb=30, mouth='o', look=.9, lean=10), .3), (11.0, still(mouth='smile', look=.8)), (12.0, lambda q: gest(t, 1. if on(t) else 0., mouth='smile')), (13.7, lambda q: anim.layer(gest(t, 1. if on(t) else 0., mouth='smile'), sf=78, ef=6, lean=9), .5), (jarred + .1, lambda q: anim.layer(gest(t, 1. if on(t) else 0., mouth='smile'), sf=60, ef=110), .5), (18.0, P_(anim.wave, mouth='smile'), .5)])
        held = (lambda g, hh, h: lantern(g, hh[0], hh[1], .8, .9)) if 12.6 < t < jarred else None
        sboat(F, s, gx, BY, BS, t, L, rock=.6, lamp=.2, wake=ss(18.4, 19.4, t), ded_fn=ded_in_boat(t, pd, L, -1, held))
    def mid(F, s):
        cx = mv((7.6, 700), (8.55, 835), e='linear')(t); has = grab - .12 <= t < saved
        def dr():
            tail = None
            if has: tail = unrot(xb, 806, tip, (cx + 28 - (26 * sm((t - 9.9) / 1.) if t > 9.9 else 0) + 2 * math.sin(t * 20), 762))
            return boy_pier(F, t, pb, xb, L=L, flow=.3, tail=tail, held=(lambda g, hh, h: lantern(g, hh[0], hh[1], .8, .9)) if t >= jarred else None, shadow=.4 if abs(tip) < 6 else .15)
        rotated(F, xb, 806, tip, dr)
        md = 'sit' if t < 7.6 else 'run' if t < grab - .12 else 'hang' if t < saved else 'sit'; cat(F.cv, cx - (26 * sm((t - 9.9) / 1.) if t > 9.9 else 0) + (10 * math.sin(t * 20) * .2 if has else 0), 815, 98, md, t, L, head=(0, 0 if md != 'sit' else 6 * n1(t, 4)))
        if has: puff(F, cx + 40, 818, (t - 9.95) / .9, 34, '#e8dfc8')
    pier_stage(F, t, td, 0, mid=mid, boat_=boatf, gull=4)
    z = 1.05 + .13 * ss(2.0, 5.5, t) * (1 - ss(11.5, 12.6, t)) + .07 * ss(12.2, 14, t) * (1 - ss(17.6, 18.8, t)); return F.finish(rays=rays_(td, .25, 1470), bloom=.5, zoom=z, focus=(1060, 700), shake=(0, 4 * damp(t - grab, 1, 6, 5)))

# ================================================================ 4. «потом»
def s04(t):
    def part(td, act):
        F = Frame(t); L = LT(td)
        def mid(F):
            jx, jy = 1230, 940; sprite(F.cv, jx - 100, jy - 130, jx + 100, jy + 10, L, lambda g: oilcan(g, jx, jy, 1.15, 5 * damp((t - 2.6) if act == 0 else (t - 8.0) if act == 1 else (t - 10.6), 1, 3, 3)), shadow=(jx, jy, 48, .35)); act_[act](F, L)
        yard_stage(F, t, td, 0, mid=mid, gull=3 if td != 'dusk' else 0); return F.finish(rays=rays_(td, .4, None if td == 'gold' else 420), bloom=.55, zoom=1.03 + .02 * sm(t / 15), focus=(900, 800))
    def a0(F, L):      # машет рукой на кувшин и валится в траву
        fx = lerp(1, -1, sm((t - 2.9) / .4)); fx = fx if abs(fx) > .15 else .15
        p = tl(t, [(-1, still(mouth='smile', look=.8, neck=6)), (1.7, lambda q: anim.pose(sf=58 + 46 * math.sin(q * 7) * math.exp(-q), ef=50, neck=-10, lean=-6, mouth='smile', look=.3), .3), (3.2, lambda q: anim.pose(lean=-30, sf=-38, ef=4, sb=-46, eb=4, hf=82, kf=26, hb=78 + 6 * max(0, math.sin(t * 2.4)), kb=8, ff=4, mouth='smile', look=.5, neck=2 + 5 * math.sin(t * .9)), .5)])
        boy.draw(F.cv, 800, 950, 330, p, L, face=fx if t < 3.3 else -1, t=t); cat(F.cv, 560, 952, 104, 'lie' if t > 3.6 else 'sit', t, L)
        for i in range(3): butter(F, 640 + 190 * i + 60 * math.sin(t * .9 + i * 2), 640 + 50 * math.cos(t * 1.1 + i), 16, t + i, ('#f6c04a', '#ef8fb0', '#8fc0f0')[i])
    def a1(F, L):      # змей
        q = t - 5.8; kx, ky = 420 + 90 * math.sin(q * 1.1), 250 + 46 * math.cos(q * 1.5); p = tl(t, [(5, lambda z: anim.pose(sf=128 + 8 * math.sin(t * 3), ef=20, sb=70, eb=50, lean=-12, neck=-18, mouth='grin', look=.8, hf=12, kf=8, hb=-14, kb=6)), (7.7, lambda z: anim.pose(sf=128 + 8 * math.sin(t * 3), ef=20, sb=-30, eb=40, lean=-6, neck=-2, mouth='smile', look=.1), .3), (8.6, lambda z: anim.pose(sf=128 + 8 * math.sin(t * 3), ef=20, sb=70, eb=50, lean=-12, neck=-18, mouth='grin', look=.8, hf=12, kf=8, hb=-14, kb=6), .3)])
        o = boy.draw(F.cv, 820, 950, 330, p, L, face=-1, t=t, flow=.8); h_ = o['hf']; F.cv.drawPath(curve([h_, (lerp(h_[0], kx, .5) + 24, lerp(h_[1], ky, .5) + 60), (kx + 20, ky + 20)], False), paint('#fff6e2', .8, 2)); kite(F, kx, ky, 74, 20 + 9 * math.sin(q * 2), t, L); cat(F.cv, 560, 952, 104, 'sit', t, L, head=(-12 + 8 * math.sin(t * 2), -14), face=-1)
    def a2(F, L):      # строит башенку из камешков
        n = 1 + min(4, int(max(0, (t - 8.9)) / .55)); sx = 960
        p = tl(t, [(8, lambda z: anim.combine(anim.sit_floor(t), anim.pose(sf=62 + 10 * math.sin(t * 5.7), ef=34, sb=30, eb=60, lean=12, neck=8, mouth='smile', look=.8))), (11.2, lambda z: anim.combine(anim.sit_floor(t), anim.pose(sf=30, ef=60, sb=20, eb=60, lean=2, neck=-14, mouth='o', look=.4)), .4)])
        boy.draw(F.cv, 820, 956, 330, p, L, t=t); cat(F.cv, 600, 952, 104, 'lie', t, L)
        sprite(F.cv, sx - 90, 760, sx + 90, 970, L, lambda g: [g.add(oval(sx + (-1) ** i * 3, 944 - i * 23, 44 - i * 6, 15 - i), ('#b7a99c', '#9a8f94', '#cbb99f', '#8d8790', '#d9c8ac')[i], R=11, ao=.4) for i in range(n)], shadow=(sx, 952, 48, .35))
    def a3(F, L):      # вечер пришёл
        k = t - 13.3; p = tl(t, [(11, lambda z: anim.combine(anim.sit_floor(t), anim.pose(sf=30, ef=60, sb=20, eb=60, lean=2, neck=-14, mouth='o', look=.4))), (13.35, lambda z: anim.jump(min(z, 1.29) + .2, .22, mouth='o'), .15), (14.3, lambda z: anim.layer(anim.scared(z), mouth='o'), .3)])
        boy.draw(F.cv, 820, 956, 330, p, L, t=t); cat(F.cv, 600, 952, 104, 'lie' if t < 13.5 else 'sit', t, L); sx = 960
        def st(g):
            for i in range(5): u = clamp01((t - 13.5) / .5); g.add(oval(sx + (-1) ** i * 3 + u * (i * 26 - 30), lerp(944 - i * 23, 946, u ** 2), 44 - i * 6, 15 - i), ('#b7a99c', '#9a8f94', '#cbb99f', '#8d8790', '#d9c8ac')[i], R=11, ao=.4)
        sprite(F.cv, sx - 120, 760, sx + 160, 970, L, st, shadow=(sx, 952, 48, .35))
    act_ = (a0, a1, a2, a3); A = [('day', 0), ('gold', 1), ('gold', 2), ('dusk', 3)]; cuts = [(5.45, .7), (8.75, .5), (11.7, 1.7)]
    i = sum(t >= c + d for c, d in cuts); a = lambda j: part(*A[j])
    if i < 3 and t > cuts[i][0]: return mix(a(i), a(i + 1), sm((t - cuts[i][0]) / cuts[i][1]))
    return a(i)
def butter(F, x, y, s, t, col):
    f = abs(math.cos(t * 9)); m = 14 * math.sin(t * 2)
    for sg in (-1, 1): F.cv.save(); F.cv.translate(x, y); F.cv.rotate(m); F.cv.scale(sg * (.25 + .75 * f), 1); F.cv.drawPath(curve([(0, 0), (s * .9, -s * .9), (s * 1.15, -s * .2), (s * .3, s * .1)], True, .5), paint(col)); F.cv.drawPath(curve([(0, 0), (s * .75, s * .25), (s * .6, s * .8), (s * .1, s * .4)], True, .5), paint(shadec(col, .8))); F.cv.restore()
    F.cv.drawPath(ribbon([(x, y - s * .35), (x, y + s * .5)], 3)[0] if isinstance(ribbon([(x, y - s * .35), (x, y + s * .5)], 3), list) else ribbon([(x, y - s * .35), (x, y + s * .5)], 3), paint('#3a2a22'))
def kite(F, x, y, s, rot, t, L):
    def fn(g):
        M = T(x, y, 1, rot); g.add(poly([(0, -s), (s * .68, -s * .1), (0, s), (-s * .68, -s * .1)]), '#e9574a', R=9, M=M, ao=0, deco=lambda c: [c.drawPath(poly([(0, -s), (s * .68, -s * .1), (0, -s * .1)]), paint('#f6c04a')), c.drawPath(poly([(0, s), (-s * .68, -s * .1), (0, -s * .1)]), paint('#2d8f96')), c.drawLine(0, -s, 0, s, paint('#fff3d8', .9, 2.5)), c.drawLine(-s * .68, -s * .1, s * .68, -s * .1, paint('#fff3d8', .9, 2.5))])
        p0 = P(M, 0, s); pts = [p0] + [(p0[0] + i * 22 + 10 * math.sin(t * 4 - i * .8), p0[1] + i * 24 + 12 * math.sin(t * 3.4 - i)) for i in range(1, 7)]; g.add(ribbon(pts, 3), '#fff3d8', R=2, ao=0)
        for i in range(1, 7): g.add(poly([(pts[i][0] - 12, pts[i][1] - 7), (pts[i][0] + 12, pts[i][1] + 7), (pts[i][0] + 12, pts[i][1] - 7), (pts[i][0] - 12, pts[i][1] + 7)]), ('#e9574a', '#f6c04a', '#2d8f96')[i % 3], R=4, ao=0)
    sprite(F.cv, x - 120, y - 120, x + 220, y + 320, L, fn)

# ================================================================ 5–6. комната лампы, сумерки
def s05(t):
    def ext():
        F = Frame(t); cam = 30; cape_stage(F, t, 'dusk', cam, w_=0, fg='left'); x0 = -PAD - cam * .72; h_ = .44
        for i, (wx, wy) in enumerate(((-22, -178), (26, -408), (-14, -658))):    # свет фонаря поднимается по окнам
            k = pulse(t, 4.3 + i * 1.2, 5.1 + i * 1.2, .45) * .9 + .12 * ss(4.3 + i * 1.2, 5 + i * 1.2, t); F.glow(1545 + wx * h_ + x0, 512 + wy * h_, 64, (1, .75, .35), k); F.glow(1545 + wx * h_ + x0, 512 + wy * h_, 13, (1, .93, .7), min(1, k * 1.6)); F.light(1545 + wx * h_ + x0, 512 + wy * h_, 60, (1, .75, .35), k)
        return F.finish(rays=rays_('dusk', .22), bloom=.6, zoom=1.0 + .34 * sm((t - 1.6) / 7.4), focus=(1420, 330))
    def inn():
        F = Frame(t); L = LT('dusk', pt(700, 760, .25, 260), sky=tuple(c * 1.2 for c in LT('dusk').sky)); blink = pulse(t, 12.75, 13.6, .25) + pulse(t, 17.3, 17.9, .25) + ss(18.7, 19.0, t); far = ss(16.6, 17.6, t)
        def bk(F):
            for (a, x, y) in ((12.8, 1500, 716), (17.3, 1610, 734), (18.7, 1702, 708)):
                k = ss(a, a + .25, t) * (.55 + .45 * math.sin((t - a) * 3.2 + 1.2)); F.fly(x + 9 * math.sin(t * 1.1 + x), y + 7 * math.cos(t * 1.3 + x), 58, k); F.light(x, y, 60, (1, .8, .35), .6 * k)
        def mid(F):
            x = mv((8.2, 380), (10.0, 700), (13.9, 700), (16.4, 1330))(t); mov = 8.2 < t < 10.0 or 13.9 < t < 16.4
            p = tl(t, [(8, lambda q: anim.walk(t, .8, 17, mouth='smile')), (9.8, still(sf=78, ef=22, neck=-6, look=.85, mouth='smile'), .4), (12.75, P_(anim.double_take, sf=60, ef=30), .2), (13.9, lambda q: anim.walk(t, .85, 19, mouth='o'), .3), (16.3, still(sf=30, ef=20, sb=50, eb=60, lean=14, neck=-3, look=.95, mouth='o'), .35), (18.9, still(sf=30, ef=20, sb=50, eb=60, lean=17, neck=-6, look=.95, mouth='grin'), .3)])
            o = boy.draw(F.cv, x, 965, 420, p, L, t=t, held=lambda g, hh, h: lantern(g, hh[0], hh[1], .95, 1, 4 * math.sin(t * 3))); hx, hy_ = o['hf']; F.light(hx, hy_ + 60, 230, (1, .72, .35), .28); F.glow(hx, hy_ + 62, 120, (1, .75, .38), .4)
            cat(F.cv, mv((8, 300), (11.5, 470), (15.5, 470), (18.5, 1120))(t), 985, 128, 'walk' if (t < 11.5 or 15.5 < t < 18.5) else 'sit', t, L, head=(0, 5 * n1(t, 1)))
        lamp_stage(F, t, 'dusk', 0., 0, mid, fl=0, back_=bk); k = ss(14, 18, t); return F.finish(bloom=.6, zoom=1.02 + .20 * k, focus=(1500, 720), rays=None, grade=((.02, .0, .02), (1.06, 1.0, .98)))
    k = ss(8.2, 9.0, t); return ext() if k <= 0 else inn() if k >= 1 else mix(ext(), inn(), k)
def s06(t):
    F = Frame(t); L = LT('dusk', sky=tuple(c * 1.2 for c in LT('dusk').sky)); go = 10.55; ph = SC['want']['ph']; on = talkin(ph, (0, 2, 3, 4, 5)); gr = 9.5
    def mid(F):
        lx, ly = 1130, 958; sprite(F.cv, lx - 60, ly - 130, lx + 60, ly + 10, L, lambda g: lantern(g, lx, ly - 95 * 1.0, 1.0, 1.), shadow=(lx, ly, 30, .4)); F.light(lx, ly - 40, 200, (1, .72, .35), .35); F.glow(lx, ly - 38, 110, (1, .75, .38), .4)
        sprite(F.cv, 1380, 610, 1500, 760, L, lambda g: None if t > gr else jar(g, 1440, 750, .78, 1, 0.)); cat(F.cv, 1690 if t < 11.2 else 1690 - 420 * (t - 11.2), 752 if t < 11.2 else min(968, 752 + 900 * (t - 11.2) ** 2), 112, 'sit' if t < 11.2 else 'run', t, L, face=1 if t < 11.2 else -1, back=t < 3.6 or t > 6.6, head=(8 * n1(t * .7, 2), 0))
        xx = 1560 if t < go else 1560 - 620 * (t - go) ** 1.15 * 1.35; bk = t < 3.4; f = 1 if t < gr - .2 else -1
        pb = tl(t, [(-1, still(back=True, sf=70, ef=40, sb=64, eb=40, lean=5, neck=-3)), (3.4, lambda q: anim.layer(gest(t, 1 if on(t) else 0, mouth='smile'), look=.9, sf=64, ef=70), .12), (6.6, lambda q: anim.layer(gest(t, 1 if on(t) else 0, mouth='smile'), sf=112, ef=48, sb=96, eb=52, neck=-9, look=.6), .4), (gr - .2, lambda q: anim.layer(gest(t, 1 if on(t) else 0, mouth='smile'), sf=88, ef=16, look=.9, lean=10), .2), (go, lambda q: anim.run(t, 1.7, 36, mouth='grin', talk=1 if on(t) else 0), .2)])
        boy.draw(F.cv, xx, 962, 420, pb, L, face=f, t=t, flow=.1 if t < go else .9, held=jarfn(.78, 1, 0, 0, dy=46) if t > gr else None)
        if t > go: puff(F, 1560, 960, (t - go) / .8, 50, '#d9b48a')
    lamp_stage(F, t, 'dusk', 0., 0, mid, fl=.25 + .75 * ss(0, 6, t))
    def dream(cv, x, y, r):
        bstars(cv, 20, r); g_ = paint('#ffcf70', .5, blur_=30); g_.setBlendMode(PLUS); cv.drawCircle(x, y + 10, 74, g_); sprite(cv, x - r, y - r, x + r, y + r, LT('night'), lambda g: (g.add(curve([(x - 58, y + 120), (x - 34, y + 52), (x + 34, y + 52), (x + 58, y + 120)], True, .15), '#f6efe2', R=30, ao=.3, deco=lambda c: c.drawRect(skia.Rect(x - 80, y + 74, x + 80, y + 98), paint('#d5402f'))), jar(g, x, y + 54, .82, 1, 1, t, 9)))
        for sg in (-1, 1): q = paint('#ffdf90', .32, blur_=9); q.setBlendMode(PLUS); a = .2 * math.sin(t * .9); cv.drawPath(poly([(x, y + 8), (x + sg * 260, y - 46 + 70 * a * sg), (x + sg * 260, y + 40 + 70 * a * sg)]), q)
    bubble(F, 1180, 300, 172, pulse(t, 7.0, 9.1, .4), dream, tail=(1480, 520)); z = 1.22 - .19 * ss(gr + .4, 11.8, t); return F.finish(bloom=.6, zoom=z, focus=(lerp(1560, 1100, ss(gr, 11.8, t)), 640), grade=((.02, .0, .02), (1.06, 1.0, .98)))

# ================================================================ 7. долина
GY = 948
def s07(t):
    F = Frame(t); up = ss(5.6, 9.5, t); td = 'twi'
    def mid(F):
        x = mv((-1.2, -330), (3.7, 860), e='linear')(t); L = LV(pt(x + 60, GY - 230, .3 * up, 320), pt(x - 160, GY - 60, .25 * up, 260))
        p = tl(t, [(-2, lambda q: anim.run(t, 1.6, 36, mouth='grin')), (3.65, still(lean=-6, neck=-2, mouth='o', look=.8, sf=30, ef=20), .3), (6.1, still(neck=-14, mouth='o', look=.7, sf=34, ef=40, sb=-30, eb=30, lean=-4), .8), (9.2, lambda q: anim.pose(sf=118 + 8 * math.sin(q * 1.7), ef=14, sb=-104 - 8 * math.sin(q * 1.7), eb=-10, neck=-20, lean=-5, mouth='grin', look=.35 + .3 * math.sin(q * .8)), .9)])
        cx = mv((-.6, -420), (4.2, 640), e='linear')(t); cat(F.cv, cx, GY + 14, 112, 'run' if t < 4.2 else 'sit', t, L, head=(14 * math.sin(t * 1.3) * up, -10 * up)); boy.draw(F.cv, x, GY, 390, p, L, t=t, flow=1. if t < 3.6 else .25, held=jarfn(.72, 1, 0, 0, dy=42) if t < 9 else jarfn(.72, 1, 0, 0, dy=42))
    k0 = .12 * ss(-.5, 2, t); valley_stage(F, t, lerp(-120, 60, sm((t + 1) / 14)), k0 + (1 - k0) * up, mid, n=420, rise=1 - ss(5.4, 10, t), cnt=.25 + .75 * ss(5.2, 9, t))
    return F.finish(bloom=.8, zoom=lerp(1.2, 1.0, ss(4.6, 10.5, t)), focus=(960, 760), sat=1.08, fade=.82 + .18 * up)

# ================================================================ 8. корзинка
def s08(t):
    F = Frame(t); td = 'twi'; s_ = 1.05; g1, g2 = 4.55, 5.5
    def path(i):      # вежливая очередь: влетают сверху, вылетают сбоку
        u = ((t - 11.9) * .20 - i * .085); return u
    def mid(F):
        L = LV(pt(1080, 620, .4, 300)); x = mv((-1, 380), (3.7, 700), (4.3, 700), (4.55, 800), (5.2, 800), (5.5, 900))(t); tr = lambda q: anim.tiptoe(t, .62, sf=128, ef=30, sb=30, eb=60, mouth='smirk')
        p = tl(t, [(-1, tr), (4.1, lambda q: anim.pose(sf=170, ef=20, sb=120, eb=40, lean=-10, hf=24, kf=50, hb=18, kb=50, mouth='o', look=.8), .25), (g1 - .14, lambda q: anim.pose(sf=44, ef=6, sb=36, eb=12, lean=46, hf=46, kf=60, hb=-16, kb=20, neck=-14, mouth='grin', look=.9), .13), (5.05, lambda q: anim.pose(sf=172, ef=10, sb=150, eb=20, air=.12 * math.sin(math.pi * clamp01(q / .4)), lean=-4, hf=20, kf=60, hb=0, kb=60, mouth='grin'), .15), (g2 - .1, lambda q: anim.pose(sf=58, ef=4, sb=44, eb=10, lean=50, hf=64, kf=100, hb=10, kb=90, neck=-18, mouth='grin', look=.9), .12), (6.4, still(sf=74, ef=82, sb=62, eb=84, lean=6, neck=22, mouth='smile', look=.85), .5), (8.0, still(sf=74, ef=82, sb=62, eb=84, lean=2, neck=26, mouth='frown', look=.7), .3), (9.3, still(sf=132, ef=24, sb=112, eb=40, neck=-14, mouth='o', look=.85, lean=-3), .5), (11.95, still(sf=84, ef=30, sb=70, eb=44, neck=3, mouth='line', look=.95), .5)])
        if t > 12.4: p = anim.add(p, neck=9 * math.sin((t - 12.4) * 2.2)); 
        if t > 15.4: p = anim.blend(p, anim.layer(p, look=.05, mouth='wavy', neck=8), ss(15.4, 15.7, t))
        rot = mv((-1, 20), (4.1, -20), (g1, 176), (4.9, 176), (5.2, 0), (g2, 178), (6.2, 178), (6.6, -14), (9.2, -14), (9.6, 0), (11.9, 0), (12.2, -6))(t); down = pulse(t, g1, 4.95, .06) or pulse(t, g2, 6.2, .08)
        o = boy.draw(F.cv, x, GY, 420, p, L, t=t, flow=.2, held=hang(basket, 118, s_, rot) if not (g2 <= t < 6.35 or g1 <= t < 4.95) else None); hf = o['hf']; bx, by = hf[0] - 118 * s_ * math.sin(math.radians(rot)), hf[1] + 118 * s_ * math.cos(math.radians(rot))
        if g2 <= t < 6.35 or g1 <= t < 4.95: bx, by = x + 190, GY - 62; sprite(F.cv, bx - 90, by - 150, bx + 90, by + 90, L, lambda g: basket(g, bx, by, s_, 180 + 6 * math.sin(t * 16) * ss(5.6, 5.8, t)), shadow=(bx, GY + 8, 60, .4))
        for a, xx in ((g1, x + 200), (g2, x + 190)): leaves(F, t - a, xx, GY, 16, 3, 260)
        cat(F.cv, 470, GY + 18, 112, 'sit', t, L, head=(10 * math.sin(t * 2.0) if t > 12 else 6 * n1(t * .8, 1), -4))
        if 9.4 < t < 12:         # сквозь дырочки светит
            for i in range(26): a = (i // 7, i % 7); F.fly(bx - 32 + a[1] * 10.5 + (5 if a[0] % 2 else 0), by - 14 - a[0] * 14, 22, .8 * win(t, 9.5, 12.0) * (.6 + .4 * math.sin(t * 3 + i)))
        if t > 11.7:
            for i in range(22):
                u = path(i)
                if u < 0: continue
                if u < .42: v = sm(u / .42); a = (lerp(1500, bx + 4, v), lerp(230, by - 74, v) - 60 * math.sin(math.pi * v)); 
                elif u < .58: v = (u - .42) / .16; a = (lerp(bx + 4, bx + 46, sm(v)), lerp(by - 74, by - 34, sm(v)))
                else: v = (u - .58) / .5; a = (bx + 46 + 620 * v, by - 34 - 120 * v ** 2 + 12 * math.sin(v * 14))
                if a[0] < W + 60: F.fly(a[0], a[1] + 5 * math.sin(t * 4 + i), 62, .95); F.light(a[0], a[1], 60, (1, .8, .35), .18)
        o['bask'] = (bx, by)
    valley_stage(F, t, 30, 1., mid, n=140, pond=True); z = 1.04 + .16 * ss(6.2, 7.2, t) + .08 * ss(9.2, 10, t); return F.finish(bloom=.75, zoom=z, focus=(980, 680), sat=1.08, shake=(0, 7 * damp(t - g1, 1, 7, 7) + 7 * damp(t - g2, 1, 7, 7)))

# ================================================================ 9. ведро
def s09(t):
    F = Frame(t); td = 'twi'; hit = 6.15; sB = 1.62
    A1, A2, A3 = 18.55, 20.2, 22.45       # куст, куст, пенёк
    X = mv((-1, 380), (3.1, 380), (4.85, 900), (hit, 1010), (16.0, 1010), (A1, 1385), (18.95, 1330), (A2, 905), (20.6, 945), (A3, 1160), (23.0, 1330), e='linear'); fc = 1. if t < 18.95 else lerp(1, -1, sm((t - 18.95) / .22)) if t < 20.45 else lerp(-1, 1, sm((t - 20.45) / .22)); fc = fc if abs(fc) > .15 else .15; GX = GY
    def bushat(F, x, y, a, im):
        d = damp(t - a, 1, 3.4, 2.6); F.cv.save(); F.cv.translate(x, y); F.cv.skew(.28 * d, 0); F.cv.scale(1 + .08 * d, 1 - .1 * d); F.img(im[0], -im[1][0], -im[1][1]); F.cv.restore()
    def mid(F):
        x = X(t); L = LV(pt(x + 120, 640, .3, 320)); wlk = lambda q: anim.walk(t, 1.15, 24, sf=84 + 8 * math.sin(t * 5), sb=74 - 8 * math.sin(t * 5), ef=8, eb=10, lean=5)
        p = tl(t, [(-1, still(sf=60, ef=60, neck=-4, mouth='smirk', look=.6)), (3.05, lambda q: anim.run(t, 1.75, 38, sf=130, ef=40, mouth='grin'), .2), (4.75, lambda q: anim.pose(sf=172, ef=6, sb=165, eb=10, hf=40, kf=80, hb=-10, kb=70, lean=6, neck=-12, mouth='grin', air=.36 * math.sin(math.pi * clamp01(q / (hit - 4.75)))), .15), (hit, lambda q: anim.pose(sf=30, sb=-30, ef=20, eb=20, hf=40, kf=76, hb=30, kb=76, lean=6, sq=.82), .06), (hit + .22, lambda q: anim.pose(sf=16, sb=-14, ef=6, eb=6, sq=1.0), .25), (8.95, lambda q: anim.pose(sf=20 + 30 * abs(n1(t * 1.4, 3)), ef=30, sb=-10, eb=20, neck=5 * math.sin(t * 9) * (1 if 9.0 < t < 10.4 or 11 < t < 13.2 else .2)), .2), (13.5, lambda q: anim.pose(sf=96 + 18 * n1(t * 1.3, 2), ef=30, sb=80 + 18 * n1(t * 1.2, 5), eb=36, neck=5 * math.sin(t * 5)), .4), (15.95, wlk, .3), (A1, lambda q: anim.pose(lean=-20, sf=60, sb=50, ef=40, eb=30, neck=-10, hf=20, kf=20, hb=-20, kb=20), .08), (19.0, wlk, .2), (A2, lambda q: anim.pose(lean=-20, sf=60, sb=50, ef=40, eb=30, neck=-10, hf=20, kf=20, hb=-20, kb=20), .08), (20.6, wlk, .2), (A3, lambda q: anim.pose(lean=30 * sm(q / .2), sf=140, sb=150, ef=10, eb=10, hf=30, kf=20, hb=-40, kb=40, rot=60 * sm(q / .5), air=.10 * math.sin(math.pi * clamp01(q / .5))), .1), (23.0, lambda q: anim.combine(anim.sit_floor(t), anim.pose(sf=30, ef=50, sb=20, eb=50, neck=8 * damp(q, 1, 1.5, 1.5), lean=4)), .25)])
        put = t >= hit; tilt = 0
        def over(g, o):
            if not put: return
            Hc, tp = o['head'], o['top']; dx, dy = tp[0] - Hc[0], tp[1] - Hc[1]; l = math.hypot(dx, dy); a = math.degrees(math.atan2(dx, -dy)); w = 9 * damp(t - hit, 1, 4, 2.5) + 7 * damp(t - A1, 1, 4, 3) + 7 * damp(t - A2, 1, 4, 3) + (3 * math.sin(t * 38) if (9.05 < t < 10.4 or 13.6 < t < 15.35) else 0); u = clamp01((t - hit) / .10); ux, uy = dx / l, dy / l; off = l * 1.10; bucket(g, Hc[0] + ux * off, Hc[1] + uy * off, sB * .84, 180 + a + w)
        hold = None if put else (lambda g, hh, h: bucket(g, hh[0] - 142 * sB * .8 * math.sin(math.radians(HR)), hh[1] + 142 * sB * .8 * math.cos(math.radians(HR)), sB * .8, HR)); HR = mv((3, 0), (3.4, 8), (4.7, 20), (5.2, 150), (hit, 180))(t)
        if not (put or t > 5.0): pass
        # куст 2 и пенёк — за героем
        b1, b2 = bushimg('twi', 5), bushimg('twi', 8); st = stump(); F.img(st[0], 1236 - st[1][0] * 1.0, GX + 4 - st[1][1]); bushat(F, 700, GX + 10, A2, b2)
        cat(F.cv, 420, GX + 20, 112, 'sit', t, L, head=(0, 5 * n1(t, 1) - (12 if hit < t < 8 else 0)), open_=.9 * pulse(t, hit + .2, 7.6, .2))
        o = boy.draw(F.cv, x, GX, 400, p, L, face=fc, t=t, flow=.5 if (3 < t < 6 or t > 16) else .15, held=hold, over=over)
        bushat(F, 1610, GX + 26, A1, b1)
        for a, xx in ((A1, 1500), (A2, 800)): leaves(F, t - a, xx, GX - 120, 24, 4, 380)
        for a, xx in ((hit, 1010), (A3 + .5, 1330)): puff(F, xx, GX + 6, (t - a) / .8, 64, '#8fa8b0')
    valley_stage(F, t, -30, 1., mid, n=130, mir=True); sh = 9 * damp(t - hit, 1, 6, 5) + 5 * damp(t - A1, 1, 6, 6) + 5 * damp(t - A2, 1, 6, 6) + 8 * damp(t - A3 - .5, 1, 6, 5)
    return F.finish(bloom=.75, sat=1.08, zoom=1.02 + .26 * ss(6.6, 8.6, t) * (1 - ss(15.4, 16.6, t)), focus=(1010, 760), shake=(0, sh))

# ================================================================ 10. коза
def s10(t):
    F = Frame(t); td = 'twi'; BXX = 800; up_ = 19.5; sit_ = 22.35; gx = mv((12.2, 2080), (15.6, 1180), (20.0, 1180), (20.6, 1250))(t); eat = ss(17.1, 17.4, t) * (1 - ss(19.3, 19.5, t)); eaten = .55 * ss(17.3, 19.4, t)
    def mid(F):
        L = LV(pt(960, 620, .3, 320)); cov = ss(3.9, 7.0, t); hid = t >= 7.2
        p = tl(t, [(-1, lambda q: anim.think(t)), (1.6, still(sf=150, ef=10, neck=-8, mouth='grin', look=.4), .25), (3.7, lambda q: anim.pose(sf=70 + 40 * math.sin(t * 5), ef=70, sb=60 - 40 * math.sin(t * 5), eb=70, neck=6 * math.sin(t * 5), mouth='smile', look=.5, lean=4 * math.sin(t * 2.5)), .3), (7.0, lambda q: anim.combine(anim.sit_floor(t), anim.pose(sf=120, ef=70, sb=110, eb=80, neck=2, mouth='smirk', look=.4)), .6), (9.7, lambda q: anim.combine(anim.sit_floor(0), anim.pose(sf=122, ef=74, sb=112, eb=84, neck=0, mouth='line', look=.4 + .5 * math.sin(max(0, q - 1.2) * 1.6) * (1 if q > 1.2 else 0)), w=1.), .3), (15.0, lambda q: anim.combine(anim.sit_floor(0), anim.pose(sf=122, ef=74, sb=112, eb=84, neck=-3, mouth='wavy', look=.9)), .3), (up_, lambda q: anim.jump(min(1.29, q + .3), .3, sf=165, sb=-165, ef=6, eb=6, mouth='open', talk=1 if q < 2 else 0), .1), (up_ + 1.0, still(sf=120, ef=30, sb=-100, eb=30, mouth='open', talk=1, look=.8, lean=6), .25), (21.7, still(sf=20, ef=20, mouth='o', look=.85), .4), (sit_ + .2, still(sf=70, ef=110, sb=20, mouth='grin', look=.7), .3)])
        n = int(13 * cov); burst = t > up_
        def bh(g, o):
            if burst or n < 1: return
            q = o['pelvis']; branches(g, q[0] - 6, q[1] + 10, 205, t, max(1, int(n * .85)), 1.35, 3, eaten * .6)
        def ov(g, o):
            if n < 1: return
            q = o['top']; e = max(eaten, .3) if burst else eaten; branches(g, q[0], q[1] + 16, 104, t, max(1, int(7 * cov * (1 - .55 * burst))), 1.0, 7, e)
            if not burst and cov > .5: r = o['pelvis']; branches(g, r[0] + 14, r[1] + 58, 118, t + 1, int(9 * ss(5, 7.4, t)), 1.25, 11, eaten)
        # ведро лежит рядом
        cat(F.cv, 470, GY + 18, 112, 'sit', t, L, head=(8 * n1(t * .7, 4), (18 * ss(9.8, 10.6, t) * (1 - ss(12.4, 12.8, t))) - (10 if t > up_ else 0)), open_=.8 * pulse(t, up_, 21, .2))
        bk = True
        if bk: sprite(F.cv, 1310, GY - 150, 1520, GY + 40, L, lambda g: bucket(g, 1420, GY + 18, 1.2, 0), shadow=(1420, GY + 18, 56, .4))
        boy.draw(F.cv, BXX, GY, 400, p, L, t=t, behind=bh, over=ov, margin=.75)
        md = 'walk' if t < 15.6 or 20.0 < t < 20.6 else 'stand' if t < sit_ else 'sit'; yy = GY + 16 - (34 * math.sin(math.pi * clamp01((t - sit_ + .22) / .22)) if sit_ - .22 < t < sit_ else 0); nk = mv((15.6, 0), (16.4, 34), (17.0, 44), (19.45, 44), (19.7, -26), (23.6, -20), (24.6, 10))(t) + 6 * eat * math.sin(t * 6.5)
        if t > 12: goat(F.cv, gx, yy + (0 if t < sit_ else 4 * damp(t - sit_, 1, 3, 4)), 330, md, t, L, face=-1, neck=nk, chew=eat, mouth_o=ss(19.6, 19.8, t) * (1 - ss(24, 24.4, t)), held=(lambda g, m, s: branches(g, m[0] - 4, m[1] + 4, 60, t, 3, .8, 5)) if 17.4 < t < up_ else None)
        leaves(F, t - up_, BXX, GY - 190, 40, 6, 620, s=14); 
        if t > sit_: puff(F, gx, GY + 14, (t - sit_) / .8, 80, '#8fa8b0'); leaves(F, t - sit_, gx, GY, 12, 9, 240)
        if eat > 0: leaves(F, ((t - 17.2) % .7) * 1.2, BXX + 150, GY - 190, 7, int(t / .7), 150, s=9)
    valley_stage(F, t, 0, .9, mid, n=130, mir=True); z = 1.02 + .24 * ss(8.4, 11, t) * (1 - ss(12.0, 13.6, t)) + .24 * ss(16.0, 17.2, t) * (1 - ss(21.4, 22.0, t))
    return F.finish(bloom=.75, sat=1.08, zoom=z, focus=(900, 760), shake=(0, 8 * damp(t - up_, 1, 6, 6) + 11 * damp(t - sit_, 1, 5, 5)))

# ================================================================ 11. банка
def s11(t):
    F = Frame(t); td = 'twi'; JX, JY = 1040, GY + 18; op = 1 - ss(4.6, 5.5, t); T1 = [11.45, 12.6, 12.95, 13.1, 13.2, 13.3, 13.4, 13.5, 13.6, 13.75] + [14.2 + .10 * i for i in range(40)]; nin = sum(t > a for a in T1); gl = clamp01(nin / 24.) ** .8; lift = ss(18.7, 19.5, t)
    def near(i, x, y):
        if i >= len(T1): u = ss(7.6 + .06 * (i % 40), 11.5 + .05 * (i % 40), t) * .55; return lerp(x, JX + 380 * math.cos(i * 2.4 + t * .35), u), lerp(y, JY - 210 + 150 * math.sin(i * 1.7 + t * .4), u)
        a = T1[i]; u = sm((t - 7.4 - .03 * i) / 2.6) ; r = lerp(230 + 60 * (i % 3), 0, sm((t - a + 1.25) / 1.25)); th = t * 1.6 + i * 2.4; ox, oy = JX + r * math.cos(th), JY - 130 - .55 * r + r * .42 * math.sin(th)
        if t > a: return -999, -999
        v = sm((t - a + .30) / .30); return lerp(lerp(x, ox, u), JX, v), lerp(lerp(y, oy, u), JY - 60, v)
    def mid(F):
        L = LV(pt(JX, JY - 90, .15 + .5 * gl, 380)); p = tl(t, [(-1, lambda q: anim.combine(anim.sit_floor(t), anim.pose(sf=22, ef=50, sb=16, eb=60, neck=16, lean=9, mouth='line', look=.5))), (2.9, lambda q: anim.combine(anim.sit_floor(t), anim.pose(sf=58, ef=26, sb=44, eb=30, neck=14, lean=13, mouth='line', look=.9)), .4), (5.6, lambda q: anim.combine(anim.sit_floor(t), anim.pose(sf=28, ef=80, sb=22, eb=82, neck=4, lean=5, mouth='line', look=.7)), .5), (7.9, lambda q: anim.combine(anim.sit_floor(t), anim.pose(sf=28, ef=80, sb=22, eb=82, neck=-7 + 5 * math.sin(q * .9), lean=2, mouth='o', look=.6)), .5), (11.4, lambda q: anim.combine(anim.sit_floor(t), anim.pose(sf=34, ef=86, sb=26, eb=86, neck=12, lean=8, mouth='smile', look=.9)), .4), (15.0, lambda q: anim.combine(anim.sit_floor(t), anim.pose(sf=62, ef=70, sb=56, eb=72, neck=10, lean=6, mouth='grin', look=.8)), .5), (18.0, lambda q: anim.combine(anim.sit_floor(t), anim.pose(sf=58, ef=70, sb=48, eb=76, neck=9, lean=8, mouth='grin', look=.8, talk=.6 if q < 2.2 else 0)), .5)])
        reach = {'f': (JX - 6, JY - 122)} if 3.2 < t < 5.0 else ({'f': (JX - 20 - 90 * lift, JY - 30 - 40 * lift), 'b': (JX - 40 - 90 * lift, JY - 40 - 40 * lift)} if lift > 0 else None); cat(F.cv, 590, GY + 20, 112, 'sit', t, L, head=(8 * math.sin(t), 4 * n1(t, 2)))
        o = boy.draw(F.cv, 840, GY + 6, 410, p, L, t=t, reach=reach)
        jx, jy = JX - 80 * lift, JY - 44 * lift; sprite(F.cv, jx - 160, jy - 190, jx + 160, jy + 14, L, lambda g: jar(g, jx, jy, 1.05, op, gl, t, min(16, nin)), shadow=(JX, JY, 44, .4 * (1 - lift))); 
        if gl > 0: F.glow(jx, jy - 62, 340, (1, .72, .32), .22 * gl); F.light(jx, jy - 60, 460, (1, .70, .30), .55 * gl)
        if lift > .5: sprite(F.cv, *[int(v) for v in (o['hf'][0] - 60, o['hf'][1] - 60, o['hf'][0] + 60, o['hf'][1] + 60)], L, lambda g: boy._arm(g, o['J'], o['M'], 'f', o['p'], 1.))
    valley_stage(F, t, 0, .9, mid, n=170, near=near, pond=True, mir=True); z = 1.06 + .26 * sm((t - 4) / 10); return F.finish(bloom=.7, sat=1.08, zoom=z, focus=(960, 1085))

# ================================================================ 12. темно
def s12(t):
    F = Frame(t); td = 'night'; dk = ss(9.0, 11.5, t); cam = lerp(-40, 60, sm((t - 6) / 7)); hk = 'left'; CX = 420
    jl = 1 - .75 * ss(8.6, 11.5, t)
    def mid(F, l, x0):
        bo = boulder(td); by = hy(td, hk, CX, 500, cam); F.img(bo, CX - 210 - cam, by - 196)
        L = LT(td, pt(790 - cam, 720, .45 * jl, 260), sky=tuple(c * 1.3 for c in LT(td).sky), kc=tuple(c * 1.3 for c in LT(td).kc)); F.img(hill_(td, hk).at(t), -PAD - cam, 520)
        look_ = 0 if t < 7.4 else 1; cat(F.cv, CX - cam, by - 132, 118, 'sit', t, L, face=1, back=not (3.0 < t < 3.0), head=(3 * math.sin(t * .8), 0), shadow=.25)
        x = mv((-1.2, 1100), (1.4, 800), e='smooth')(t); wk = t < 1.3; gy = hy(td, hk, x, 540, cam) + 26
        p = tl(t, [(-2, lambda q: anim.walk(t, 1.2, 22, mouth='grin', sf=60, ef=70)), (1.3, still(sf=78, ef=40, sb=60, eb=50, mouth='grin', neck=4, look=.9), .3), (4.2, still(sf=86, ef=30, sb=66, eb=46, mouth='o', neck=8, look=.9, lean=8), .5), (6.4, still(sf=56, ef=60, sb=40, eb=70, mouth='line', neck=0, look=.7), .4), (7.5, still(back=True, sf=40, ef=60, sb=36, eb=70, neck=-2), .12), (9.4, still(back=True, sf=16, ef=30, sb=12, eb=36, neck=-4, lean=2), .8)])
        f = -1 if t < 7.45 else 1; o = boy.draw(F.cv, x - cam, gy, 330, p, L, face=f, t=t, flow=.45, held=jarfn(.72, 1, .35 + .65 * jl, 10, dy=44, t=t)); jx, jy = o['hf']; F.light(jx, jy + 6, 200, (1, .72, .32), .7 * jl); F.glow(jx, jy + 8, 150, (1, .74, .34), .35 * jl)
        VF(60, 4).draw(F, t, .5 * (1 - dk), cam, (.4, 1.1), over=lambda i, x, y: (x * .5, y + 80))
    cape_stage(F, t, td, cam, 0., 0, mid=mid, fg=None); foreg(F, t, td, 'left', cam, 110)
    return F.finish(bloom=.6, fade=1 - .16 * dk, sat=1.05 - .25 * dk, zoom=1.03 + .34 * sm((t - 8.6) / 5.6), focus=(1290, 330), grade=((0, .004, .015), (.97, 1.0, 1.06)))

# ================================================================ 13. лодка идёт на скалы
def s13(t):
    F = Frame(t); L = LT('night', sky=tuple(c * 1.25 for c in LT('night').sky)); p = tl(t, [(-1, lambda q: anim.look_around(t, mouth='line')), (7.5, still(sf=110, ef=70, lean=8, neck=-3, look=.95, mouth='o'))]); bx = lerp(500, 775, sm((t + 1) / 17)); LL = L.copy(points=[pt(bx + 100, 640, .8, 190)])
    cam = lerp(0, 330, sm((t - 8.8) / 4.6)); bk = dict(x=bx - cam * .55, y=742, S=300, sail=1., lamp=1., rock=1.9, ded_fn=lambda cv, x, y, u: ded.draw(cv, x, y + 16, 228, p, LL, t=t, shadow=0))
    _, pos = sea_stage(F, t, cam, bk, L=LL); lx, ly = pos['lamp']; F.glow(lx, ly, 150, (1, .74, .34), .6); F.light(lx, ly, 190, (1, .72, .3), .8)
    z = lerp(1.0, 1.36, ss(-.5, 4.6, t)) - .36 * sm((t - 8.6) / 3.4); return F.finish(bloom=.65, zoom=z, focus=(bx, 660), fade=.92, sat=.92, shake=(0, 5 * math.sin(t * 1.4)), grade=((0, .003, .014), (.96, 1.0, 1.07)))

# ================================================================ 14. бегом к маяку
def run_scene(t, t0, SP=520., x0=0., bridge_t=4.7):
    F = Frame(t); td = 'night'; q = t - t0; wx = 760 + SP * q; cam = 90 - 34 * q; h = 335
    F.img(sky_plate(td, cl=2), -PAD - q * 4, 0); twinkle(F, t); F.img(far_land(td), -PAD - 8 * q, 0); sea_(td, 640).draw(F.fr, t); F.img(cape(td, 0, 0)[0], -PAD + 260 - 62 * q, -34)
    gs = SP * q; YG = 716; run_ground(F, gs + 400, YG); L = LT(td, pt(850, 700, .55, 260), kc=tuple(c * 1.4 for c in LT(td).kc), sky=tuple(c * 1.3 for c in LT(td).sky)); gy = ground_y(gs + 400 + 760, YG) + 70
    # мостик через ручей
    bw = SP * (bridge_t - t0) + 760; bsx = bw - gs - 380; yb = 940; up = 0
    if -900 < bsx < W + 100:
        p = curve([(bsx + 120, YG + 160), (bsx + 640, YG + 160), (bsx + 700, 1100), (bsx + 40, 1100)], True, .3); F.cv.drawPath(p, paint('#0a1c3c')); 
        for i in range(8): F.cv.drawPath(oval(bsx + 200 + 60 * i + 20 * math.sin(t * 2 + i), 930 + 22 * (i % 5), 40, 2.4), paint('#8fb6e8', .35 + .2 * math.sin(t * 3 + i)))
        F.img(bridge(td), bsx, yb - 210); u = (760 - bsx) / 760.; up = 76 * math.sin(math.pi * u) ** .9 if 0 < u < 1 else 0
        u2 = (560 - bsx) / 760.; upc = 76 * math.sin(math.pi * u2) ** .9 if 0 < u2 < 1 else 0
    else: upc = 0
    gy = gy if not up else min(gy, yb - 24 - up); cat(F.cv, 545, min(gy + 14 if not up else 990, yb - 20 - upc) if upc else ground_y(gs + 400 + 545, YG) + 84, 108, 'run', t, L)
    o = boy.draw(F.cv, 760, gy, h, anim.run(t, 1.9, 40, mouth='o', sb=30), L, t=t, flow=1.15, held=jarfn(.6, 1, 1, 9, dy=36, t=t)); jx, jy = o['hf']; F.light(jx, jy, 230, (1, .72, .32), .8); F.glow(jx, jy, 150, (1, .74, .34), .4); foreg(F, t, td, 'both', (gs * .9) % 160 - 80, 150)
    return F.finish(bloom=.65, zoom=1.04, shake=(0, 3 * math.sin(t * 24)), grade=((0, .003, .014), (.98, 1.0, 1.05)))
def lamproom_dark(t, act):
    pass
def s14(t):
    ta, tb = 6.2, 7.75
    def gasp():
        F = Frame(t); td = 'night'; cam = 60
        def mid(F, l, x0):
            F.img(hill_(td, 'left').at(t), -PAD - cam, 520); L = LT(td, pt(860, 760, .5, 260), sky=tuple(c * 1.3 for c in LT(td).sky), kc=tuple(c * 1.4 for c in LT(td).kc)); u = max(0, t - 1.6); x = 800 + 420 * u ** 1.4; gy = hy(td, 'left', min(x, 1500), 540, cam) + 26
            p = tl(t, [(-1, still(back=True, sf=16, ef=30, sb=12, eb=36, neck=-4)), (.4, P_(anim.surprise, mouth='open', talk=1), .12), (1.6, lambda q: anim.run(t, 1.9, 40, mouth='o'), .15)]); o = boy.draw(F.cv, x - cam, gy, 330, p, L, t=t, flow=.4 + .7 * (t > 1.7), held=jarfn(.72, 1, .8, 10, dy=44, t=t)); jx, jy = o['hf']; F.light(jx, jy, 200, (1, .72, .32), .6); F.glow(jx, jy, 140, (1, .74, .34), .35)
            bo = boulder(td); by = hy(td, 'left', 420, 500, cam); F.img(bo, 210 - cam, by - 196) if False else None; cat(F.cv, 470 + (0 if t < 1.9 else 520 * (t - 1.9)), gy + 10, 112, 'sit' if t < 1.9 else 'run', t, L)
        cape_stage(F, t, td, cam, 0., 0, mid=mid, fg='left'); return F.finish(bloom=.6, fade=.9, sat=.9, zoom=1.12, focus=(860, 640))
    def stairs():
        F = Frame(t); q = t - ta; tower_stage(F, t, 4.2 + q * 4.6, pose_=anim.run(t, 2.2, 40, mouth='o')); return F.finish(bloom=.6)
    def room():
        F = Frame(t); td = 'night'; L0 = LT(td, sky=tuple(c * 1.35 for c in LT(td).sky), kc=tuple(c * 1.25 for c in LT(td).kc))
        def mid(F):
            x = mv((7.3, 180), (8.2, 690), e='linear')(t); emp = 11.75; L = L0.copy(points=[pt(x + 110, 700, .4, 300)])
            p = tl(t, [(7, lambda q: anim.run(t, 1.9, 38, mouth='o', sf=60, ef=40)), (8.2, still(sf=112, ef=16, sb=16, eb=50, lean=6, neck=-10, mouth='o', look=.9), .3), (10.2, still(sf=104 + 8 * math.sin(t * 9), ef=18, sb=16, eb=50, lean=9, neck=-8, mouth='wavy', look=.9), .3), (11.2, still(sf=84, ef=30, sb=16, eb=50, lean=26, neck=14, mouth='o', look=.95), .4), (13.1, still(sf=20, ef=12, sb=6, eb=30, lean=8, neck=26, mouth='frown', look=.7), .6)])
            o = boy.draw(F.cv, x, 965, 420, p, L, t=t, held=lambda g, hh, h: lantern(g, hh[0], hh[1], .95, 1, 4 * math.sin(t * 3)), heldb=jarfn(.66, 1, .8, 9, dy=40, t=t)); hx, hy_ = o['hf']; F.light(hx, hy_ + 60, 330, (1, .72, .35), .75); F.glow(hx, hy_ + 62, 150, (1, .75, .38), .4); jx, jy = o['hb']; F.light(jx, jy, 160, (1, .72, .32), .4)
            cat(F.cv, mv((8.0, 60), (9.6, 420), e='linear')(t), 985, 128, 'run' if t < 9.6 else 'sit', t, L, head=(0, -8))
        lamp_stage(F, t, td, 0., 0, mid)
        def oilb(cv, x, y, r):
            q = skia.Paint(); q.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, y + 40)], [sk('#5b3f86'), sk('#ff9a5c')])); cv.drawRect(skia.Rect.MakeWH(2 * r + 10, 2 * r + 10), q); LL = LT('gold'); grass(cv, 0, 2 * r + 8, lambda xx: y + 88, 120, 34, grc(LT('dusk')), 5, wd=3); cv.drawRect(skia.Rect(0, y + 86, 2 * r + 10, 2 * r + 10), paint(mixc(*[grc(LT('dusk'))[i] for i in (0, 1)], .3))); sprite(cv, x - r, y - r, x + r, y + r, LL, lambda g: oilcan(g, x + 8, y + 92, 1.35, 3 * math.sin(t * 2)), shadow=(x, y + 92, 56, .4)); grass(cv, 0, 2 * r + 8, lambda xx: y + 128, 60, 40, grc(LT('dusk')), 6, wd=4)
        bubble(F, 420, 330, 165, ss(13.3, 13.8, t) * (1 - ss(16.0, 16.4, t)), oilb, tail=(660, 590)); return F.finish(bloom=.6, zoom=1.02 + .12 * ss(9.8, 11.6, t), focus=(840, 700), grade=((0, .003, .014), (1.0, 1.0, 1.03)), sat=1. - .1 * ss(11, 12, t))
    if t < 1.95: return gasp()
    if t < 2.35: return mix(gasp(), run_scene(t, 2.0), sm((t - 1.95) / .4))
    if t < ta - .3: return run_scene(t, 2.0)
    if t < ta: return mix(run_scene(t, 2.0), stairs(), sm((t - ta + .3) / .3))
    if t < tb - .25: return stairs()
    if t < tb: return mix(stairs(), room(), sm((t - tb + .25) / .25))
    return room()

# ================================================================ 15. кладовая
def store_bg(F, t): s = store(); F.img(s['img'], -PAD, 0); F.light(1300, 290, 420, (1, .74, .4), .22 + .02 * math.sin(t * 3)); F.glow(1300, 290, 240, (1, .76, .4), .35)
def store_L(jx, jy, k=.5): return LT('night', pt(1300, 320, .5, 640), pt(jx, jy, k, 300), kc=(.62, .54, .50), sky=(.34, .34, .48), gnd=(.2, .16, .14))
def s15(t):
    td = 'night'; ta = 2.6
    def stairs():
        F = Frame(t); tower_stage(F, t, 9.2 - (t + .6) * 3.0, pose_=anim.run(t, 2.0, 38, mouth='o'), face=-1); return F.finish(bloom=.6)
    def room():
        F = Frame(t); store_bg(F, t); x = mv((2.2, 200), (3.5, 780), e='linear')(t); look_ = ss(10.9, 11.6, t)
        p = tl(t, [(2, lambda q: anim.run(t, 1.7, 36, mouth='o', sf=70, ef=40)), (3.45, still(sf=30, ef=40, sb=30, eb=60, mouth='smile', look=.9, neck=-3), .25), (4.9, lambda q: anim.pose(sf=52 + 6 * math.sin(q * 6), ef=20, sb=30, eb=60, neck=8 * math.sin(q * 3.4), look=.5 + .4 * math.sin(q * 3.4), mouth='o'), .3), (6.9, still(sf=24, ef=40, sb=30, eb=60, neck=-12, look=.75, mouth='wavy'), .3), (8.4, lambda q: anim.pose(sf=20, ef=40, sb=30, eb=60, neck=10 * math.sin(min(1, q * 1.4) * 6.28), look=.4, mouth='frown'), .3), (9.0, still(sf=24, ef=40, sb=30, eb=60, neck=-12, look=.75, mouth='o'), .3), (11.0, still(sf=54, ef=70, sb=50, eb=76, neck=18, lean=4, look=.8, mouth='line'), .5)])
        L = store_L(x + 80, 760, .3 + .3 * look_); reach = None; o = boy.draw(F.cv, x, 960, 420, p, L, t=t, heldb=jarfn(.8, 1, 1, 12, dy=44, t=t) if t < 11.1 else None, held=jarfn(.95, 1, 1, 14, dy=46, t=t, dx=-6) if t >= 11.1 else None); jx, jy = o['hb'] if t < 11.1 else o['hf']; F.light(jx, jy, 260, (1, .72, .32), .45 + .3 * look_); F.glow(jx, jy, 170, (1, .74, .34), .3 + .2 * look_)
        cat(F.cv, mv((2.8, 180), (4.6, 540), e='linear')(t), 980, 128, 'run' if t < 4.6 else 'sit', t, L, head=(0, -6))
        def b1(cv, xx, yy, r):
            sprite(cv, xx - r, yy - r, xx + r, yy + r, LT('gold'), lambda g: basket(g, xx, yy + 52, 1.15, 4 * math.sin(t * 2)))
            for i in range(9): u = (t * 1.3 + i * .37) % 1; px = xx - 40 + i * 10; cv.drawPath(oval(px, yy + 20 + 120 * u * u + (i % 3) * 12, 4.5, 8), paint('#f3bb48', .95 * (1 - u * .5)))
            cv.drawPath(curve([(xx + 16, 0), (xx + 14, yy - 60), (xx + 12, yy - 10)], False), paint('#f0b440', 1, 11))
        def b2(cv, xx, yy, r):
            q = skia.Paint(); q.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, 2 * r)], [sk('#12265a'), sk('#3f6a80')])); cv.drawRect(skia.Rect.MakeWH(2 * r + 10, 2 * r + 10), q); bstars(cv, 14, r); cv.drawRect(skia.Rect(0, yy + 100, 2 * r + 10, 2 * r + 10), paint('#1f4a48')); goat(cv, xx + 26, yy + 128, 196, 'stand', t, LV(), face=-1, neck=30 + 4 * math.sin(t * 7), chew=1, held=lambda g, m, s: bucket(g, m[0] + 4, m[1] + 78, .56, 6 * math.sin(t * 7))); grass(cv, 0, 2 * r + 8, lambda x_: yy + 150, 90, 36, grc(LT('twi')), 5, wd=3.4)
        q = (x + 40, 560); bubble(F, 1010, 285, 178, pulse(t, 7.0, 8.4, .3), b1, tail=q); bubble(F, 1010, 285, 178, pulse(t, 9.0, 10.8, .3), b2, tail=q)
        return F.finish(bloom=.6, zoom=1.02 + .42 * sm((t - 10.9) / 4.2), focus=(860, 740))
    if t < ta - .3: return stairs()
    if t < ta: return mix(stairs(), room(), sm((t - ta + .3) / .3))
    return room()

# ================================================================ 16. «Летите»
def s16(t):
    td = 'night'; op = 1 - ss(12.0, 12.7, t); JX, JY = 812, 726; tc = 15.0
    def yardp():
        F = Frame(t); k = 1 - ss(13.4, 15.4, t) * .9
        def mid(F):
            L = LT(td, pt(JX, 700, .55 * k, 320), sky=tuple(c * 1.35 for c in LT(td).sky), kc=tuple(c * 1.4 for c in LT(td).kc)); up = ss(12.6, 13.6, t)
            p = tl(t, [(-1, still(sf=56, ef=62, sb=48, eb=70, neck=17, lean=3, mouth='line', look=.8)), (4.0, still(sf=66, ef=62, sb=58, eb=70, neck=8, lean=4, mouth='smile', look=.85), .6), (5.9, still(sf=56, ef=62, sb=48, eb=70, neck=22, lean=6, mouth='frown', look=.8), .7), (7.6, still(sf=60, ef=62, sb=52, eb=70, neck=12, lean=3, mouth='line', talk=1 if (7.7 < t < 10.2 or 10.8 < t < 11.3) else 0, look=.8), .4), (11.8, still(sf=62, ef=56, sb=56, eb=66, neck=6, lean=2, mouth='line', look=.8), .4), (13.3, still(sf=96, ef=34, sb=84, eb=44, neck=-18, lean=-4, mouth='smile', look=.7), .8)])
            n = int(14 * (1 - ss(13.0, 15.4, t))); o = boy.draw(F.cv, 720, 938, 350, p, L, t=t, flow=.2 + .25 * up, held=lambda g, hh, h: jar(g, hh[0] + 2, hh[1] + 48, .92, op, k, t, n)); hx, hy_ = o['hf']; F.light(hx, hy_, 300, (1, .72, .32), .65 * k); F.glow(hx, hy_, 190, (1, .74, .34), .4 * k); mid.p = (hx, hy_ - 44)
            cat(F.cv, 500, 950, 120, 'sit', t, L, head=(6 * n1(t * .6, 2), -14 * up))
        yard_stage(F, t, td, 0, 0., mid)
        ox, oy = mid.p
        for i in range(170):        # спираль вверх
            t0 = 12.75 + 2.9 * rnd(i, 1) ** .8; q = t - t0
            if q < 0: continue
            r = 26 + 130 * sm(q / 1.6) + 60 * rnd(i, 3) * sm(q / 2); a = q * (2.4 + rnd(i, 4)) + i * 2.4; y = oy - 60 * q - 95 * q * q; x = ox + r * math.cos(a) + 90 * q * (rnd(i, 5) - .4)
            F.fly(x, y + r * .22 * math.sin(a), 46 + 34 * rnd(i, 6), ss(0, .25, q) * (.7 + .3 * math.sin(t * 5 + i))); 
            if i % 9 == 0: F.light(x, y, 120, (1, .78, .36), .22)
        return F.finish(bloom=.7, zoom=1.24 - .20 * ss(12.2, 14.4, t), focus=(790, 800), grade=((0, .003, .012), (1., 1., 1.03)))
    def capep():
        F = Frame(t); q = t - tc
        def mid(F, l, x0):
            lx, ly = l
            for i in range(360):
                z = rnd(i, 1); u = (z + q * (.075 + .05 * rnd(i, 2))) ; yy = 700 - 820 * u; r = (70 + 60 * math.sin(u * 5)) * (1 + u * 1.7) * (.55 + .8 * rnd(i, 3)); a = t * (1.0 + .5 * rnd(i, 4)) + i * 2.4 + u * 6; F.fly(lx + r * math.cos(a) + 70 * u, yy + r * .2 * math.sin(a), 30 + 34 * rnd(i, 5), (.55 + .45 * math.sin(t * 3 + i)) * ss(0, .1, u) * (1 - ss(.92, 1.1, u)))
            for j in range(4): F.light(lx, 620 - j * 150, 170, (1, .78, .36), .35)
        cape_stage(F, t, td, lerp(10, 40, q / 7), 0., 0, mid=mid); return F.finish(bloom=.8, zoom=1.22, focus=(1180, lerp(760, 180, sm(q / 5.4))))
    if t < tc: return yardp()
    if t < tc + .8: return mix(yardp(), capep(), sm((t - tc) / .8))
    return capep()

# ================================================================ 17. огонь
def s17(t):
    td = 'night'; ta, tb, tc = 2.45, 4.0, 13.35
    def pour():
        F = Frame(t); store_bg(F, t); oil = ss(.2, 2.0, t); L = store_L(1240, 800, .1); JX, JY = 1258, 912
        o = boy.draw(F.cv, 1060, 962, 420, still(lean=30, neck=6, sf=52, ef=22, sb=40, eb=30, hf=30, kf=50, hb=6, kb=46, mouth='line', look=.95)(t), L, t=t, reach={'f': (JX - 26, JY - 50), 'b': (JX - 34, JY - 14)}); 
        if t < 2.05: F.cv.drawPath(curve([(1258, 792), (1258 + 2 * math.sin(t * 9), 850), (1258, JY - 12 - 80 * oil)], False), paint('#f3b23c', 1, 11))
        sprite(F.cv, JX - 80, JY - 150, JX + 80, JY + 12, L, lambda g: jar(g, JX, JY, 1.0, 0., 0., t, 0, .08 + .82 * oil), shadow=(JX, JY, 44, .4)); cat(F.cv, 760, 980, 128, 'sit', t, L, head=(0, 6)); return F.finish(bloom=.6, zoom=1.26, focus=(1200, 800))
    def stairs():
        F = Frame(t); tower_stage(F, t, 3.4 + (t - ta) * 4.6, pose_=anim.run(t, 2.2, 40, mouth='line'), jar_=lambda g, hh, h: jar(g, hh[0], hh[1] + 34, .55, 0, 0, t, 0, .85), glow=.6); return F.finish(bloom=.6)
    def room():
        F = Frame(t); fl = ss(8.0, 8.4, t); blink = 1 - .75 * pulse(t, 8.9, 9.25, .18); grow = ss(9.7, 11.2, t); lit = ss(11.7, 13.3, t); k = min(1, .10 * fl * blink + .22 * grow + .75 * lit); L0 = LT(td, sky=tuple(c * 1.35 + .35 * k * w for c, w in zip(LT(td).sky, (1, .8, .5))), kc=tuple(c * 1.25 for c in LT(td).kc))
        def mid(F):
            x = mv((3.6, 380), (4.4, 690), (11.4, 690), (12.6, 560))(t); L = L0.copy(points=[pt(860, 560, .3 + .7 * k, 420), pt(x + 110, 720, .25 * (1 - lit), 260)])
            p = tl(t, [(3, lambda q: anim.run(t, 1.9, 38, mouth='line')), (4.4, still(sf=78, ef=30, sb=64, eb=50, lean=12, neck=4, mouth='line', look=.95), .3), (5.0, still(sf=76, ef=30, sb=60, eb=50, lean=8, neck=2, mouth='line', talk=.8 if t < 5.8 else 0, look=.9), .3), (6.5, still(sf=112, ef=14, sb=20, eb=40, lean=8, neck=-8, mouth='line', look=.9), .5), (8.4, still(sf=100, ef=24, sb=20, eb=40, lean=5, neck=-10, mouth='o', look=.9), .4), (10.6, still(sf=40, ef=50, sb=30, eb=60, lean=-3, neck=-14, mouth='o', look=.8), .5), (12.3, still(sf=126, ef=10, sb=-112, eb=-10, lean=-5, neck=-16, mouth='grin', look=.6), .5)])
            pourj = t < 5.9; held = (lambda g, hh, h: jar(g, hh[0] + 4, hh[1] + 36, .8, 0, 0, t, 0, .85 * (1 - ss(4.6, 5.8, t)), 52 * ss(4.4, 4.8, t))) if pourj else (lambda g, hh, h: lantern(g, hh[0], hh[1], .95, 1, 4 * math.sin(t * 3))) if t < 11.2 else None
            o = boy.draw(F.cv, x, 965, 420, p, L, t=t, held=held, flow=.15 + .2 * lit)
            if not pourj and t < 11.2: hx, hy_ = o['hf']; F.light(hx, hy_ + 60, 300, (1, .72, .35), .55); F.glow(hx, hy_ + 62, 140, (1, .75, .38), .35)
            cat(F.cv, 420, 985, 128, 'sit', t, L, head=(0, -10 * grow))
            if fl > 0 and lit < 1:     # сам огонёк в линзе
                h_ = (44 + 20 * math.sin(t * 13) * .2) * blink * (1 + 2.0 * grow); f = curve([(960, 560 - h_ * 1.5), (960 + h_ * .34, 560 - h_ * .5), (960 + h_ * .22, 566), (960 - h_ * .22, 566), (960 - h_ * .34, 560 - h_ * .5)], True, .5); q = paint('#ffb648', .8 * fl * (1 - lit), blur_=8); q.setBlendMode(PLUS); F.cv.drawPath(f, q); F.cv.drawPath(f, paint('#ffe9a8', fl * (1 - lit), blur_=2)); F.glow(960, 540, 160 + 190 * grow, (1, .75, .35), (.45 * fl * blink + .3 * grow) * (1 - lit)); F.light(960, 540, 260 + 300 * grow, (1, .74, .36), (.5 * fl * blink + .5 * grow) * (1 - .5 * lit))
            if lit > 0:                # волна света по комнате
                w = ss(11.9, 13.4, t); F.glow(960, 520, 300 + 900 * w, (1, .84, .5), .5 * math.sin(math.pi * min(1, w)) ** .8)
        lamp_stage(F, t, td, lit, 0, mid)
        if t < 5.9: pass
        else: pass
        return F.finish(bloom=.65, zoom=1.24 - .20 * ss(11.2, 12.8, t), focus=(870, 640))
    def capep():
        F = Frame(t); q = t - tc; az = 2.45 + q * .40
        def mid(F, l, x0):
            VF(150, 8).draw(F, t, .8, 0, (.35, 1.1), light=.25, over=lambda i, x, y: (l[0] + (x - 960) * .55, y - 260 - 200 * rnd(i, 2)))
        cape_stage(F, t, td, lerp(-60, 70, q / 10), 1., None, az=az, bk=ss(-.2, .8, q) * 1.15, mid=mid); return F.finish(bloom=.85, zoom=1.14 - .12 * sm(q / 7), focus=(1300, 300), sat=1.08)
    if t < ta - .25: return pour()
    if t < ta: return mix(pour(), stairs(), sm((t - ta + .25) / .25))
    if t < tb - .25: return stairs()
    if t < tb: return mix(stairs(), room(), sm((t - tb + .25) / .25))
    if t < tc: return room()
    if t < tc + .7: return trans('beam', room(), capep(), (t - tc) / .7)
    return capep()

# ================================================================ 18. лодка поворачивает
def s18(t):
    F = Frame(t); hit = ss(.7, 1.6, t); turn_ = sm((t - 3.6) / 3.4); f = lerp(1, -1, turn_); f = f if abs(f) > .16 else (.16 if f >= 0 else -.16)
    az = lerp(-.42, .10, hit) + .06 * math.sin(t * .7) * hit; L = LT('night', sky=tuple(c * 1.25 for c in LT('night').sky)).copy(points=[(500, 420, 260, (.42 * hit, .32 * hit, .17 * hit), 900)])
    x = mv((-1, 800), (3.6, 870), (7, 850), (12.5, 520))(t); p = tl(t, [(-1, still(sf=110, ef=70, lean=8, neck=-3, look=.95, mouth='o')), (1.5, still(sf=150, ef=16, neck=-10, look=.8, mouth='grin'), .3), (3.3, still(sf=60, ef=30, sb=50, eb=30, lean=-6, mouth='smile', look=.8), .5), (7.4, P_(anim.wave, mouth='smile'), .5)]); LD = L.copy(points=L.points + [pt(x + 100, 640, .5, 190)])
    cam = lerp(330, 60, sm((t - 2.5) / 6)); xs = x - cam * .55 + 40
    bk = dict(x=xs, y=742, S=310, face=f, sail=1., lamp=1., rock=1.3, wake=.8 * ss(6.4, 8, t), ded_fn=lambda cv, xx, y, u: ded.draw(cv, xx, y + 16, 235, p, LD, face=1 if f > 0 else -1, t=t, shadow=0))
    (lx, ly), pos = sea_stage(F, t, cam, bk, az=az, bk=1.15 * ss(-.4, .6, t), L=LD, lamp=1); q = pos['lamp']; F.glow(*q, 130, (1, .74, .34), .5); F.light(xs, 620, 330, (1, .78, .42), .30 * hit); F.glow(xs, 600, 420, (1, .8, .45), .07 * hit)
    return F.finish(bloom=.75, zoom=1.22 - .16 * sm((t - 3) / 6), focus=(xs, 640), shake=(0, 4 * math.sin(t * 1.4)))

# ================================================================ 19–20. причал ночью
def beam_az(t): return .55 + .42 * math.sin(t * .33)
def night_L(*p): return LT('night', *p, sky=tuple(c * 1.45 for c in LT('night').sky), kc=tuple(c * 1.35 for c in LT('night').kc))
def s19(t):
    F = Frame(t); ph = SC['truth']['ph']; ond, onb = talkin(ph, (0, 2, 3)), talkin(ph, (6, 7, 8, 9, 10)); L = night_L(pt(1000, 640, .32, 420)); DX, SX = 985, 660; sad_ = ss(15.8, 16.8, t)
    def boatf(F, s):
        in_ = t < 1.6; u = clamp01((t - .3) / 1.3); pd = anim.layer(anim.walk(t, .85, 24), mouth='open', talk=1.) if u > 0 else still(mouth='open', talk=1.)(t); xx = lerp(0, 1105 - (BX - .17 * BS), sm(u)); yy = lerp(0, -112, sm(u)) - 40 * math.sin(math.pi * u); sboat(F, s, BX, BY, BS, t, L, rock=.55, lamp=1, ded_fn=ded_in_boat(t, pd, L, -1, None, xx, yy) if in_ else None)
    def mid(F, s):
        if t >= 1.6:
            x = mv((1.6, 1105), (3.0, DX), e='linear')(t); pd = tl(t, [(1, lambda q: anim.walk(t, .85, 20, mouth='smile', talk=1 if ond(t) else 0)), (2.95, lambda q: gest(t, 1 if ond(t) else 0, mouth='smile'), .3), (8.3, lambda q: anim.layer(gest(t, 1 if ond(t) else 0, mouth='line'), sf=58, ef=70, neck=5), .4), (10.0, still(mouth='line', neck=8, look=.8, sf=16, ef=30), .5), (17.0, still(mouth='line', neck=12, look=.85, sf=18, ef=30, lean=5), .6), (23.0, still(mouth='line', neck=15, look=.85, sf=26, ef=40, lean=7), .6)]); ded.draw(F.cv, x, 814, 425, pd, L, face=-1, t=t)
        pb = tl(t, [(-1, still(mouth='smile', neck=-7, look=.85, sf=26, ef=30)), (5.0, still(mouth='line', neck=-5, look=.8)), (8.4, still(mouth='wavy', neck=2, look=.6, sf=-20, ef=60, sb=-22, eb=60), .4), (10.8, lambda q: anim.add(still(mouth='line', look=.75, sf=-20, ef=60, sb=-22, eb=60)(q), neck=4 + 5 * sm(math.sin(q * 1.6) * .5 + .5) * (q < 4.4)), .5), (15.4, still(mouth='line', neck=26, look=.6, sf=4, ef=8, sb=-2, eb=8, lean=9), .8), (18.5, lambda q: anim.layer(still(mouth='line', neck=17, look=.75, sf=10, ef=14, sb=0, eb=10, lean=6)(q), talk=.9 if onb(t) else 0), .5), (21.7, lambda q: anim.layer(still(mouth='line', neck=10, look=.8, sf=62, ef=112, sb=0, eb=10, lean=4)(q), talk=.9 if onb(t) else 0), .5), (25.2, lambda q: anim.layer(still(mouth='frown', neck=20, look=.75, sf=20, ef=30, sb=14, eb=30, lean=8)(q), talk=.9 if onb(t) else 0), .5)])
        o = boy_pier(F, t, pb, SX, L=L, flow=.25 + .1 * math.sin(t * .7)); sprite(F.cv, SX - 130, 720, SX - 30, 830, L, lambda g: jar(g, SX - 84, 816, .62, 0, 0, t, 0), shadow=(SX - 84, 816, 26, .3))
        lean = ss(17.0, 18.2, t); cat(F.cv, lerp(520, 596, lean), 817, 100, 'walk' if .02 < lean < .98 else 'sit', t, L, head=(10 * lean, 0))
        def nodb(cv, x, y, r): bstars(cv, 16, r); boy.draw(cv, x, y + 190, 330, anim.layer(still(mouth='smile', look=.7)(t), neck=4 + 16 * abs(math.sin((t - 13.5) * 3.2)) if t > 13.4 else 0), night_L(pt(x, y, .3, 300)), t=t, shadow=0)
        bubble(F, 560, 270, 160, pulse(t, 11.4, 15.5, .4) , nodb, tail=(640, 510))
    pier_stage(F, t, 'night', 0, 1, beam_az(t), 1., mid, boatf); F.light(1000, 560, 520, (1, .78, .45), .20); VF(60, 12).draw(F, t, .5, 0, (.35, 1.1), over=lambda i, x, y: (x, y - 120))
    z = 1.03 + .16 * ss(2.6, 5.0, t) + .16 * ss(15.4, 18.0, t); return F.finish(bloom=.7, zoom=z, focus=(lerp(880, 820, ss(15, 18, t)), 700), sat=1.04)
def s20(t):
    F = Frame(t); ph = SC['hug']['ph']; on = talkin(ph, (2, 3)); L = night_L(pt(900, 620, .4, 420)); SX = 700; hug = ss(3.7, 4.6, t); rel = ss(12.0, 13.0, t); hk = hug * (1 - rel)
    def boatf(F, s): sboat(F, s, BX, BY, BS, t, L, rock=.55, lamp=1)
    def mid(F, s):
        xd = lerp(985, 852, sm((t - 2.7) / 1.0)); wk = 2.7 < t < 3.7; kneel = lambda q: anim.pose(hf=84, kf=88, hb=-6, kb=84, fb=-50, sf=60, ef=30, sb=46, eb=30, lean=12, neck=10, mouth='smile', look=.8)
        pd = tl(t, [(-1, still(mouth='line', neck=15, look=.85, sf=26, ef=40, lean=7)), (2.7, lambda q: anim.walk(t, .85, 18, mouth='smile')), (3.55, kneel, .6), (7.3, lambda q: anim.layer(kneel(q), talk=1 if on(t) else 0, neck=4 + 3 * n1(t, 3))), (12.4, lambda q: anim.pose(hf=84, kf=88, hb=-6, kb=84, fb=-50, sf=112 * ss(14.6, 15.4, t) + 40 * (1 - ss(14.6, 15.4, t)), ef=14, sb=30, eb=40, lean=0, neck=-14, mouth='smile', look=.7), .8)])
        pb = tl(t, [(-1, still(mouth='frown', neck=20, look=.75, sf=20, ef=30, sb=14, eb=30, lean=8)), (3.9, still(mouth='smile', neck=2, look=.8, sf=88, ef=20, sb=76, eb=24, lean=10), .5), (9.2, still(mouth='smile', neck=-4, look=.8, sf=88, ef=20, sb=76, eb=24, lean=10), .5), (12.4, still(mouth='smile', neck=-16, look=.75, sf=26, ef=24, lean=0), .8)])
        od = ded.draw(F.cv, xd, 814, 425, pd, L, face=-1, t=t, reach={'f': (lerp(790, SX + 6, hk), lerp(620, 690, hk))} if 3.6 < t < 12.6 else None)
        ob = boy_pier(F, t, pb, SX + 34 * hk, L=L, flow=.25, reach={'f': (xd - 30, 640)} if .4 < hk else None)
        if .15 < hk: ded_arm(F, od, L)
        cat(F.cv, 560, 817, 100, 'sit', t, L, head=(8 * math.sin(t * .8), -8 * rel))
    pier_stage(F, t, 'night', 0, 1, beam_az(t + 27.2), 1., mid, boatf); k = .5 + .5 * ss(4, 9, t); F.light(860, 600, 520, (1, .78, .45), .20 + .15 * hug)
    VF(150, 12).draw(F, t, k, 0, (.35, 1.8), light=.3, over=lambda i, x, y: (x, y - 120 - 60 * ss(4, 10, t)))
    if t > 11.5: q = skia.Paint(); k2 = ss(12.0, 15, t); [star(F, rnd(i, 51) * W, rnd(i, 52) * 430, 5 + 7 * rnd(i, 53), k2 * (.5 + .5 * math.sin(t * (1 + rnd(i, 54)) + i))) for i in range(60)]
    z = 1.35 - .30 * sm((t - 10.8) / 4.2); return F.finish(bloom=.75, zoom=z, focus=(820, lerp(700, 560, rel)), sat=1.06)

# ================================================================ 21. утро, масло налито
def s21(t):
    td = 'morn'; ta = 5.35
    def room():
        F = Frame(t); L = LT(td)
        def mid(F):
            JX = 838; p = tl(t, [(-1, still(sf=76, ef=26, sb=60, eb=40, lean=12, neck=4, mouth='smile', look=.9)), (3.6, still(sf=30, ef=60, sb=24, eb=60, mouth='grin', neck=-6, look=.6), .4)]); rot = lerp(0, -50, ss(-.6, .4, t) * (1 - ss(3.0, 3.6, t)))
            o = boy.draw(F.cv, 640, 965, 420, p, L, t=t); hx, hy_ = o['hf']; pr = ss(.2, .5, t) * (1 - ss(2.9, 3.1, t)); 
            sprite(F.cv, hx - 190, hy_ - 210, hx + 230, hy_ + 160, L, lambda g: g and oilcan_f(g, hx + 34, hy_ + 46, 1.15, -rot))
            if pr > .5: F.cv.drawPath(curve([(hx + 122, hy_ - 4), (hx + 142, hy_ + 26), (hx + 146, 742)], False), paint('#f3b23c', 1, 9))
            sprite(F.cv, *[int(v) for v in (hx - 70, hy_ - 70, hx + 70, hy_ + 70)], L, lambda g: boy._arm(g, o['J'], o['M'], 'f', o['p'], 1.)); cat(F.cv, 1240, 985, 128, 'sit', t, L, face=-1, head=(6 * n1(t, 3), -4))
        F_ = lamp_stage(F, t, td, 0., 0, mid); return F.finish(bloom=.5, rays=(260, 560, .3, '#ffdca0'), zoom=1.14 - .06 * sm(t / 5), focus=(800, 700))
    def yd():
        F = Frame(t); L = LT(td); q = t - ta
        def mid(F):
            gx = mv((5.0, -260), (7.8, 560), e='linear')(t); dn = ss(7.9, 8.3, t); md = 'walk' if t < 7.8 else 'stand'; hb = (lambda g, m, s: bucket(g, m[0] - 4, m[1] + 138, .95, 5 * math.sin(t * 7) if md == 'walk' else 0, 1)) if t < 8.3 else None
            pd = tl(t, [(5, still(mouth='smile', look=.85, sf=20, ef=40)), (8.6, P_(anim.laugh, mouth='grin'), .3)]); ded.draw(F.cv, 1240, 926, 455, pd, L, face=-1, t=t)
            pb = tl(t, [(5, still(mouth='o', look=.9, sf=30, ef=40)), (7.9, still(mouth='o', look=.95, lean=14, neck=10, sf=40, ef=40), .3), (9.0, P_(anim.laugh, mouth='grin'), .3)]); boy.draw(F.cv, 980, 938, 322, pb, L, face=-1, t=t)
            o = goat(F.cv, gx, 962, 330, md, t, L, neck=mv((7.6, 0), (8.2, 34), (9.0, 30), (9.5, -8))(t), chew=1 if t > 9.8 else 0, held=hb)
            if t >= 8.3: bx, by = 792, 950; sprite(F.cv, bx - 90, by - 150, bx + 90, by + 20, L, lambda g: bucket(g, bx, by, .95, 6 * damp(t - 8.3, 1, 2.5, 3), 1), shadow=(bx, by, 44, .35)); puff(F, bx, by, (t - 8.3) / .7, 30)
            cat(F.cv, mv((8.8, 1420), (10.4, 1085))(t) if t > 8.8 else 1420, 960, 112, 'walk' if 8.8 < t < 10.4 else 'sit', t, L, face=-1)
        yard_stage(F, t, td, 0, mid=mid, cl=1, gull=3); return F.finish(rays=rays_(td, .35, 330), bloom=.5, zoom=1.03 + .16 * ss(8.0, 9.2, t), focus=(840, 860), shake=(0, 4 * damp(t - 8.3, 1, 6, 6)))
    if t < ta: return room()
    if t < ta + .6: return mix(room(), yd(), sm((t - ta) / .6))
    return yd()
def oilcan_f(g, x, y, s, rot): 
    """кувшин носиком вправо"""
    M = T(x, y, s, rot, -1); g.add(ribbon([(30, -78), (58, -70), (54, -34), (32, -22)], 9), '#9a6a2c', R=5, M=M, ao=.1); g.add(ribbon([(-26, -30), (-52, -62), (-66, -92)], 17, 9), '#c08a3e', R=6, M=M, spec=.8, ao=.1)
    g.add(curve([(-32, 0), (-38, -36), (-24, -76), (-13, -92), (13, -92), (24, -76), (38, -36), (32, 0)], True, .5), '#c9954a', R=24, M=M, spec=.9, ao=.3); g.add(rrect(-16, -102, 16, -90, 4), '#a87a30', R=5, M=M, spec=.6, ao=.2)

# ================================================================ 22 + финал
ELINES = (('Конец', 330, 380, 300),)
def s22(t):
    F = Frame(t); td = 'lilac'; ph = SC['moral']['ph']; cam = lerp(-90, 50, sm((t + 1) / 22)); fk = .15 + .85 * ss(14.6, 18.5, t); L0 = LT(td); L = L0.copy(sky=tuple(c * 1.2 for c in L0.sky), points=[pt(700, 600, .30 * fk, 500)])
    def mid(F, l, x0):
        VF(170, 21).draw(F, t, fk, cam, (.35, .8), light=.25, over=lambda i, x, y: (x, y - 60 + 200 * (1 - fk)), cnt=170 * fk)
        F.img(hill_(td, 'flat').at(t), -PAD - cam, 640); G = lambda x: hy(td, 'flat', x, 640, cam) + 44; sway = 1.5 * math.sin(t * .5)
        goat(F.cv, 1330 - cam, G(1330) + 14, 250, 'stand', t, L, face=-1, neck=34 + 5 * math.sin(t * .8) if (t % 9) < 6 else -5, chew=1 if (t % 9) < 6 else 0)
        tk = talkin(ph, (0, 1, 2, 3))(t); arm = ss(12.4, 13.2, t); d = ded.draw(F.cv, 860 - cam, G(860) + 26, 440, anim.combine(anim.sit_floor(t), anim.pose(back=True, sf=20, ef=40, sb=30 + 34 * arm, eb=50 - 30 * arm, neck=(5 if t > 4 else 2) + sway, lean=1 + 2 * arm)) | dict(back=True), L, face=-1, t=t)
        b = boy.draw(F.cv, 640 - cam, G(640) + 30, 330, anim.combine(anim.sit_floor(t), anim.pose(back=True, sf=26 + (22 * n1(t * .9, 3) + 30 if tk else 0), ef=44, sb=16, eb=50, neck=-3 + (4 * n1(t * 1.3, 5) if tk else 0) + 4 * arm, lean=1 - 3 * arm)) | dict(back=True), L, face=1, t=t, flow=.4)
        cat(F.cv, 440 - cam, G(440) + 36, 112, 'sit', t, L, back=True, head=(9 * math.sin(t * .9), 0)); VF(170, 21).draw(F, t, fk, cam, (.8, 1.5), light=.3, over=lambda i, x, y: (x, y + 60), cnt=170 * fk)
    cape_stage(F, t, td, cam, 1., None, az=2.5 + .55 * math.sin(t * .24), bk=.8 * ss(-1, 1.5, t), mid=mid, fg=None, gull=0); foreg(F, t, td, 'both', cam, 150)
    letters(F, t, ELINES, 20.3, 32.2, step=8.)
    e = ss(33.0, 34.1, t); return F.finish(bloom=.75, zoom=1.10 - .08 * sm(t / 20), focus=(900, 640), fade=1 - e)

SCENES = [title] + [globals()['s%02d' % i] for i in range(23)]
