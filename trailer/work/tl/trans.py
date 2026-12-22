# -*- coding: utf-8 -*-
"""tl.trans — переходы между мирами. Каждый устроен через самолётик и технику следующего мира."""
from .base import *
from . import plane
@functools.lru_cache(None)
def nz(seed=0, cell=180, ax=1., ay=1., oct=5): return fbm(W, H, cell, oct, 300 + seed, ax, ay)
YY, XX = np.mgrid[0:H, 0:W].astype(F)
def pxy(T): p = plane.pos(T); return W / 2 + p[0] / p[2] * plane.FPX, H / 2 - p[1] / p[2] * plane.FPX
def wet(A, B, u, T):
    """тушь -> акварель: самолётик роняет краску, вода расходится по рисунку пером"""
    ox, oy = 1330, 540; d = np.hypot(XX - ox, (YY - oy) * 1.15); R = d / 1500 + (nz(1, 260) - .5) * .62 + (nz(2, 44) - .5) * .16; r = -.20 + 1.62 * u ** 1.25; m = np.clip((r - R) / .012, 0, 1); beh = np.clip((r - R) / .30, 0, 1); e = np.exp(-((r - R - .018) / .016) ** 2) * m; e2 = np.exp(-np.clip(r - R, 0, 9) / .10) * m
    hue = nz(3, 340)[..., None]; pig = np.where(hue > .5, lerp(np.array(hx('#7cc0e6'), F), np.array(hx('#f3a0bb'), F), np.clip((hue - .5) * 6, 0, 1)), lerp(np.array(hx('#7cc0e6'), F), np.array(hx('#f6cf7a'), F), np.clip((.5 - hue) * 6, 0, 1))); wash = .985 * pig ** (.35 + .9 * e2[..., None] + 1.1 * e[..., None]); k = np.clip(beh * 1.35 - .12, 0, 1)[..., None]; ink = np.clip(A / .93, 0, 1) ** (1 - .92 * np.clip(beh * 1.2, 0, 1))[..., None]; X = (wash * (1 - k) + B * k) * lerp(ink, 1., np.clip(beh * 1.6 - .6, 0, 1)[..., None]); return A * (1 - m[..., None]) + X * m[..., None]
