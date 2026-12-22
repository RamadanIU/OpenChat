# -*- coding: utf-8 -*-
"""felt — движок «войлочной кукольной мультипликации»: ворс, вязка, нитки, объём, мягкий свет, тени, боке."""
import os
from fbase import *
CD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache'); os.makedirs(CD, exist_ok=True)
MX = skia.Matrix

# ------------------------------------------------------------ матрицы
def T(x, y): m = MX(); m.setTranslate(x, y); return m
def S(k, ky=None): m = MX(); m.setScale(k, k if ky is None else ky); return m
def Ro(a, x=0, y=0): m = MX(); m.setRotate(a, x, y); return m
def Sk(kx, ky=0): m = MX(); m.setSkew(kx, ky); return m
def mul(*ms):
    r = ms[0]
    for m in ms[1:]: r = MX.Concat(r, m)
    return r
def ap(m, x, y): p = m.mapXY(x, y); return p.x(), p.y()
def mscale(m): return abs(m.getScaleX() * m.getScaleY() - m.getSkewX() * m.getSkewY()) ** .5

# ------------------------------------------------------------ фактуры (тайл 1024: R — цвет, G — рельеф, 128 = ноль)
def _wrap_draw(n, draw, bg=128):
    a = np.full((n, n, 4), bg, np.uint8); a[..., 3] = 255; sf = surf(a); c = sf.getCanvas()
    for dx in (-n, 0, n):
        for dy in (-n, 0, n): c.save(); c.translate(dx, dy); draw(c); c.restore()
    return a[..., 0].astype(F) / 255.
def _cache(name, fn):
    p = os.path.join(CD, name + '.npy')
    if not os.path.exists(p): a = fn(); np.save(p + '.tmp.npy', a); os.replace(p + '.tmp.npy', p)
    return np.load(p)
def _pack(alb, h): return np.dstack([np.clip(alb * 255, 0, 255), np.clip(h * 255, 0, 255), np.full_like(alb, 128), np.full_like(alb, 255)]).astype(np.uint8)
def _t_felt():
    n = 1024; r = np.random.default_rng(3); groups = []
    for g in range(10):
        p = skia.Path()
        for i in range(2600):
            x, y = r.uniform(0, n, 2); a = r.uniform(0, 6.283); l = r.uniform(12, 46); b = r.normal(0, .55); p.moveTo(x, y)
            p.quadTo(x + math.cos(a) * l * .5, y + math.sin(a) * l * .5, x + math.cos(a + b) * l, y + math.sin(a + b) * l)
        groups.append((p, 1 if g % 2 else 0, r.uniform(.8, 1.9)))
    def d(c):
        for p, lt, w in groups: c.drawPath(p, paint((1, 1, 1) if lt else (0, 0, 0), .30, w))
    f = _wrap_draw(n, d); f = blur(f, .5); lo = tile_noise(n, 5, 4, 6); lump = tile_noise(n, 9, 3, 10)
    alb = .5 + (f - f.mean()) * .75 + (lo - .5) * .28; h = .5 + (f - f.mean()) * .50 + (lump - .5) * .42; return _pack(alb, h)
