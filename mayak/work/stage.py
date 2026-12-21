# -*- coding: utf-8 -*-
"""Сцены-площадки и общие приёмы фильма «Маяк и светлячки»."""
import json, functools, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from lum.places import *
from lum.fx import *
from lum.cast import *
from lum.things import *
from motionkit import anim
TL = json.load(open('timeline.json')); SC = {s['id']: s for s in TL['sc']}
FPS = 30
def clamp(x, a=0., b=1.): return a if x < a else b if x > b else x
def LT(td, *pts, **k): return TOD[td]['L'].copy(points=list(pts), **k) if (pts or k) else TOD[td]['L']
def pt(x, y, k=.7, r=200, z=70, col=(1., .72, .30)): return (x, y, z, tuple(c * k for c in col), r)
def win(t, a, b, f=.4): return ss(a, a + f, t) * (1 - ss(b - f, b, t))
mv = lambda *k, e='smooth': anim.Move(list(k), e)

# ---------------------------------------------------------------- позы
def tl(t, segs, fade=.28):
    """[(t0, fn(lt)[, fade])] -> поза с мягкой сменой"""
    cur = None
    for i, s in enumerate(segs):
        if i == 0: cur = s[1](t - s[0]); continue
        if t < s[0]: break
        f = s[2] if len(s) > 2 else fade; k = sm((t - s[0]) / f) if f else 1; n = s[1](t - s[0]); cur = n if k >= 1 else anim.blend(cur, n, k)
    return cur
def gest(t, on=1., e=1., **kw):
    """разговор: спокойные жесты, руки не закрывают лицо"""
    p = anim.idle(t); p.update(sf=24 + 16 * n1(t * .8, 1) * e, ef=48 + 20 * n1(t * .9, 2) * e, sb=-6 + 6 * n1(t * .7, 4), eb=16 + 10 * n1(t * .8, 6), neck=3.5 * n1(t * 1.2, 8), lean=2 + 2 * n1(t * .5, 2), look=.6, talk=on)
    p.update(kw); return p
def P_(fn, **kw): return lambda t: anim.layer(fn(t), **kw)
def still(**kw): return lambda t: anim.layer(anim.idle(t), **kw)
def talkin(ph, idx): return lambda t: any(ph[i]['a'] - .05 <= t <= ph[i]['b'] + .02 for i in idx)
def rotated(F, x, y, a, fn):
    F.cv.save(); F.cv.rotate(a, x, y); r = fn(); F.cv.restore(); return r
def unrot(x, y, a, q): r = math.radians(-a); dx, dy = q[0] - x, q[1] - y; return (x + dx * math.cos(r) - dy * math.sin(r), y + dx * math.sin(r) + dy * math.cos(r))
def hang(fn, hgt, s, rot=0., dy=0):
    """предмет висит на ручке: hgt — высота ручки над дном"""
    r = math.radians(rot); return lambda g, hh, h: fn(g, hh[0] - hgt * s * math.sin(r), hh[1] + hgt * s * math.cos(r) + dy, s, rot)
def ded_arm(F, o, L):
    """передняя рука дедушки поверх другого героя (объятие)"""
    m = .3 * o['h']; q = [o['hf'], o['sh']]; x0, x1 = min(a[0] for a in q) - m, max(a[0] for a in q) + m; y0, y1 = min(a[1] for a in q) - m, max(a[1] for a in q) + m; sprite(F.cv, x0, y0, x1, y1, L, lambda g: ded._arm(g, o['J'], o['M'], 'f', o['p'], 1.))

