# -*- coding: utf-8 -*-
"""tl.oil — масло: густые мазки, которые ложатся по форме и медленно текут; рельеф краски ловит свет."""
from .base import *
N_SPR = 6; SW, SH = 128, 48
@functools.lru_cache(None)
def sprites():
    """атлас мазков: цвет (белый, с щетинным краем) и высота"""
    C = np.zeros((SH * N_SPR, SW, 4), np.uint8); Hh = np.zeros_like(C); y, x = np.mgrid[0:SH, 0:SW].astype(F); u, v = x / (SW - 1), (y / (SH - 1) - .5) * 2
    for i in range(N_SPR):
        br = cv2.resize(np.random.default_rng(i).random((SH // 2, 5)).astype(F), (SW, SH), interpolation=cv2.INTER_CUBIC); br = br - br.mean(); fine = cv2.resize(np.random.default_rng(i + 50).random((SH, 9)).astype(F), (SW, SH), interpolation=cv2.INTER_CUBIC) - .5
        en = 1 - np.clip((u - .80 - .30 * br) / .16, 0, 1); st = np.clip((u - .03 - .06 * np.abs(br)) / .05, 0, 1); wd = .80 - .16 * u + .10 * np.sin(u * 5 + i); a = np.clip((wd - np.abs(v + .10 * np.sin(u * 3 + i * 2))) / .14, 0, 1) * en * st; a *= np.clip(1.12 - np.clip(u - .5, 0, 1) * np.clip(fine * 3.2 + .3, 0, 1), 0, 1); a = np.clip(a, 0, 1)
        h = np.clip(.52 + .42 * br + .28 * fine + .30 * np.exp(-((np.abs(v) - wd * .86) / .13) ** 2) + .22 * np.exp(-((u - .86) / .07) ** 2), 0, 1); A = (a * 255).astype(np.uint8); C[i * SH:(i + 1) * SH] = np.dstack([A, A, A, A]); g = (h * a * 255).astype(np.uint8); Hh[i * SH:(i + 1) * SH] = np.dstack([g, g, g, A])
    return to_img(C), to_img(Hh)
class Oil:
    def __init__(s, base): s.C = np.dstack([q8(base), np.full((H, W), 255, np.uint8)]).copy(); s._c = surf(s.C); s.cc = s._c.getCanvas(); s.Z = np.zeros((H, W, 4), np.uint8); s.Z[..., :3] = 90; s.Z[..., 3] = 255; s._z = surf(s.Z); s.zc = s._z.getCanvas()
    def strokes(s, x, y, ang, L_, col, a, seed=0, wk=1.):
        """массив мазков; col — N×3 0..1, a — непрозрачность"""
        n = len(x)
        if not n: return
        im, hm = sprites(); sc = L_ / SW; r = np.random.default_rng(seed); k = (np.arange(n) * 7 + seed) % N_SPR; ca, sa = np.cos(ang) * sc, np.sin(ang) * sc; cx, cy = SW / 2, SH / 2; tx = x - ca * cx + sa * cy; ty = y - sa * cx - ca * cy
        xf_ = [skia.RSXform(float(p), float(q), float(u), float(v)) for p, q, u, v in zip(ca, sa, tx, ty)]; rc = [skia.Rect.MakeXYWH(0, int(i) * SH, SW, SH) for i in k]; c8 = np.clip(col * 255, 0, 255).astype(int); a8 = np.clip(a * 255, 0, 255).astype(int); cl = [skia.Color(int(p[0]), int(p[1]), int(p[2]), int(q)) for p, q in zip(c8, a8)]
        s.cc.drawAtlas(im, xf_, rc, cl, skia.BlendMode.kModulate, LINS); s.zc.drawAtlas(hm, xf_, rc, [skia.Color(255, 255, 255, int(q)) for q in a8], skia.BlendMode.kModulate, LINS)
    def out(s, k=1., spec=.16):
        z = s.Z[..., 0].astype(F) / 255.; z = cv2.GaussianBlur(z, (0, 0), .9); gx = cv2.Sobel(z, cv2.CV_32F, 1, 0, ksize=3) * .5; gy = cv2.Sobel(z, cv2.CV_32F, 0, 1, ksize=3) * .5; d = (gx * .62 + gy * .78) * k; x = s.C[..., :3].astype(F) / 255.; l = 1 + np.clip(d * 1.55, -.34, .42); sp = np.clip(d - .10, 0, 1) * spec * 3; return np.clip(x * l[..., None] + sp[..., None], 0, 1)
# ---------------------------------------------------------------- рассвет
SUN = (960, 560)
@functools.lru_cache(None)
def field():
    """цветовая карта и направление мазков для рассвета над холмами"""
    y, x = np.mgrid[0:H, 0:W].astype(F); v = y / 760.; c = grad(760, [(0, '#1d5f9e'), (.22, '#3d92c4'), (.45, '#8ecbd0'), (.62, '#f9d9a0'), (.78, '#ffb765'), (1, '#ff9a5c')]); c = np.vstack([c, np.repeat(c[-1:], H - 760, 0)])[:, None].repeat(W, 1).copy()
    dx, dy = x - SUN[0], y - SUN[1]; r = np.hypot(dx, dy); g = np.exp(-(r / 330) ** 2)[..., None]; c = c * (1 - g * .8) + np.array(hx('#ffe9a0'), F) * g * .8; ring = (.5 + .5 * np.cos(r / 46.)) * np.exp(-r / 620.) * .16; c = c + ring[..., None] * np.array([1.0, .75, .35], F)
    n = fbm(W, H, 330, 4, 201, 2.6, .55); cl = np.clip((n - .53) * 7, 0, 1) * np.clip((620 - y) / 200, 0, 1); c = c * (1 - cl[..., None] * .75) + np.array(hx('#fff3dd'), F) * cl[..., None] * .75; sh = np.clip((fbm(W, H, 330, 4, 201, 2.6, .55) - .60) * 9, 0, 1) * np.clip((y - 60) / 300, 0, 1); c = c * (1 - .28 * (sh * cl)[..., None]) + np.array(hx('#f08fa0'), F) * .28 * (sh * cl)[..., None]
    n2 = fbm(W, H, 420, 3, 203); ang = np.arctan2(dy, dx) + math.pi / 2 + (n2 - .5) * 2.4; far = np.clip((r - 260) / 500, 0, 1); wav = np.sin(x * .0042 + n2 * 5) * .55 + (n2 - .5) * 2.2; ang = np.where(far > 0, np.arctan2(np.sin(ang) * (1 - far) + np.sin(wav) * far, np.cos(ang) * (1 - far) + np.cos(wav) * far), ang)
    hills = [(640, 46, .0031, 0., '#6f8fc0', '#a99bc8'), (712, 40, .0042, 1.3, '#3f9a8c', '#8cc98a'), (800, 44, .0034, 2.9, '#3f9a4c', '#a8d25a'), (905, 34, .0040, 4.4, '#2f8040', '#7fc24a')]; ly = np.zeros((H, W), np.uint8)
    for i, (b, a, f, p, c0, c1) in enumerate(hills):
        top = b + a * np.sin(x * f + p) + 14 * np.sin(x * f * 2.7 + p); m = y > top; k = np.clip(1 - (y - top) / 130, 0, 1) ** 1.4; m3 = m[..., None]; hc = np.array(hx(c0), F) * (1 - k[..., None]) + np.array(hx(c1), F) * k[..., None]; hc = hc + np.exp(-np.abs(x - SUN[0]) / 420)[..., None] * k[..., None] * np.array([.30, .20, .0], F); c = np.where(m3, hc, c); sl = np.arctan(a * f * np.cos(x * f + p) + 14 * f * 2.7 * np.cos(x * f * 2.7 + p)); ang = np.where(m, sl + .32 * (n2 - .5) + (-.5 if i % 2 else .45), ang); ly[m] = i + 1
    return np.clip(c, 0, 1).astype(F), ang.astype(F), ly
@functools.lru_cache(None)
def seeds():
    r = np.random.default_rng(9); o = []
    for n, L0, L1, jit in ((1500, 170, 230, .028), (3400, 96, 140, .036), (3000, 52, 84, .045)):
        g = int(math.sqrt(n * W / H)); q = n // g + 1; gx, gy = np.meshgrid((np.arange(g) + .5) / g * (W + 160) - 80, (np.arange(q) + .5) / q * (H + 120) - 60); x = (gx + r.uniform(-.6, .6, gx.shape) * W / g).ravel(); y = (gy + r.uniform(-.6, .6, gy.shape) * H / q).ravel(); m = len(x); p = r.permutation(m); o.append((x[p], y[p], r.uniform(L0, L1, m), r.random(m), r.normal(0, jit, (m, 3)), r.uniform(-.22, .22, m)))
    return o
def dawn(t, warm=0.):
    c, ang, ly = field(); O = Oil(cv2.GaussianBlur(c, (0, 0), 8))
    for i, (x, y, L_, ph, jt, ja) in enumerate(seeds()):
        xi = np.clip(x, 0, W - 1).astype(int); yi = np.clip(y, 0, H - 1).astype(int); a = ang[yi, xi]; sky = ly[yi, xi] == 0; sp = np.where(sky, .42, .10) * (.7 + .6 * ph); u = (t * sp + ph) % 1; d = (u - .5) * L_ * np.where(sky, 1.5, .5); x2, y2 = x + np.cos(a) * d, y + np.sin(a) * d; xi = np.clip(x2, 0, W - 1).astype(int); yi = np.clip(y2, 0, H - 1).astype(int); a2 = ang[yi, xi]; col = c[yi, xi] * (1 + jt * np.array([1., .8, .9])) + jt * .35; al = np.clip(np.sin(u * math.pi) * 2.2, 0, 1) * np.where(sky, 1, 1)
        if i == 2: k = (np.abs(jt[:, 0]) > .02) | (~sky); x2, y2, a2, ja, L_, col, al = x2[k], y2[k], a2[k], ja[k], L_[k], col[k], al[k]
        O.strokes(x2, y2, a2 + ja, L_, np.clip(col, 0, 1), al, i * 3)
    # солнце густыми мазками по кругу
    r = np.random.default_rng(4); n = 240; q = r.uniform(0, 6.283, n) + t * .22; rr = 84 * np.sqrt(r.random(n)); O.strokes(SUN[0] + rr * np.cos(q), SUN[1] + rr * np.sin(q), q + math.pi / 2 + r.uniform(-.2, .2, n), r.uniform(44, 74, n), np.array(hx('#fff0b4'), F) * (1 + r.normal(0, .035, (n, 3))), np.ones(n), 5)
    return O
def plane_oil(ms, U, size, T):
    c = np.ones((H, W, 3), F) * np.array(hx('#f7efdf'), F); O = Oil(c); r = np.random.default_rng(3)
    for nm, f, z, l in ms:
        p = poly(f); O.cc.save(); O.cc.clipPath(p, True); O.zc.save(); O.zc.clipPath(p, True); bc = np.array(hx(shadec('#fbf3e2' if not nm.startswith('tip') else '#f0573d', .62 + .42 * l)), F); O.cc.drawPath(p, paint(tuple(bc))); n = 70; w = r.dirichlet((1, 1, 1), n); pts = w @ np.array(f); a = math.atan2(f[0][1] - (f[1][1] + f[2][1]) / 2, f[0][0] - (f[1][0] + f[2][0]) / 2); O.strokes(pts[:, 0], pts[:, 1], a + r.uniform(-.15, .15, n), r.uniform(.22, .4, n) * size, np.clip(bc * (1 + r.normal(0, .05, (n, 3))), 0, 1), np.ones(n), 2); O.cc.restore(); O.zc.restore()
    from .air import _alpha
    return O.out(), _alpha(U)
def frame(t, T=None): return dawn(t).out(.75)