def peel(A, B, u, T):
    """акварельный лист отгибается вслед за самолётиком, под ним — пластилин"""
    a = math.radians(208); n = np.array([math.cos(a), math.sin(a)], F); c0 = np.array([W, H]) @ n; c1 = np.array([0., 0.]) @ n; R = 150.; k = u * u * (3 - 2 * u) * .55 + u * .45; c = lerp(c0 - 30, c1 + R * 1.7, k); s = XX * n[0] + YY * n[1]; d = s - c
    X = B.copy(); sh = np.exp(-np.clip(-d - R * .85, 0, 999) / 95) * (d < 0) * .55 * min(1, u * 6); X *= (1 - sh)[..., None]                       # тень листа на нижнем мире
    fl = d >= 0; X = np.where(fl[..., None], A, X); sh2 = np.exp(-np.clip(d - R * .92, 0, 999) / 60) * (d > 0) * .34; X = np.where(fl[..., None], X * (1 - sh2)[..., None], X)
    q = np.clip(d / R, -1, 1); th1 = np.arcsin(-q); ins = np.abs(d) < R; m1 = ins & (d < 0)          # нижняя четверть свёртка: лицевая сторона уходит вверх
    def smp(src): return cv2.remap(A, (XX + (src - s) * n[0]).astype(F), (YY + (src - s) * n[1]).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    th2 = math.pi + np.arcsin(q); s2 = c - R * th2; ex = (s2 > c0 - 0) & ins; bx = XX + (s2 - s) * n[0]; by = YY + (s2 - s) * n[1]; ex = ins & (bx > 0) & (bx < W) & (by > 0) & (by < H)
    bk = smp(s2); bk = np.array(hx('#f7f1e4'), F) * (.88 + .12 * bk) * (.62 + .44 * np.clip(np.cos(np.arcsin(q) + .55), 0, 1))[..., None] + (np.exp(-((q + .42) / .16) ** 2) * .10)[..., None]
    s1 = c - R * th1; f1 = smp(s1) * (.55 + .45 * np.cos(th1))[..., None]; fx, fy = XX + (s1 - s) * n[0], YY + (s1 - s) * n[1]; e1 = m1 & (fx > 0) & (fx < W) & (fy > 0) & (fy < H); X = np.where(e1[..., None], f1, X); X = np.where(ex[..., None], bk, X); return X
def cut(A, B, u, T):
    """самолётик режет картинку, как ножницы: сперва тонкий разрез, потом половины расходятся"""
    f = 560 + 70 * np.sin(XX[0] * .0042 + .5) + 26 * np.sin(XX[0] * .011); cx = pxy(T)[0] + 60; cx = max(cx, lerp(-40, W + 120, inv(0, .66, u))); op = inv(.44, 1., u); x = XX[0]; D = 46 * np.clip((cx - x) / W, 0, 1) ** 1.5 + op ** 2.1 * (760 + 330 * (1 - x / W)); D = D.astype(F); X = B.copy(); wd = np.clip(D / 14, 0, 1)
    for sg in (-1, 1):                        # -1 — верхняя половина, 1 — нижняя
        ys = YY - sg * D[None]; e = (f[None] - ys) * -sg; al = np.clip(e + .5, 0, 1); dy = np.clip(-e, 0, 9999); sh = np.exp(-dy / (10 + 34 * op + 14 * wd[None])) * (.55 if sg < 0 else .38) * wd[None] * (al < 1); X = X * (1 - sh)[..., None]; src = cv2.remap(A, XX, ys.astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); ed = np.clip((7 - e) / 1.5, 0, 1) * wd[None]; src = src * (1 - ed[..., None]) + np.array(hx('#fffaf0'), F) * ed[..., None]; in_ = np.exp(-np.clip(e - 7, 0, 99) / 5) * .22 * wd[None]; src = src * (1 - in_ * (e > 7))[..., None]; al = al * ((ys > -1) & (ys < H)); X = X * (1 - al[..., None]) + src * al[..., None]
    return X
def hoop(A, B, u, T, ctr):
    """пяльцы раскрываются вокруг самолётика, внутри — вышитый мир"""
    x0, y0 = ctr; k = u * u * (3 - 2 * u); r = lerp(60, 1420, k ** 1.25); cx, cy = lerp(x0, W / 2, k), lerp(y0, H / 2, k); z = lerp(1.35, 1., k); M = np.float32([[z, 0, cx - z * lerp(x0, W / 2, k)], [0, z, cy - z * lerp(y0, H / 2, k)]]); Bz = cv2.warpAffine(B, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) if z > 1.002 else B; d = np.hypot(XX - cx, YY - cy); w = lerp(20, 52, k)
    m = np.clip(r - d + .5, 0, 1)[..., None]; sh = np.exp(-np.clip(d - r - w, 0, 999) / 40) * .5; X = A * (1 - sh)[..., None]; Bi = Bz * (1 - .45 * np.exp(-np.clip(r - d, 0, 999) / 26))[..., None]; X = X * (1 - m) + Bi * m; v = (d - r) / w; ring = np.clip(np.minimum(v * w + 1, (1 - v) * w + 1), 0, 1); an = np.arctan2(YY - cy, XX - cx); gr = .5 + .5 * np.sin(d * .55 + 5 * np.sin(an * 3) + nz(7, 60) * 9); ny = np.sqrt(np.clip(1 - (2 * v - 1) ** 2, 0, 1)); lg = .58 + .42 * ny + .22 * (2 * v - 1) * np.cos(an + 2.2); col = (np.array(hx('#c98f55'), F) * (1 - .25 * gr[..., None]) + .02) * lg[..., None] + (ny ** 24 * .16)[..., None]
    groove = np.exp(-((v - .5) / .05) ** 2) * .45; col = col * (1 - groove)[..., None]; X = X * (1 - ring[..., None]) + col * ring[..., None]; ang = -math.pi / 2 + .25; sx, sy = cx + (r + w * .8) * math.cos(ang), cy + (r + w * .8) * math.sin(ang)
    return X
def unravel(A, B, u, T):
    """вышивка распускается по ниткам, нитки тянутся за самолётиком (справа налево)"""
    rh = 8; n = H // rh; r = np.random.default_rng(5); j = r.uniform(0, 1, n); px, py = pxy(T); fr = lerp(W + 140, -260, u ** .92); yc = (np.arange(n) + .5) * rh; lag = 150 * np.abs((yc - py) / H) ** 1.3 * 1.6 + 170 * j; xb = fr + lag; m = np.clip((xb[(YY[:, 0] / rh).astype(int).clip(0, n - 1)][:, None] - XX) / 4 + .5, 0, 1)[..., None]; gap = (np.arange(H) % rh) / rh; near = np.clip(1 - (xb[(YY[:, 0] / rh).astype(int).clip(0, n - 1)][:, None] - XX) / 240, 0, 1); hole = np.clip((np.abs(gap - .5)[:, None] * 2 - (1.12 - .55 * near)) / .18, 0, 1)[..., None] * .8; m2 = m * (1 - hole); sh = np.exp(-np.clip(XX - xb[(YY[:, 0] / rh).astype(int).clip(0, n - 1)][:, None], 0, 999) / 22)[..., None] * .4 * (1 - m)
    X = B * (1 - m2) * (1 - sh) + A * m2; o = np.dstack([q8(X), np.full((H, W), 255, np.uint8)]).copy(); c = surf(o).getCanvas(); tl = plane.frame(T); q = tl[0] + tl[1] @ np.array([0, -.05, -.9]); tx, ty = W / 2 + q[0] / q[2] * plane.FPX, H / 2 - q[1] / q[2] * plane.FPX
    for i in range(n):
        x, y = xb[i], yc[i]
        if not (-30 < x < W + 30) or i % 2: continue
        col = A[int(y), int(np.clip(x - 14, 0, W - 1))]; b = ((x + tx) / 2 + 60 * math.sin(i * 1.7 + T * 9), lerp(y, ty, .35) + 46 * math.sin(i * 2.3 + T * 12)); L = [(x, y), (lerp(x, b[0], .5), y + 14 * math.sin(i + T * 14)), b, (tx + 8 * math.sin(i), ty + 8 * math.cos(i * 1.3))]
        if i % 4 == 0 or x < tx: p = curve(L, False); c.drawPath(tr(p, xf(3, 5)), paint('#000000', .30, w=4.5, blur_=2)); c.drawPath(p, paint(tuple(float(v) for v in col * .82), 1, w=5)); c.drawPath(tr(p, xf(-.6, -1.2)), paint(tuple(float(v) for v in np.clip(col * 1.25, 0, 1)), .8, w=1.8))
        else: L2 = [(x, y), (x + 22, y + 8 * math.sin(i * 2 + T * 15)), (x + 46 + 26 * j[i], y + 20 * math.sin(i * 1.3 + T * 11))]; c.drawPath(curve(L2, False), paint(tuple(float(v) for v in col * .9), 1, w=4.5))
    return o[..., :3].astype(F) / 255.
def dust(A, B, u, T):
    """меловая пыль сдувается ветром от самолётика, проступают мазки рассвета"""
    st = nz(11, 300, 3.2, .16, 5); R = XX / W * .78 + np.abs(YY - 520) / H * .22 + (st - .5) * .75 + (nz(12, 90) - .5) * .12; r = -.32 + 1.72 * u; m = np.clip((r - R) / .05, 0, 1); nr = np.exp(-((R - r - .03) / .10) ** 2); sx = (nr * 70).astype(F); As = cv2.remap(A, XX - sx, YY + (nz(13, 260) - .5) * sx * .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); As = As * (1 - .3 * nr[..., None]) + (nr * .15 * (.4 + nz(14, 6, oct=2)))[..., None] * np.array([.95, .92, .85], F); X = As * (1 - m[..., None]) + B * m[..., None]; o = np.dstack([q8(X), np.full((H, W), 255, np.uint8)]).copy(); c = surf(o).getCanvas()
    for i in range(240):
        t0 = rnd(i, 1, 0, .85); a = (u - t0) / .32
        if 0 < a < 1: y = rnd(i, 2, 0, H); xx = (t0 * 1.72 - .32 + rnd(i, 4, -.12, .12)) / .78 * W; x = xx + 520 * a + 60 * math.sin(i); c.drawCircle(x, y + 60 * math.sin(a * 5 + i) - 40 * a, rnd(i, 3, 1.5, 5.5) * (1 - a * .5), paint(['#fff6dc', '#ffe27a', '#8fd0e8', '#ff9aa8'][i % 4], .85 * math.sin(a * math.pi)))
    return o[..., :3].astype(F) / 255.