# ---------------------------------------------------------------- вода, трава
@functools.lru_cache(None)
def sea_(td, hz, y1=H, sx=None, sp=None, amp=1., crest=.1): return Sea(hz, y1, sx=TOD[td]['sun'][0] * PW - PAD if sx is None else sx, deep=DEEP[td], sp=(.25 if td in ('night', 'twi') else 1.) if sp is None else sp, amp=amp, crest=crest)
@functools.lru_cache(None)
def fg_(td, side='left'): im, fx = fore_grass(td, side=side); return Sway(im, fx, 16)
@functools.lru_cache(None)
def mead_(): v = valley('twi'); return Sway(v['mead'], v['flex'], 9)
@functools.lru_cache(None)
def yardg_(td, lit): y = yard(td, lit); return Sway(y['img'][760:], y['flex'], 7)
@functools.lru_cache(None)
def hill_(td, kind): h_ = hill(td, kind); return Sway(h_['img'], h_['flex'], 8)
def hy(td, kind, sx, off=520, cam=0): yl = hill(td, kind)['yl']; return off + float(np.interp((sx + PAD + cam) / 10, np.arange(len(yl)), yl)) + 14
def foreg(F, t, td, side='left', cam=0, y=30, a=1.): F.img(fg_(td, side).at(t), -PAD - 100 - cam * 1.35, H - 420 + y, a)

# ---------------------------------------------------------------- мелочи
def gulls(F, t, n=4, seed=0, y=230, col='#ffffff', a=.9, s=17, vx=34):
    for i in range(n):
        x = (rnd(i, seed) * 2200 + vx * (1 + .3 * rnd(i, seed + 1)) * t) % 2300 - 200; yy = y + 150 * (rnd(i, seed + 2) - .5) + 16 * math.sin(t * .7 + i * 2); f = math.sin(t * (4.2 + rnd(i, 4)) + i * 1.7) * (.5 + .5 * n1(t * .4, i)); k = s * (.7 + .7 * rnd(i, seed + 3)); w = k * 1.5; u = -k * (.28 + .75 * f)
        p = skia.Path(); p.moveTo(x, yy); p.quadTo(x - w * .5, yy + u - k * .22, x - w * 1.15, yy + u * .75); p.quadTo(x - w * .5, yy + u + k * .02, x - k * .1, yy + k * .2); p.lineTo(x + k * .1, yy + k * .2); p.quadTo(x + w * .5, yy + u + k * .02, x + w * 1.15, yy + u * .75); p.quadTo(x + w * .5, yy + u - k * .22, x, yy); p.close(); F.cv.drawPath(p, paint(col, a)); F.cv.drawPath(oval(x + k * .08, yy + k * .1, k * .30, k * .13), paint(col, a))
def twinkle(F, t, n=26, seed=3, ymax=420, k=.8):
    for i in range(n): b = max(0, math.sin(t * (.7 + rnd(i, seed + 2)) + i * 2.1)) ** 3; F.fly(rnd(i, seed) * W, rnd(i, seed + 1) * ymax, 16 + 20 * rnd(i, seed + 3), b * k, 0) if False else star(F, rnd(i, seed) * W, rnd(i, seed + 1) * ymax, 3 + 4 * rnd(i, seed + 3), b * k)
def star(F, x, y, r, a):
    if a <= .03: return
    p = paint('#eaf2ff', a * .9); p.setBlendMode(PLUS); F.cv.drawCircle(x, y, r * .28, p); q = paint('#cfe0ff', a * .35, blur_=.8); q.setBlendMode(PLUS); F.cv.drawPath(oval(x, y, r * 1.5, .7), q); F.cv.drawPath(oval(x, y, .7, r * 1.5), q)
def puff(F, x, y, u, s=60, col='#e8dfc8', n=7, a=.5, spread=1.):
    if not 0 < u < 1: return
    for i in range(n): an = math.pi * (i + .5) / n; d = s * (.4 + 1.1 * out(u)) * spread; F.cv.drawCircle(x + math.cos(an) * d, y - math.sin(an) * d * .38, s * (.26 + .30 * u) * (.7 + .5 * rnd(i, 5)), paint(col, a * (1 - u) ** 1.4, blur_=s * .10))
