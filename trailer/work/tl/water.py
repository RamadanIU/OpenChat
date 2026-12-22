# -*- coding: utf-8 -*-
"""tl.water — акварель: прозрачные заливки по мокрой бумаге, тёмный край, зерно пигмента, белые просветы."""
from .base import *
@functools.lru_cache(None)
def tooth(w=W, h=H):
    a = fbm(w, h, 11, 3, 41) * .55 + fbm(w, h, 4, 2, 42) * .45; a = (a - a.mean()) / a.std(); return a.astype(F)
@functools.lru_cache(None)
def pig():
    """пятна пигмента: крупные затёки + зерно, с запасом под сдвиг"""
    w, h = 3400, 1500; a = fbm(w, h, 230, 5, 51); b = fbm(w, h, 60, 4, 52, ridged=True); c = fbm(w, h, 5, 2, 53); return ((a - .5) * 1.5 + (b - .62) * .55).astype(F), ((c - .5) * 1.0).astype(F)
@functools.lru_cache(None)
def paperc(w=W, h=H):
    t = tooth(w, h); gx = cv2.Sobel(cv2.GaussianBlur(t, (0, 0), 1.2), cv2.CV_32F, 1, 1, ksize=3); return (np.array(hx('#fbf7ee'), F) * (1 + .012 * t - .020 * np.clip(gx, -2, 2))[..., None]).astype(F)
class Water:
    def __init__(s, w=W, h=H, od=None): s.w, s.h = w, h; s.D = np.zeros((h, w, 3), F) if od is None else od.copy(); s.n = 0; s.M = None
    def mask(s, p, soft=0.):
        a = np.zeros((s.h, s.w, 4), np.uint8); c = surf(a).getCanvas()
        for q in (p if isinstance(p, list) else [p]): c.drawPath(q, paint('#ffffff', 1, blur_=soft))
        m = a[..., 3]; ys = np.where(m.any(1))[0]
        if len(ys) == 0: return None
        xs = np.where(m.any(0))[0]; pad = 12; y0, y1, x0, x1 = max(0, ys[0] - pad), min(s.h, ys[-1] + pad), max(0, xs[0] - pad), min(s.w, xs[-1] + pad); return m[y0:y1, x0:x1].astype(F) / 255., (slice(y0, y1), slice(x0, x1))
    def wash(s, p, col, d=.8, soft=0., edge=.55, ko=True, off=(0, 0), var=.55, gr=.30, col2=None, vert=True, gap=2, es=5.):
        """заливка: col — цвет при плотности 1; ko — оставить под ней белую бумагу; col2 — перетекание в другой цвет"""
        r = s.mask(p, soft); s.n += 1
        if r is None: return
        m, sl = r; y0, x0 = sl[0].start, sl[1].start; h, w = m.shape; P, G = pig(); ox = int(x0 - off[0] + s.n * 311) % 1300; oy = int(y0 - off[1] + s.n * 173) % 380; pw, ph = min(w, 3400 - ox), min(h, 1500 - oy); pg = P[oy:oy + h, ox:ox + w]; gg = G[oy:oy + h, ox:ox + w]
        if pg.shape != m.shape: pg = cv2.resize(pg, (w, h)); gg = cv2.resize(gg, (w, h))
        e = np.clip(m - cv2.GaussianBlur(m, (0, 0), es), 0, 1) * 2. if edge and not soft else 0; dn = m * (1 + var * pg + gr * gg) * d + (e * edge * d * (1 + .8 * pg) if edge and not soft else 0); dn = np.maximum(dn, 0)
        A = -np.log(np.clip(np.array(hx(col), F), .02, .995))
        if col2 is not None: A2 = -np.log(np.clip(np.array(hx(col2), F), .02, .995)); k = (np.linspace(0, 1, h, dtype=F)[:, None] if vert else np.linspace(0, 1, w, dtype=F)[None, :]) + pg * .5; k = np.clip((k - .15) / .7, 0, 1)[..., None]; A = A * (1 - k) + A2 * k
        if ko:
            mm = m if gap <= 0 else cv2.dilate(m, np.ones((gap * 2 + 1,) * 2, np.uint8)); s.D[sl] *= (1 - mm)[..., None]
        s.D[sl] += dn[..., None] * A
        if s.M is not None: s.M[sl] = np.maximum(s.M[sl], m)
    def lift(s, p, k=1., soft=0.):
        r = s.mask(p, soft)
        if r: s.D[r[1]] *= (1 - r[0] * k)[..., None]
    def dabs(s, pts, col, r, d=.7, seed=0, ko=False, soft=0., **k):
        g = np.random.default_rng(seed); s.wash([oval(x, y, r * g.uniform(.6, 1.25), r * g.uniform(.5, 1.), g.uniform(0, 180)) for x, y in pts], col, d, ko=ko, soft=soft, **k)
def wobble(D, amp=5., cell=26, seed=0, w=W, h=H):
    mx_, my = _wob(amp, cell, seed, w, h); return cv2.remap(D, mx_, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
@functools.lru_cache(None)
def _wob(amp, cell, seed, w, h): y, x = np.mgrid[0:h, 0:w].astype(F); return x + (fbm(w, h, cell, 3, 60 + seed) - .5) * amp * 2, y + (fbm(w, h, cell, 3, 70 + seed) - .5) * amp * 2
def develop(D, w=W, h=H): return np.clip(paperc(w, h) * np.exp(-D * (1 + .16 * tooth(w, h)[..., None])), 0, 1)
@functools.lru_cache(None)
def border():
    """неровный край росписи: у краёв листа остаётся белая бумага"""
    y, x = np.mgrid[0:H, 0:W].astype(F); n = (fbm(W, H, 190, 4, 81) - .5) * 90 + (fbm(W, H, 30, 3, 82) - .5) * 26; dr = (fbm(W, H, 130, 3, 83, 2.2, .05) - .5) * 80; d = np.minimum(np.minimum(x + dr, W - x + dr), np.minimum(y, H - y)) + n - 38; m = np.clip(d / 5 + .5, 0, 1); e = np.clip(1 - np.abs(d - 7) / 9, 0, 1) * .35; return (m * (1 + e))[..., None].astype(F)
