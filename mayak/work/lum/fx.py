# -*- coding: utf-8 -*-
"""lum.fx — кадр: слои с параллаксом, светлячки, луч, свечение, лучи солнца, цвет, субтитры."""
from .world import *
import os
FD = os.path.join(os.path.dirname(__file__), '..', 'motionkit', 'fonts')
FD2 = os.path.join(os.path.dirname(__file__), '..', 'fonts')
_tf = {}
def font(name, size, wght=None):
    k = (name, wght)
    if k not in _tf:
        tf = skia.Typeface.MakeFromFile(os.path.join(FD2 if os.path.exists(os.path.join(FD2, name)) else FD, name))
        if wght:
            try:
                tag = (ord('w') << 24) | (ord('g') << 16) | (ord('h') << 8) | ord('t'); C_ = skia.FontArguments.VariationPosition.Coordinate; a = skia.FontArguments(); a.setVariationDesignPosition(skia.FontArguments.VariationPosition(skia.FontArguments.VariationPosition.Coordinates([C_(tag, wght)]))); tf = tf.makeClone(a)
            except Exception: pass
        _tf[k] = tf
    f = skia.Font(_tf[k], size); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); return f

@functools.lru_cache(None)
def glow_sprite(core=.07, n=128, col=(1., .86, .42), hot=(1., .98, .85)):
    y, x = np.mgrid[0:n, 0:n].astype(F); d = np.sqrt((x - n / 2 + .5) ** 2 + (y - n / 2 + .5) ** 2) / (n / 2); c = np.clip(1 - (d / core) ** 2, 0, 1) ** .7; g = np.clip(np.exp(-(d / .20) ** 1.1) * .55 + np.exp(-(d / .42) ** 2) * .16, 0, 1) * np.clip(1 - d, 0, 1) ** .8
    o = np.clip(np.array(col, F) * g[..., None] + np.array(hot, F) * c[..., None], 0, 1); a = o.max(-1); return to_img(np.dstack([(o * 255).astype(np.uint8), np.minimum(255, a * 255 + 1).astype(np.uint8)]))
@functools.lru_cache(None)
def bokeh_sprite(n=160, col=(1., .84, .42)):
    y, x = np.mgrid[0:n, 0:n].astype(F); d = np.sqrt((x - n / 2 + .5) ** 2 + (y - n / 2 + .5) ** 2) / (n / 2); g = sst(.80 - d, -.06, .22) * (.17 + .13 * np.clip(d / .8, 0, 1) ** 4) + np.exp(-(d / .34) ** 2) * .22 * np.clip(1 - d, 0, 1); o = np.array(col, F) * g[..., None]
    return to_img(np.dstack([(o * 255).astype(np.uint8), (o.max(-1) * 255).astype(np.uint8)]))
PLUS = skia.BlendMode.kPlus
SAMP = skia.SamplingOptions(skia.FilterMode.kLinear)