def leaves(F, t, x, y, n=26, seed=0, v=430, cols=('#4d8a42', '#86b04a', '#2f6a3a'), s=11, g=520):
    if not 0 < t < 2.4: return
    for i in range(n):
        an = math.radians(-160 + 140 * rnd(i, seed)); vv = v * (.35 + .75 * rnd(i, seed + 1)); dr = 1 - math.exp(-t * 2.2); xx = x + math.cos(an) * vv * dr / 1.6 + 14 * math.sin(t * 5 + i); yy = y + math.sin(an) * vv * dr / 1.3 + g * .22 * t * t; m = T(xx, yy, s * (.7 + .7 * rnd(i, 3)), t * 260 * (rnd(i, 4) - .5) + i * 40)
        p = curve([(-1, 0), (0, -.45), (1.1, 0), (0, .45)], True, .5); p.transform(m); F.cv.drawPath(p, paint(cols[i % len(cols)], 1 - ss(1.6, 2.4, t)))
def sparks(F, x, y, t, n=16, s=120, k=1., seed=0):
    if not 0 < t < 1.6: return
    for i in range(n): a = rnd(i, seed) * 6.283; d = s * out(min(1, t / 1.2)) * (.4 + .8 * rnd(i, seed + 1)); F.fly(x + math.cos(a) * d, y + math.sin(a) * d * .8 + 30 * t * t, 26, k * (1 - t / 1.6))
def bubble(F, x, y, r, k, fn, tail=None, bg=('#1b2f63', '#0a1638')):
    """мысль-картинка: круг из света с мягким краем"""
    if k <= .01: return
    n = int(r * 2 + 8); arr, cv, sf_ = layer(n, n); c = n / 2; q = skia.Paint(); q.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, n)], [sk(bg[0]), sk(bg[1])])); cv.drawRect(skia.Rect.MakeWH(n, n), q); fn(cv, c, c, r)
    yy, xx = np.mgrid[0:n, 0:n].astype(F32); d = np.sqrt((xx - c) ** 2 + (yy - c) ** 2); m = np.clip((r - d) / (r * .10), 0, 1); m = m * m * (3 - 2 * m); arr[...] = (arr * m[..., None]).astype(np.uint8)
    s = back(min(1, k * 1.0)) if k < 1 else 1; F.glow(x, y, r * 1.55, (.95, .78, .45), .35 * k); F.img(arr.copy(), x - n / 2 * s, y - n / 2 * s, k, scale=s)
    p = paint('#ffe7b0', .75 * k, 3.); F.cv.drawPath(oval(x, y, r * .955 * s, r * .955 * s), p); p = paint('#ffd98a', .5 * k, 9, 5); p.setBlendMode(PLUS); F.cv.drawPath(oval(x, y, r * .955 * s, r * .955 * s), p)
    if tail:
        for i, u in enumerate((.30, .62)): a = math.atan2(tail[1] - y, tail[0] - x); ex, ey = x + math.cos(a) * r, y + math.sin(a) * r; q = (lerp(ex, tail[0], u), lerp(ey, tail[1], u)); F.cv.drawCircle(*q, 15 - 6 * i, paint('#ffe7b0', .8 * k)); F.glow(*q, 40, (1, .8, .45), .4 * k)
F32 = np.float32
def bstars(cv, n, r, seed=0):
    for i in range(n): cv.drawCircle(rnd(i, seed) * 2 * r, rnd(i, seed + 1) * 1.2 * r, .8 + 1.4 * rnd(i, seed + 2), paint('#ffffff', .4 + .6 * rnd(i, seed + 3)))

# ---------------------------------------------------------------- буквы из светлячков
@functools.lru_cache(None)
def letter_pts(lines, step=9.):
    pts = []; whole = skia.Path()
    for s, x, y, size in lines:
        f = font('MarckScript-Regular.ttf', size); g = f.textToGlyphs(s); xs = f.getPos(g, skia.Point(x, y))
        for gi, p0 in zip(g, xs):
            p = f.getPath(gi)
            if p is None or p.isEmpty(): continue
            q = skia.Path(p); q.offset(p0.x(), p0.y()); whole.addPath(q); it = skia.PathMeasure(q, False)
            while True:
                L_ = it.getLength(); n = max(2, int(L_ / step))
                for i in range(n): a = it.getPosTan(L_ * i / n); pts.append((a[0].x(), a[0].y()))
                if not it.nextContour(): break
    return pts, whole
