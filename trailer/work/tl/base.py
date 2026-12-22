# -*- coding: utf-8 -*-
"""lum.base — математика, шум, цвет, растеризация путей, кисти. Собственный движок картинки фильма."""
import math, functools
import numpy as np, cv2, skia
cv2.setNumThreads(1)
W, H = 1920, 1080
F = np.float32

def clamp01(x): return 0.0 if x < 0 else 1.0 if x > 1 else x
def lerp(a, b, k): return a + (b - a) * k
def inv(a, b, x): return clamp01((x - a) / (b - a)) if b != a else 0.0
def sm(x): x = clamp01(x); return x * x * (3 - 2 * x)
def ss(a, b, x): return sm(inv(a, b, x))
def back(x, s=1.7): x = clamp01(x) - 1; return 1 + x * x * ((s + 1) * x + s)
def out(x, p=2.): return 1 - (1 - clamp01(x)) ** p
def pulse(t, a, b, f=.3): return ss(a - f, a, t) * (1 - ss(b, b + f, t))
def damp(t, amp=1., fr=3., dec=4.): return 0. if t < 0 else amp * math.sin(t * fr * 2 * math.pi) * math.exp(-dec * t)

def hx(c):
    if isinstance(c, str):
        c = c.lstrip('#'); return tuple(int(c[i:i + 2], 16) / 255. for i in (0, 2, 4))
    return tuple(c)
def mixc(a, b, k): a, b = hx(a), hx(b); return tuple(lerp(x, y, k) for x, y in zip(a, b))
def shadec(c, k):
    c = hx(c); return tuple(x * k for x in c) if k <= 1 else tuple(x + (1 - x) * (k - 1) for x in c)
def sk(c, a=1.0):
    r, g, b = hx(c); return skia.Color(int(r * 255 + .5), int(g * 255 + .5), int(b * 255 + .5), int(255 * clamp01(a)))

def _h(i, s=0):
    x = (i * 374761393 + s * 668265263) & 0xFFFFFFFF; x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((x ^ (x >> 16)) & 0xFFFF) / 65535.
def n1(t, s=0): i = math.floor(t); f = t - i; f = f * f * (3 - 2 * f); return lerp(_h(i, s), _h(i + 1, s), f) * 2 - 1
def rnd(i, s=0, a=0., b=1.): return lerp(a, b, _h(int(i), s))

# ---------------------------------------------------------------- шум
def vnoise(w, h, cx, cy, rng):
    gw, gh = int(w / cx) + 4, int(h / cy) + 4
    g = rng.random((gh, gw)).astype(F)
    big = cv2.resize(g, (int(gw * cx), int(gh * cy)), interpolation=cv2.INTER_CUBIC)
    ox, oy = int(cx), int(cy); return big[oy:oy + h, ox:ox + w]

def fbm(w, h, cell=256, oct=5, seed=0, ax=1.0, ay=1.0, gain=.5, ridged=False):
    """0..1 фрактальный шум; ax/ay — вытянутость ячейки."""
    rng = np.random.default_rng(seed); o = np.zeros((h, w), F); a, s = 1., 0.
    for k in range(oct):
        c = cell / 2 ** k; cx, cy = c * ax, c * ay
        if min(cx, cy) < 1.5: break
        n = vnoise(w, h, max(cx, 1.5), max(cy, 1.5), rng)
        if ridged: n = 1 - np.abs(n * 2 - 1)
        o += a * n; s += a; a *= gain
    return o / s

@functools.lru_cache(None)
def tile_noise(n=512, seed=0, oct=5, cell=8):
    """бесшовный шум 0..1, для воды и ветра"""
    rng = np.random.default_rng(seed); o = np.zeros((n, n), F); a, s = 1., 0.
    for k in range(oct):
        c = cell * 2 ** k
        if c > n // 2: break
        g = rng.random((c, c)).astype(F); g = np.pad(g, 2, mode='wrap')
        st = n / c; big = cv2.resize(g, None, fx=st, fy=st, interpolation=cv2.INTER_CUBIC)
        p = int(2 * st); o += a * big[p:p + n, p:p + n]; s += a; a *= .55
    o /= s; return (o - o.min()) / (o.max() - o.min())

