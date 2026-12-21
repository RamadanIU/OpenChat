# -*- coding: utf-8 -*-
"""lum.gb — G-буфер: детали рисуются с объёмом (нормали), затем освещаются любым светом.
Так герои получают мягкий объём, контровой свет, отсвет фонаря, светлячков и луча маяка."""
from .base import *

class Light:
    """key/rim — направления (x вправо, y вниз, z к зрителю); цвета линейные множители"""
    def __init__(s, key=(-.5, -.6, .6), kc=(1.1, 1., .85), sky=(.35, .42, .55), gnd=(.25, .2, .18), rim=(.8, -.4), rc=(.6, .6, .7),
                 points=(), rp=2.2, wrap=.25, gain=1.0):
        s.key, s.kc, s.sky, s.gnd, s.rim, s.rc, s.points, s.rp, s.wrap, s.gain = key, kc, sky, gnd, rim, rc, list(points), rp, wrap, gain
    def copy(s, **k):
        o = Light(); o.__dict__.update(s.__dict__); o.points = list(s.points); o.__dict__.update(k); return o
    def mix(s, o, k):
        f = lambda a, b: tuple(lerp(x, y, k) for x, y in zip(a, b))
        return Light(f(s.key, o.key), f(s.kc, o.kc), f(s.sky, o.sky), f(s.gnd, o.gnd), f(s.rim, o.rim), f(s.rc, o.rc),
                     s.points + o.points, lerp(s.rp, o.rp, k), lerp(s.wrap, o.wrap, k), lerp(s.gain, o.gain, k))