def letters(F, t, lines, t0, t1, step=9., seed=4, src=None):
    """светлячки слетаются в надпись с t0, разлетаются в t1"""
    pts, wh = letter_pts(lines, step)
    if t < t0 - .2 or t > t1 + 2.2: return
    k = ss(t0 + 1.5, t0 + 2.5, t) * (1 - ss(t1 - .1, t1 + .6, t))
    if k > 0:
        for sg, a, c in ((26, .55, '#ffb648'), (9, .55, '#ffc966')): q = paint(c, a * k, blur_=sg); q.setBlendMode(PLUS); F.cv.drawPath(wh, q)
        F.cv.drawPath(wh, paint('#fff1cc', .96 * k))
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        if rnd(i, seed + 9) > .62 and k > .5: pass
        a = rnd(i, seed); d = 1.1 * rnd(i, seed + 1); u = sm(clamp01((t - t0 - d) / 1.5)); sx, sy = src(i) if src else (rnd(i, seed + 2) * W, 860 + 260 * rnd(i, seed + 3)); w = (1 - u) * 110
        xx, yy = lerp(sx, x, u) + math.sin(t * 2.3 + i) * w, lerp(sy, y, u) + math.cos(t * 1.9 + i * 1.7) * w * .7; v = max(0, t - t1 - .5 * a); xx += v * (rnd(i, seed + 5) - .5) * 620; yy += -v * 260 * rnd(i, seed + 6) + v * v * 90 * (rnd(i, seed + 7) - .3)
        b = ss(t0 + d * .6 - .1, t0 + d * .6 + .4, t) * (1 - ss(t1 + .7, t1 + 2.0, t)) * (.45 + .45 * math.sin(t * (2 + 2 * a) + i * 2.4)); F.fly(xx + 1.5 * math.sin(t * 3 + i), yy + 1.5 * math.cos(t * 2.6 + i), 30 - 10 * u, b * (1 if u < 1 else .8))

# ---------------------------------------------------------------- площадки
def cape_stage(F, t, td, cam=0., lamp=0., w_=None, az=None, bk=1., fg='left', boats=(), sun=1., mid=None, gull=0, seaamp=1., dark=0.):
    F.img(sky_plate(td, cl=2 if td == 'night' else 1), -PAD - cam * .12, 0)
    if TOD[td]['stars']: twinkle(F, t)
    F.img(far_land(td), -PAD - cam * .28, 0); s = sea_(td, 640, amp=seaamp); s.draw(F.fr, t)
    if gull: gulls(F, t, gull, 2, col='#fff4e4' if td != 'dusk' else '#5a3a6a', a=.85)
    lo, info = cape(td, 0, w_) if w_ is not None else cape(td, 0) if td != 'lilac' else cape(td, 1); x0 = -PAD - cam * .72
    reflect_layer(F.fr, lo, x0, 0, 800, s, .4, depth=170); foam(F.fr, info['dist'], 640, x0, t, mixc('#ffffff', TOD[td]['haze'], .4), .3 if td == 'night' else .6)
    F.img(lo, x0, 0)
    if td == 'night' and lamp > 0: F.img(cape(td, 1)[0], x0, 0, lamp)
    lx, ly = info['lamp'][0] + x0, info['lamp'][1]
    if az is not None and bk > 0: F.beam(lx, ly, az, k=bk, t=t); F.light(lx, ly, 210, (1, .8, .4), .9 * bk); c = math.cos(az); beam_water(F, lx, c, bk, s)
    for b in boats: sboat(F, s, L=LT(td), t=t, **b)
    if mid: mid(F, (lx, ly), x0)
    if fg: foreg(F, t, td, fg, cam)
    return lx, ly