def blur(a, s):
    if s <= .3: return a
    if s > 12:      # быстрый крупный блюр
        k = 2 if s < 24 else 4 if s < 60 else 8; h, w = a.shape[:2]
        sm_ = cv2.resize(a, (max(2, w // k), max(2, h // k)), interpolation=cv2.INTER_AREA)
        return cv2.resize(cv2.GaussianBlur(sm_, (0, 0), s / k), (w, h), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(a, (0, 0), s)

def grad(h, stops):
    """вертикальный градиент: stops [(y0..1, цвет)] -> h×3"""
    y = np.linspace(0, 1, h, dtype=F); ys = [s[0] for s in stops]; cs = np.array([hx(s[1]) for s in stops], F)
    return np.stack([np.interp(y, ys, cs[:, i]) for i in range(3)], -1).astype(F)

# ---------------------------------------------------------------- растеризация
def surf(arr):
    """поверхность skia поверх numpy-массива, премультиплицированная альфа"""
    h, w = arr.shape[:2]; return skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), arr, w * 4)

def raster(w, h, draw, scale=1.0, ox=0., oy=0.):
    """draw(canvas) -> uint8 RGBA premul"""
    arr = np.zeros((h, w, 4), np.uint8); s = surf(arr); c = s.getCanvas()
    if scale != 1: c.scale(scale, scale)
    if ox or oy: c.translate(-ox, -oy)
    draw(c); s.flushAndSubmit() if hasattr(s, 'flushAndSubmit') else None
    return arr

def paint(c, a=1.0, w=None, blur_=0, cap='round', blend=None):
    p = skia.Paint(AntiAlias=True); p.setColor(sk(c, a))
    if w: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w); p.setStrokeJoin(skia.Paint.kRound_Join); p.setStrokeCap(
        {'round': skia.Paint.kRound_Cap, 'butt': skia.Paint.kButt_Cap}[cap])
    if blur_: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur_))
    if blend: p.setBlendMode(blend)
    return p

def poly(pts, close=True):
    p = skia.Path(); p.moveTo(*pts[0]); [p.lineTo(*q) for q in pts[1:]]
    if close: p.close()
    return p

def curve(pts, close=True, k=.5):
    n = len(pts); p = skia.Path(); p.moveTo(*pts[0])
    for i in range(n if close else n - 1):
        p0 = pts[(i - 1) % n] if (close or i > 0) else pts[i]; p1 = pts[i]; p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (close or i + 2 < n) else p2
        p.cubicTo(p1[0] + (p2[0] - p0[0]) * k / 3, p1[1] + (p2[1] - p0[1]) * k / 3,
                  p2[0] - (p3[0] - p1[0]) * k / 3, p2[1] - (p3[1] - p1[1]) * k / 3, *p2)
    if close: p.close()
    return p

def oval(x, y, rx, ry, rot=0):
    p = skia.Path(); p.addOval(skia.Rect(x - rx, y - ry, x + rx, y + ry))
    if rot: m = skia.Matrix(); m.setRotate(rot, x, y); p.transform(m)
    return p

def rrect(x0, y0, x1, y1, r):
    p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect(x0, y0, x1, y1), r, r)); return p

def ribbon(pts, w0, w1=None, wm=None, cap=True):
    """плавная лента переменной ширины. pts – точки центра (>=2), сглаживаются"""
    w1 = w0 if w1 is None else w1
    if len(pts) > 2: pts = spline(pts, 8)
    n = len(pts); L, R = [], []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy) or 1e-6
        u = i / (n - 1); w = lerp(w0, w1, u) / 2
        if wm: w = (lerp(w0, wm, u * 2) if u < .5 else lerp(wm, w1, u * 2 - 1)) / 2
        L.append((x - dy / l * w, y + dx / l * w)); R.append((x + dy / l * w, y - dx / l * w))
    p = poly(L + R[::-1])
    if cap: return [p, oval(*pts[0], w0 / 2, w0 / 2), oval(*pts[-1], w1 / 2, w1 / 2)]
    return p

def spline(pts, n=8):
    o = []; m = len(pts)
    for i in range(m - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, m - 1)]
        for j in range(n):
            u = j / n; u2, u3 = u * u, u * u * u
            o.append(tuple(.5 * (2 * p1[d] + (p2[d] - p0[d]) * u + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * u2 +
                                 (3 * p1[d] - p0[d] - 3 * p2[d] + p3[d]) * u3) for d in (0, 1)))
    o.append(tuple(pts[-1])); return o

def union(*ps):
    """составная фигура: просто список путей, рисуются вместе"""
    r = []
    for q in ps: r += q if isinstance(q, list) else [q]
    return r

