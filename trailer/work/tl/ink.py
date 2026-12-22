# -*- coding: utf-8 -*-
"""tl.ink — перо и тушь: штриховка по тону, перекрёстная в тенях, живой контур с нажимом, размывка."""
from .base import *
INK = np.array([.095, .085, .13], F)
ANG = [38, -34, 72, 4, -62, 90, 20, -12]             # направления штриха
TW, TH = W + 700, H + 500
@functools.lru_cache(None)
def htex(a, p=8.6, seed=0):
    """0 — середина штриха, 1 — просвет; штрихи дрожат, обрываются, у каждого свой нажим"""
    th = math.radians(a); y, x = np.mgrid[0:TH, 0:TW].astype(F); u = x * math.cos(th) + y * math.sin(th); v = -x * math.sin(th) + y * math.cos(th); wob = (cv2.resize(fbm(TW // 4, TH // 4, 46, 3, seed + 3), (TW, TH)) - .5) * 15; v = (v + wob) / p; i = np.floor(v).astype(int); f = np.abs(v - i - .5) * 2; r = np.random.default_rng(seed + int(a) + 90); n = 4096; pr = r.uniform(-.13, .13, n).astype(F); of = r.uniform(0, 900, n).astype(F); ln = r.uniform(110, 260, n).astype(F); k = i % n; s = ((u + of[k]) / ln[k]) % 1; end = np.clip(np.minimum(s, 1 - s) * ln[k] / 26, 0, 1); return (f * .92 + pr[k] + (1 - end) * .42 + (cv2.resize(fbm(TW // 2, TH // 2, 9, 2, seed + 5), (TW, TH)) - .5) * .30).astype(np.float16)
@functools.lru_cache(None)
def paper(): 
    a = np.array(hx('#f6eedd'), F) * (1 + (fbm(W, H, 5, 2, 5)[..., None] - .5) * .055 + (fbm(W, H, 420, 4, 6)[..., None] - .5) * .09); return a.astype(F)
@functools.lru_cache(None)
def washn(): return fbm(TW, TH, 210, 5, 31).astype(F), fbm(TW, TH, 6, 2, 32).astype(F)
class Ink:
    LG = np.array([-.55, -.83])                        # откуда свет
    def __init__(s, boil=0):
        s.b = boil; s.T = np.zeros((H, W, 4), np.uint8); s._t = surf(s.T); s.tc = s._t.getCanvas(); s.tc.clear(skia.Color(255, 0, 0, 255)); s.L = np.zeros((H, W, 4), np.uint8); s._l = surf(s.L); s.lc = s._l.getCanvas(); s.off = {0: (0, 0)}; s.lay = 0; s.n = 0; s.mc = None
    def layer(s, i, ox, oy=0): s.lay = i; s.off[i] = (ox, oy)
    def shape(s, p, tone=.9, ang=0, d=.25, w=4., lines=True, ln=1., jit=1.3, sh=None):
        """фигура: тон (1 — бумага), угол штриха, d — перепад тона от света к тени, w — перо"""
        if isinstance(p, list): p = join(p)
        b = p.getBounds(); cx, cy = (b.fLeft + b.fRight) / 2, (b.fTop + b.fBottom) / 2; r = max(b.width(), b.height()) / 2; code = (s.lay * 8 + ang) * 6 + 3; 
        if d: g = s.LG; c = lambda v: skia.Color(int(255 * clamp01(v)), code, 0, 255); q = skia.Paint(AntiAlias=False, Shader=skia.GradientShader.MakeLinear([skia.Point(cx + g[0] * r, cy + g[1] * r), skia.Point(cx - g[0] * r, cy - g[1] * r)], [c(tone + d), c(tone + d * .25), c(tone - d)], [0, .5, 1])) 
        else: q = skia.Paint(AntiAlias=False, Color=skia.Color(int(255 * clamp01(tone)), code, 0, 255))
        s.mc and s.mc.drawPath(p, paint('#ffffff')); s.tc.drawPath(p, q); e = skia.Paint(AntiAlias=True); e.setBlendMode(skia.BlendMode.kDstOut); s.lc.drawPath(p, e)
        if lines and w: s.pen(p, w, ln, jit)
        return p
    def tone(s, p, tone, ang=None, blur_=0):
        """только затемнить (тень) поверх фигуры"""
        q = skia.Paint(AntiAlias=False); v = int(255 * tone); q.setColor(skia.Color(v, 255, 255, 255)); q.setBlendMode(skia.BlendMode.kMultiply)
        if blur_: q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur_))
        s.tc.drawPath(p, q)
    def _pts(s, p, step=7.):
        o = []; cm = skia.PathMeasure(p, False, 1.)
        while True:
            L_ = cm.getLength(); n = max(2, int(L_ / step)); q = []
            if L_ > .5:
                for i in range(n + 1): z = cm.getPosTan(min(L_ - .01, L_ * i / n)); pt = z[0] if isinstance(z, tuple) else z; q.append((pt.fX, pt.fY))
                o.append((q, cm.isClosed()))
            if not cm.nextContour(): break
        return o
    def pen(s, p, w=4., ln=1., jit=1.3, col='#17151f', a=1.):
        """контур пером: дрожит, толще со стороны тени"""
        b = p.getBounds(); cx, cy = (b.fLeft + b.fRight) / 2, (b.fTop + b.fBottom) / 2; s.n += 1; sd = s.n * 13 + s.b * 101
        for q, cl in s._pts(p):
            n = len(q); Lf, Rt = [], []
            for i, (x, y) in enumerate(q):
                x0, y0 = q[max(0, i - 1)]; x1, y1 = q[min(n - 1, i + 1)]; dx, dy = x1 - x0, y1 - y0; l = math.hypot(dx, dy) or 1; nx, ny = -dy / l, dx / l; ox, oy = x - cx, y - cy; ol = math.hypot(ox, oy) or 1; sg = 1 if nx * ox + ny * oy > 0 else -1; k = clamp01(.5 - .62 * (nx * sg * s.LG[0] + ny * sg * s.LG[1])); u = i / (n - 1); tp = min(1, u * 9 + .22, (1 - u) * 9 + .22) if not cl else 1; ww = w * (.32 + .78 * k) * tp * (1 + .30 * n1(i * .21, sd)) * .5 * ln; j = jit * n1(i * .16, sd + 5); x += nx * j; y += ny * j; Lf.append((x + nx * ww, y + ny * ww)); Rt.append((x - nx * ww, y - ny * ww))
            s.lc.drawPath(poly(Lf + Rt[::-1]), paint(col, a)); s.mc and s.mc.drawPath(poly(Lf + Rt[::-1]), paint('#ffffff'))
    def stroke(s, pts, w, a=1., smooth=True, col='#17151f', taper=(.2, .2)):
        """одиночный мазок пера/кисти с заострёнными концами"""
        q = spline(pts, 8) if smooth and len(pts) > 2 else pts; n = len(q); s.n += 1; sd = s.n * 7 + s.b * 101; Lf, Rt = [], []
        for i, (x, y) in enumerate(q):
            x0, y0 = q[max(0, i - 1)]; x1, y1 = q[min(n - 1, i + 1)]; dx, dy = x1 - x0, y1 - y0; l = math.hypot(dx, dy) or 1; u = i / (n - 1); k = min(1, (u + .02) / taper[0] if taper[0] else 1, (1 - u + .02) / taper[1] if taper[1] else 1); ww = w * k * (1 + .25 * n1(i * .4, sd)) / 2; Lf.append((x - dy / l * ww, y + dx / l * ww)); Rt.append((x + dy / l * ww, y - dx / l * ww))
        s.lc.drawPath(poly(Lf + Rt[::-1]), paint(col, a))
    def out(s, wash=.34):
        tone = s.T[..., 0].astype(F) / 255.; code = s.T[..., 1]; h1 = np.zeros((H, W), F); h2 = np.zeros((H, W), F); g1, g2 = washn(); wn = np.ones((H, W), F) * .5
        for c in np.unique(code):
            k = int(c) // 6; ly, an = k // 8, k % 8; m = code == c
            if m.sum() < 30: continue
            ys = np.where(m.any(1))[0]; xs = np.where(m.any(0))[0]; y0, y1, x0, x1 = ys[0], ys[-1] + 1, xs[0], xs[-1] + 1; ox, oy = s.off.get(ly, (0, 0)); ox, oy = int(ox) % 690, int(oy) % 490; sl = (slice(y0, y1), slice(x0, x1)); tl = (slice(y0 + oy, y1 + oy), slice(x0 + ox, x1 + ox)); mm = m[sl]
            h1[sl][mm] = htex(ANG[an], seed=s.b % 2)[tl][mm]; h2[sl][mm] = htex(ANG[an] + 58, seed=s.b % 2)[tl][mm]; wn[sl][mm] = (g1[tl] * .7 + g2[tl] * .3)[mm]
        d = 1 - tone; i1 = np.clip((d * 1.18 - .10 - h1) / .24 + .5, 0, 1) * (d > .07); i2 = np.clip(((d - .42) * 1.45 - h2) / .24 + .5, 0, 1); blk = np.clip((d - .90) * 14, 0, 1); ink = np.maximum(np.maximum(i1, i2), blk) * .93
        ln = s.L[..., 3].astype(F) / 255.; ws = wash * np.clip(d * 1.15 - .05, 0, 1) * (.55 + .9 * wn); x = paper() * (1 - ws[..., None] * np.array([.86, .80, .68], F)); a = np.maximum(ink, 0); x = x * (1 - a[..., None]) + INK * a[..., None]
        al = ln[..., None]; x = x * (1 - al) + (s.L[..., :3].astype(F) / 255.)
        return np.clip(x, 0, 1)