def beam_water(F, lx, c, k, s):
    """золотая дорожка от луча на воде"""
    for sg in (1, -1):
        cc = c * sg
        if cc > -.15: continue
        x = lx + cc * 900; y0 = s.hz; q = skia.Paint(); q.setBlendMode(PLUS); q.setShader(skia.GradientShader.MakeRadial(skia.Point(0, 0), 1, [skia.Color4f(1, .78, .38, .20 * k * abs(cc)).toColor(), skia.Color4f(1, .7, .3, 0).toColor()])); F.ac.save(); F.ac.translate(x, y0 + 70); F.ac.scale(620, 120); F.ac.drawCircle(0, 0, 1, q); F.ac.restore()

def sboat(F, s, x, y, S, t, L, face=1., cut=.030, refl=.34, wake=0., dy=0., **k):
    """лодка на воде: подводная часть срезана волной, снизу отражение и пена"""
    ww, hh = int(S * 2.4), int(S * 1.7); arr, cv, sf_ = layer(ww, hh); ox, oy = S * 1.2, S * 1.42; pos = boat(cv, ox, oy + dy, S, t, L, face, **k); bx, by = x - ox, y - oy
    xx = np.arange(ww, dtype=F32); wl = oy + S * cut + S * .006 * np.sin(xx / S * 26 + t * 2.4) + S * .004 * np.sin(xx / S * 61 - t * 3.7); r0 = int(oy - S * .02); r1 = min(hh, int(oy + S * .28)); yy = np.arange(r0, r1, dtype=F32)[:, None]; m = np.clip(wl[None] - yy + .5, 0, 1); arr[r0:r1] = (arr[r0:r1] * m[..., None]).astype(np.uint8)
    reflect_layer(F.fr, arr, bx, by, y + S * cut, s, refl, depth=int(S * .62)); F.img(arr.copy(), bx, by)
    for i in range(3): F.cv.drawPath(curve([(x + (u - .5) * S * (.80 + .16 * i), y + S * (cut + .008 + i * .016) + S * .007 * math.sin(u * 14 + t * 2.4 + i * 2)) for u in (0, .15, .3, .45, .6, .75, .9, 1)], False), paint('#ffffff', (.42, .22, .12)[i], S * .009, S * .004))
    if wake > .02:
        for i in range(5): u = i / 5; F.cv.drawPath(oval(x - face * S * (.55 + .35 * i), y + S * (cut + .02 + .03 * i) + 3 * math.sin(t * 2 + i), S * (.16 + .05 * i), S * .012), paint('#ffffff', .34 * wake * (1 - u), blur_=S * .008))
    return {a: ((b[0] + bx, b[1] + by) if isinstance(b, tuple) else b) for a, b in pos.items()}