class Frame:
    def __init__(s, t):
        s.t = t; s.fr = np.zeros((H, W, 4), np.uint8); s.fr[..., 3] = 255; s._sf = surf(s.fr); s.cv = s._sf.getCanvas(); s.A = np.zeros((H // 2, W // 2, 4), np.uint8); s._sa = surf(s.A); s.ac = s._sa.getCanvas(); s.ac.scale(.5, .5); s.lm = []; s.beamk = 0
    def img(s, im, x=0., y=0., a=1., scale=1., blend=None, cf=None):
        if isinstance(im, np.ndarray): im = to_img(im)
        p = skia.Paint(); 
        if a < 1: p.setAlphaf(clamp01(a))
        if blend: p.setBlendMode(blend)
        if cf: p.setColorFilter(cf)
        if scale == 1 and abs(x - round(x)) < .02 and abs(y - round(y)) < .02: s.cv.drawImage(im, round(x), round(y), skia.SamplingOptions(), p)
        else: s.cv.drawImageRect(im, skia.Rect.MakeWH(im.width(), im.height()), skia.Rect.MakeXYWH(x, y, im.width() * scale, im.height() * scale), SAMP, p)
    def glow(s, x, y, r, col=(1., .8, .4), a=1., cv=None):
        p = skia.Paint(AntiAlias=True); p.setBlendMode(PLUS); c = hx(col); n = 9
        cs = [skia.Color4f(c[0], c[1], c[2], a * (math.exp(-(i / n * 2.35) ** 2) - math.exp(-2.35 ** 2)) ) for i in range(n + 1)]; p.setShader(skia.GradientShader.MakeRadial(skia.Point(x, y), r, [q.toColor() for q in cs])); (cv or s.cv).drawCircle(x, y, r, p)
    def light(s, x, y, r, col, k): s.lm.append((x, y, r, hx(col), k))
    def fly(s, x, y, size, b, blurk=0., cv=None):
        """светлячок: size — диаметр свечения px, b — яркость"""
        if b <= .01 or x < -size or x > W + size or y < -size or y > H + size: return
        p = skia.Paint(); p.setBlendMode(PLUS); p.setAlphaf(clamp01(b)); im = bokeh_sprite() if blurk > .5 else glow_sprite(); r = size / 2; (cv or s.cv).drawImageRect(im, skia.Rect.MakeWH(im.width(), im.height()), skia.Rect.MakeXYWH(x - r, y - r, size, size), SAMP, p)

    # ------------------------------------------------ луч маяка
    def beam(s, x, y, az, L_=1700., k=1., col=(1., .84, .48), w0=16, spread=.085, both=True, t=0.):
        """az — азимут, рад: 0 вправо, pi влево, pi/2 — на зрителя"""
        for dd in ((0, math.pi) if both else (0,)):
            c, d = math.cos(az + dd), math.sin(az + dd); ln = L_ * (abs(c) * .92 + .18); ex, ey = x + c * L_, y + d * L_ * .10; al = k * (.30 + .70 * abs(c) ** .7) * (1 if d > -.2 else .8); wd = (w0 + ln * spread * (1 + .5 * d))
            if abs(c) < .04: continue
            dx, dy = ex - x, ey - y; l = math.hypot(dx, dy); dx, dy = dx / l, dy / l; nx, ny = -dy, dx
            for wk, ak in ((1.5, .16), (1.0, .26), (.55, .30), (.22, .28)):
                p = skia.Path(); a0 = w0 * .5 * min(1, wk + .2); a1 = wd * wk; p.moveTo(x + nx * a0, y + ny * a0); p.lineTo(x + dx * ln + nx * a1, y + dy * ln + ny * a1); p.lineTo(x + dx * ln - nx * a1, y + dy * ln - ny * a1); p.lineTo(x - nx * a0, y - ny * a0); p.close()
                q = skia.Paint(AntiAlias=True); q.setBlendMode(PLUS); q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10 + 14 * wk)); cc = lambda a: skia.Color4f(col[0], col[1], col[2], clamp01(a)).toColor(); f = al * ak
                q.setShader(skia.GradientShader.MakeLinear([skia.Point(x, y), skia.Point(x + dx * ln, y + dy * ln)], [cc(f), cc(f * .62), cc(f * .28), cc(0)], [0, .22, .6, 1])); s.ac.drawPath(p, q)
        fl = max(0, math.sin(az), math.sin(az + math.pi) if both else 0) ** 10; s.glow(x, y, 120 + 260 * fl, col, k * (.8 + .2 * fl), s.ac); s.glow(x, y, 46 + 30 * fl, (1, .97, .85), k, s.ac); s.beamk = max(s.beamk, k)

    # ------------------------------------------------ финальная обработка
    def finish(s, bloom=.55, thr=.62, rays=None, grade=None, vig=.28, zoom=1., focus=(W / 2, H / 2), shake=(0, 0), fade=1., sat=1.06, seed=0):
        """rays=(x, y, сила, цвет) — лучи от солнца; grade=(тени rgb, света rgb) — тонировка"""
        fr = s.fr
        if zoom != 1 or shake != (0, 0):
            M = np.float32([[zoom, 0, focus[0] - zoom * focus[0] + shake[0]], [0, zoom, focus[1] - zoom * focus[1] + shake[1]]]); warp = lambda a, m: cv2.warpAffine(a, m, (a.shape[1], a.shape[0]), flags=cv2.INTER_LINEAR if zoom < 1.02 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); fr = warp(fr, M)
            M2 = M.copy(); M2[:, 2] /= 2; A = warp(s.A, M2) if s.A.any() else s.A
        else: M = None; A = s.A
        x = fr[..., :3].astype(F) * (1 / 255.); sh, sw = 270, 480
        if s.lm:                      # свет светлячков/фонаря ложится на окружение
            lm = np.zeros((135, 240, 3), F); yy, xx = np.mgrid[0:135, 0:240].astype(F)
            for (lx, ly, r, c, k) in s.lm:
                if M is not None: lx, ly = M[0, 0] * lx + M[0, 2], M[1, 1] * ly + M[1, 2]
                r8 = r / 8.; x0, x1, y0, y1 = int(max(0, lx / 8 - r8 * 2.4)), int(min(240, lx / 8 + r8 * 2.4 + 1)), int(max(0, ly / 8 - r8 * 2.4)), int(min(135, ly / 8 + r8 * 2.4 + 1))
                if x1 <= x0 or y1 <= y0: continue
                g = np.exp(-((xx[y0:y1, x0:x1] - lx / 8) ** 2 + (yy[y0:y1, x0:x1] - ly / 8) ** 2) / (r8 * r8)) * k; lm[y0:y1, x0:x1] += g[..., None] * np.array(c, F)
            lm = lm / (1 + lm * .55); lm = cv2.resize(lm, (W, H), interpolation=cv2.INTER_LINEAR); x = x + (x * .9 + .035) * lm * (1 - .72 * np.clip(x.max(-1, keepdims=True), 0, 1) ** 1.5)
        if A.any():
            a = A[..., :3].astype(F) / 255.
            if s.beamk:
                tn = tile_noise(512, 11, 5, 4); yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(F); n = cv2.remap(tn, xx * 1.1 - s.t * 9, yy * 1.6 + s.t * 4, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); a = a * (.72 + .56 * cv2.resize(n, (W // 2, H // 2), interpolation=cv2.INTER_LINEAR))[..., None]
            x = x + cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR) * (1 - x * .45)
        small = cv2.resize(x, (sw, sh), interpolation=cv2.INTER_AREA); br = np.clip(small - thr, 0, 1.2) / (1 - thr) * np.maximum(small, .2)
        if bloom:
            g = cv2.GaussianBlur(br, (0, 0), 3.2) * .55 + cv2.GaussianBlur(br, (0, 0), 10) * .50 + cv2.resize(cv2.GaussianBlur(cv2.resize(br, (120, 67), interpolation=cv2.INTER_AREA), (0, 0), 8), (sw, sh), interpolation=cv2.INTER_LINEAR) * .55
        else: g = np.zeros_like(small)
        g = g * bloom
        if rays:
            rx, ry, rk, rc = rays; q = np.clip(small.mean(-1) - .55, 0, 1) * 1.6; cx, cy = rx / 4, ry / 4
            for i in range(6):
                z = 1 + .035 * 1.75 ** i; q = .5 * q + .5 * cv2.warpAffine(q, np.float32([[z, 0, cx - z * cx], [0, z, cy - z * cy]]), (sw, sh), flags=cv2.INTER_LINEAR)
            g = g + q[..., None] * np.array(hx(rc), F) * rk
        x = x + cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR) * (1 - np.clip(x, 0, 1) * .8)
        lum = (x[..., 0] * .3 + x[..., 1] * .59 + x[..., 2] * .11)[..., None]
        if grade: sh_, hi = np.array(grade[0], F), np.array(grade[1], F); x = x * (1 + (hi - 1) * np.clip(lum, 0, 1)) + sh_ * (1 - np.clip(lum * 1.6, 0, 1))
        if sat != 1: x = lum + (x - lum) * sat
        x = np.where(x > .80, .80 + .24 * (1 - np.exp(-(x - .80) / .21)), x) if x.max() > .80 else x
        if vig: x = x * _vig()[..., None] ** vig if vig != .28 else x * _vig28()[..., None]
        if fade < 1: x = x * fade
        return dither(x, seed, 1.5)
@functools.lru_cache(None)
def _vig():
    yy, xx = np.mgrid[0:H, 0:W].astype(F); d = ((xx / W - .5) * 1.02) ** 2 + ((yy / H - .5) * .98) ** 2; return np.clip(1.05 - d * 1.55, .2, 1).astype(F)
@functools.lru_cache(None)
def _vig28(): return _vig() ** .55

# ------------------------------------------------ рой светлячков
class Flies:
    def __init__(s, n, seed=0, x=(0, W), y=(300, 950), z=(.5, 1.6), size=46, spd=1., far=.35):
        r = np.random.default_rng(seed); s.n = n; s.x = r.uniform(*x, n); s.y = r.uniform(*y, n); s.z = r.uniform(0, 1, n) ** 1.6 * (z[1] - z[0]) + z[0]; s.p = r.random((n, 6)) * 6.283; s.f = r.uniform(.10, .32, (n, 4)) * spd; s.am = r.uniform(18, 80, (n, 2)); s.bf = r.uniform(.25, .6, n); s.size = size
    def pos(s, t, cam=0., camy=0.):
        x = s.x + np.sin(s.p[:, 0] + t * s.f[:, 0] * 6.283) * s.am[:, 0] + np.sin(s.p[:, 1] + t * s.f[:, 1] * 9.7) * s.am[:, 0] * .4 - cam * s.z; y = s.y + np.cos(s.p[:, 2] + t * s.f[:, 2] * 6.283) * s.am[:, 1] * .7 + np.sin(s.p[:, 3] + t * s.f[:, 3] * 11) * s.am[:, 1] * .25 - camy * s.z; b = np.clip(.62 + .55 * np.sin(s.p[:, 4] + t * s.bf * 6.283), .06, 1); return x, y, b
    def draw(s, F_, t, k=1., cam=0., zr=(0, 9), light=.0, over=None, cnt=None, camy=0.):
        x, y, b = s.pos(t, cam, camy); n = s.n if cnt is None else int(cnt)
        for i in range(n):
            z = s.z[i]
            if not (zr[0] <= z < zr[1]): continue
            xx, yy = (x[i], y[i]) if over is None else over(i, x[i], y[i]); bl = z > 1.75
            F_.fly(xx, yy, s.size * z * (1.15 if bl else 1.), k * b[i] * (.55 if bl else 1.), 1. if bl else 0.)
            if light and b[i] > .4 and not bl and i % 3 == 0: F_.light(xx, yy, 60 * z, (1., .80, .35), light * b[i] * k)

# ------------------------------------------------ текст
def subtitle(cv, phs, t, y=1008, size=41, a=1.):
    for p in phs:
        if p['a'] - .12 <= t < p['b'] + .25:
            k = ss(p['a'] - .12, p['a'] + .16, t) * (1 - ss(p['b'], p['b'] + .25, t)) * a
            if k <= 0: return
            f = font('Nunito-700.ttf', size); w = f.measureText(p['s']); x = (W - w) / 2; bl = skia.TextBlob.MakeFromString(p['s'], f)
            for sg, al in ((9, .75), (3.5, .7)): cv.drawTextBlob(bl, x, y + 2, paint('#050a18', al * k, blur_=sg))
            cv.drawTextBlob(bl, x, y, paint('#fff6e2', k)); return

def split_subs(ph, mx=62):
    """фразы -> короткие строки субтитров, время пропорционально длине"""
    o = []
    for p in ph:
        s = p['s'].strip(); parts = [s]
        while len(parts[-1]) > mx:
            q = parts.pop(); mid = len(q) / 2 if len(q) < mx * 2 else mx * .82; cand = [i for i, c in enumerate(q) if c == ' ' and i > 12 and i < len(q) - 10]
            b = min(cand, key=lambda i: abs(i - mid) - (13 if q[i - 1] in ',.!?…:—' else 0) + (30 if q[i + 1] == '—' else 0) + (8 if len(q[:i].split()[-1]) < 3 else 0)); parts += [q[:b], q[b + 1:]]
        n = sum(len(x) for x in parts); t = p['a']
        for x in parts: d = (p['b'] - p['a']) * len(x) / n; o.append(dict(a=t, b=t + d, s=x)); t += d
    for a, b in zip(o, o[1:]): a['b'] = min(b['a'] - .1, a['b'] + .5) if b['a'] - a['b'] > .1 else b['a'] - .02
    o[-1]['b'] += .6; return o
