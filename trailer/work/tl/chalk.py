# -*- coding: utf-8 -*-
"""tl.chalk — цветной мел на тёмной бумаге: зерно по фактуре листа, растушёвка, меловая пыль."""
from .base import *
from .type import *
@functools.lru_cache(None)
def grain():
    a = fbm(W, H, 7, 2, 101) * .5 + fbm(W, H, 3, 1, 102) * .28 + fbm(W, H, 26, 2, 103) * .22; r = np.argsort(np.argsort(a[::8, ::8].ravel())); lo, hi = np.percentile(a, 1), np.percentile(a, 99); return np.clip((a - lo) / (hi - lo), 0, 1).astype(F)
@functools.lru_cache(None)
def sheet():
    a = np.array(hx('#1b2437'), F) * (.90 + .24 * fbm(W, H, 500, 4, 105)[..., None]); g = grain(); return np.clip(a + ((g - .5) * .030)[..., None] + (np.clip(fbm(W, H, 260, 4, 107, 2.4, .5) - .52, 0, 1) * .16)[..., None] * np.array([.8, .9, 1.1], F), 0, 1).astype(F)
@functools.lru_cache(None)
def streak(seed=0, n=700):
    """след бока мелка: полосы вдоль x, альфа = сколько мела не легло"""
    a = fbm(n, n, 60, 4, 110 + seed, 7., .16); a = np.clip((a - .34) * 2.2, 0, 1); a = seamless(a, 70); v = (a * 255).astype(np.uint8); z = np.zeros_like(v); return to_img(np.dstack([z, z, z, v]))
class Chalk:
    def __init__(s, boil=0): s.b = boil; s.A = np.zeros((H, W, 4), np.uint8); s._s = surf(s.A); s.c = s._s.getCanvas(); s.G = np.zeros((H // 4, W // 4, 4), np.uint8); s._g = surf(s.G); s.gc = s._g.getCanvas(); s.gc.scale(.25, .25); s.n = 0; s.fk = 1.; s.lk = 1.
    def fill(s, p, col, a=.8, ang=30, st=.6, ko=True, soft=0.):
        """закрасить боком мелка; ko — сперва стереть то, что под фигурой"""
        if isinstance(p, list): p = join(p)
        s.n += 1; c = s.c
        if ko: q = skia.Paint(AntiAlias=True, BlendMode=skia.BlendMode.kDstOut); q.setAlphaf(1.); c.drawPath(p, q)
        a *= s.fk
        if a <= .01: return p
        c.saveLayer(); c.drawPath(p, paint(col, a, blur_=soft))
        if st: q = skia.Paint(AntiAlias=True, Shader=shader(streak(s.n % 3), ang + 4 * n1(s.b * 7.7, s.n), 1., s.n * 71 + s.b * 37, s.n * 43), BlendMode=skia.BlendMode.kDstOut); q.setAlphaf(st); c.save(); c.clipPath(p, True); c.drawPaint(q); c.restore()
        c.restore(); return p
    def _wob(s, pts, amp): sd = s.n * 17 + s.b * 97; return [(x + amp * n1(i * .35, sd), y + amp * n1(i * .31, sd + 7)) for i, (x, y) in enumerate(pts)]
    def line(s, pts, col='#f4efe2', w=6., a=.95, twice=True, smooth=True, amp=2.2, prog=1.):
        """меловая черта с дрожью и вторым лёгким проходом"""
        q = spline(pts, 7) if smooth and len(pts) > 2 else [tuple(lerp(np.array(pts[0]), np.array(pts[-1]), i / 14)) for i in range(15)] if len(pts) == 2 else pts; s.n += 1; prog = min(prog, s.lk); 
        if prog < 1: q = q[:max(2, int(len(q) * prog))]
        if prog <= .01: return
        for k in range(2 if twice else 1): z = s._wob(q, amp * (1 + .5 * k)); s.n += 1; ps = ribbon(z, w * (1 if k == 0 else .55), w * (.8 if k == 0 else .5)) if False else None; path = poly(z, False); s.c.drawPath(path, paint(col, a if k == 0 else a * .5, w=w if k == 0 else w * .6))
    def edge(s, p, col='#f4efe2', w=5., a=.9, twice=True):
        """контур фигуры мелом"""
        cm = skia.PathMeasure(p, False, 1.)
        while True:
            L_ = cm.getLength()
            if L_ > 4:
                n = max(6, int(L_ / 16)); q = []
                for i in range(n + 1): z = cm.getPosTan(min(L_ - .01, L_ * i / n)); pt = z[0] if isinstance(z, tuple) else z; q.append((pt.fX, pt.fY))
                s.line(q, col, w, a, twice, smooth=False, amp=1.7)
            if not cm.nextContour(): break
    def shape(s, p, col, a=.8, ang=30, st=.55, lc='#f4efe2', w=5., la=.85): p = join(p) if isinstance(p, list) else p; s.fill(p, col, a, ang, st); s.edge(p, lc, w, la, False) if w else None; return p
    def glow(s, x, y, r, col, a): c = hx(col); n = 8; cs = [skia.Color4f(c[0], c[1], c[2], a * math.exp(-(i / n * 2.2) ** 2) * (1 - i / n)).toColor() for i in range(n + 1)]; q = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(skia.Point(x, y), r, cs), BlendMode=skia.BlendMode.kPlus); s.gc.drawCircle(x, y, r, q)
    def out(s, dust=.42):
        a = s.A[..., 3].astype(F) / 255.; c = s.A[..., :3].astype(F) / 255.; g = grain(); oy, ox = (s.b * 3) % 7, (s.b * 5) % 9
        cov = np.clip((a * 1.42 - g * 1.02) / .30, 0, 1) * (.42 + .58 * a); sm_ = cv2.resize(s.A[..., :4], (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(F) / 255.; sm_ = cv2.GaussianBlur(sm_, (0, 0), 1.6) * .62 + cv2.GaussianBlur(sm_, (0, 0), 7) * .38; sm_ = cv2.resize(sm_, (W, H), interpolation=cv2.INTER_LINEAR); k = dust * (.72 + .56 * g); x = sheet() * (1 - np.clip(sm_[..., 3:] * k[..., None], 0, 1)) + sm_[..., :3] * k[..., None]
        col = c / np.maximum(a, 1e-3)[..., None]; x = x * (1 - cov[..., None]) + col * cov[..., None] * (.93 + .14 * g[..., None])
        if s.G.any(): gl = cv2.resize(cv2.GaussianBlur(s.G[..., :3].astype(F) / 255., (0, 0), 2), (W, H), interpolation=cv2.INTER_LINEAR); x = x + gl * (.55 + .9 * g[..., None]) * (.25 + x)
        return np.clip(x, 0, 1)