VF = functools.lru_cache(None)(lambda n=170, seed=1: Flies(n, seed, (-250, 2250), (470, 1000), (.35, 2.15), size=50))
def LV(*pts): L = TOD['twi']['L']; return L.copy(points=list(pts), kc=tuple(c * 1.35 for c in L.kc), sky=tuple(c * 1.25 for c in L.sky))
@functools.lru_cache(None)
def _flip(k): v = valley('twi')[k]; return np.ascontiguousarray(v[:, ::-1])
@functools.lru_cache(None)
def meadm_(): v = valley('twi'); return Sway(np.ascontiguousarray(v['mead'][:, ::-1]), np.ascontiguousarray(v['flex'][:, ::-1]), 9)
def valley_stage(F, t, cam=0., k=1., mid=None, cnt=1., rise=0., n=170, front=True, near=None, mir=False, pond=False, frame_=1.):
    """долина: k — яркость роя; cnt — доля роя; mid(F) — герои; mir — зеркально; pond — луг у пруда"""
    v = valley('twi'); far = _flip('far') if mir else v['far']; F.img(sky_plate('twi', cl=2, milky=1.3), -PAD - cam * .1, 0); twinkle(F, t, 22, 7, 380); F.img(far, -PAD - cam * .35, 0); fl = VF(n); N = int(n * cnt); ov = near; dy = 0
    if rise: ov0 = ov; ov = lambda i, x, y: (x, y + rise * (200 + 240 * rnd(i, 3))) if ov0 is None else ov0(i, x, y + rise * (200 + 240 * rnd(i, 3)))
    if k > 0:      # тёплая дымка от роя над лугом
        for i in range(5): F.glow(180 + i * 400 + 60 * math.sin(t * .2 + i), 690 + 30 * math.sin(i * 2), 420, (1., .72, .32), .085 * k * cnt)
    fl.draw(F, t, k, cam, (0, .62), light=.35, cnt=N, over=ov)
    if pond:
        s = sea_('twi', 640, 830, amp=.55, sp=.3); s.draw(F.fr, t); dy = 118
        for i in range(9): x = 160 + i * 215 + 40 * rnd(i, 2) - cam * .7; F.cv.drawPath(oval(x, 668 + 60 * rnd(i, 4), 34 + 18 * rnd(i, 5), 6), paint('#2f6a62', .9)); F.cv.drawPath(oval(x - 4, 666 + 60 * rnd(i, 4), 28 + 14 * rnd(i, 5), 4), paint('#4f8f7c', .8))
    F.img((meadm_() if mir else mead_()).at(t), -PAD - cam, v['base'] + dy)
    fl.draw(F, t, k, cam, (.62, 1.0), light=.6, cnt=N, over=ov)
    if mid: mid(F)
    fl.draw(F, t, k, cam, (1.0, 1.7), light=.6, cnt=N, over=ov)
    if front:
        if frame_ > 0: F.img(_flip('frame') if mir else v['frame'], -PAD, -60 * (1 - frame_), frame_ if frame_ < 1 else 1.)
        foreg(F, t, 'twi', 'both', cam, 100)
    fl.draw(F, t, k * .8, cam, (1.7, 9), cnt=N, over=ov)

def yard_stage(F, t, td, cam=0., lit=0., mid=None, cl=None, fg=True, gull=0):
    y = yard(td, lit) if lit else yard(td); x0 = -PAD - cam; F.img(sky_plate(td, cl=cl or {'night': 2, 'day': 3}.get(td, 1), hz=600), -PAD - cam * .12, 0)
    if TOD[td]['stars']: twinkle(F, t)
    F.img(far_land(td, hz=600), -PAD - cam * .28, 0); sea_(td, 600, 910).draw(F.fr, t)
    if gull: gulls(F, t, gull, 5, 200, a=.85)
    F.img(np.ascontiguousarray(y['img'][:760]), x0, 0); F.img(yardg_(td, lit).at(t), x0, 760)
    if lit: F.light(1367 + 0 - cam, 250, 150, (1, .75, .35), .5)
    if mid: mid(F)
    if fg: foreg(F, t, td, 'both', cam, 130)

def pier_stage(F, t, td, cam=0., lamp=0, az=None, bk=1., mid=None, boat_=None, gull=0):
    F.img(sky_plate(td, cl=2 if td == 'night' else 1, hz=560), -PAD - cam * .12, 0)
    if TOD[td]['stars']: twinkle(F, t)
    F.img(far_land(td, hz=560), -PAD - cam * .28, 0); s = sea_(td, 560, sp=.35 if td == 'night' else .6); s.draw(F.fr, t); cs, (lx, ly) = cape_small(td, lamp); cx = -60 - cam * .6
    if gull: gulls(F, t, gull, 9, 210)
    reflect_layer(F.fr, cs, cx, 208, 650, s, .4, depth=120); F.img(cs, cx, 208)
    if az is not None: F.beam(lx + cx, ly + 208, az, L_=1700, k=bk, w0=9, t=t); F.light(lx + cx, ly + 208, 130, (1, .8, .4), .8)
    p = pier(td); reflect_layer(F.fr, p['img'], -PAD - cam, 0, 962, s, .42, depth=110)
    for px, wy, r in p['piles']:
        for j in range(2): F.cv.drawPath(oval(px - PAD - cam, wy + 1 + j * 3, r + 7 + 9 * j + 3 * math.sin(t * 1.6 + px + j), 5 + 3 * j), paint('#ffffff', (.45, .2)[j] * (.6 if td == 'night' else 1), 2.6 - j, 1.2))
    if boat_: boat_(F, s)
    F.img(p['img'], -PAD - cam, 0)
    if mid: mid(F, s)
    return s, (lx + cx, ly + 208)