class GB:
    def __init__(s, w, h, ox=0., oy=0.):
        """буфер w×h, его левый верхний угол в мировых px = (ox, oy)"""
        s.w, s.h, s.ox, s.oy = int(w), int(h), ox, oy
        s.alb = np.zeros((s.h, s.w, 3), F); s.n = np.zeros((s.h, s.w, 3), F); s.n[..., 2] = 1
        s.a = np.zeros((s.h, s.w), F); s.ao = np.ones((s.h, s.w), F); s.em = np.zeros((s.h, s.w, 3), F); s.has_em = False
        s.spec = np.zeros((s.h, s.w), F)

    def add(s, path, col, R=20., M=None, deco=None, bump=None, bk=1.0, ao=.4, aos=9., aod=(0, 3), flat=1.0, emis=None, spec=0., soft=.3,
            alpha=1.0, tilt=(0, 0)):
        """path — фигура, R — радиус скругления объёма (px), deco(cv) — рисунок поверх цвета, bump(cv) — рельеф
        (серым: 128=ноль, светлее=выше), ao — тень-касание на нижние слои, emis — свечение, tilt — общий наклон плоскости"""
        path = path if isinstance(path, list) else [path]
        if M is not None: path = [skia.Path(q) for q in path]; [q.transform(M) for q in path]; sc = abs(M.getScaleX() * M.getScaleY() - M.getSkewX() * M.getSkewY()) ** .5; R *= sc; aos *= sc; aod = (aod[0] * sc, aod[1] * sc)
        b = path[0].getBounds(); b = skia.Rect(b.left(), b.top(), b.right(), b.bottom()); pad = 3
        for q in path[1:]: b.join(q.getBounds())
        x0, y0 = max(0, int(b.left() - s.ox) - pad), max(0, int(b.top() - s.oy) - pad)
        x1, y1 = min(s.w, int(b.right() - s.ox) + pad + 2), min(s.h, int(b.bottom() - s.oy) + pad + 2)
        if x1 - x0 < 2 or y1 - y0 < 2: return
        w, h = x1 - x0, y1 - y0; offx, offy = x0 + s.ox, y0 + s.oy
        m8 = raster(w, h, lambda c: [c.drawPath(q, paint((1, 1, 1))) for q in path], 1, offx, offy)[..., 3]
        m = m8.astype(F) * (alpha / 255.)
        sl = (slice(y0, y1), slice(x0, x1))
        if ao > 0 and s.a.any():
            p = int(aos * 2.2) + 2; ax0, ay0 = max(0, x0 - p), max(0, y0 - p); ax1, ay1 = min(s.w, x1 + p), min(s.h, y1 + p)
            big = np.zeros((ay1 - ay0, ax1 - ax0), F); big[y0 - ay0:y1 - ay0, x0 - ax0:x1 - ax0] = m
            big = cv2.warpAffine(big, np.float32([[1, 0, aod[0]], [0, 1, aod[1]]]), (big.shape[1], big.shape[0]))
            s.ao[ay0:ay1, ax0:ax1] *= 1 - ao * np.minimum(1, blur(big, aos) * 1.35)
        d = cv2.distanceTransform((m8 > 127).astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
        d = blur(np.minimum(d, R * 1.6), max(.8, R * soft))
        gx = cv2.Sobel(d, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(d, cv2.CV_32F, 0, 1, ksize=3)
        l = np.sqrt(gx * gx + gy * gy) + 1e-4; ti = np.clip(1 - d / R, 0, 1) * flat
        k = ti * np.minimum(1, l / 2.0) / l; nx = -gx * k + tilt[0]; ny = -gy * k + tilt[1]
        if bump is not None:
            bm = np.full((h, w, 4), 0, np.uint8); bm[..., :3] = 128; bm[..., 3] = 255
            sf = surf(bm); c = sf.getCanvas(); c.translate(-offx, -offy)
            if M is not None: c.concat(M)
            bump(c); hh = blur(bm[..., 0].astype(F), .8) / 255.
            nx = nx - cv2.Sobel(hh, cv2.CV_32F, 1, 0, ksize=3) * bk; ny = ny - cv2.Sobel(hh, cv2.CV_32F, 0, 1, ksize=3) * bk
        r2 = nx * nx + ny * ny; over = np.sqrt(np.maximum(r2, 1e-6)); lim = np.minimum(1, .97 / over)
        nx, ny = nx * lim, ny * lim; nz = np.sqrt(np.maximum(1 - nx * nx - ny * ny, .02))
        m3 = m[..., None]
        if deco is not None or not isinstance(col, (str, tuple)):
            base = np.zeros((h, w, 4), np.uint8); sf = surf(base); c = sf.getCanvas(); c.translate(-offx, -offy)
            if M is not None: c.concat(M)
            if isinstance(col, (str, tuple)): c.drawColor(sk(col))
            else: c.drawPaint(col)
            if deco: deco(c)
            colr = base[..., :3].astype(F) / 255.
        else: colr = np.array(hx(col), F)
        s.alb[sl] = s.alb[sl] * (1 - m3) + colr * m3
        nn = np.stack([nx, ny, nz], -1); s.n[sl] = s.n[sl] * (1 - m3) + nn * m3
        s.ao[sl] = s.ao[sl] * (1 - m) + m; s.a[sl] = s.a[sl] + (1 - s.a[sl]) * m
        s.spec[sl] = s.spec[sl] * (1 - m) + spec * m
        if emis is not None or s.has_em:
            e = np.array(hx(emis), F) if emis is not None else np.zeros(3, F)
            s.em[sl] = s.em[sl] * (1 - m3) + e * m3; s.has_em = True

    def deco(s, draw, M=None):
        """рисунок поверх уже нарисованного (только цвет, форма и объём прежние)"""
        def f(c):
            if M is not None: c.concat(M)
            draw(c)
        o = raster(s.w, s.h, f, 1, s.ox, s.oy).astype(F) / 255.
        s.alb = s.alb * (1 - o[..., 3:]) + o[..., :3]

    def shade(s, L, brush=.10, seed=0):
        """-> premul uint8 RGBA"""
        A = s.a; n = s.n
        if brush:
            bt = brush_tex(); hh, ww = A.shape; ry = -(-hh // 1024); rx = -(-ww // 1024)
            b2 = np.tile(bt, (ry, rx, 1))[:hh, :ww] if (ry > 1 or rx > 1) else bt[:hh, :ww]
            nx = n[..., 0] + b2[..., 0] * brush; ny = n[..., 1] + b2[..., 1] * brush
        else: nx, ny = n[..., 0], n[..., 1]
        nz = n[..., 2]
        kx, ky, kz = np.array(L.key, F) / (np.linalg.norm(L.key) + 1e-6)
        kd = np.clip((nx * kx + ny * ky + nz * kz + L.wrap) / (1 + L.wrap), 0, 1); kd = kd * kd * (3 - 2 * kd) * .5 + kd * .5
        hemi = np.clip(.5 - .5 * ny, 0, 1)
        al = s.alb * s.alb; ao = s.ao
        lit = np.empty(al.shape, F)
        for i in range(3): lit[..., i] = (L.gnd[i] + (L.sky[i] - L.gnd[i]) * hemi) * ao + L.kc[i] * kd * (.35 + .65 * ao)
        rx_, ry_ = L.rim; rl = math.hypot(rx_, ry_) or 1
        fr = np.clip(1.02 - nz, 0, 1) ** L.rp * np.clip((nx * rx_ + ny * ry_) / rl + .1, 0, 1) * (.4 + .6 * ao)
        add = np.zeros(al.shape, F)
        for i in range(3): add[..., i] = fr * L.rc[i] * (.25 + .75 * al[..., i])
        if L.points:
            hh, ww = A.shape; yy, xx = np.mgrid[0:hh, 0:ww].astype(F); xx += s.ox; yy += s.oy
            for (px, py, pz, pc, pr) in L.points:
                dx, dy = px - xx, py - yy; d2 = dx * dx + dy * dy + pz * pz; di = np.sqrt(d2)
                nd = np.clip((nx * dx + ny * dy + nz * pz) / di * .85 + .15, 0, 1); at = nd * (pr * pr) / (d2 + pr * pr * .6)
                at = at * (.5 + .5 * ao)
                for i in range(3): lit[..., i] += pc[i] * at
        sp = s.spec
        if sp.any():
            hv = np.array((kx, ky, kz + 1), F); hv /= np.linalg.norm(hv)
            q = np.clip(nx * hv[0] + ny * hv[1] + nz * hv[2], 0, 1) ** 26 * sp
            for i in range(3): add[..., i] += q * L.kc[i]
        c = al * lit * L.gain + add
        if s.has_em: c += s.em * s.em
        c = np.sqrt(np.clip(c, 0, 1.6)); c = np.where(c > .82, .82 + (c - .82) * .5, c)
        o = np.empty((s.h, s.w, 4), np.uint8); a3 = A[..., None]
        o[..., :3] = np.clip(c * a3 * 255 + .5, 0, 255); o[..., 3] = np.clip(A * 255 + .5, 0, 255)
        o[..., :3] = np.minimum(o[..., :3], o[..., 3:]); return o
