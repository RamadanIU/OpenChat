# -*- coding: utf-8 -*-
"""tl.paper — бумажный театр: вырезанные детали, волокна, срез бумаги, тени по высоте."""
from .base import *
OV = skia.BlendMode.kOverlay; MU = skia.BlendMode.kMultiply; SL = skia.BlendMode.kSoftLight
@functools.lru_cache(None)
def fibre(seed=1, n=900):
    r = np.random.default_rng(seed); a = .5 + (fbm(n, n, 7, 2, seed) - .5) * .30 + (fbm(n, n, 180, 4, seed + 1) - .5) * .28; o = np.zeros((n, n, 4), np.uint8); c = surf(o).getCanvas()
    for i in range(900):
        x, y, g = r.random() * n, r.random() * n, r.random() * 6.283; l = r.uniform(6, 26); b = r.uniform(-.7, .7); p = skia.Path(); p.moveTo(x, y); p.quadTo(x + math.cos(g) * l * .5, y + math.sin(g) * l * .5, x + math.cos(g + b) * l, y + math.sin(g + b) * l); w = i % 2; c.drawPath(p, paint('#ffffff' if w else '#000000', .30 if w else .16, w=r.uniform(.6, 1.3)))
    k = o[..., :3].astype(F).mean(-1) / 255.; al = o[..., 3].astype(F) / 255.; a = a * (1 - al) + (k + .0) * 1. + al * 0; crease = fbm(n, n, 260, 3, seed + 5, ridged=True); a += (np.clip(crease - .80, 0, 1) * 1.1 - .03); return grey(seamless(np.clip(a, 0, 1), 80))
@functools.lru_cache(None)
def pattern(kind, seed=0, n=640):
    """рисунок дизайнерской бумаги: альфа-маска белым"""
    o = np.zeros((n, n, 4), np.uint8); c = surf(o).getCanvas(); w = paint('#ffffff')
    if kind == 'stripe': [c.drawRect(skia.Rect(x, 0, x + 14, n), w) for x in range(0, n, 40)]
    elif kind == 'hstripe': [c.drawRect(skia.Rect(0, y, n, y + 16), w) for y in range(0, n, 40)]
    elif kind == 'check': [c.drawRect(skia.Rect(x, 0, x + 20, n), paint('#ffffff', .5)) for x in range(0, n, 40)]; [c.drawRect(skia.Rect(0, y, n, y + 20), paint('#ffffff', .5)) for y in range(0, n, 40)]
    elif kind == 'leaf':
        for j in range(8):
            for i in range(8):
                x, y = i * 80 + (j % 2) * 40 + 20, j * 80 + 40
                for g in (-40, 40, 140, 220): c.save(); c.translate(x, y); c.rotate(g + 10 * (i % 3)); c.drawPath(curve([(4, 0), (14, -7), (28, 0), (14, 7)]), w); c.restore()
    elif kind == 'flower':
        for j in range(5):
            for i in range(5):
                x, y = i * 128 + (j % 2) * 64 + 32, j * 128 + 64; [c.drawPath(oval(x + math.cos(g) * 14, y + math.sin(g) * 14, 10, 7, math.degrees(g)), w) for g in [k * 1.2566 for k in range(5)]]; c.drawPath(curve([(x + 10, y + 26), (x + 26, y + 40), (x + 14, y + 56)], False), paint('#ffffff', w=4))
    elif kind == 'zig': 
        for y in range(-20, n + 40, 40): c.drawPath(poly([(x, y + (12 if (x // 20) % 2 else -12)) for x in range(-20, n + 40, 20)], False), paint('#ffffff', w=6))
    elif kind == 'grain':
        r = np.random.default_rng(3)
        for y in range(0, n, 9): c.drawPath(curve([(x, y + 5 * math.sin(x * .01 + y * .05) + r.uniform(-1, 1)) for x in range(-20, n + 40, 40)], False), paint('#ffffff', r.uniform(.2, .8), w=r.uniform(1, 3)))
    return to_img(o)
class Paper:
    LX, LY = .55, .84                         # направление тени
    def __init__(s, bg='#f3e6cf'): s.fr = np.zeros((H, W, 4), np.uint8); s.fr[..., 3] = 255; s._s = surf(s.fr); s.c = s._s.getCanvas(); s.c.clear(sk(bg)); s.n = 0
    def shadow(s, p, h, a=.42):
        for k, al, b in ((.35, .55, .22), (1., .75, .55)): q = tr(p, xf(s.LX * h * k, s.LY * h * k)); s.c.drawPath(q, paint('#2a1626', a * al, blur_=max(.8, h * b)))
    def piece(s, p, col, h=8, tex=None, pat=None, pc='#ffffff', pa=.35, ps=1., grad=None, edge=1., sh=.42, m=None):
        """деталь из бумаги. h — высота над нижним слоем (тень), m — матрица текстуры/узора"""
        if isinstance(p, list): p = join(p)
        c = s.c; s.n += 1; 
        if h: s.shadow(p, h, sh)
        ang, tx, ty = (0, 0, 0) if m is None else m
        c.drawPath(p, paint(col)); 
        if grad: q = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(*grad[0]), skia.Point(*grad[1])], [sk(grad[2]), sk(grad[3])])); c.drawPath(p, q)
        if pat: q = skia.Paint(AntiAlias=True, Shader=shader(pattern(pat), ang, ps, tx, ty)); q.setColorFilter(skia.ColorFilters.Blend(sk(pc, 1), skia.BlendMode.kSrcIn)); q.setAlphaf(pa); c.drawPath(p, q)
        q = skia.Paint(AntiAlias=True, Shader=shader(fibre(1 + s.n % 3), ang + s.n * 37 % 360, 1., tx + s.n * 53, ty)); q.setBlendMode(OV); q.setAlphaf(.85); c.drawPath(p, q)
        if edge:                              # срез: светлая грань слева-сверху, тёмная справа-снизу
            c.save(); c.clipPath(p, skia.ClipOp.kIntersect, True); e = 2.2 * edge
            c.drawPath(tr(p, xf(e * .55, e * .75)), paint('#ffffff', .62, w=e * 1.25)); 
            c.drawPath(tr(p, xf(-e * .55, -e * .75)), paint('#30141c', .26, w=e * 1.5)); c.restore()
        return p
    def line(s, pts, col, w, a=1., close=False): s.c.drawPath(curve(pts, close), paint(col, a, w=w))
    def out(s, light=(.46, .34), warm=(1.06, 1.0, .92), vig=.55, k=1.):
        x = s.fr[..., :3].astype(F) / 255.; return np.clip(x * _lamp(light, vig)[..., None] * np.array(warm, F) * k, 0, 1)
@functools.lru_cache(8)
def _lamp(l, v): yy, xx = np.mgrid[0:H, 0:W].astype(F); d = ((xx / W - l[0]) * 1.25) ** 2 + ((yy / H - l[1]) * .95) ** 2; return np.clip(1.13 - d * v * 1.25, .25, 1.13).astype(F)
def scallop(cx, cy, rx, ry, n, amp, ph=0.):
    """волнистая рамка (дырка)"""
    return [(cx + (rx + amp * math.cos(n * a + ph)) * _se(math.cos(a)), cy + (ry + amp * math.cos(n * a + ph)) * _se(math.sin(a))) for a in [i / 240 * 2 * math.pi for i in range(240)]]
def _se(v): return math.copysign(abs(v) ** .55, v)
