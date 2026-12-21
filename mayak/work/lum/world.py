# -*- coding: utf-8 -*-
"""lum.world — процедурная живопись: небо, облака, звёзды, скалы, маяк, домик, деревья, трава, цветы, вода."""
from .base import *
from .gb import GB, Light
from .things import T, cat_m, P

def lin(a, lo, hi): return np.clip((a - lo) / (hi - lo), 0, 1)
def sst(a, lo, hi): x = lin(a, lo, hi); return x * x * (3 - 2 * x)
def ramp(x, stops):
    xs = [s[0] for s in stops]; cs = np.array([hx(s[1]) for s in stops], F); return np.stack([np.interp(x, xs, cs[:, i]) for i in range(3)], -1).astype(F)

# ---------------------------------------------------------------- время суток
TOD = {
 'day':  dict(sky=[(0, '#2f7fb8'), (.35, '#6cb4d3'), (.7, '#bfe3df'), (1, '#fbeecb')], cl=('#8fb2cc', '#e9eef0', '#fffaf0'), cir='#ffffff', sun=(.72, .42), sg=('#fff3cf', .55, .5), stars=0,
              L=Light(key=(.45, -.65, .6), kc=(1.25, 1.12, .9), sky=(.42, .52, .62), gnd=(.3, .28, .22), rim=(.8, -.5), rc=(.9, .8, .6)), haze='#cfe6e4'),
 'gold': dict(sky=[(0, '#3a6ea5'), (.3, '#86a9bd'), (.58, '#f0c795'), (.8, '#ffb36b'), (1, '#ff9a5c')], cl=('#9b6b86', '#f5a873', '#fff0c4'), cir='#ffdcb0', sun=(.30, .86), sg=('#ffe7a8', 1.0, .42), stars=0,
              L=Light(key=(-.75, -.35, .5), kc=(1.45, 1.05, .62), sky=(.34, .38, .52), gnd=(.36, .24, .18), rim=(-.9, -.3), rc=(1.3, .85, .4)), haze='#ffc68c'),
 'dusk': dict(sky=[(0, '#141c4a'), (.3, '#3c3576'), (.55, '#8d4a86'), (.75, '#e0697a'), (.9, '#ff9a6a'), (1, '#ffc98a')], cl=('#3f2f63', '#b04f7c', '#ffa984'), cir='#ff8f8a', sun=(.30, 1.02), sg=('#ffb877', .8, .4), stars=.35,
              L=Light(key=(-.7, -.25, .5), kc=(.75, .42, .42), sky=(.26, .24, .48), gnd=(.2, .13, .2), rim=(-.9, -.2), rc=(1.3, .62, .5)), haze='#d8748a'),
 'twi':  dict(sky=[(0, '#0a1238'), (.35, '#172a62'), (.62, '#2f4f86'), (.82, '#5c7fa0'), (1, '#a9b7a8')], cl=('#1c2c5c', '#3f5a8c', '#8fa9bd'), cir='#7f97b8', sun=(.3, 1.05), sg=('#d9c9a4', .4, .35), stars=.75,
              L=Light(key=(-.4, -.7, .5), kc=(.26, .34, .55), sky=(.15, .22, .42), gnd=(.07, .1, .14), rim=(-.8, -.5), rc=(.45, .62, .95)), haze='#43618a'),
 'night': dict(sky=[(0, '#040819'), (.35, '#0a1638'), (.7, '#15305c'), (.92, '#28517c'), (1, '#3a6a8a')], cl=('#0b1734', '#1b3258', '#3d5d86'), cir='#2c4a78', sun=(.8, .2), sg=('#9fc0e8', .0, .3), stars=1.,
              L=Light(key=(.3, -.75, .5), kc=(.16, .24, .44), sky=(.09, .15, .32), gnd=(.04, .06, .1), rim=(.8, -.5), rc=(.35, .55, .95)), haze='#1d3d66'),
 'lilac': dict(sky=[(0, '#0f1646'), (.28, '#2c2f74'), (.52, '#6a4b95'), (.74, '#c56f9d'), (.9, '#f7a08c'), (1, '#ffd19a')], cl=('#46407f', '#a666a0', '#ffb79c'), cir='#e79ab8', sun=(.62, 1.0), sg=('#ffcf95', .85, .42), stars=.8,
              L=Light(key=(.5, -.4, .5), kc=(.62, .42, .46), sky=(.28, .27, .52), gnd=(.18, .14, .22), rim=(.9, -.3), rc=(1.2, .7, .6)), haze='#b57aa6'),
 'morn': dict(sky=[(0, '#4b8fc4'), (.35, '#8fc3dc'), (.65, '#f2d9d0'), (.85, '#ffd3a8'), (1, '#ffe3b0')], cl=('#9aa6cc', '#ffd2c2', '#fffaf0'), cir='#fff0e8', sun=(.75, .8), sg=('#fff0c0', .9, .42), stars=0,
              L=Light(key=(.65, -.5, .55), kc=(1.3, 1.1, .85), sky=(.42, .47, .6), gnd=(.32, .27, .24), rim=(.9, -.4), rc=(1.2, .95, .6)), haze='#ffe0cc'),
}