def _t_knit():
    n = 960; cw, ch = 24, 20; r = np.random.default_rng(4); a = np.zeros((n, n), F); al = np.zeros((n, n), F); yy, xx = np.mgrid[0:ch * 2, 0:cw].astype(F)
    def leaf(cx, ang):
        x, y = xx - cx, yy - ch; c, s_ = math.cos(ang), math.sin(ang); u, v = x * c + y * s_, -x * s_ + y * c; q = (u / 5.6) ** 2 + (v / 13.5) ** 2; tw = .10 * np.sin((v * 1.1 + u * .9)); return np.sqrt(np.clip(1 - q, 0, 1)) * (1 + tw)
    st = np.maximum(leaf(cw / 2 - 5.6, .42), leaf(cw / 2 + 5.6, -.42))
    for j in range(n // ch):
        for i in range(n // cw):
            y0 = j * ch - ch // 2; ys = np.arange(y0, y0 + ch * 2) % n; xs = np.arange(i * cw, i * cw + cw); sub = a[np.ix_(ys, xs)]; a[np.ix_(ys, xs)] = np.maximum(sub, st * r.uniform(.9, 1))
    f = _t('felt')[:n, :n, 0].astype(F) / 255.; alb = .30 + a * .28 + (f - .5) * .5; h = .22 + a * .55 + (f - .5) * .18; return _pack(alb, h)
def _t_curl():
    n = 1024; r = np.random.default_rng(6); ps = []
    for g in range(26):
        p = skia.Path()
        for i in range(210):
            x, y = r.uniform(0, n, 2); R = r.uniform(9, 22); a0 = r.uniform(0, 360); p.addArc(skia.Rect(x - R, y - R, x + R, y + R), a0, r.uniform(200, 330))
        ps.append(p)
    def d(c):
        for k, p in enumerate(ps): c.drawPath(p, paint((0, 0, 0), .55, 9)); c.drawPath(p, paint((.62, .62, .62), 1, 6.5)); c.drawPath(p, paint((.9, .9, .9), .9, 2.4))
    f = blur(_wrap_draw(n, d, 60), .9); return _pack(.5 + (f - f.mean()) * .55, .15 + f * .75)
def _t_weave():
    n = 960; yy, xx = np.mgrid[0:n, 0:n].astype(F); k = 2 * np.pi / 12; ck = (np.floor(xx / 6) + np.floor(yy / 6)) % 2; a = np.where(ck > 0, np.abs(np.sin(yy * k)), np.abs(np.sin(xx * k))) ; f = _t('felt')[:n, :n, 0].astype(F) / 255.; a = blur(a, .8)
    return _pack(.42 + a * .16 + (f - .5) * .6, .3 + a * .3 + (f - .5) * .3)
def _t_wood():
    n = 1024; a = tile_noise(n, 21, 6, 8); b = tile_noise(n, 22, 5, 16); idx = (np.arange(n)[:, None], np.arange(n)[None])
    A = cv2.resize(np.tile(a, (1, 1))[:, :n // 8], (n, n), interpolation=cv2.INTER_CUBIC); m = np.linspace(0, 1, n, dtype=F)[None]; A2 = np.roll(A, n // 2, 1); w = np.clip(np.abs(m - .5) * 4 - 1, 0, 1); A = A * (1 - w) + A2 * w
    v = np.sin((A * 9 + b * .6) * 6.283) * .5 + .5; g = tile_noise(n, 23, 6, 32); G_ = cv2.resize(g[:, :n // 16], (n, n), interpolation=cv2.INTER_CUBIC); G2 = np.roll(G_, n // 2, 1); G_ = G_ * (1 - w) + G2 * w
    return _pack(.5 + (v - .5) * .30 + (G_ - .5) * .75, .5 + (v - .5) * .16 + (G_ - .5) * .6)
_TX = {}
def _t(name):
    if name not in _TX: _TX[name] = _cache('tex_' + name, dict(felt=_t_felt, knit=_t_knit, curl=_t_curl, weave=_t_weave, wood=_t_wood)[name])
    return _TX[name]
_SH = {}
def shader(name, ts=1.):
    k = (name, round(ts, 3))
    if k not in _SH:
        m = S(ts); im = to_img(_t(name)); _SH[k] = (im, im.makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear) if ts < .8 else skia.SamplingOptions(skia.FilterMode.kLinear), m)); q = skia.Paint(); q.setShader(_SH[k][1]); _SH[k] = _SH[k] + (q,)      # setShader в skia-python очень медленный, поэтому кисть кэшируется
    return _SH[k][2]

def mat(tex='felt', ts=1., ta=.55, bk=3., hair=1., sheen=.55, spec=0.): return dict(tex=tex, ts=ts, ta=ta, bk=bk, hair=hair, sheen=sheen, spec=spec)
FELT = mat(); FELT2 = mat(ts=.8, ta=.45, bk=2.4, hair=.7); SMOOTH = mat(ts=.7, ta=.30, bk=1.4, hair=.45, sheen=.4); KNIT = mat('knit', 1., .8, 5.5, .8, .5); KNITS = mat('knit', .7, .8, 4.6, .7, .5); CURL = mat('curl', 1., .9, 5.5, 1.6, .5)
CLOTH = mat('weave', 1., .5, 2.4, .25, .35); WOOD = mat('wood', 1., .75, 2.0, 0, .12, .12); THREAD = mat('weave', .6, .5, 2.4, .3, .5); PLAIN = mat('felt', 1., .12, .5, 0, .1)

class Light:
    def __init__(s, key=(-.55, -.62, .62), kc=(1.18, 1.02, .80), sky=(.40, .44, .54), gnd=(.30, .22, .17), rim=(.8, -.35), rc=(.55, .45, .35), points=(), wrap=.30, gain=1., sheen=1.):
        s.key, s.kc, s.sky, s.gnd, s.rim, s.rc, s.points, s.wrap, s.gain, s.sheen = key, kc, sky, gnd, rim, rc, list(points), wrap, gain, sheen
    def cp(s, **k): o = Light(); o.__dict__.update(s.__dict__); o.points = list(s.points); o.__dict__.update(k); return o
DAY = Light(); NIGHT = Light(key=(-.4, -.7, .5), kc=(.20, .26, .42), sky=(.13, .17, .30), gnd=(.07, .07, .12), rim=(-.8, -.5), rc=(.22, .32, .55), sheen=.7)

def hairs(path, dens=1., ln=6., seed=0, step=2.6):
    """короткие ворсинки по контуру"""
    o = skia.Path(); pm = skia.PathMeasure(path, False); r = np.random.default_rng(seed); st = step / max(dens, .05)
    while True:
        L = pm.getLength(); n = int(L / st)
        if n > 0:
            n = min(n, 1400); q = r.random((n, 4)); pp = L * (np.arange(n) + q[:, 0]) / n
            for i in range(n):
                g = pm.getPosTan(float(pp[i]))
                if g is None: continue
                (x, y), (tx, ty) = (g[0].x(), g[0].y()), (g[1].x(), g[1].y()); s = 1 if q[i, 1] > .5 else -1; a = (q[i, 2] - .5) * 2.4; l = ln * (.35 + q[i, 3]); c, sn = math.cos(a), math.sin(a); nx, ny = (-ty * s, tx * s); dx, dy = nx * c - ny * sn, nx * sn + ny * c
                o.moveTo(x - dx, y - dy); o.quadTo(x + dx * l * .6 + tx * l * .2, y + dy * l * .6 + ty * l * .2, x + dx * l + tx * l * .5 * (q[i, 0] - .5), y + dy * l + ty * l * .5 * (q[i, 0] - .5))
        if not pm.nextContour(): break
    return o

class GB:
    def __init__(s, w=W, h=H, ox=0., oy=0.):
        s.w, s.h, s.ox, s.oy = int(w), int(h), ox, oy; z = lambda *k: np.zeros((s.h, s.w) + k, F)
        s.alb = z(3); s.n = z(3); s.n[..., 2] = 1; s.a = z(); s.ao = np.ones((s.h, s.w), F); s.em = None; s.sh = z(); s.sp = z(); s.k = 0; s.bb = [10 ** 6, 10 ** 6, -1, -1]
    def add(s, path, col, R=20., M=None, m=FELT, deco=None, bump=None, ao=.42, aos=9., aod=(3, 7), alpha=1., emis=None, flat=1., soft=.3, tilt=(0, 0), warp=None, hair=None, tint=None, seed=None):
        path = path if isinstance(path, list) else [path]; s.k += 1; seed = s.k if seed is None else seed
        sc = 1.
        if M is not None: path = [skia.Path(q) for q in path]; [q.transform(M) for q in path]; sc = mscale(M)
        R = max(1., R * sc); aos *= sc; aod = (aod[0] * sc, aod[1] * sc)
        b = path[0].getBounds(); b = skia.Rect(b.left(), b.top(), b.right(), b.bottom()); hr = m['hair'] if hair is None else hair; pad = 3 + (int(9 * sc * min(hr, 2)) if hr else 0)
        for q in path[1:]: b.join(q.getBounds())
        x0, y0 = max(0, int(b.left() - s.ox) - pad), max(0, int(b.top() - s.oy) - pad); x1, y1 = min(s.w, int(b.right() - s.ox) + pad + 2), min(s.h, int(b.bottom() - s.oy) + pad + 2)
        if x1 - x0 < 3 or y1 - y0 < 3: return
        w, h = x1 - x0, y1 - y0; ofx, ofy = x0 + s.ox, y0 + s.oy; s.bb = [min(s.bb[0], x0), min(s.bb[1], y0), max(s.bb[2], x1), max(s.bb[3], y1)]
        fl = raster(w, h, lambda c: [c.drawPath(q, paint((1, 1, 1))) for q in path], 1, ofx, ofy)
        core = fl[..., 3]; m8 = core
        if hr:
            m8 = core.copy(); hp = [hairs(q, min(1.5, hr), 6.2 * sc * (.7 + .3 * hr), seed * 7 + i, 2.4 * max(.8, sc)) for i, q in enumerate(path)]
            hh_ = raster(w, h, lambda c: [c.drawPath(q, paint((1, 1, 1), .50, max(.75, 1.0 * sc ** .5))) for q in hp], 1, ofx, ofy)[..., 3]; m8 = np.maximum(core, hh_)
        a = m8.astype(F) * (alpha / 255.); sl = (slice(y0, y1), slice(x0, x1))
        if ao > 0:
            p = int(aos * 2.4) + int(max(abs(aod[0]), abs(aod[1]))) + 2; ax0, ay0 = max(0, x0 - p), max(0, y0 - p); ax1, ay1 = min(s.w, x1 + p), min(s.h, y1 + p); big = np.zeros((ay1 - ay0, ax1 - ax0), F); big[y0 - ay0:y1 - ay0, x0 - ax0:x1 - ax0] = core.astype(F) * (alpha / 255.)
            big = cv2.warpAffine(big, np.float32([[1, 0, aod[0]], [0, 1, aod[1]]]), (big.shape[1], big.shape[0])); s.ao[ay0:ay1, ax0:ax1] *= 1 - ao * np.minimum(1, blur(big, aos) * 1.3)
        d = cv2.distanceTransform((core > 127).astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE); d = blur(np.minimum(d, R * 1.6), max(.8, R * soft))
        gx = cv2.Sobel(d, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(d, cv2.CV_32F, 0, 1, ksize=3); l = np.sqrt(gx * gx + gy * gy) + 1e-4; ti = np.clip(1 - d / R, 0, 1) * flat; k = ti * np.minimum(1, l / 2.) / l; nx = -gx * k + tilt[0]; ny = -gy * k + tilt[1]
        det = np.zeros((h, w, 4), np.uint8); sf = surf(det); c = sf.getCanvas(); c.translate(-ofx, -ofy)
        if M is not None: c.concat(M)
        if warp is None: c.drawPaint(shader(m['tex'], m['ts']))
        else: c.drawColor(skia.Color(128, 90, 128, 255)); warp(c, 1)
        det = det[..., :2].astype(F) / 255.; hgt = det[..., 1]
        if bump is not None:
            bm = np.zeros((h, w, 4), np.uint8); bm[..., :3] = 128; bm[..., 3] = 255; sf = surf(bm); c = sf.getCanvas(); c.translate(-ofx, -ofy)
            if M is not None: c.concat(M)
            bump(c); hgt = hgt + (bm[..., 0].astype(F) / 255. - .5) * 1.4
        hgt = blur(hgt, .7); bk = m['bk'] * .30; nx = nx - cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=3) * bk; ny = ny - cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=3) * bk
        r2 = nx * nx + ny * ny; ov = np.sqrt(np.maximum(r2, 1e-6)); lim = np.minimum(1, .97 / ov); nx, ny = nx * lim, ny * lim; nz = np.sqrt(np.maximum(1 - nx * nx - ny * ny, .02)); a3 = a[..., None]
        if deco is not None or warp is not None or not isinstance(col, (str, tuple)):
            bs = np.zeros((h, w, 4), np.uint8); sf = surf(bs); c = sf.getCanvas(); c.translate(-ofx, -ofy)
            if M is not None: c.concat(M)
            if isinstance(col, (str, tuple)): c.drawColor(sk(col))
            elif col is not None: c.drawPaint(col)
            if warp is not None: warp(c, 0)
            if deco is not None: deco(c)
            cr = bs[..., :3].astype(F) / 255.
        else: cr = np.array(hx(col), F)
        cr = np.clip(cr * (1 + (det[..., 0:1] - .5) * 2 * m['ta']), 0, 1.15)
        s.alb[sl] = s.alb[sl] * (1 - a3) + cr * a3; s.n[sl] = s.n[sl] * (1 - a3) + np.stack([nx, ny, nz], -1) * a3
        s.ao[sl] = s.ao[sl] * (1 - a) + a; s.a[sl] += (1 - s.a[sl]) * a; s.sh[sl] = s.sh[sl] * (1 - a) + m['sheen'] * a; s.sp[sl] = s.sp[sl] * (1 - a) + m['spec'] * a
        if emis is not None or s.em is not None:
            if s.em is None: s.em = np.zeros((s.h, s.w, 3), F)
            e = np.array(hx(emis), F) if emis is not None else np.zeros(3, F); s.em[sl] = s.em[sl] * (1 - a3) + e * a3
    def stitch(s, path, col='#f6e7c8', w=5., dash=(15, 9), M=None, ph=0., raised=.5):
        """строчка ниткой: рисуется поверх формы, с тенью и бликом"""
        path = path if isinstance(path, list) else [path]
        if M is not None: path = [skia.Path(q) for q in path]; [q.transform(M) for q in path]; k = mscale(M); w *= k; dash = tuple(d * k for d in dash)
        def dr(c, cc, a, ww, dx=0, dy=0):
            p = paint(cc, a, ww); 
            if dash[0]: p.setPathEffect(skia.DashPathEffect.Make(list(dash), ph))
            c.save(); c.translate(dx, dy); [c.drawPath(q, p) for q in path]; c.restore()
        b = path[0].getBounds(); b = skia.Rect(b.left(), b.top(), b.right(), b.bottom()); [b.join(q.getBounds()) for q in path[1:]]; pd = int(w * 2 + 6)
        x0, y0 = max(0, int(b.left() - s.ox) - pd), max(0, int(b.top() - s.oy) - pd); x1, y1 = min(s.w, int(b.right() - s.ox) + pd), min(s.h, int(b.bottom() - s.oy) + pd)
        if x1 - x0 < 3 or y1 - y0 < 3: return
        sl = (slice(y0, y1), slice(x0, x1)); wd, hd = x1 - x0, y1 - y0; ofx, ofy = x0 + s.ox, y0 + s.oy
        sh = blur(raster(wd, hd, lambda c: dr(c, (1, 1, 1), 1, w * 1.5, w * .25, w * .55), 1, ofx, ofy)[..., 3].astype(F) / 255., w * .4); s.ao[sl] *= 1 - .5 * sh
        th = raster(wd, hd, lambda c: dr(c, (1, 1, 1), 1, w), 1, ofx, ofy)[..., 3].astype(F) / 255. * np.minimum(1, s.a[sl] * 1.2); t3 = th[..., None]
        g = blur(th, w * .22); nx = -cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) * raised; ny = -cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) * raised; q = np.minimum(1, .95 / np.sqrt(nx * nx + ny * ny + 1e-6)); nx, ny = nx * q, ny * q
        s.alb[sl] = s.alb[sl] * (1 - t3) + np.array(hx(col), F) * t3; s.n[sl] = s.n[sl] * (1 - t3) + np.stack([nx, ny, np.sqrt(np.maximum(1 - nx * nx - ny * ny, .05))], -1) * t3; s.ao[sl] = s.ao[sl] * (1 - th) + th
    def shade(s, L, bbox=True):
        """-> (premul RGBA uint8, x, y)"""
        if s.bb[2] < 0: return None
        x0, y0, x1, y1 = s.bb if bbox else (0, 0, s.w, s.h); sl = (slice(y0, y1), slice(x0, x1)); A = s.a[sl]; n = s.n[sl]; nx, ny, nz = n[..., 0], n[..., 1], n[..., 2]; ao = s.ao[sl]; al = s.alb[sl]; al = al * al
        kk = np.array(L.key, F); kk /= np.linalg.norm(kk); kd = np.clip((nx * kk[0] + ny * kk[1] + nz * kk[2] + L.wrap) / (1 + L.wrap), 0, 1); hemi = np.clip(.5 - .5 * ny, 0, 1); aok = .30 + .70 * ao
        lit = np.empty(al.shape, F); fr = np.clip(1.0 - nz, 0, 1); she = fr ** 1.6 * s.sh[sl] * L.sheen * (.35 + .65 * ao); rl = math.hypot(*L.rim) or 1; rm = fr ** 1.8 * np.clip((nx * L.rim[0] + ny * L.rim[1]) / rl + .15, 0, 1) * (.4 + .6 * ao)
        for i in range(3): lit[..., i] = (L.gnd[i] + (L.sky[i] - L.gnd[i]) * hemi) * ao + L.kc[i] * kd * aok
        c = al * lit
        for i in range(3): c[..., i] += she * (np.sqrt(al[..., i]) * .55 + .08) * (L.sky[i] * .7 + L.kc[i] * .45 * (.3 + kd)) + rm * L.rc[i] * (.2 + .8 * np.sqrt(al[..., i]))
        if L.points:
            hh, ww = A.shape; yy, xx = np.mgrid[0:hh, 0:ww].astype(F); xx += s.ox + x0; yy += s.oy + y0
            for (px, py, pz, pc, pr) in L.points:
                dx, dy = px - xx, py - yy; d2 = dx * dx + dy * dy + pz * pz; di = np.sqrt(d2); nd = np.clip((nx * dx + ny * dy + nz * pz) / di * .8 + .2, 0, 1); at = nd * (pr * pr) / (d2 + pr * pr * .5) * aok
                for i in range(3): c[..., i] += pc[i] * at * (al[..., i] + she * .25)
        if s.sp[sl].any():
            hv = kk + np.array((0, 0, 1), F); hv /= np.linalg.norm(hv); q = np.clip(nx * hv[0] + ny * hv[1] + nz * hv[2], 0, 1) ** 22 * s.sp[sl]
            for i in range(3): c[..., i] += q * L.kc[i]
        c *= L.gain
        if s.em is not None: c += s.em[sl] ** 2
        c = np.sqrt(np.clip(c, 0, 1.8)); c = np.where(c > .84, .84 + (c - .84) * .42, c); o = np.empty(A.shape + (4,), np.uint8); A = np.clip(A, 0, 1); o[..., :3] = np.clip(c * A[..., None] * 255 + .5, 0, 255); o[..., 3] = np.clip(A * 255 + .5, 0, 255); o[..., :3] = np.minimum(o[..., :3], o[..., 3:]); return o, x0 + s.ox, y0 + s.oy

# ------------------------------------------------------------ камера и кадр
class Cam:
    def __init__(s, cx=540., cy=960., z=1., rot=0.): s.cx, s.cy, s.z, s.rot = cx, cy, z, rot
    def M(s, d=1.):
        """d — глубина: 1 = плоскость героя, <1 дальше, >1 ближе"""
        z = 1 + (s.z - 1) * d if s.z >= 1 else s.z ** d; m = T(W / 2, H / 2)
        if s.rot: m = mul(m, Ro(s.rot * min(1, d)))
        return mul(m, S(z), T(-(540 + (s.cx - 540) * d), -(960 + (s.cy - 960) * d)))
PLUS = skia.BlendMode.kPlus; MULT = skia.BlendMode.kMultiply; CUB = skia.SamplingOptions(skia.CubicResampler.Mitchell()); LIN = skia.SamplingOptions(skia.FilterMode.kLinear)
@functools.lru_cache(None)
def soft_sprite(n=128, p=2.2):
    y, x = np.mgrid[0:n, 0:n].astype(F); d = np.sqrt((x - n / 2 + .5) ** 2 + (y - n / 2 + .5) ** 2) / (n / 2); a = np.exp(-(d * p) ** 2) - math.exp(-p * p); a = np.clip(a / (1 - math.exp(-p * p)), 0, 1); return a
@functools.lru_cache(None)
def dot_img(col, kind='soft'):
    a = soft_sprite()
    if kind == 'bokeh': y, x = np.mgrid[0:128, 0:128].astype(F); d = np.sqrt((x - 63.5) ** 2 + (y - 63.5) ** 2) / 64; a = np.clip((.9 - d) / .10, 0, 1) * (.75 + .25 * np.clip(d, 0, 1) ** 3)
    return to_img((np.dstack([a * c for c in hx(col)] + [a]) * 255).astype(np.uint8))

class Frame:
    def __init__(s, bg=(0, 0, 0)):
        s.fr = np.zeros((H, W, 4), np.uint8); s.fr[..., :3] = [int(c * 255) for c in hx(bg)]; s.fr[..., 3] = 255; s._s = surf(s.fr); s.cv = s._s.getCanvas()
    def plate(s, pl, M, a=1.):
        im, x, y, k = pl; c = s.cv; c.save(); c.concat(M); p = skia.Paint(); p.setAlphaf(clamp01(a)); c.drawImageRect(im, skia.Rect.MakeWH(im.width(), im.height()), skia.Rect.MakeXYWH(x, y, im.width() / k, im.height() / k), LIN, p); c.restore()
    def put(s, sh, shadow=None, a=1., blur_=0., mulc=None):
        """sh — результат GB.shade; shadow=(dx,dy,размытие,сила[,цвет])"""
        if sh is None: return
        o, x, y = sh; x, y = int(round(x)), int(round(y))
        if shadow: s.shadow(o[..., 3], x, y, *shadow)
        if blur_ > .3:
            p = int(blur_ * 3) + 2; o = cv2.copyMakeBorder(o, p, p, p, p, cv2.BORDER_CONSTANT); o = np.clip(blur(o.astype(F), blur_) + .5, 0, 255).astype(np.uint8); x -= p; y -= p
        q = skia.Paint(); q.setAlphaf(clamp01(a)); s.cv.drawImage(to_img(o), x, y, skia.SamplingOptions(), q)
    def shadow(s, A, x, y, dx, dy, bl, k, col=(.13, .05, .10)):
        q = 4; h, w = A.shape; p = int(bl * 2.6) + 4; big = cv2.copyMakeBorder(A, p, p, p, p, cv2.BORDER_CONSTANT); sm_ = cv2.resize(big, (max(2, big.shape[1] // q), max(2, big.shape[0] // q)), interpolation=cv2.INTER_AREA).astype(F) / 255.; sm_ = cv2.GaussianBlur(sm_, (0, 0), max(.5, bl / q)) * k
        im = to_img((np.dstack([sm_ * c for c in col] + [sm_]) * 255).astype(np.uint8)); s.cv.drawImageRect(im, skia.Rect.MakeWH(im.width(), im.height()), skia.Rect.MakeXYWH(x - p + dx, y - p + dy, big.shape[1], big.shape[0]), LIN, skia.Paint())
    def blob(s, x, y, rx, ry, k, col=(.12, .05, .09), rot=0):
        """мягкая тень-касание на полу"""
        im = dot_img(col); s.cv.save(); s.cv.translate(x, y); s.cv.rotate(rot); p = skia.Paint(); p.setAlphaf(clamp01(k)); s.cv.drawImageRect(im, skia.Rect.MakeWH(128, 128), skia.Rect(-rx, -ry, rx, ry), LIN, p); s.cv.restore()
    def glow(s, x, y, rx, ry, col, a, kind='soft', rot=0):
        im = dot_img(col, kind); p = skia.Paint(); p.setBlendMode(PLUS); p.setAlphaf(clamp01(a)); s.cv.save(); s.cv.translate(x, y); s.cv.rotate(rot); s.cv.drawImageRect(im, skia.Rect.MakeWH(128, 128), skia.Rect(-rx, -ry, rx, ry), LIN, p); s.cv.restore()
    def finish(s, bloom=.34, thr=.72, grade=None, vig=.5, sat=1.05, seed=0, gobo=0., t=0., expo=1., shake=(0, 0), lightmul=None):
        fr = s.fr
        if shake != (0, 0): fr = cv2.warpAffine(fr, np.float32([[1.03, 0, -.015 * W + shake[0]], [0, 1.03, -.015 * H + shake[1]]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        x = fr[..., :3].astype(F) * (1 / 255.)
        if expo != 1: x *= expo
        if lightmul is not None: x *= cv2.resize(lightmul.astype(F), (W, H), interpolation=cv2.INTER_LINEAR) if lightmul.ndim == 3 else cv2.resize(lightmul.astype(F), (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
        if gobo:      # тени листвы за окном медленно плывут по кадру
            tn = tile_noise(512, 31, 3, 4); yy, xx = np.mgrid[0:120, 0:68].astype(F); n = cv2.remap(tn, xx * 2.1 + t * 7 + 6 * math.sin(t * .7), yy * 2.1 + 5 * math.sin(t * .9), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); n = np.clip((n - .36) * 3.2, 0, 1); n = blur(n, 1.2); x *= cv2.resize(1 - gobo * (1 - n), (W, H), interpolation=cv2.INTER_CUBIC)[..., None]
        sw, sh = 270, 480; small = cv2.resize(x, (sw, sh), interpolation=cv2.INTER_AREA); br = np.clip(small - thr, 0, 1.2) / (1 - thr) * np.maximum(small, .2)
        if bloom: g = (cv2.GaussianBlur(br, (0, 0), 3.) * .5 + cv2.GaussianBlur(br, (0, 0), 11) * .5 + cv2.GaussianBlur(br, (0, 0), 34) * .45) * bloom; x = x + cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR) * (1 - np.clip(x, 0, 1) * .8)
        lum = (x[..., 0] * .3 + x[..., 1] * .59 + x[..., 2] * .11)[..., None]
        x = x + (x - .5) * .16 * np.clip(1 - np.abs(x - .5) * 1.6, 0, 1) - .012
        if grade: a, b = np.array(grade[0], F), np.array(grade[1], F); x = x * (1 + (b - 1) * np.clip(lum, 0, 1)) + a * (1 - np.clip(lum * 1.6, 0, 1))
        if sat != 1: x = lum + (x - lum) * sat
        x = np.where(x > .82, .82 + .20 * (1 - np.exp(-(x - .82) / .20)), x)
        if vig: x = x * (1 - vig * (1 - _vig()))[..., None]
        return dither(x, seed, 2.2)
@functools.lru_cache(None)
def _vig():
    yy, xx = np.mgrid[0:H, 0:W].astype(F); d = ((xx / W - .5) * 1.5) ** 2 + ((yy / H - .48) * 1.45) ** 2; return np.clip(1.12 - d * .85, .25, 1).astype(F)
