# -*- coding: utf-8 -*-
"""tl.stitch — вышивка: гладь с блеском нити по направлению, стебельчатый и строчной швы, узелки, лён."""
from .base import *
OV = skia.BlendMode.kOverlay; MU = skia.BlendMode.kMultiply
@functools.lru_cache(None)
def threads(seed=0, n=768, p=6.0):
    """нити вдоль x: профиль, разнобой нитей, стыки стежков (длинный-короткий)"""
    r = np.random.default_rng(seed); k = int(n / p); p = n / k; y = np.arange(n, dtype=F); i = (y / p).astype(int); u = y / p - i; prof = np.sqrt(np.clip(1 - (u * 2 - 1) ** 2, 0, 1)); hl = np.exp(-((u - .32) / .17) ** 2); o = np.zeros((n, n), F); x = np.arange(n, dtype=F)
    br = r.uniform(-1, 1, k); 
    for j in range(k):
        L = r.uniform(60, 96); of = r.uniform(0, L); c = int(round(n / L)); L = n / c; v = ((x + of) / L) % 1; e = np.minimum(v, 1 - v) * L; dip = np.clip(e / 4.5, 0, 1) ** .6 if seed != 9 else 1.; sn = np.sin(v * math.pi) ** .5; tw = .5 + .5 * np.sin((x * .55 + r.uniform(0, 6.28)))
        rows = np.where(i == j)[0]
        for q in rows: o[q] = .50 + .10 * br[j] + (.30 * hl[q] * (.55 + .45 * sn) + .20 * (prof[q] - .72) + .03 * (tw - .5) * prof[q]) - (1 - dip) * .26
    return grey(o)
@functools.lru_cache(None)
def linen(seed=2, base='#e9dfcb'):
    p = 5; h, w = H + 40, W + 40; y, x = np.mgrid[0:h, 0:w].astype(F); wx = fbm(w, h, 260, 3, seed) * 7; wy = fbm(w, h, 260, 3, seed + 1) * 7; a, b = (x + wx) / p, (y + wy) / p; ov = ((a.astype(int) + b.astype(int)) % 2).astype(F); pu, pv = np.sin(np.pi * (a % 1)), np.sin(np.pi * (b % 1)); warp = pv ** .8 * (.65 + .35 * pu); weft = pu ** .8 * (.65 + .35 * pv); z = ov * warp + (1 - ov) * weft
    r = np.random.default_rng(seed); ty = np.interp((b.astype(int) % 400), np.arange(400), r.normal(0, 1, 400)); tx = np.interp((a.astype(int) % 600), np.arange(600), r.normal(0, 1, 600)); z = .80 + .22 * (z - .5) + .011 * ty + .009 * tx; slub = fbm(w, h, 90, 3, seed + 7, 6., .12); z += .09 * np.clip(slub - .60, 0, 1); fold = fbm(w, h, 700, 2, seed + 9); z *= .93 + .16 * fold; return np.clip(np.array(hx(base), F) * z[..., None] * 1.10, 0, 1)