def lamp_stage(F, t, td, lamp=0., cam=0., mid=None, fl=0., back_=None):
    """комната большой лампы; lamp 0..1; fl — светлячки за окном"""
    F.img(sky_plate(td, cl=2 if td == 'night' else 1), -PAD - cam * .1, 0)
    if TOD[td]['stars']: twinkle(F, t)
    F.img(far_land(td), -PAD - cam * .15, 0); sea_(td, 640, 800, sx=500).draw(F.fr, t); F.img(landview(td), -PAD - cam * .3, 0)
    if fl > 0:
        for i in range(int(46 * min(1, fl)) if fl < 1 else 46): F.fly(1330 + 640 * rnd(i, 3) - cam * .3 + 12 * math.sin(t * .8 + i), 655 + 95 * rnd(i, 4) + 8 * math.cos(t * .7 + i * 2), 32 + 16 * rnd(i, 5), (.55 + .55 * math.sin(t * (1.2 + rnd(i, 6)) + i * 2)) * min(1, fl * 2 - rnd(i, 7)))
    if back_: back_(F)
    r = lamproom(td, 0.); x0 = -PAD - cam; F.img(r['room'], x0, 0)
    if lamp > 0: F.img(lamproom(td, 1.)['room'], x0, 0, lamp); F.glow(960 - cam, 500, 620, (1, .78, .38), .8 * lamp)
    F.img(r['lens'], r['lxy'][0] + x0, r['lxy'][1])
    if lamp > 0: F.img(lamproom(td, 1.)['lens'], r['lxy'][0] + x0, r['lxy'][1], lamp)
    if mid: mid(F)
    if lamp > .3: F.glow(960 - cam, 520, 330, (1, .93, .7), .55 * lamp)

def tower_stage(F, t, th, h=225, pose_=None, face=None, jar_=None, n=7, y0=640, glow=1.):
    """винтовая лестница: th — угол (рад) вдоль лестницы вверх"""
    x, y = stair_pt(th, TR + 5); cam = y - y0; o0 = (-cam) % PER; T_ = tower(); L = LT('night', pt(x - PAD + 60, y0 - 90, .5 * glow, 180), kc=(.50, .46, .55), sky=(.26, .27, .42)); front = math.sin(th) > 0; fx = (-1 if math.sin(th) > 0 else 1) * (1 if face is None else face)
    for j in range(-2, 3): F.img(T_['wall'], -PAD, o0 + j * PER)
    for j in range(-2, 3): F.img(T_['back'], -PAD, o0 + j * PER)
    def b():
        return boy.draw(F.cv, x - PAD, y0 + 6, h, pose_, L, face=clamp(math.sin(th) * -3.2, -1, 1) * (1 if face is None else face) or .1, t=t, flow=1., heldb=(lambda g, hh, hgt: jar(g, hh[0], hh[1] + 34, .55, 1, glow, t, n)) if jar_ is None else jar_, shadow=.3)
    if not front: b()
    for j in range(-2, 3): F.img(T_['front'], -PAD, o0 + j * PER)
    if front: b()
    F.light(x - PAD + 20, y0 - 60, 260, (1., .72, .34), 1.0 * glow); return x - PAD