# ---------------------------------------------------------------- живопись
def kuwahara(img, r=4, q=8.0):
    """мазок: обобщённый Кувахара (8 перекрывающихся секторов), float 0..1, любые каналы"""
    img = img.astype(F); k = 2 * r + 1; lum = img[..., :3].mean(-1) if img.ndim == 3 else img
    m = cv2.blur(img, (r + 1, r + 1)); l1 = cv2.blur(lum, (r + 1, r + 1)); l2 = cv2.blur(lum * lum, (r + 1, r + 1))
    var = np.maximum(l2 - l1 * l1, 0) * 255 * 255
    num = 0; den = 0; d = r * .75; dg = d * .72
    for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d), (dg, dg), (-dg, dg), (dg, -dg), (-dg, -dg)):
        M = np.float32([[1, 0, dx], [0, 1, dy]]); sz = (img.shape[1], img.shape[0])
        mm = cv2.warpAffine(m, M, sz, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        vv = cv2.warpAffine(var, M, sz, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        w = 1 / (1 + vv) ** (q / 4); den = den + w; num = num + mm * (w[..., None] if img.ndim == 3 else w)
    return num / (den[..., None] if img.ndim == 3 else den)

@functools.lru_cache(None)
def brush_tex(n=1024, seed=5):
    """направленная фактура мазка, -1..1 (два канала для нормалей)"""
    a = fbm(n, n, 60, 4, seed, 2.6, .5) - .5; b = fbm(n, n, 60, 4, seed + 1, .5, 2.6) - .5
    return np.stack([a, b], -1) * 2.4

def dither(img, seed=0, amp=1.0):
    n = _dn(); h, w = img.shape[:2]
    oy, ox = (seed * 137) % 97, (seed * 241) % 89
    x = img * 255 + (n[oy:oy + h, ox:ox + w, None] * amp + .5)
    return np.clip(x, 0, 255).astype(np.uint8)
@functools.lru_cache(None)
def _dn():
    r = np.random.default_rng(1); return (r.random((2200, 4200)) + r.random((2200, 4200)) - 1).astype(F)

def to_img(rgba8):
    return skia.Image.fromarray(np.ascontiguousarray(rgba8), alphaType=skia.kPremul_AlphaType, colorType=skia.kRGBA_8888_ColorType, copy=True)

def samp_for(cv):
    """сглаженная выборка, если холст повёрнут или наклонён; иначе пиксель в пиксель"""
    m = cv.getTotalMatrix(); return skia.SamplingOptions() if m.isTranslate() or m.isIdentity() else skia.SamplingOptions(skia.CubicResampler.Mitchell())

# ---------------------------------------------------------------- добавлено для трейлера
def ik2(a, b, l1, l2, s=1):
    """колено/локоть между a и b; s = ±1 — сторона сгиба. -> (сустав, конец)"""
    dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1e-6; m = (l1 + l2) * .999
    if d > m: b = (a[0] + dx / d * m, a[1] + dy / d * m); dx, dy = b[0] - a[0], b[1] - a[1]; d = m
    d = max(d, abs(l1 - l2) + 1e-3); c = clamp01((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d) * .5 + .5) * 2 - 1; q = math.atan2(dy, dx) + s * math.acos(c); return (a[0] + l1 * math.cos(q), a[1] + l1 * math.sin(q)), b
def grey(a, k=1.):
    """0..1 -> серая картинка skia для наложения (0.5 — нейтрально)"""
    v = np.clip(a * 255, 0, 255).astype(np.uint8); return to_img(np.dstack([v, v, v, np.full_like(v, 255)]))
TILE = skia.TileMode.kRepeat
LINS = skia.SamplingOptions(skia.FilterMode.kLinear)
def shader(im, ang=0., sc=1., ox=0., oy=0., tm=TILE):
    m = skia.Matrix(); m.setRotate(ang); m.preScale(sc, sc); m.postTranslate(ox, oy); return im.makeShader(tm, tm, LINS, m)
def seamless(a, m=64):
    """сделать текстуру бесшовной перекрёстным наложением краёв"""
    a = a.astype(F); h, w = a.shape[:2]; r = np.linspace(0, 1, m, dtype=F)
    a = a.copy(); rr = r[None, :, None] if a.ndim == 3 else r[None, :]; L = a[:, :m] * rr + a[:, w - m:] * (1 - rr); a = a[:, :w - m]; a[:, :m] = L; h = a.shape[0]
    rr = r[:, None, None] if a.ndim == 3 else r[:, None]; U = a[:m] * rr + a[h - m:] * (1 - rr); a = a[:h - m]; a[:m] = U; return a
def q8(im): return np.clip(im * 255 + .5, 0, 255).astype(np.uint8)
def xf(tx=0, ty=0, rot=0, sx=1, sy=None):
    m = skia.Matrix(); m.setTranslate(tx, ty); m.preRotate(rot); m.preScale(sx, sx if sy is None else sy); return m
def tr(p, m): q = skia.Path(p); q.transform(m); return q
def join(ps):
    """объединение путей в один контур"""
    r = None
    for p in (ps if isinstance(ps, (list, tuple)) else [ps]): r = p if r is None else (skia.Op(r, p, skia.PathOp.kUnion_PathOp) or r)
    return r
def limb(a, m, b, w0, wm, w1): return join(ribbon([a, m, b], w0, w1, wm))
def tight(im, thr=4):
    """обрезка прозрачных полей: (картинка, x0, y0)"""
    a = im[..., 3] > thr; ys, xs = np.where(a.any(1))[0], np.where(a.any(0))[0]; return im[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1].copy(), int(xs[0]), int(ys[0])
def mp(m, x, y): q = m.mapXY(x, y); return (q.fX, q.fY)
def mcp(m): q = skia.Matrix(); q.preConcat(m); return q