# ---------------------------------------------------------------- небо
def cumulus(w, h, clusters, sun, cols, seed=0, detail=1.0):
    """облака как плотность: купола-кластеры + фрактальный шум, свет — марш к солнцу. clusters: [(cx, base_y, width, height)] -> rgb, alpha"""
    yy, xx = np.mgrid[0:h, 0:w].astype(F); wx, wy = (fbm(w, h, 180, 4, seed + 1) - .5) * 90, (fbm(w, h, 180, 4, seed + 2) - .5) * 70
    puff = np.abs(fbm(w, h, 150, 6, seed + 3, 1.15, .95, gain=.56) * 2 - 1); puff = 1 - np.minimum(puff * 2.6, 1); n = fbm(w, h, 210, 6, seed + 4, 1.25, .9, gain=.55); sh = np.zeros((h, w), F) - 1; vert = np.zeros((h, w), F)
    for (cx, by, cw, ch) in clusters:
        X, Y = (xx + wx - cx) / (cw * .5), (by - (yy + wy * .6)) / ch; bn = np.interp(xx[0] / 130 + cx, np.arange(0, 400), np.random.default_rng(seed + int(cx)).random(400)).astype(F)[None]; dome = np.sqrt(np.clip(1 - np.abs(X) ** 2.1, 0, 1)) * (.55 + .55 * blur(np.repeat(bn, 3, 0), 20)[1:2])
        d = np.where(Y > 0, (dome - Y) * 1.25, dome * .8 + Y * 5.5); d = np.where(np.abs(X) < 1, d, -1); sh = np.maximum(sh, d); vert = np.maximum(vert, np.clip(Y, 0, 1.2) * np.exp(-(X * .9) ** 4))
    D = np.clip(sh * 1.35 + (n - .5) * 1.7 * detail + (puff - .55) * .42 * detail - .06, 0, 1); D = np.where(sh < -.9, 0, D); D = blur(D, 1.0); dn = sst(D, .02, .55)
    small = cv2.resize(D, (w // 2, h // 2), interpolation=cv2.INTER_AREA); sx, sy = sun[0] * w, sun[1] * h; acc = np.zeros_like(small); y2, x2 = np.mgrid[0:h // 2, 0:w // 2].astype(F); dx, dy = sx / 2 - x2, min(sy, h * .3 if sun[1] < .7 else sy) / 2 - y2; l = np.sqrt(dx * dx + dy * dy) + 1; dx, dy = dx / l, dy / l - .55; st = 3.2
    for i in range(1, 15): acc += cv2.remap(small, x2 + dx * st * i, y2 + dy * st * i, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * (1.15 - i * .05)
    T_ = cv2.resize(np.exp(-acc * .30), (w, h), interpolation=cv2.INTER_CUBIC); d = d_true(xx, yy, sx, sy); near = np.exp(-d / (w * .30)); edge = np.exp(-D * 5.0)
    lit = np.clip(T_ * .95 + vert * .20 + edge * near * .8 + (puff - .5) * .26 - .03, 0, 1); rgb = ramp(lit, [(0, cols[0]), (.30, mixc(cols[0], cols[1], .6)), (.55, cols[1]), (.92, cols[2])]); return rgb, dn

def stars_layer(w, h, seed=1, dens=1.0, milky=1.0, hzfade=.9):
    rng = np.random.default_rng(seed); o = np.zeros((h, w, 3), F); yy, xx = np.mgrid[0:h, 0:w].astype(F)
    d = (xx * .42 + yy * .9 - w * .36 - (xx - w * .5) ** 2 / w * .12) / (h * .20); band = np.exp(-d * d)
    n = fbm(w, h, 300, 6, seed + 1); n2 = fbm(w, h, 120, 5, seed + 2, ridged=True); dust = sst(n2, .55, .85) * np.exp(-(d * 1.7) ** 2)
    m = band * (.25 + 1.1 * sst(n, .38, .75)) * (1 - .75 * dust) * milky
    o += m[..., None] * (np.array(hx('#6f7fc9'), F) * .30 + sst(n, .55, .8)[..., None] * np.array(hx('#d9a3c4'), F) * .28); o += (band * milky * .10)[..., None] * np.array(hx('#7fd0d8'), F)
    N = int(w * h / 900 * dens); x = rng.random(N) * (w - 4) + 2; y = rng.random(N) * (h * hzfade); keep = rng.random(N) < .35 + .65 * band[y.astype(int), x.astype(int)]; x, y = x[keep], y[keep]
    b = rng.random(len(x)) ** 5 * .95 + .08; cs = np.array([hx('#ffffff'), hx('#cfe0ff'), hx('#ffe9c8'), hx('#ffd0c0')], F)[rng.choice(4, len(x), p=[.5, .3, .15, .05])]
    big = np.zeros((h, w, 3), F)
    for xi, yi, bi, ci in zip(x.astype(int), y.astype(int), b, cs):
        o[yi, xi] += ci * bi * 1.2
        if bi > .45: big[yi - 1:yi + 2, xi - 1:xi + 2] += ci * bi * .9
    o = o + blur(big, 1.0) * 1.2 + blur(big, 5) * 2.6
    return o * (1 - sst(yy, h * .55, h * hzfade))[..., None]

def sky(w, h, tod, seed=0, clusters=(), cirrus=.6, milky=1.0, sun_disc=True, extra=None):
    """небо над горизонтом, float rgb h×w"""
    P_ = TOD[tod]; g = grad(h, P_['sky']); o = np.repeat(g[:, None], w, 1); yy, xx = np.mgrid[0:h, 0:w].astype(F)
    warp = (fbm(w, h, 420, 4, seed + 11, 2.2, .7) - .5) * h * .10; yi = np.clip(yy + warp, 0, h - 1); o = cv2.remap(o, xx, yi, cv2.INTER_LINEAR)
    sc, sa, sr = P_['sg']; sx, sy = P_['sun'][0] * w, P_['sun'][1] * h; d = np.sqrt((xx - sx) ** 2 + ((yy - sy) * 1.25) ** 2)
    gl = np.exp(-d / (sr * h)) * sa; o = o + (np.array(hx(sc), F) - o) * np.clip(gl, 0, 1)[..., None]
    if P_['stars']: o = 1 - (1 - np.clip(o, 0, 1)) * (1 - np.clip(stars_layer(w, h, seed + 21, 1.0, milky * P_['stars']) * P_['stars'], 0, 1))
    if cirrus:
        wv = (fbm(w, h, 360, 4, seed + 31) - .5) * 120; n = fbm(w, h, 300, 6, seed + 32, 4.2, .55); n = cv2.remap(n, xx, np.clip(yy + wv, 0, h - 1), cv2.INTER_LINEAR); n3 = fbm(w, h, 700, 3, seed + 33, 1.6, 1.)
        a = sst(n, .47, .78) * sst(n3, .35, .65) * cirrus * np.clip(yy / (h * .2), .25, 1); c = np.array(hx(P_['cir']), F) * (.72 + .4 * np.exp(-d / (h * .9)))[..., None]; o = o + (c - o) * (a * .75)[..., None]
    if sun_disc and tod in ('gold', 'morn', 'day'):
        r = h * .034; o = o + (np.array(hx('#fffbe8'), F) - o) * np.clip((r - d_true(xx, yy, sx, sy)) / 2 + .5, 0, 1)[..., None]
    if clusters:
        rgb, a = cumulus(w, h, clusters, P_['sun'], P_['cl'], seed + 41); hz = sst(yy, h * .35, h * 1.05)[..., None] * .55; rgb = rgb * (1 - hz) + np.array(hx(P_['haze']), F) * hz; o = o + (rgb - o) * (a * .96)[..., None]
    return np.clip(o, 0, 1)
def d_true(xx, yy, x, y): return np.sqrt((xx - x) ** 2 + (yy - y) ** 2)

# ---------------------------------------------------------------- рельеф
def ridge(w, h, y0, amp, cell, seed, top, bot, fall, det=4, rough=.0):
    """дальняя гряда: rgba. y0 — средняя линия, fall — высота ухода в дымку"""
    rng = np.random.default_rng(seed); n = fbm(w, 8, cell, det, seed)[4]; n = (n - n.min()) / (np.ptp(n) + 1e-6); line = y0 - (n - .5) * 2 * amp
    if rough: line = line - fbm(w, 8, 14, 3, seed + 1)[4] * rough
    yy = np.arange(h, dtype=F)[:, None]; a = np.clip(yy - line[None] + .5, 0, 1); k = np.clip((yy - line[None]) / fall, 0, 1)
    tx = (fbm(w, h, 90, 5, seed + 2, 1.6, .8) - .5) * .16
    rgb = np.array(hx(top), F) * (1 - k[..., None]) + np.array(hx(bot), F) * k[..., None]; rgb = np.clip(rgb * (1 + tx[..., None]), 0, 1); return np.dstack([rgb, a]).astype(F), line

def rockfield(w, h, L, seed=0, cell=46, c0='#8d8078', c1='#5d5560', stretch=1.7, moss=None):
    """живописная скала гранями: цвет h×w×3 под светом L"""
    rng = np.random.default_rng(seed); gx = np.zeros((h, w), F); gy = np.zeros((h, w), F); tone = np.zeros((h, w), F)
    for lv, (cs, wt) in enumerate(((cell * 2.2, .75), (cell, .55), (cell * .45, .3))):
        hh = int(h / stretch) + 1; n = max(4, int(w * hh / cs ** 2)); sd = np.ones((hh, w), np.uint8); xs, ys = rng.integers(0, w, n), rng.integers(0, hh, n); sd[ys, xs] = 0
        _, lab = cv2.distanceTransformWithLabels(sd, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); mx = lab.max() + 1
        a = rng.random(mx) * 2 * np.pi; r = rng.random(mx) ** .7; X, Y, Tn = (np.cos(a) * r).astype(F)[lab], (np.sin(a) * r).astype(F)[lab], rng.random(mx).astype(F)[lab]
        f = lambda z: cv2.resize(z, (w, h), interpolation=cv2.INTER_LINEAR); gx += f(X) * wt; gy += f(Y) * wt; tone += (f(Tn) - .5) * wt * .35
    wx, wy = (fbm(w, h, 60, 4, seed + 5) - .5) * 46, (fbm(w, h, 60, 4, seed + 6) - .5) * 46; yy, xx = np.mgrid[0:h, 0:w].astype(F)
    rm = lambda z: cv2.remap(z, xx + wx, yy + wy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); gx, gy, tone = blur(rm(gx), 1.3), blur(rm(gy), 1.3), rm(tone)
    fn = fbm(w, h, 24, 4, seed + 7); gx += cv2.Sobel(fn, cv2.CV_32F, 1, 0) * 1.2; gy += cv2.Sobel(fn, cv2.CV_32F, 0, 1) * 1.2
    nz = 1 / np.sqrt(1 + gx * gx + gy * gy); nx, ny = gx * nz, gy * nz; al = ramp(np.clip(.5 + tone + (fbm(w, h, 200, 4, seed + 8) - .5) * .6, 0, 1), [(0, c1), (1, c0)])
    if moss: mm = sst(-ny + (fbm(w, h, 70, 5, seed + 9) - .5) * 1.7, .5, .95)[..., None]; al = al * (1 - mm * .5) + np.array(hx(moss), F) * mm * .5
    return lit_flat(al, nx, ny, nz, L)

def lit_flat(al, nx, ny, nz, L, ao=1.0):
    k = np.array(L.key, F); k = k / np.linalg.norm(k); kd = np.clip((nx * k[0] + ny * k[1] + nz * k[2] + .12) / 1.12, 0, 1); he = np.clip(.5 - .5 * ny, 0, 1); al = al * al
    o = np.stack([al[..., i] * ((L.gnd[i] + (L.sky[i] - L.gnd[i]) * he) + L.kc[i] * kd) * ao for i in range(3)], -1); return np.sqrt(np.clip(o, 0, 1.2)).clip(0, 1)

def mask_poly(w, h, pts, rough=0, seed=0, soft=.0):
    p = curve(pts, True, .55); m = raster(w, h, lambda c: c.drawPath(p, paint((1, 1, 1))))[..., 3].astype(F) / 255
    if rough:
        yy, xx = np.mgrid[0:h, 0:w].astype(F); m = cv2.remap(m, xx + (fbm(w, h, 50, 5, seed) - .5) * rough * 2.4, yy + (fbm(w, h, 50, 5, seed + 1) - .5) * rough * 2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return blur(m, soft) if soft else m

def over(dst, src, a=None):
    """float: dst rgb, src rgba"""
    k = src[..., 3:] if a is None else src[..., 3:] * a; return dst * (1 - k) + src[..., :3] * k

# ---------------------------------------------------------------- трава, цветы, деревья (skia-мазки по float-слою)
def layer(w, h): arr = np.zeros((h, w, 4), np.uint8); s = surf(arr); return arr, s.getCanvas(), s
def unpre(arr): a = arr[..., 3:].astype(F) / 255; return np.dstack([np.where(a > 0, arr[..., :3] / 255. / np.maximum(a, 1e-3), 0), a]).astype(F).clip(0, 1)

def grass(cv, x0, x1, yf, n, hgt, cols, seed=0, wind=.25, tip=None, wd=3.2, ydep=0., flex=None):
    """пучки травинок вдоль линии yf(x); cols — [тёмный..светлый]; flex — канва карты гибкости"""
    rng = np.random.default_rng(seed); order = np.sort(rng.random(n)); 
    for k in range(n):
        d = order[k]; x = x0 + rng.random() * (x1 - x0); y = yf(x) + d * ydep; hh = hgt * (.55 + .75 * rng.random()) * (1 + .5 * d if ydep else 1); b = (rng.random() - .5 + wind) * hh * .9; w = wd * (.6 + .8 * rng.random()) * (1 + .4 * d if ydep else 1)
        p = skia.Path(); p.moveTo(x - w / 2, y + 4); p.quadTo(x + b * .15 - w * .4, y - hh * .55, x + b, y - hh); p.quadTo(x + b * .22 + w * .5, y - hh * .5, x + w / 2, y + 4); p.close()
        c = rng.random(); ca = mixc(cols[0], cols[1], min(1, c * 2)) if c < .5 or len(cols) < 3 else mixc(cols[1], cols[2], c * 2 - 1); tp = tip or shadec(ca, 1.25)
        q = skia.Paint(AntiAlias=True); q.setShader(skia.GradientShader.MakeLinear([skia.Point(x, y), skia.Point(x + b, y - hh)], [sk(shadec(ca, .55)), sk(mixc(ca, tp, .75))])); cv.drawPath(p, q)
        if flex is not None:
            q = skia.Paint(AntiAlias=True); q.setShader(skia.GradientShader.MakeLinear([skia.Point(x, y), skia.Point(x + b, y - hh)], [skia.Color(0, 0, 0, 255), skia.Color(255, 255, 255, 255)])); flex.drawPath(p, q)

def flowers(cv, x0, x1, yf, n, s, cols, seed=0, ydep=0., flex=None, stem='#3c5d3a', hgt=40, dim=1.):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x = x0 + rng.random() * (x1 - x0); d = rng.random(); y = yf(x) + d * ydep; hh = hgt * (.6 + .7 * rng.random()); b = (rng.random() - .4) * hh * .4; r = s * (.6 + .6 * rng.random()); c = shadec(cols[int(rng.integers(len(cols)))], dim); kind = rng.integers(3)
        p = skia.Path(); p.moveTo(x, y); p.quadTo(x + b * .2, y - hh * .6, x + b, y - hh); cv.drawPath(p, paint(shadec(stem, dim), 1, max(1.2, s * .16)))
        fx_, fy_ = x + b, y - hh
        if kind == 0:
            for a in range(6): an = a * math.pi / 3 + rng.random() * .3; cv.drawPath(oval(fx_ + math.cos(an) * r * .55, fy_ + math.sin(an) * r * .42, r * .42, r * .3, math.degrees(an)), paint(shadec(c, .82 + .3 * rng.random())))
            cv.drawPath(oval(fx_, fy_, r * .28, r * .22), paint(shadec('#f7c948', dim)))
        elif kind == 1:     # колокольчик/мак
            cv.drawPath(curve([(fx_ - r * .6, fy_), (fx_ - r * .45, fy_ - r * .8), (fx_, fy_ - r * .55), (fx_ + r * .45, fy_ - r * .85), (fx_ + r * .6, fy_), (fx_, fy_ + r * .35)], True, .6), paint(c)); cv.drawPath(oval(fx_, fy_ - r * .1, r * .3, r * .22), paint(shadec(c, .7)))
        else:               # лаванда
            for j in range(6): cv.drawPath(oval(fx_ + (j % 2 - .5) * r * .4 - b * .05 * j, fy_ + j * r * .36, r * .26, r * .22), paint(shadec(c, .8 + .07 * j)))
        if flex is not None: flex.drawPath(oval(fx_, fy_, r * 1.1, r * 1.1), paint((1, 1, 1))); flex.drawPath(p, paint((.5, .5, .5), 1, 3))

def tree(cv, x, y, s, L, seed=0, cols=('#1f4a35', '#3f7a3f', '#9dbb58'), trunk='#4d3627', lean=0., flex=None, dens=1.0, dabs=1.):
    """дерево мазками листвы; s — высота; свет L определяет, где листва светлее"""
    rng = np.random.default_rng(seed); k = L.key; kx, ky = k[0], k[1]; kl = math.hypot(kx, ky) or 1; kx, ky = kx / kl, ky / kl
    lum = lambda c, m: tuple(math.sqrt(min(1, (c[i] ** 2) * (L.sky[i] * .55 + L.gnd[i] * .25 + L.kc[i] * m))) for i in range(3))
    tx, ty = x + lean * s, y - s * .55; tr = hx(trunk)
    for pts, w0, w1 in ([(x, y), (x + lean * s * .3 - s * .01, y - s * .28), (tx, ty)], s * .075, s * .035), ([(x + lean * s * .4, y - s * .33), (x + s * .1, y - s * .48), (x + s * .2, y - s * .62)], s * .03, s * .012), ([(x + lean * s * .3, y - s * .3), (x - s * .1, y - s * .45), (x - s * .19, y - s * .55)], s * .028, s * .012):
        for q in ribbon(pts, w0, w1): cv.drawPath(q, paint(lum(tr, .25)))
        cv.drawPath(curve([(p_[0] + kx * w0 * .22, p_[1]) for p_ in pts], False), paint(lum(tr, .95), .7, w0 * .22))
    cl = []
    for i in range(int(15 * dens)):
        a = rng.random() * 2 * math.pi; r = rng.random() ** .6; cl.append((tx + math.cos(a) * r * s * .30, y - s * .68 + math.sin(a) * r * s * .21, s * (.10 + .08 * rng.random()), rng.random()))
    cl.sort(key=lambda q: -q[1] * .3 + q[3] * s * .2 + (q[0] * kx + q[1] * ky) * .5)
    for (cx, cy, r, z) in cl:
        cv.drawPath(oval(cx, cy, r * .95, r * .8), paint(lum(hx(cols[0]), .08), .9))
        if flex is not None: flex.drawPath(oval(cx, cy, r * 1.25, r * 1.1), paint((.55, .55, .55), .9, blur_=r * .2))
        n = int(150 * dabs)
        for j in range(n):
            a = rng.random() * 2 * math.pi; q = math.sqrt(rng.random()); dx, dy = math.cos(a) * q * 1.12, math.sin(a) * q * .98; nd = (dx * kx + dy * ky) * .62 + math.sqrt(max(0, 1 - q * q)) * .28 + .12 + (rng.random() - .5) * .3
            m = max(0, min(1, nd)); c = mixc(cols[0], cols[1], m * 2) if m < .5 else mixc(cols[1], cols[2], m * 2 - 1); ls = r * (.10 + .07 * rng.random())
            cv.drawPath(oval(cx + dx * r, cy + dy * r, ls * 1.25, ls * .62, rng.random() * 180), paint(lum(c, m * 1.1), .92))

def bush(cv, x, y, s, L, seed=0, cols=('#1f4a35', '#3f7a3f', '#9dbb58'), berries=None, flex=None):
    rng = np.random.default_rng(seed); k = L.key; kx, ky = k[0], k[1]; lum = lambda c, m: tuple(math.sqrt(min(1, (c[i] ** 2) * (L.sky[i] * .6 + L.gnd[i] * .25 + L.kc[i] * m))) for i in range(3))
    for i in range(7):
        cx, cy, r = x + (i - 3) * s * .2 + rng.random() * s * .06, y - s * (.24 + .24 * math.sin((i + .6) / 7 * math.pi)) , s * (.26 + .08 * rng.random()); cv.drawPath(oval(cx, cy, r, r * .85), paint(lum(hx(cols[0]), .1)))
        if flex is not None: flex.drawPath(oval(cx, cy, r, r), paint((.35, .35, .35), 1, blur_=r * .3))
        for j in range(110):
            a = rng.random() * 6.283; q = math.sqrt(rng.random()); dx, dy = math.cos(a) * q * 1.1, math.sin(a) * q; m = max(0, min(1, (dx * kx + dy * ky) * .6 + .3 + (rng.random() - .5) * .3)); c = mixc(cols[0], cols[1], m * 2) if m < .5 else mixc(cols[1], cols[2], m * 2 - 1); ls = r * .13
            cv.drawPath(oval(cx + dx * r, cy + dy * r * .85, ls * 1.3, ls * .65, rng.random() * 180), paint(lum(c, m * 1.1), .95))
            if berries and rng.random() < .05: cv.drawCircle(cx + dx * r, cy + dy * r * .85, ls * .7, paint(lum(hx(berries), .9)))

# ---------------------------------------------------------------- постройки (в G-буфер)
def lighthouse(g, x, y, h, lamp=0., win=0., door=0., bricks=1., dk=1., only_base=False):
    """маяк: (x,y) — середина основания, h — полная высота"""
    M = T(x, y, h / 1000.); WH, RD, ST = ('#f6efe2', '#c9503a', '#8f8a88') if not only_base else ('#d8cbb6', '#b5432f', '#7d7674')
    body = curve([(-118, 6), (-100, -200), (-82, -420), (-70, -700), (70, -700), (82, -420), (100, -200), (118, 6)], True, .35)
    def deco(c):
        for a, b in ((-200, -330), (-470, -590)): c.drawPath(curve([(-140, a), (0, a + 16), (140, a), (140, b), (0, b + 14), (-140, b)], True, .5), paint(RD))
        c.drawPath(curve([(-140, -8), (0, 8), (140, -8), (140, -60), (0, -44), (-140, -60)], True, .5), paint(ST))
        rng = np.random.default_rng(3)
        for i in range(0 if only_base else 70): c.drawPath(oval(rng.random() * 220 - 110, -rng.random() * 700, 4 + rng.random() * 18, 2 + rng.random() * 5), paint('#c9b9a0', .16))
    def bump(c):
        if not bricks: return
        for j in range(0, 50):
            yy = -j * 14.5; c.drawPath(curve([(-140, yy), (0, yy + 13), (140, yy)], False), paint((.3, .3, .3), .55, 1.5, blur_=.5))
            for i in range(-6, 7): xx = i * 19 + (9 if j % 2 else 0); c.drawLine(xx, yy + 11 - abs(i) * 1.6, xx, yy - 2.5 - abs(i) * 1.6, paint((.3, .3, .3), .4, 1.3, blur_=.5))
    g.add(body, WH, R=100, M=M, deco=deco, bump=bump, bk=1.0 * min(1, h / 700), ao=.35, aos=20, flat=.98, soft=.25)
    for wx, wy in ((-22, -160), (26, -390), (-14, -640)):
        g.add(poly([(wx - 21, wy + 5), (wx + 21, wy + 5), (wx + 21, wy + 12), (wx - 21, wy + 12)]), ST, R=4, M=M, ao=.2)
        a = skia.Path(); a.moveTo(wx - 18, wy + 4); a.lineTo(wx - 18, wy - 34); a.arcTo(skia.Rect(wx - 18, wy - 52, wx + 18, wy - 16), 180, 180, False); a.lineTo(wx + 18, wy + 4); a.close(); g.add(a, '#7a736e', R=5, M=M, ao=.15)
        a2 = skia.Path(); a2.moveTo(wx - 12, wy); a2.lineTo(wx - 12, wy - 32); a2.arcTo(skia.Rect(wx - 12, wy - 45, wx + 12, wy - 21), 180, 180, False); a2.lineTo(wx + 12, wy); a2.close(); g.add(a2, mixc('#28405a', '#ffcf7a', win), R=6, M=M, emis=mixc('#060a10', '#ffb850', win), ao=0, spec=.6)
        g.add(ribbon([(wx, wy), (wx, wy - 44)], 2.6), '#5d5148', R=2, M=M, ao=0); g.add(ribbon([(wx - 12, wy - 20), (wx + 12, wy - 20)], 2.6), '#5d5148', R=2, M=M, ao=0)
    # дверь
    M0 = M; M = cat_m(M, ('preTranslate', 61, 0), ('preScale', dk, dk), ('preTranslate', -61, 0))
    a = skia.Path(); a.moveTo(28, 2); a.lineTo(28, -62); a.arcTo(skia.Rect(28, -96, 94, -30), 180, 180, False); a.lineTo(94, -4); a.close(); g.add(a, ST, R=8, M=M, ao=.3, aos=6)
    a = skia.Path(); a.moveTo(37, 2); a.lineTo(37, -60); a.arcTo(skia.Rect(37, -86, 85, -38), 180, 180, False); a.lineTo(85, -2); a.close()
    g.add(a, mixc('#2f7f8a', '#ffcf7a', door), R=8, M=M, ao=.2, emis=mixc('#000000', '#ffb850', door) if door else None, bump=lambda c: [c.drawLine(37 + i * 9.6, 5, 37 + i * 9.6, -90, paint((.1, .1, .1), .9, 1.4)) for i in range(1, 5)])
    if not door: g.add(oval(77, -34, 3, 3), '#e0b050', R=3, M=M, spec=1)
    dr = P(M, 61, 0); M = M0
    if only_base: return dict(door=dr)
    # галерея
    g.add(curve([(-72, -698), (-104, -730), (104, -730), (72, -698)], True, .2), ST, R=16, M=M, ao=.45, aos=14, aod=(0, 10)); g.add(rrect(-116, -746, 116, -728, 5), '#d9d0c2', R=8, M=M, ao=.3)
    # фонарная комната
    gl = rrect(-58, -868, 58, -744, 5); g.add(gl, mixc('#5f8a98', '#ffe9a8', lamp), R=52, M=M, spec=.9, emis=mixc('#0a141a', '#ffdf8a', lamp), ao=.2)
    for ew, eh, c_ in ((38, 50, .35), (26, 38, .6), (14, 22, 1.)): g.add(oval(0, -804, ew, eh), mixc('#88b3b8', '#fff3c4', lamp), R=ew * .8, M=M, spec=1, alpha=.8, emis=mixc('#142228', '#fff4c8', lamp * (.6 + .4 * c_)), ao=.05)
    for q in (-58, -30, 0, 30, 58): g.add(ribbon([(q, -746), (q, -868)], 5), '#3f4e55', R=3, M=M, ao=.05)
    g.add(ribbon([(-58, -806), (58, -806)], 3.4), '#3f4e55', R=2, M=M, ao=0)
    for q in range(-112, 113, 16): g.add(ribbon([(q, -744), (q, -780)], 2.6), '#44535a', R=2, M=M, ao=0)
    for yy in (-780, -764): g.add(ribbon([(-114, yy), (114, yy)], 3.6), '#44535a', R=2, M=M, ao=0)
    # купол
    g.add(rrect(-72, -884, 72, -864, 6), '#b9674a', R=8, M=M, ao=.3)
    g.add(curve([(-70, -882), (-60, -918), (-30, -952), (0, -966), (30, -952), (60, -918), (70, -882)], True, .55), '#3f9a96', R=60, M=M, spec=.5, ao=.25, bump=lambda c: [c.drawPath(curve([(i * 17, -880), (i * 14, -920), (0, -968)], False), paint((.85, .85, .85), .9, 3, blur_=1)) for i in range(-4, 5)])
    g.add(ribbon([(0, -962), (0, -992)], 5), '#3f9a96', R=3, M=M, ao=0); g.add(oval(0, -994, 8, 8), '#e0b050', R=8, M=M, spec=1, ao=0)
    return dict(lamp=P(M, 0, -804), door=dr, gal=P(M, 0, -746))

def cottage(g, x, y, s, win=0., seed=0):
    """домик смотрителя: (x,y) — середина основания, s — ширина"""
    M = T(x, y, s / 400.); rng = np.random.default_rng(seed + 9)
    g.add(rrect(96, -330, 138, -226, 3), '#b9a48f', R=9, M=M, ao=.1, bump=lambda c: [c.drawLine(90, -330 + i * 14, 140, -330 + i * 14, paint((.2, .2, .2), .7, 2)) for i in range(8)]); g.add(rrect(90, -340, 144, -326, 3), '#a5533c', R=5, M=M)
    def stones(c):
        for i in range(26): xx, yy = rng.random() * 380 - 190, -rng.random() * 46; c.drawPath(oval(xx, yy, 14 + 12 * rng.random(), 8 + 5 * rng.random()), paint(shadec('#9a918a', .8 + .4 * rng.random())))
    g.add(poly([(-184, 4), (-180, -170), (180, -170), (184, 4)]), '#f3e8d2', R=22, M=M, deco=stones, ao=.35, aos=16)
    # крыша с черепицей
    def tiles(c):
        for j in range(9):
            yy = -160 - j * 15
            for i in range(-15, 16): xx = i * 17 + (8 if j % 2 else 0); c.drawPath(oval(xx, yy, 8.6, 11), paint(shadec('#c9593c', .78 + .4 * rng.random())))
    g.add(curve([(-216, -148), (-150, -276), (150, -276), (216, -148)], True, .06), '#b04a33', R=26, M=M, deco=tiles, ao=.5, aos=14, aod=(0, 12), bump=lambda c: [c.drawPath(curve([(i * 17 + (8 if j % 2 else 0) - 9, -154 - j * 15), (i * 17 + (8 if j % 2 else 0), -147 - j * 15), (i * 17 + (8 if j % 2 else 0) + 9, -154 - j * 15)], False), paint((.1, .1, .1), .8, 2.6, blur_=.8)) for j in range(9) for i in range(-15, 16)], bk=1.6)
    g.add(ribbon([(-152, -277), (152, -277)], 13), '#c9694a', R=6, M=M, ao=.3)
    for wx in (-112, 74):
        g.add(rrect(wx - 34, -128, wx + 34, -52, 3), '#a9764a', R=5, M=M, ao=.3, aos=5); g.add(rrect(wx - 27, -121, wx + 27, -58, 2), mixc('#35546a', '#ffcf7a', win), R=6, M=M, emis=mixc('#05090e', '#ffb850', win), ao=0, spec=.5)
        g.add(ribbon([(wx, -121), (wx, -58)], 4), '#a9764a', R=2, M=M, ao=0); g.add(ribbon([(wx - 27, -92), (wx + 27, -92)], 4), '#a9764a', R=2, M=M, ao=0)
        for sg in (-1, 1): g.add(rrect(*sorted((wx + sg * 37, wx + sg * 58))[:1], -128, sorted((wx + sg * 37, wx + sg * 58))[1], -52, 2), '#2f8a92', R=4, M=M, ao=.3, aos=4, bump=lambda c: [c.drawLine(-200, -124 + i * 7, 200, -124 + i * 7, paint((.1, .1, .1), .7, 2)) for i in range(11)])
        g.add(rrect(wx - 36, -48, wx + 36, -34, 3), '#8a5a36', R=5, M=M, ao=.3)
        for i in range(9): g.add(oval(wx - 32 + i * 8, -54 - 5 * (i % 2), 6.5, 6.5), ['#e0574a', '#f2a93c', '#f6e3d0', '#5d8f4a'][i % 4], R=5, M=M, ao=.2, aos=2)
    a = skia.Path(); a.moveTo(-46, 2); a.lineTo(-46, -92); a.arcTo(skia.Rect(-46, -122, 12, -64), 180, 180, False); a.lineTo(12, 2); a.close(); g.add(a, '#a9764a', R=6, M=M, ao=.3)
    a = skia.Path(); a.moveTo(-39, 2); a.lineTo(-39, -92); a.arcTo(skia.Rect(-39, -115, 5, -71), 180, 180, False); a.lineTo(5, 2); a.close(); g.add(a, '#2f7f8a', R=7, M=M, bump=lambda c: [c.drawLine(-39 + i * 9, 4, -39 + i * 9, -120, paint((.1, .1, .1), .8, 1.6)) for i in range(1, 5)]); g.add(oval(-4, -48, 3.4, 3.4), '#e0b050', R=3, M=M, spec=1)

def gb_layer(w, h, L, fn, brush=.08):
    g = GB(w, h); r = fn(g); return unpre(g.shade(L, brush)), r

# ---------------------------------------------------------------- вода с отражением кадра
class Sea:
    def __init__(s, hz, y1=H, cx=W / 2, scale=1.0, amp=1.0, deep='#0c2a3d', refl=.85, tintc=(1, 1, 1), spark='#fff0c0', sx=None, sw=.10, sp=1.0, crest=.10, speed=1.0, comp=1.0):
        s.hz, s.y1, s.amp, s.sp, s.crest, s.speed = int(hz), int(min(H, y1)), amp, sp, crest, speed; n = s.y1 - s.hz; s.n = n
        yy, xx = np.mgrid[0:n, 0:W].astype(F); q = (yy + 1.5) / (H - hz); v = 1 / (q + .022); s.q = q; s.xx, s.yy = xx, yy
        s.u1 = (xx - cx) * v * .26 * scale; s.w1 = v * 300 * scale; s.u2 = (xx - cx) * v * .72 * scale; s.w2 = v * 900 * scale
        s.v1, s.v2 = v * .26 * scale, v * .72 * scale; s.fr = (refl * (.30 + .70 * np.exp(-q * 2.1)))[..., None]; s.deep = np.array(hx(deep), F); s.tint = np.array(tintc, F); s.spark = np.array(hx(spark), F); s.comp = comp
        s.ax = (4 + 26 * q) * amp; s.ay = (3 + 64 * q ** .8) * amp; s.sx, s.sw = sx, sw
        s.set_sun(sx); s.dg = (1.0 - .45 * np.clip(q, 0, 1))[..., None]; s.far = np.exp(-q * 16)
    def set_sun(s, sx): s.col = np.exp(-((s.xx - sx) / (W * (s.sw * .35 + s.sw * s.q * 1.6))) ** 2) if sx is not None else None
    def draw(s, fr, t, sp=None, spark=None, refl_src=None, cam=0.):
        """fr — uint8 RGBA кадр (H×W×4), рисует воду на строках hz..y1"""
        t = t * s.speed; tn = tile_noise(512, 3, 5, 8); wr = cv2.BORDER_WRAP
        n1_ = cv2.remap(tn, (s.u1 + cam * s.v1 if cam else s.u1) + t * 9, s.w1 + t * 15, cv2.INTER_LINEAR, borderMode=wr); n2 = cv2.remap(tn, (s.u2 + cam * s.v2 if cam else s.u2) - t * 21, s.w2 + t * 26 + 130, cv2.INTER_LINEAR, borderMode=wr)
        a = (n1_ - .5) * 1.25 + (n2 - .5) * .75; b = (n2 - .5) * 1.2 - (n1_ - .5) * .5
        src = fr if refl_src is None else refl_src
        my = s.hz - 2 - s.yy * s.comp - np.abs(a) * s.ay; mx = s.xx + b * s.ax; rf = cv2.remap(src[:s.hz, :, :3], np.clip(mx, 0, W - 1), np.clip(my, 0, s.hz - 1), cv2.INTER_LINEAR).astype(F) / 255.
        k = np.clip(s.fr * (1 - .55 * np.clip(a, 0, 1)[..., None]), 0, 1); o = rf * s.tint * k + s.deep * s.dg * (1 - k)
        o += (np.clip(a * 1.9 - .15, 0, 1) * s.crest * (1 - s.far))[..., None] * (rf * .6 + .25)
        if s.col is not None:
            g = np.clip((n1_ * .55 + n2 * .75) - .78 - .05 * s.q + .10 * s.col, 0, 1) * 6 * (1 - .45 * np.clip(s.q, 0, 1)); g = np.minimum(g, 1) ** 1.5 * s.col * (s.sp if sp is None else sp); o += g[..., None] * (s.spark if spark is None else np.array(hx(spark), F))
        fr[s.hz:s.y1, :, :3] = np.clip(o * 255 + .5, 0, 255).astype(np.uint8); fr[s.hz:s.y1, :, 3] = 255; s.a = a; s.b = b; return a

def comp(d, s_):
    """правильное наложение непремультиплицированных rgba float"""
    a, b = s_[..., 3:], d[..., 3:]; o = a + b * (1 - a); return np.dstack([(s_[..., :3] * a + d[..., :3] * b * (1 - a)) / np.maximum(o, 1e-4), o]).astype(F)

def reflect_layer(fr, img, x, y, base, sea, k=.45, tintc=(.55, .62, .72), comp_=1.0, depth=200):
    """отражение слоя img (premul uint8, левый верх в x,y) относительно линии base на уже нарисованной воде"""
    y0, y1 = max(sea.hz, int(base)), min(sea.y1, int(base + depth)); n = y1 - y0
    if n < 2: return
    sl = slice(y0 - sea.hz, y1 - sea.hz); yy = np.arange(y0, y1, dtype=F)[:, None]; my = 2 * base - yy * 1.0 - np.abs(sea.a[sl]) * sea.ay[sl] * .6; my = base - (yy - base) * comp_ - np.abs(sea.a[sl]) * sea.ay[sl] * .6 - y; mx = sea.xx[sl] + sea.b[sl] * sea.ax[sl] - x
    r = cv2.remap(img, mx.astype(F), my.astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT).astype(F); fade = (k * np.clip(1 - (yy - base) / depth, 0, 1))[..., None]; a = r[..., 3:] / 255 * fade
    fr[y0:y1, :, :3] = np.clip(fr[y0:y1, :, :3] * (1 - a) + r[..., :3] * np.array(tintc, F) * fade, 0, 255).astype(np.uint8)

def foam(fr, dist, y0, x, t, col=(1, 1, 1), k=.6, n0=None):
    """пена у берега. dist — карта расстояний до суши (строки с y0), x — сдвиг слоя"""
    h = min(dist.shape[0], H - y0); x = int(round(x)); d = dist[:h, max(0, -x):max(0, -x) + W - max(0, x)]; xo = max(0, x); w = d.shape[1]; hit = np.where((d < 46).any(1))[0]
    if len(hit) == 0: return
    a, b = hit[0], hit[-1] + 1; d = d[a:b]; tn = tile_noise(512, 9, 5, 16); yy, xx = np.mgrid[a:b, 0:w].astype(F); n = cv2.remap(tn, xx * 1.3 + t * 8 - x, yy * 3.2 - t * 5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); br = 5 * math.sin(t * .9)
    f = np.exp(-d / (6 + 5 * n)) * .9 + np.exp(-((d - 17 - br - n * 16) / 3.2) ** 2) * sst(n, .3, .7) * .7 + np.exp(-((d - 34 - br * 1.5 - n * 20) / 2.6) ** 2) * sst(n, .45, .8) * .35; f = np.clip(f * (.45 + n), 0, 1) * (d > .5) * k; f = f[..., None]
    r = fr[y0 + a:y0 + b, xo:xo + w, :3]; r[...] = np.clip(r * (1 - f) + np.array(col, F) * 255 * f, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- колыхание
class Sway:
    """слой RGBA (premul uint8) + карта гибкости 0..1 -> ветер. lw — длина волны ветра"""
    def __init__(s, img, flex, amp=9., lw=420., speed=1.0):
        s.img = img; s.h, s.w = img.shape[:2]; f = flex.astype(F) / 255. if flex.dtype == np.uint8 else flex; s.f = blur(f[..., 0] if f.ndim == 3 else f, 1.2) * amp; s.yy, s.xx = np.mgrid[0:s.h, 0:s.w].astype(F); s.speed = speed
        hh, ww = s.h // 12 + 2, s.w // 12 + 2; s.ph = np.arange(ww, dtype=F)[None] * 12 / lw * 6.283 + fbm(ww, hh, 26, 3, 5) * 5
    def at(s, t, gust=1., x0=0, x1=None):
        t = t * s.speed; p = s.ph; d = np.sin(p - t * 1.7) * .65 + np.sin(p * 2.3 - t * 3.1) * .25 + .25; d = cv2.resize(d.astype(F), (s.w, s.h), interpolation=cv2.INTER_LINEAR); sl = slice(x0, x1); d = d[:, sl] * s.f[:, sl] * gust
        return cv2.remap(s.img, s.xx[:, sl] - d, s.yy[:, sl] + np.abs(d) * .12, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

def pre8(rgba, seed=0):
    """float rgba -> premul uint8 с дизерингом"""
    a = np.clip(rgba[..., 3:], 0, 1); c = dither(np.clip(rgba[..., :3], 0, 1) * a, seed); a8 = (a * 255 + .5).astype(np.uint8); return np.dstack([np.minimum(c, a8), a8])
def rgb8(rgb, seed=0): c = dither(np.clip(rgb, 0, 1), seed); return np.dstack([c, np.full(c.shape[:2], 255, np.uint8)])