def sea_stage(F, t, cam=0., boatk=None, az=None, bk=0., rocks=True, L=None, lamp=0):
    """открытое море ночью: слева вдали мыс, справа чёрные скалы"""
    td = 'night'; F.img(sky_plate(td, cl=2, hz=560), -PAD - cam * .1, 0); twinkle(F, t); F.img(far_land(td, hz=560), -PAD - cam * .15, 0); s = sea_(td, 560, sx=960, sp=.45, amp=1.7, crest=.16); s.draw(F.fr, t); cs, (lx, ly) = cape_small(td, lamp, .32); cx = -70 - cam * .2
    reflect_layer(F.fr, cs, cx, 352, 610, s, .35, depth=60); F.img(cs, cx, 352); lx, ly = lx + cx, ly + 352
    if az is not None and bk > 0: F.beam(lx, ly, az, L_=2300, k=bk, w0=7, spread=.10, t=t); F.light(lx, ly, 90, (1, .8, .4), bk)
    if boatk: pos = sboat(F, s, L=L or LT(td), t=t, **boatk)
    if rocks:
        r = searocks(); rx = 700 - cam * 1.0; reflect_layer(F.fr, r['img'], rx, 150, 770, s, .5, depth=200); foam(F.fr, r['dist'], 150, rx, t, k=.42); F.img(r['img'], rx, 150)
    return (lx, ly), (pos if boatk else None)
def run_ground(F, sx, y=720, td='night'):
    im = hill(td, 'flat')['img']; m = _mir(td); x = -((sx) % (2 * PW)); 
    for k in range(3):
        xx = x + k * PW
        if -PW < xx < W: F.img(im if k % 2 == 0 else m, xx, y)
@functools.lru_cache(None)
def _mir(td): return np.ascontiguousarray(hill(td, 'flat')['img'][:, ::-1])
def ground_y(sx, y=720, td='night'):
    q = sx % (2 * PW); q = q if q < PW else 2 * PW - q; yl = hill(td, 'flat')['yl']; return y + float(np.interp(q / 10, np.arange(len(yl)), yl)) + 20

# ---------------------------------------------------------------- переходы
def mix(a, b, k): return cv2.addWeighted(a, 1 - k, b, k, 0)
def trans(kind, a, b, u, t=0.):
    u = clamp01(u)
    if kind == 'mix': return mix(a, b, sm(u))
    if kind == 'dark':
        k = 1 - math.sin(math.pi * u) ** .8 * .95; return cv2.convertScaleAbs(a if u < .5 else b, alpha=k)
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(F32)
    if kind == 'fly':      # рой: кадр растворяется по мягкому шуму, по краю — огоньки
        n = fbm_(); th = lerp(-.2, 1.2, sm(u)); m = sst(th - n, -.10, .14); edge = np.exp(-((th - n - .02) / .06) ** 2)
        o = b * 1.; m = cv2.resize(m.astype(F32), (W, H))[..., None]; o = a * (1 - m) + b * m; g = cv2.resize((edge * .22 * math.sin(math.pi * u)).astype(F32), (W, H))[..., None] * np.array([255, 200, 100], F32); o = np.clip(o + g, 0, 255).astype(np.uint8); F = Frame(0); F.fr[..., :3] = o
        for i in range(90):
            x, y = rnd(i, 1) * W, rnd(i, 2) * H; q = float(n[min(H // 4 - 1, int(y / 4)), min(W // 4 - 1, int(x / 4))]); F.fly(x + 30 * math.sin(u * 3 + i), y - 60 * u, 60 + 50 * rnd(i, 3), max(0, 1 - abs(th - q) / .16) * .95)
        return F.fr[..., :3].copy()
    if kind == 'beam':     # проход луча
        ang = xx / (W / 4) + (yy / (H / 4) - .5) * .25; th = lerp(-.35, 1.35, sm(u)); m = cv2.resize(sst(th - ang, -.10, .10).astype(F32), (W, H))[..., None]; g = cv2.resize((np.exp(-((th - ang) / .13) ** 2) * .55).astype(F32), (W, H))[..., None] * np.array([255, 214, 130], F32); return np.clip(a * (1 - m) + b * m + g, 0, 255).astype(np.uint8)
    return mix(a, b, u)
@functools.lru_cache(None)
def fbm_():
    n = fbm(W // 4, H // 4, 90, 3, 12); return ((n - n.min()) / (n.max() - n.min())).astype(F32)