def _jag(sg=5.2, dv=1.5, seed=0): return skia.DiscretePathEffect.Make(sg, dv, seed)
class Stitch:
    L = math.radians(-58)                       # направление света на ткани
    def __init__(s, bg): s.fr = np.dstack([q8(bg), np.full(bg.shape[:2], 255, np.uint8)]).copy(); s._s = surf(s.fr); s.c = s._s.getCanvas(); s.k = 0
    def sheen(s, ang): d = abs(math.cos(math.radians(ang) - s.L)); return .80 + .34 * d ** 2.0
    def satin(s, p, col, ang=0., grow=1., gdir=None, h=4., m=None, tex=1.05, rim=True, seed=0, clip=None, col2=None, plain=False):
        """гладь. ang — направление нитей (экран, град), grow — сколько рядов уже вышито (0..1)"""
        if isinstance(p, list): p = join(p)
        if grow <= .005: return
        c = s.c; s.k += 1; c.save()
        if clip is not None: c.clipPath(clip, skia.ClipOp.kIntersect, True)
        if grow < .995:
            b = p.getBounds(); cx, cy, r = (b.fLeft + b.fRight) / 2, (b.fTop + b.fBottom) / 2, math.hypot(b.width(), b.height()) / 2; g = ang + 90 if gdir is None else gdir; q = poly([(-r - 9, -r - 9), (-r + 2 * r * grow, -r - 9), (-r + 2 * r * grow, r + 9), (-r - 9, r + 9)]); c.clipPath(tr(q, xf(cx, cy, g)), skia.ClipOp.kIntersect, True)
        je = _jag(5.2, 1.5, seed + 3); tx, ty = (0, 0) if m is None else m
        if h: q = paint('#3a2716', .40, blur_=h * .55); q.setPathEffect(je); c.drawPath(tr(p, xf(h * .55, h * .85)), q)
        k = s.sheen(ang); q = paint(shadec(col, k)); q.setPathEffect(je); 
        if col2: b = p.getBounds(); q.setShader(skia.GradientShader.MakeLinear([skia.Point(b.fLeft, b.fTop), skia.Point(b.fLeft + .01, b.fBottom)], [sk(shadec(col, k)), sk(shadec(col2, k))]))
        c.drawPath(p, q)
        q = skia.Paint(AntiAlias=True, Shader=shader(threads(9 if plain else seed % 3), ang, tex, tx, ty)); q.setBlendMode(OV); q.setPathEffect(je); c.drawPath(p, q)
        if rim:                                # объём: гладь выпуклая, край темнее
            c.clipPath(p, skia.ClipOp.kIntersect, True); c.drawPath(tr(p, xf(-1.6, -2.4)), paint('#2a1608', .30, w=6, blur_=2.6)); c.drawPath(tr(p, xf(1.4, 2.2)), paint('#fff8e8', .26, w=4, blur_=1.6))
        c.restore()
    def leaf(s, x, y, L_, w, ang, col, k=1., m=None, seed=0, h=3.):
        """лист: две половины с разным наклоном стежков"""
        if k <= .01: return
        L_, w = L_ * k, w * k; mt = xf(x, y, ang); a = tr(curve([(0, 0), (L_ * .32, -w * .5), (L_ * .72, -w * .36), (L_, 0), (L_ * .5, w * .02)], k=.8), mt); b = tr(curve([(0, 0), (L_ * .32, w * .5), (L_ * .72, w * .36), (L_, 0), (L_ * .5, w * .02)], k=.8), mt); t = m or (x, y); s.satin(a, shadec(col, 1.06), ang - 52, h=h, m=t, rim=False, seed=seed, tex=.8); s.satin(b, shadec(col, .90), ang + 52, h=h * .7, m=t, rim=False, seed=seed + 1, tex=.8); s.c.drawPath(tr(poly([(0, 0), (L_ * .92, 0)], False), mt), paint(shadec(col, .62), .75, w=2.))
    def rope(s, pts, col, w=7., upto=1., step=None, h=3., raw=False):
        """стебельчатый шов: косые короткие стежки внахлёст"""
        q = pts if raw else spline(pts, 14); step = step or w * 1.25; acc = 0.; o = []; tot = sum(math.dist(a, b) for a, b in zip(q, q[1:])); lim = tot * upto; run = 0.
        for a, b in zip(q, q[1:]):
            d = math.dist(a, b)
            while acc < d and run + acc <= lim: u = acc / d if d else 0; o.append((lerp(a[0], b[0], u), lerp(a[1], b[1], u), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))); acc += step
            acc -= d; run += d
            if run > lim: break
        c = s.c
        for x, y, g in o: c.drawPath(tr(oval(0, 0, step * .95, w * .40), xf(x + h * .5, y + h * .8, g - 17)), paint('#3a2716', .34, blur_=1.6))
        for i, (x, y, g) in enumerate(o): m = xf(x, y, g - 17); kk = s.sheen(g - 17) * (1 + .06 * math.sin(i * 2.4)); c.drawPath(tr(oval(0, 0, step * .95, w * .42), m), paint(shadec(col, kk * .84))); c.drawPath(tr(oval(0, -w * .08, step * .80, w * .22), m), paint(shadec(col, min(1.9, kk * 1.22)), .9))
        return o
    def dash(s, pts, col, w=7., L_=24., gap=15., ph=0., raw=False, a=1.):
        """строчка вперёд иголку"""
        q = pts if raw else spline(pts, 14); p = skia.Path(); p.moveTo(*q[0]); [p.lineTo(*z) for z in q[1:]]; e = skia.DashPathEffect.Make([L_, gap], ph)
        for of, cc, al, ww, bl in (((2, 3.4), '#3a2716', .42, w, 1.6), ((0, 0), shadec(col, .86), 1, w, 0), ((-.6, -1.2), shadec(col, 1.22), .9, w * .42, 0)): z = paint(cc, al * a, w=ww, blur_=bl); z.setPathEffect(e); s.c.drawPath(tr(p, xf(*of)), z)
    def knot(s, x, y, r, col): s.c.drawPath(oval(x + 1.6, y + 2.6, r, r), paint('#3a2716', .4, blur_=1.8)); s.c.drawPath(oval(x, y, r, r), paint(shadec(col, .92))); [s.c.drawPath(tr(curve([(-r * .8, -r * .1), (0, -r * .5), (r * .8, -r * .1)], False), xf(x, y + r * .25, g)), paint(shadec(col, 1.3 if g < 90 else .7), .8, w=r * .28)) for g in (-30, 40, 150, 215)]
    def out(s): x = s.fr[..., :3].astype(F) / 255.; return np.clip(x * _v()[..., None] * np.array([1.03, 1., .95], F), 0, 1)
@functools.lru_cache(None)
def _v(): yy, xx = np.mgrid[0:H, 0:W].astype(F); return np.clip(1.10 - .62 * ((xx / W - .42) ** 2 + (yy / H - .36) ** 2), .5, 1.1).astype(F)
