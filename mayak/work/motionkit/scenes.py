# -*- coding: utf-8 -*-
"""motionkit.scenes: фоны — улицы, дома, рынок, двор, интерьеры, природа. С параллаксом.

    from motionkit.scenes import Scene, SCENES
    sc = Scene('village_street', tod='day', seed=3)     # tod: day | golden | dawn | night
    sc.bg(cv, cam_x, t)          # фон (рисовать первым)
    ... герои: x_экрана = x_мира - cam_x, ноги на sc.ground ...
    sc.fg(cv, cam_x, t)          # передний план (поверх героев: кусты, края, колонны)

Мир шире экрана (sc.width, по умолчанию 3840): камера cam_x от 0 до sc.width-1920.
Точки интереса мира: sc.spots (например sc.spots['door'] — x двери дома).
Все цвета проходят через тон времени суток и текущий стиль (core.use_style).
"""
import math
from contextlib import contextmanager
import skia
from .core import (use_style, W, H, S, C, fill, stroke, shape, limb, taper, circle, oval, rect, poly, line, path_smooth,
                   path_poly, path_oval, path_circle, path_rrect, path_arch, shade, mix, rgb, lerp, clamp01, noise1,
                   rnd, radial_glow, vgradient, ground_shadow, band, smooth)
from . import props as PR

INTERIORS = ('majlis', 'kitchen', 'bedroom', 'classroom')

TOD = {
    'day':    dict(sky=('#79b4da', '#d5ebf0'), sun='#fff6d5', tint=None, k=0.0, dark=1.0, sunpos=(.78, .2), haze='#e9eef0'),
    'golden': dict(sky=('#e8875a', '#fbd59c'), sun='#ffe6a8', tint='#ff9a5a', k=.16, dark=.97, sunpos=(.82, .55), haze='#f6c79a'),
    'dawn':   dict(sky=('#8ea6d4', '#f6cdb3'), sun='#fff0d0', tint='#f2b0a0', k=.1, dark=.97, sunpos=(.18, .62), haze='#efd2c4'),
    'night':  dict(sky=('#0e1834', '#2d406e'), sun='#f5efd8', tint='#3a4c8c', k=.42, dark=.62, sunpos=(.8, .17), haze='#3a4a78'),
}


class Ctx:
    def __init__(self, tod):
        self.tod = tod; self.P = TOD[tod]; self.night = tod == 'night'

    def A(self, c, k=1.0):
        """Цвет сцены. Тон времени суток накладывается общим фильтром стиля (см. Scene.actors)."""
        return rgb(c)


# ---------------------------------------------------------------- небо и дали
def sky(cv, X, t, horizon=760, sun=True, clouds=True, cam=0):
    P = X.P
    pg = skia.Paint(AntiAlias=True)
    pg.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, horizon + 40)],
                                                [C(P['sky'][0], raw=True), C(P['sky'][1], raw=True)]))
    cv.drawRect(skia.Rect(0, 0, W, horizon + 40), pg)
    cv.drawRect(skia.Rect(0, horizon + 39, W, H), fill(P['sky'][1], raw=True))
    sx, sy = P['sunpos'][0] * W, P['sunpos'][1] * horizon
    if sun:
        if X.night:
            radial_glow(cv, sx, sy, 160, '#c9d4ff', .25)
            cv.drawCircle(sx, sy, 46, fill(P['sun'], raw=True))
            cv.drawCircle(sx + 20, sy - 12, 42, fill(P['sky'][0], raw=True))          # полумесяц
            for i in range(90):
                x = rnd(i, 11, 0, W); y = rnd(i, 12, 0, horizon * .85); r = rnd(i, 13, .8, 2.4)
                a = .45 + .35 * math.sin(t * rnd(i, 14, .5, 1.3) + i)       # мягкое мерцание
                cv.drawCircle(x, y, r, fill('#ffffff', a, raw=True))
        else:
            radial_glow(cv, sx, sy, 260, P['sun'], .55)
            cv.drawCircle(sx, sy, 58, fill(P['sun'], raw=True))
    if clouds and not X.night:
        for i in range(6):
            cx = (rnd(i, 21, 0, W * 1.4) - cam * .05 + t * rnd(i, 22, 4, 10)) % (W + 600) - 300
            cy = rnd(i, 23, 80, horizon * .45); sc = rnd(i, 24, .6, 1.3)
            col = shade(X.A('#ffffff', .6), 1.0)
            for j, (dx, dy, r) in enumerate(((-60, 10, 40), (-20, -10, 55), (35, -2, 48), (80, 14, 34), (10, 18, 50))):
                cv.drawCircle(cx + dx * sc, cy + dy * sc, r * sc, fill(col, .85))


def hills(cv, X, y, color, amp=60, freq=.003, seed=0, cam=0, par=.3, bottom=H):
    p = skia.Path(); p.moveTo(0, bottom)
    for xx in range(0, W + 41, 40):
        wx = xx + cam * par
        yy = y - amp * (.6 * math.sin(wx * freq + seed) + .4 * math.sin(wx * freq * 2.3 + seed * 1.7))
        p.lineTo(xx, yy)
    p.lineTo(W, bottom); p.close()
    shape(cv, p, X.A(color), outline=False)
    if S().outline > 0:
        q = skia.Path(); first = True
        for xx in range(0, W + 41, 40):
            wx = xx + cam * par
            yy = y - amp * (.6 * math.sin(wx * freq + seed) + .4 * math.sin(wx * freq * 2.3 + seed * 1.7))
            (q.moveTo if first else q.lineTo)(xx, yy); first = False
        cv.drawPath(q, stroke(S().ink, S().outline * .6, .5))


def mesas(cv, X, y, color, cam=0, par=.08, seed=0):
    for i in range(5):
        x = (rnd(i, seed + 31, 0, W * 1.6) - cam * par) % (W + 800) - 400
        w = rnd(i, seed + 32, 220, 480); h = rnd(i, seed + 33, 60, 150)
        poly(cv, [(x - w / 2, y), (x - w / 2 + 40, y - h), (x + w / 2 - 50, y - h * .92), (x + w / 2, y)], X.A(color), outline=False)


def city_silhouette(cv, X, y, color, cam=0, par=.15, seed=0, lights=None):
    lights = X.night if lights is None else lights
    col = X.A(color)
    for i in range(26):
        x = (rnd(i, seed + 41, 0, W * 2) - cam * par) % (W + 600) - 300
        w = rnd(i, seed + 42, 70, 160); h = rnd(i, seed + 43, 50, 150)
        rect(cv, x, y - h, x + w, y + 2, col, outline=False, shade_on=False)
        if rnd(i, seed + 44) > .82:
            cv.drawCircle(x + w / 2, y - h, w * .32, fill(col))
        if rnd(i, seed + 45) > .9:
            rect(cv, x + w * .7, y - h - 120, x + w * .7 + 18, y - h, col, outline=False, shade_on=False)
            cv.drawCircle(x + w * .7 + 9, y - h - 122, 12, fill(col))
        if lights:
            for j in range(3):
                if rnd(i * 7 + j, seed + 46) > .55:
                    wx = x + w * (.2 + .25 * j); wy = y - h * .6
                    cv.drawRect(skia.Rect(wx, wy, wx + 9, wy + 12), fill('#ffd27a', .85, raw=True))


# ---------------------------------------------------------------- земля
def ground(cv, X, gy, kind='sand', cam=0, seed=0):
    cols = {'sand': ('#e3c38f', '#d4ae78'), 'grass': ('#93b86a', '#7ea35a'), 'street': ('#d6bf98', '#c7ad84'),
            'dirt': ('#c9a77a', '#b8936a'), 'tiles': ('#e6d6b8', '#cdb994'), 'beach': ('#efd9a8', '#e2c58e')}[kind]
    vgradient(cv, 0, gy - 2, W, H, X.A(cols[0]), X.A(cols[1]))
    if kind in ('sand', 'beach', 'dirt'):
        for i in range(30):
            x = (rnd(i, seed + 51, 0, W * 2) - cam) % (W + 200) - 100; y = gy + rnd(i, seed + 52, 20, H - gy - 10)
            w = rnd(i, seed + 53, 30, 90)
            p = skia.Path(); p.moveTo(x - w, y); p.quadTo(x, y - 6, x + w, y)
            cv.drawPath(p, stroke(X.A(shade(cols[1], .92)), 2.5, .6))
    elif kind == 'grass':
        for i in range(70):
            x = (rnd(i, seed + 54, 0, W * 2) - cam) % (W + 100) - 50; y = gy + rnd(i, seed + 55, 10, H - gy)
            for j in range(3):
                cv.drawLine(x + j * 4, y, x + j * 4 + (j - 1) * 5, y - 12 - j % 2 * 5, stroke(X.A('#6f9a4e'), 2.4))
    elif kind == 'street':
        for row in range(6):
            y = gy + 18 + row * row * 9 + row * 14; hgt = 10 + row * 4
            off = (row % 2) * 40
            for i in range(-1, 30):
                x = (i * (80 + row * 14) + off - cam) % (W + 200) - 100
                cv.drawPath(path_rrect(x, y, x + 64 + row * 12, y + hgt, 6), fill(X.A(shade(cols[1], .95)), .55))
    elif kind == 'tiles':
        for row in range(8):
            y = gy + row * (12 + row * 6)
            cv.drawLine(0, y, W, y, stroke(X.A(shade(cols[1], .9)), 2))
        for i in range(-20, 21):
            x0 = W / 2 + i * 90 - (cam % 90)
            cv.drawLine(x0, gy, W / 2 + (x0 - W / 2) * 2.4, H, stroke(X.A(shade(cols[1], .9)), 2))
    cv.drawRect(skia.Rect(0, gy - 3, W, gy + 6), fill(X.A(shade(cols[0], .9)), .5))


# ---------------------------------------------------------------- природа
def palm(cv, X, x, gy, h=420, t=0, lean=6, seed=0):
    sw = 3 * math.sin(t * .8 + seed) + lean
    top = (x + math.sin(math.radians(sw)) * h, gy - math.cos(math.radians(sw)) * h)
    mid = (x + (top[0] - x) * .4 + 18, gy - h * .5)
    band(cv, [(x, gy), mid, top], h * .075, h * .045, X.A('#8a6a48'))
    for i in range(7):
        yy = lerp(gy, top[1], (i + .5) / 8); xx = lerp(x, top[0], (i + .5) / 8) + 8 * math.sin(i)
        cv.drawLine(xx - h * .035, yy, xx + h * .035, yy - 6, stroke(X.A('#6f5238'), 3, .6))
    for i in range(9):
        a = -170 + i * 40 + 6 * math.sin(t * 1.1 + i + seed); L = h * rnd(i, seed + 61, .38, .5)
        r = math.radians(a)
        tip = (top[0] + math.cos(r) * L, top[1] + math.sin(r) * L * .7 + L * .35)
        ctrl = (top[0] + math.cos(r) * L * .55, top[1] + math.sin(r) * L * .55 - L * .12)
        band(cv, [top, ctrl, tip], h * .05, h * .008, X.A(shade('#5f8f45', 1 - .07 * (i % 3))))
    for i in range(5):
        circle(cv, top[0] - 16 + i * 8, top[1] + 14 + (i % 2) * 6, h * .016, X.A('#a8582a'), outline=False)


def tree(cv, X, x, gy, h=360, t=0, kind='round', fruit=None, seed=0):
    """kind: round (лиственное), olive (олива), cypress (кипарис), lemon (с плодами)."""
    trunk = X.A('#7a5638'); leaf = X.A({'round': '#6e9d4f', 'olive': '#8ea36a', 'cypress': '#4f7a46', 'lemon': '#5f9447'}[kind])
    sw = 2 * math.sin(t * .7 + seed)
    if kind == 'cypress':
        band(cv, [(x, gy), (x, gy - h * .2)], h * .06, h * .05, trunk)
        shape(cv, path_smooth([(x, gy - h * 1.0 + sw), (x + h * .14, gy - h * .5), (x + h * .1, gy - h * .15),
                                (x - h * .1, gy - h * .15), (x - h * .14, gy - h * .5)], True, .7), leaf)
        return
    band(cv, [(x, gy), (x - 10, gy - h * .35), (x + sw, gy - h * .6)], h * .09, h * .05, trunk)
    for i in range(3):
        a = -50 + i * 50; limb(cv, [(x + sw, gy - h * .55), (x + sw + math.sin(math.radians(a)) * h * .2, gy - h * .75)], h * .025, trunk)
    blobs = [(-.2, -.75, .26), (.18, -.78, .25), (0, -.95, .28), (-.3, -.6, .18), (.3, -.62, .19), (0, -.68, .25)]
    for i, (bx, by, r) in enumerate(blobs):
        circle(cv, x + bx * h + sw * (1 + by), gy + by * h, r * h * (.85 if kind == 'olive' else 1), shade(leaf, 1 - .05 * (i % 3)))
    if fruit or kind == 'lemon':
        fc = X.A(fruit or '#f2d24a')
        for i in range(9):
            fx = x + rnd(i, seed + 71, -.35, .35) * h + sw; fy = gy - rnd(i, seed + 72, .58, 1.05) * h
            circle(cv, fx, fy, h * .024, fc, outline=False)


def bush(cv, X, x, gy, s=1.0, col='#6e9d4f', flowers=None, seed=0):
    col = X.A(col)
    for i, (bx, by, r) in enumerate(((-40, -30, 34), (0, -44, 42), (42, -28, 32), (-10, -20, 30), (25, -18, 26))):
        circle(cv, x + bx * s, gy + by * s, r * s, shade(col, 1 - .05 * (i % 3)))
    if flowers:
        for i in range(6):
            circle(cv, x + rnd(i, seed + 81, -55, 55) * s, gy - rnd(i, seed + 82, 15, 70) * s, 5 * s, X.A(flowers), outline=False)


def grass_tufts(cv, X, x0, x1, gy, t=0, n=14, col='#7ea35a', seed=0, h=34):
    for i in range(n):
        x = lerp(x0, x1, rnd(i, seed + 91)); hh = h * rnd(i, seed + 92, .6, 1.2)
        for j in range(5):
            a = (j - 2) * 14 + 5 * math.sin(t * 1.4 + i + j)
            tip = (x + math.sin(math.radians(a)) * hh, gy - math.cos(math.radians(a)) * hh)
            band(cv, [(x + (j - 2) * 3, gy), ((x + tip[0]) / 2, (gy + tip[1]) / 2 - 4), tip], 5, 1, X.A(shade(col, 1 - .06 * (j % 2))), outline=False)


def pond(cv, X, x, gy, w=420, d=70, t=0):
    oval(cv, x, gy + d * .5, w / 2 + 14, d / 2 + 8, X.A('#c8a87a'), outline=False)
    oval(cv, x, gy + d * .5, w / 2, d / 2, X.A('#5aa7c9'))
    for i in range(4):
        ph = (t * .3 + i / 4) % 1
        cv.drawPath(path_oval(x + (i - 1.5) * w * .18, gy + d * .5, w * .06 + ph * 30, d * .06 + ph * 6), stroke('#ffffff', 2, .5 * (1 - ph), raw=True))


# ---------------------------------------------------------------- постройки
def house(cv, X, x, gy, w=420, h=300, wall='#d9b98c', door_col='#7a4a2a', door_open=0.0, windows=2, style='parapet',
          door=True, door_x=.5, awning=None, lamp=False, t=0, seed=0, steps=True, plants=True):
    """Глинобитный дом. style: parapet (зубцы), flat, dome, tower. door_open 0..1."""
    wc = X.A(wall); x0 = x - w / 2
    if style == 'tower':
        rect(cv, x0 + w * .62, gy - h * 1.45, x0 + w * .95, gy - h * .9, shade(wc, .95), r=4)
    if style == 'dome':
        cv.save(); oval(cv, x, gy - h, w * .28, w * .22, shade(wc, 1.04)); cv.restore()
    rect(cv, x0, gy - h, x0 + w, gy, wc, r=6)
    # фактура штукатурки
    for i in range(10):
        px = x0 + rnd(i, seed + 101, 10, w - 30); py = gy - rnd(i, seed + 102, 20, h - 20)
        cv.drawPath(path_oval(px, py, rnd(i, seed + 103, 8, 22), 3), fill(shade(wc, .93), .7))
    cv.drawRect(skia.Rect(x0, gy - 24, x0 + w, gy), fill(shade(wc, .88), .9))
    if style == 'parapet':
        n = max(3, int(w / 48))
        for i in range(n):
            cx = x0 + (i + .5) * w / n
            poly(cv, [(cx - 14, gy - h + 1), (cx + 14, gy - h + 1), (cx, gy - h - 22)], shade(wc, .97))
        cv.drawRect(skia.Rect(x0, gy - h, x0 + w, gy - h + 10), fill(shade(wc, .9)))
        for sx in (x0 + w * .15, x0 + w * .85):
            rect(cv, sx - 5, gy - h + 18, sx + 5, gy - h + 34, X.A('#7a5638'), r=2)     # водостоки
    elif style == 'flat':
        rect(cv, x0 - 8, gy - h - 6, x0 + w + 8, gy - h + 8, shade(wc, .93), r=3)
    # окна
    dx = x0 + w * door_x
    slots = [x0 + w * (k + .5) / (windows + 1) for k in range(windows + 1)]
    slots = sorted(slots, key=lambda v: abs(v - dx))[1:windows + 1] if door else slots[:windows]
    for k, wx in enumerate(slots):
        ww, wh = min(70, w * .16), min(90, h * .3); wy = gy - h * .72
        lit = X.night and rnd(k, seed + 104) > .3
        shape(cv, path_arch(wx - ww / 2 - 6, wy - 6, wx + ww / 2 + 6, wy + wh + 6), shade(wc, .86))
        shape(cv, path_arch(wx - ww / 2, wy, wx + ww / 2, wy + wh), X.A('#ffd88a', .3) if lit else X.A('#3b3a45'))
        if lit: radial_glow(cv, wx, wy + wh / 2, ww * 1.6, '#ffcf70', .3)
        cv.save(); cv.clipPath(path_arch(wx - ww / 2, wy, wx + ww / 2, wy + wh), doAntiAlias=True)
        lat = X.A('#8a5a34')
        for j in range(-6, 7):
            cv.drawLine(wx + j * 12 - wh, wy, wx + j * 12 + wh, wy + wh * 2, stroke(lat, 3))
            cv.drawLine(wx + j * 12 + wh, wy, wx + j * 12 - wh, wy + wh * 2, stroke(lat, 3))
        cv.restore()
        rect(cv, wx - ww / 2 - 10, wy + wh, wx + ww / 2 + 10, wy + wh + 10, shade(wc, .85), r=3)
    if door:
        dw, dh = min(120, w * .3), min(200, h * .66)
        frame = path_arch(dx - dw / 2 - 12, gy - dh - 12, dx + dw / 2 + 12, gy)
        shape(cv, frame, shade(wc, .84))
        inner = path_arch(dx - dw / 2, gy - dh, dx + dw / 2, gy)
        cv.drawPath(inner, fill(X.A('#2a1d16') if not X.night else '#ffcf70'))
        if X.night and door_open > 0: radial_glow(cv, dx, gy - dh / 2, dw * 1.5 * door_open, '#ffcf70', .35)
        # створка открывается: сжимается к левому краю
        k = 1 - door_open * .85
        cv.save(); cv.clipPath(inner, doAntiAlias=True)
        leaf = path_poly([(dx - dw / 2, gy - dh - dw), (dx - dw / 2 + dw * k, gy - dh - dw + dw * .1 * door_open),
                          (dx - dw / 2 + dw * k, gy), (dx - dw / 2, gy)])
        shape(cv, leaf, X.A(door_col))
        for j in range(1, 4):
            xx = dx - dw / 2 + dw * k * j / 4; cv.drawLine(xx, gy - dh - dw, xx, gy, stroke(X.A(shade(door_col, .8)), 2))
        for j in range(3):
            for i2 in range(2):
                cv.drawCircle(dx - dw / 2 + dw * k * (.25 + .5 * i2), gy - dh * (.25 + .3 * j), 3.2, fill(X.A('#d9b45a')))
        cv.restore()
        if door_open < .5: circle(cv, dx - dw / 2 + dw * k * .85, gy - dh * .45, 5, X.A('#d9b45a'))
        if steps:
            rect(cv, dx - dw / 2 - 26, gy - 10, dx + dw / 2 + 26, gy + 4, shade(wc, .8), r=3)
    if awning:
        a = X.A(awning)
        shape(cv, path_poly([(dx - 110, gy - h * .78 - 30), (dx + 110, gy - h * .78 - 30), (dx + 130, gy - h * .78 + 20),
                             (dx - 130, gy - h * .78 + 20)]), a)
        for j in range(-4, 5):
            if j % 2: cv.drawPath(path_poly([(dx + j * 24, gy - h * .78 - 30), (dx + j * 24 + 24, gy - h * .78 - 30),
                                             (dx + j * 28 + 28, gy - h * .78 + 20), (dx + j * 28, gy - h * .78 + 20)]), fill(shade(a, 1.3), .8))
    if lamp:
        PR.lantern(cv, dx + 95, gy - h * .62, .9, t, lit=X.night, hang=True)
    if plants:
        PR.pot_plant(cv, x0 + 40, gy, .9, t, flower=X.A('#e45b4a') if seed % 2 else None)


def mosque(cv, X, x, gy, s=1.0, wall='#efe4cf', dome='#7fae9c', far=False):
    """Мечеть — только уважительно, без надписей. far=True — силуэт вдали."""
    wc = X.A(wall); dc = X.A(dome)
    if far:
        wc = X.A(mix(wall, X.P['haze'], .45)); dc = X.A(mix(dome, X.P['haze'], .45))
    sx = lambda v: x + v * s; sy = lambda v: gy - v * s
    rect(cv, sx(-260), sy(220), sx(260), gy, wc, r=6)
    rect(cv, sx(-110), sy(300), sx(110), sy(210), wc, r=6)
    shape(cv, path_smooth([(sx(-120), sy(300)), (sx(-110), sy(380)), (sx(-55), sy(450)), (sx(0), sy(480)), (sx(55), sy(450)),
                           (sx(110), sy(380)), (sx(120), sy(300))], True, .5), dc)
    rect(cv, sx(-3), sy(540), sx(3), sy(478), X.A('#d9b45a'))
    cv.drawCircle(sx(0), sy(545), 7 * s, fill(X.A('#d9b45a')))
    for mx in (-320, 320):
        rect(cv, sx(mx - 22), sy(520), sx(mx + 22), gy, wc, r=4)
        rect(cv, sx(mx - 30), sy(420), sx(mx + 30), sy(400), shade(wc, .9), r=3)
        poly(cv, [(sx(mx - 24), sy(520)), (sx(mx + 24), sy(520)), (sx(mx), sy(580))], dc)
    for i in range(-2, 3):
        ax = sx(i * 90)
        shape(cv, path_arch(ax - 30 * s, sy(160), ax + 30 * s, gy), X.A('#3b3a45') if not X.night else '#ffd38a')
    cv.drawRect(skia.Rect(sx(-260), sy(225), sx(260), sy(210)), fill(shade(wc, .9)))


def well(cv, X, x, gy, s=1.0, t=0, rope=0.0):
    """Колодец: каменное кольцо, деревянная рама, ведро. rope 0..1 — ведро опущено."""
    st = X.A('#b8ab96')
    for sx in (-80, 80): rect(cv, x + (sx - 6) * s, gy - 220 * s, x + (sx + 6) * s, gy - 90 * s, X.A('#7a5638'), r=3)
    rect(cv, x - 96 * s, gy - 228 * s, x + 96 * s, gy - 214 * s, X.A('#8a6440'), r=4)
    cv.drawLine(x, gy - 214 * s, x, gy - (150 - 60 * rope) * s, stroke(X.A('#6b5038'), 3 * s))
    if rope < .6: PR.bucket(cv, x, gy - (100 - 60 * rope) * s, .7 * s, t, shadow=False)
    shape(cv, path_smooth([(x - 100 * s, gy), (x - 104 * s, gy - 70 * s), (x - 95 * s, gy - 100 * s), (x + 95 * s, gy - 100 * s),
                           (x + 104 * s, gy - 70 * s), (x + 100 * s, gy)], True, .3), st)
    oval(cv, x, gy - 100 * s, 95 * s, 14 * s, X.A('#3b3a45'), outline=False)
    for r in range(3):
        for i in range(6):
            bx = x - 90 * s + i * 34 * s + (r % 2) * 17 * s
            cv.drawPath(path_rrect(bx, gy - (88 - r * 28) * s, bx + 28 * s, gy - (66 - r * 28) * s, 5 * s), stroke(shade(st, .85), 2))


def stall(cv, X, x, gy, s=1.0, awning=('#d9533e', '#f2e6cf'), goods='fruit', t=0, seed=0):
    """Прилавок на рынке. goods: fruit | cloth | pots | bread | dates."""
    a1, a2 = X.A(awning[0]), X.A(awning[1]); wood = X.A('#8a5a34')
    for px in (-150, 150): rect(cv, x + (px - 6) * s, gy - 300 * s, x + (px + 6) * s, gy, wood, r=3)
    # навес полосами, с волной
    top = gy - 300 * s
    for i in range(8):
        x0 = x - 170 * s + i * 42.5 * s
        shape(cv, path_poly([(x0, top - 30 * s), (x0 + 42.5 * s, top - 30 * s), (x0 + 42.5 * s, top + 20 * s), (x0, top + 20 * s)]),
              a1 if i % 2 == 0 else a2, outline=False)
    for i in range(8):
        cx = x - 170 * s + (i + .5) * 42.5 * s
        cv.drawCircle(cx, top + 20 * s, 21 * s, fill(a1 if i % 2 == 0 else a2))
    if S().outline: cv.drawRect(skia.Rect(x - 170 * s, top - 30 * s, x + 170 * s, top + 20 * s), stroke(S().ink, S().outline))
    rect(cv, x - 165 * s, gy - 110 * s, x + 165 * s, gy, X.A('#a8744a'), r=4)
    for i in range(4): cv.drawLine(x - 165 * s, gy - 110 * s + i * 28 * s, x + 165 * s, gy - 110 * s + i * 28 * s, stroke(shade(X.A('#a8744a'), .8), 2))
    if goods == 'fruit':
        for i, f in enumerate(('#d9452f', '#ef9a2e', '#f2d24a', '#b2283a')):
            PR.basket(cv, x + (-120 + i * 80) * s, gy - 110 * s, .9 * s, t, fruit=X.A(f), shadow=False)
    elif goods == 'dates':
        for i in range(4): PR.plate_dates(cv, x + (-120 + i * 80) * s, gy - 110 * s, 1.1 * s, t, shadow=False)
    elif goods == 'pots':
        for i in range(4): PR.jug(cv, x + (-120 + i * 80) * s, gy - 110 * s, .8 * s, t, col=X.A(['#c46f45', '#b85c3a', '#d08a5a', '#a8603a'][i]), shadow=False)
    elif goods == 'bread':
        for i in range(6): PR.bread(cv, x + (-130 + i * 52) * s, gy - (110 + (i % 2) * 8) * s, 1.0 * s, t, shadow=False)
    elif goods == 'cloth':
        for i, ccol in enumerate(('#3e6b8a', '#c4566a', '#e2b54d', '#5d9c86', '#7b5b44')):
            cx = x + (-130 + i * 65) * s; sw = 4 * math.sin(t * 1.2 + i)
            shape(cv, path_poly([(cx - 24 * s, top + 40 * s), (cx + 24 * s, top + 40 * s), (cx + 24 * s + sw, top + 150 * s), (cx - 24 * s + sw, top + 150 * s)]),
                  X.A(ccol))
            for j in range(4): rect(cv, cx - 26 * s, gy - (126 + j * 14) * s, cx + 26 * s, gy - (114 + j * 14) * s, X.A(shade(ccol, 1 - .06 * j)), r=3)


def fence(cv, X, x0, x1, gy, h=90, col='#9a6a3e'):
    c = X.A(col); n = int((x1 - x0) / 46) + 1
    for i in range(n):
        x = x0 + i * 46; rect(cv, x - 6, gy - h, x + 6, gy, c, r=3)
    for yy in (gy - h * .75, gy - h * .35): rect(cv, x0 - 8, yy - 6, x1 + 8, yy + 6, shade(c, .9), r=3)


def shed(cv, X, x, gy, s=1.0):
    wood = X.A('#9a6a3e')
    rect(cv, x - 150 * s, gy - 190 * s, x + 150 * s, gy, wood, r=4)
    for i in range(12): cv.drawLine(x - 150 * s + i * 25 * s, gy - 190 * s, x - 150 * s + i * 25 * s, gy, stroke(shade(wood, .85), 2))
    poly(cv, [(x - 175 * s, gy - 185 * s), (x + 175 * s, gy - 185 * s), (x + 110 * s, gy - 260 * s), (x - 110 * s, gy - 260 * s)], X.A('#a14e3e'))
    rect(cv, x - 45 * s, gy - 130 * s, x + 45 * s, gy, X.A('#5a3a24'), r=3)


def boat(cv, X, x, y, s=1.0, t=0):
    """Лодка-дау с парусом (на воде), покачивается."""
    cv.save(); cv.translate(x, y + 4 * math.sin(t * 1.1)); cv.rotate(2 * math.sin(t * .9)); cv.scale(s, s)
    shape(cv, path_smooth([(-120, -30), (130, -40), (100, 10), (-90, 10)], True, .3), X.A('#8a5a34'))
    limb(cv, [(0, -30), (0, -230)], 6, X.A('#6b4426'))
    shape(cv, path_poly([(4, -220), (110, -60), (4, -60)]), X.A('#f2e8d4'))
    cv.restore()


# ---------------------------------------------------------------- интерьер
def room(cv, X, floor_y=860, wall='#e9d3ae', wains='#c49a6a', floor='wood', beams=True, cam=0):
    vgradient(cv, 0, 0, W, floor_y, X.A(shade(wall, 1.03)), X.A(shade(wall, .92)))
    for i in range(14):
        px = (rnd(i, 111, 0, W * 1.5) - cam * .9) % (W + 200) - 100; py = rnd(i, 112, 120, floor_y - 160)
        cv.drawPath(path_oval(px, py, rnd(i, 113, 14, 40), 4), fill(X.A(shade(wall, .95)), .6))
    rect(cv, 0, floor_y - 120, W, floor_y, X.A(wains), shade_on=False)
    cv.drawRect(skia.Rect(0, floor_y - 126, W, floor_y - 116), fill(X.A(shade(wains, .8))))
    if beams:
        cv.drawRect(skia.Rect(0, 0, W, 46), fill(X.A('#8a5a34')))
        for i in range(-1, 12):
            x = i * 190 - (cam * .95) % 190
            rect(cv, x, 0, x + 34, 60, X.A('#6b4426'), r=4, shade_on=False)
    fc = {'wood': ('#b07f52', '#8f6440'), 'tiles': ('#e6d6b8', '#cdb994'), 'stone': ('#cfc4b2', '#b3a690'), 'carpet': ('#a8443a', '#8a3530')}[floor]
    vgradient(cv, 0, floor_y, W, H, X.A(fc[0]), X.A(fc[1]))
    if floor == 'wood':
        for i in range(-12, 13):
            x0 = W / 2 + i * 150 - (cam % 150)
            cv.drawLine(x0, floor_y, W / 2 + (x0 - W / 2) * 2.2, H, stroke(X.A(shade(fc[1], .9)), 2, .7))
    elif floor in ('tiles', 'stone'):
        for row in range(7): cv.drawLine(0, floor_y + row * (10 + row * 7), W, floor_y + row * (10 + row * 7), stroke(X.A(shade(fc[1], .9)), 2))
        for i in range(-14, 15):
            x0 = W / 2 + i * 110 - (cam % 110)
            cv.drawLine(x0, floor_y, W / 2 + (x0 - W / 2) * 2.2, H, stroke(X.A(shade(fc[1], .9)), 2))
    cv.drawRect(skia.Rect(0, floor_y, W, floor_y + 14), fill('#000000', .08, raw=True))


def window_in(cv, X, x, y, w=220, h=300, t=0, view='sky', shutters=True, beam=True):
    """Окно в стене изнутри (x — центр, y — верх арки). view: sky | palms | city | night."""
    outer = path_arch(x - w / 2 - 18, y - 18, x + w / 2 + 18, y + h + 18)
    shape(cv, outer, X.A('#c9ab82'))
    inner = path_arch(x - w / 2, y, x + w / 2, y + h)
    cv.save(); cv.clipPath(inner, doAntiAlias=True)
    P = X.P
    pg = skia.Paint(AntiAlias=True)
    pg.setShader(skia.GradientShader.MakeLinear([skia.Point(0, y), skia.Point(0, y + h)],
                                                [C(P['sky'][0], raw=True), C(P['sky'][1], raw=True)]))
    cv.drawRect(skia.Rect(x - w, y, x + w, y + h), pg)
    if X.night:
        for i in range(14): cv.drawCircle(x + rnd(i, 121, -w / 2, w / 2), y + rnd(i, 122, 10, h * .6), 1.6, fill('#ffffff', .7, raw=True))
        cv.drawCircle(x + w * .2, y + h * .25, 18, fill(P['sun'], raw=True)); cv.drawCircle(x + w * .2 + 8, y + h * .25 - 5, 16, fill(P['sky'][0], raw=True))
    if view in ('palms', 'sky', 'city', 'night'):
        hills(cv, X, y + h * .85, '#d9b98c' if view != 'night' else '#2a3558', amp=12, freq=.02, seed=x * .01, bottom=y + h + 10)
    if view == 'palms':
        palm(cv, X, x - w * .25, y + h, h * .7, t, seed=1); palm(cv, X, x + w * .3, y + h + 10, h * .55, t, lean=-8, seed=2)
    if view == 'city':
        for i in range(5): rect(cv, x - w / 2 + i * w / 5, y + h * (.55 + .1 * (i % 2)), x - w / 2 + (i + .9) * w / 5, y + h, X.A('#d9b98c'), outline=False)
    cv.restore()
    cv.drawPath(inner, stroke(X.A('#8a5a34'), 8))
    cv.drawLine(x, y + w * .1, x, y + h, stroke(X.A('#8a5a34'), 6))
    rect(cv, x - w / 2 - 26, y + h, x + w / 2 + 26, y + h + 16, X.A('#b8956a'), r=3)
    if shutters:
        for sd in (-1, 1):
            sx0 = x + sd * (w / 2 + 18); sx1 = sx0 + sd * w * .32
            shape(cv, path_poly([(sx0, y + w * .2), (sx1, y + w * .25), (sx1, y + h - 5), (sx0, y + h)]), X.A('#6f8f7a'))
            for j in range(6):
                yy = y + w * .25 + j * (h - w * .25) / 6 + 10; cv.drawLine(sx0, yy, sx1, yy + 4, stroke(X.A('#5a7864'), 2))
    if beam and not X.night:
        p = skia.Paint(AntiAlias=True)
        p.setShader(skia.GradientShader.MakeLinear([skia.Point(x, y + h), skia.Point(x + 260, H)],
                                                   [C('#fff4d0', .28), C('#fff4d0', 0)]))
        cv.drawPath(path_poly([(x - w / 2, y + h * .2), (x + w / 2, y + h * .2), (x + w / 2 + 360, H), (x - w / 2 + 160, H)]), p)


def niche(cv, X, x, y, w=120, h=170, item='jug', t=0):
    """Арочная ниша в стене с предметом (jug|lantern|book|teapot|plant)."""
    shape(cv, path_arch(x - w / 2, y, x + w / 2, y + h), X.A('#cdb08a'))
    cv.drawPath(path_arch(x - w / 2 + 8, y + 8, x + w / 2 - 8, y + h), fill(X.A('#b8956a')))
    f = {'jug': PR.jug, 'lantern': PR.lantern, 'book': PR.book, 'teapot': PR.teapot, 'plant': PR.pot_plant}[item]
    f(cv, x, y + h - 2, .8, t, shadow=False, lit=X.night) if item == 'lantern' else f(cv, x, y + h - 2, .8, t, shadow=False)


def shelf(cv, X, x, y, w=320, items=('jug', 'book', 'teapot', 'bowl'), t=0):
    rect(cv, x - w / 2, y, x + w / 2, y + 14, X.A('#8a5a34'), r=3)
    for sx in (-w / 2 + 20, w / 2 - 20): poly(cv, [(x + sx - 8, y + 14), (x + sx + 8, y + 14), (x + sx, y + 40)], X.A('#7a4f2e'))
    for i, it in enumerate(items):
        PR.prop(cv, it, x - w / 2 + (i + .5) * w / len(items), y, .7, t, shadow=False)


def curtain(cv, X, x0, x1, y0, y1, col='#a8443a', t=0, open_=0.0):
    c = X.A(col); w = (x1 - x0) / 2 * (1 - .7 * open_)
    for sd, xa in ((1, x0), (-1, x1)):
        pts = [(xa, y0), (xa + sd * w, y0)]
        for j in range(6):
            yy = lerp(y0, y1, (j + 1) / 6); pts.append((xa + sd * (w * (1 - .3 * j / 6)) + 6 * math.sin(t * 1.2 + j), yy))
        pts.append((xa, y1))
        shape(cv, path_poly(pts), c)
        for j in range(1, 4): cv.drawLine(xa + sd * w * j / 4, y0, xa + sd * w * j / 4 * .9, y1, stroke(shade(c, .85), 3, .7))


def door_in(cv, X, x, gy, w=150, h=300, open_=0.0, col='#7a4a2a'):
    shape(cv, path_arch(x - w / 2 - 16, gy - h - 16, x + w / 2 + 16, gy), X.A('#b8956a'))
    inner = path_arch(x - w / 2, gy - h, x + w / 2, gy)
    cv.drawPath(inner, fill(X.A('#e9d9b8') if not X.night else X.A('#1d2440')))
    k = 1 - .85 * open_
    cv.save(); cv.clipPath(inner, doAntiAlias=True)
    shape(cv, path_poly([(x - w / 2, gy - h - w), (x - w / 2 + w * k, gy - h - w), (x - w / 2 + w * k, gy), (x - w / 2, gy)]), X.A(col))
    for j in range(1, 3): rect(cv, x - w / 2 + w * k * .15, gy - h * (.35 + .4 * (j - 1)) - 50, x - w / 2 + w * k * .85, gy - h * (.35 + .4 * (j - 1)) + 30, X.A(shade(col, .9)), r=6)
    cv.restore()
    if open_ < .5: circle(cv, x - w / 2 + w * k * .85, gy - h * .45, 6, X.A('#d9b45a'))


def blackboard(cv, X, x, y, w=520, h=260):
    """Пустая доска (без надписей — мел рисует сцена сама, если нужно)."""
    rect(cv, x - w / 2 - 14, y - 14, x + w / 2 + 14, y + h + 14, X.A('#8a5a34'), r=6)
    rect(cv, x - w / 2, y, x + w / 2, y + h, X.A('#2f5546'), r=3, shade_on=False)
    for i in range(5): cv.drawPath(path_oval(x + rnd(i, 131, -w / 2.5, w / 2.5), y + rnd(i, 132, 30, h - 30), rnd(i, 133, 30, 80), 6), fill('#ffffff', .05, raw=True))
    rect(cv, x - w / 2, y + h + 8, x + w / 2, y + h + 18, X.A('#7a4f2e'), r=3)


def desk(cv, X, x, gy, s=1.0):
    """Низкая парта ученика (сидят на полу/коленях)."""
    PR.low_table(cv, x, gy, s, w=170, col=X.A('#9a6a3e'))


# ---------------------------------------------------------------- сцены
class Scene:
    """Готовый фон. kind — из SCENES. opts: door_open, rope, view, wall, floor, lights ..."""
    def __init__(self, kind, tod='day', seed=0, width=3840, **opts):
        self.kind, self.seed, self.width, self.opts = kind, seed, width, opts
        self.X = Ctx(tod); self.tod = tod
        fn_bg, fn_fg, gy, desc = SCENES[kind]
        self.ground, self._bg, self._fg = opts.get('ground', gy), fn_bg, fn_fg
        self.spots = {}
        if kind in ('house_front',): self.spots['door'] = width / 2
        if kind == 'village_street': self.spots.update(door=1200, door2=2650)
        if kind in ('courtyard', 'farm', 'oasis'): self.spots['well'] = width / 2 + 300 if kind != 'oasis' else width / 2

    def tod_style(self):
        st = S(); P = self.X.P
        if not P['tint']: return st
        if self.X.night and self.kind in INTERIORS:     # вечер в доме: тёплый свет ламп, а не синева улицы
            return st.copy(tint='#d09a60', tint_k=.22, val=st.val * .86)
        return st.copy(tint=P['tint'], tint_k=P['k'], val=st.val * P['dark'])

    @contextmanager
    def actors(self):
        """with sc.actors(): рисуй героев, животных и предметы — они получат тот же свет (вечер, ночь)."""
        old = S(); use_style(self.tod_style())
        try: yield
        finally: use_style(old)

    def center(self):
        """Камера по центру мира (кадр по умолчанию)."""
        return (self.width - W) / 2

    def bg(self, cv, cam=None, t=0.0):
        cam = self.center() if cam is None else cam
        with self.actors(): self._bg(self, cv, cam, t)

    def fg(self, cv, cam=None, t=0.0):
        cam = self.center() if cam is None else cam
        if self._fg:
            with self.actors(): self._fg(self, cv, cam, t)

    def sx(self, world_x, cam):
        return world_x - cam


def _world(cv, cam):
    cv.save(); cv.translate(-cam, 0)


def _bg_desert(sc, cv, cam, t):
    X = sc.X; gy = sc.ground
    sky(cv, X, t, gy - 120, cam=cam)
    mesas(cv, X, gy - 150, mix('#c9906a', X.P['haze'], .35), cam)
    hills(cv, X, gy - 120, '#e8c898', 40, .002, sc.seed, cam, .15)
    hills(cv, X, gy - 50, '#e2bd88', 55, .0028, sc.seed + 2, cam, .4)
    ground(cv, X, gy, 'sand', cam, sc.seed)
    _world(cv, cam)
    for i in range(6):
        PR.rock(cv, rnd(i, sc.seed + 141, 100, sc.width), gy + rnd(i, sc.seed + 142, 20, 120), rnd(i, sc.seed + 143, .6, 1.4), seed=i)
    for i in range(3):
        palm(cv, X, rnd(i, sc.seed + 144, 300, sc.width - 300), gy - 6, rnd(i, sc.seed + 145, 300, 420), t, seed=i)
    cv.restore()


def _fg_desert(sc, cv, cam, t):
    X = sc.X
    hills(cv, X, H + 30, '#d9b47e', 30, .004, sc.seed + 5, cam, 1.3)
    _world(cv, cam * 1.3)
    grass_tufts(cv, X, 0, sc.width * 1.4, H - 6, t, 10, '#a8a058', sc.seed)
    cv.restore()


def _bg_oasis(sc, cv, cam, t):
    X = sc.X; gy = sc.ground
    sky(cv, X, t, gy - 120, cam=cam)
    mesas(cv, X, gy - 150, mix('#c9906a', X.P['haze'], .35), cam)
    hills(cv, X, gy - 80, '#e2bd88', 45, .0025, sc.seed, cam, .3)
    ground(cv, X, gy, 'sand', cam, sc.seed)
    _world(cv, cam)
    cx = sc.width / 2
    grass_tufts(cv, X, cx - 500, cx + 500, gy + 10, t, 22, '#7ea35a', sc.seed)
    for i, (dx, hh, ln) in enumerate(((-480, 460, 8), (-330, 380, -4), (380, 500, -10), (560, 360, 6), (-700, 330, 4))):
        palm(cv, X, cx + dx, gy + 4, hh, t, ln, seed=i)
    pond(cv, X, cx, gy + 40, 560, 90, t)
    cv.restore()


def _bg_street(sc, cv, cam, t):
    X = sc.X; gy = sc.ground
    sky(cv, X, t, gy - 200, cam=cam)
    city_silhouette(cv, X, gy - 300, mix('#cfa883', X.P['haze'], .4), cam, .15, sc.seed)
    _world(cv, cam * .5)
    for i in range(7):
        x = 200 + i * 520; mosq = (i == 3 and sc.opts.get('mosque', True))
        if mosq: mosque(cv, X, x, gy - 230, .45, far=True)
        else: house(cv, X, x, gy - 230, 380, rnd(i, sc.seed + 151, 160, 230), mix('#d4b088', X.P['haze'], .3), door=False, windows=3,
                    style='flat' if i % 2 else 'parapet', seed=i, plants=False)
    cv.restore()
    vgradient(cv, 0, gy - 232, W, gy, X.A('#c9ad84'), X.A('#d2b78e'))
    ground(cv, X, gy, 'street', cam, sc.seed)
    _world(cv, cam)
    walls = ['#dcbb8e', '#e4c9a0', '#d2ab7e', '#e8d2ae', '#d8b48a']
    xs = [350, 820, 1200, 1700, 2200, 2650, 3150, 3600]
    for i, x in enumerate(xs):
        w = 420 if x not in (1200, 2650) else 460
        dopen = sc.opts.get('door_open', 0.0) if x == 1200 else 0.0
        house(cv, X, x, gy, w, rnd(i, sc.seed + 152, 300, 380), walls[i % len(walls)], door=(i % 3 != 2) or x in (1200, 2650),
              door_open=dopen, windows=2, style=['parapet', 'flat', 'tower', 'parapet', 'dome'][i % 5],
              awning=(['#c4566a', '#3e6b8a', '#5d9c86'][i % 3] if i % 4 == 1 else None), lamp=(i % 2 == 0), t=t, seed=i + sc.seed)
    cv.restore()


def _fg_street(sc, cv, cam, t):
    X = sc.X
    _world(cv, cam * 1.25)
    for i in range(5):
        x = 200 + i * 900
        PR.pot_plant(cv, x, H + 10, 1.7, t, flower=X.A('#e45b4a') if i % 2 else None, col=X.A('#b85c3a'))
    cv.restore()


def _bg_market(sc, cv, cam, t):
    X = sc.X; gy = sc.ground
    sky(cv, X, t, gy - 250, cam=cam)
    city_silhouette(cv, X, gy - 330, mix('#cfa883', X.P['haze'], .4), cam, .12, sc.seed)
    _world(cv, cam * .6)
    for i in range(8):
        house(cv, X, 150 + i * 460, gy - 160, 440, rnd(i, sc.seed + 161, 260, 340), ['#dcbb8e', '#e4c9a0', '#d2ab7e'][i % 3],
              door=i % 2 == 0, windows=2, style=['parapet', 'flat', 'dome'][i % 3], seed=i, plants=False, steps=False)
    cv.restore()
    vgradient(cv, 0, gy - 162, W, gy, X.A('#c9ad84'), X.A('#d2b78e'))
    ground(cv, X, gy - 80, 'street', cam, sc.seed)
    _world(cv, cam)
    goods = ['fruit', 'cloth', 'pots', 'dates', 'bread', 'fruit', 'cloth', 'dates']
    aw = [('#d9533e', '#f2e6cf'), ('#3e6b8a', '#f2e6cf'), ('#5d9c86', '#f2e6cf'), ('#e2b54d', '#8a4a2a'), ('#c4566a', '#f6efe0')]
    for i in range(8):
        stall(cv, X, 260 + i * 460, gy - 75, .92, aw[i % 5], goods[i], t, i)
        if i % 2: PR.sack(cv, 260 + i * 460 + 195, gy - 50, .9, t)
        else: PR.crate(cv, 260 + i * 460 + 200, gy - 50, .9, t, fill_=['apple', 'orange', 'lemon', 'pomegranate'][i % 4])
    cv.restore()


def _bg_house_front(sc, cv, cam, t):
    X = sc.X; gy = sc.ground
    sky(cv, X, t, gy - 200, cam=cam)
    hills(cv, X, gy - 200, mix('#d9b98c', X.P['haze'], .4), 40, .002, sc.seed, cam, .1)
    _world(cv, cam * .5)
    for i in range(6): house(cv, X, 300 + i * 620, gy - 160, 360, 200, mix('#d4b088', X.P['haze'], .3), door=False, windows=2, seed=i, plants=False)
    cv.restore()
    ground(cv, X, gy, 'dirt', cam, sc.seed)
    _world(cv, cam)
    cx = sc.width / 2
    palm(cv, X, cx - 620, gy, 520, t, 6, 1); palm(cv, X, cx + 700, gy, 460, t, -7, 2)
    house(cv, X, cx, gy, 900, 520, sc.opts.get('wall', '#dcbb8e'), door_open=sc.opts.get('door_open', 0.0), windows=2,
          style='parapet', lamp=True, t=t, seed=sc.seed, plants=False)
    PR.bench(cv, cx + 300, gy + 6, 1.0, t)
    PR.pot_plant(cv, cx - 230, gy + 4, 1.1, t, flower=X.A('#e45b4a')); PR.pot_plant(cv, cx + 180, gy + 4, 1.0, t)
    PR.sandals(cv, cx - 60, gy + 14, 1.0)
    cv.restore()


def _bg_courtyard(sc, cv, cam, t):
    X = sc.X; gy = sc.ground
    sky(cv, X, t, 300, cam=cam, clouds=True)
    _world(cv, cam * .85)
    wall = X.A('#e4c9a0')
    rect(cv, -200, 260, sc.width + 200, gy, wall, shade_on=False)
    for i in range(14):
        ax = i * 300
        shape(cv, path_arch(ax + 40, 420, ax + 260, gy - 10), X.A('#b8956a'))
        cv.drawPath(path_arch(ax + 58, 438, ax + 242, gy - 10), fill(X.A('#8a6a4a') if not X.night else X.A('#2a3050')))
        rect(cv, ax + 20, 400, ax + 40, gy, shade(wall, .95), r=4)
    rect(cv, -200, 240, sc.width + 200, 280, shade(wall, .9), shade_on=False)
    cv.restore()
    ground(cv, X, gy, 'tiles', cam, sc.seed)
    _world(cv, cam)
    cx = sc.width / 2
    tree(cv, X, cx - 500, gy + 20, 420, t, 'lemon', seed=1); tree(cv, X, cx + 900, gy + 20, 380, t, 'olive', seed=2)
    well(cv, X, cx + 300, gy + 40, 1.0, t, sc.opts.get('rope', 0.0))
    for i in range(4): PR.pot_plant(cv, cx - 900 + i * 600, gy + 10, 1.1, t, flower=X.A(['#e45b4a', '#f2d24a', None, '#c4566a'][i]) if i != 2 else None)
    cv.restore()


def _interior(sc, cv, cam, t, floor='wood', wall='#e9d3ae', wains='#c49a6a'):
    X = sc.X; room(cv, X, sc.ground, sc.opts.get('wall', wall), sc.opts.get('wains', wains), sc.opts.get('floor', floor), True, cam)


def _bg_majlis(sc, cv, cam, t):
    X = sc.X; gy = sc.ground; _interior(sc, cv, cam, t, 'stone')
    _world(cv, cam * .9)
    window_in(cv, X, 700, 230, 230, 320, t, sc.opts.get('view', 'palms'))
    window_in(cv, X, 1900, 230, 230, 320, t, sc.opts.get('view', 'palms'))
    niche(cv, X, 1300, 300, 130, 190, 'lantern', t); niche(cv, X, 2500, 300, 130, 190, 'teapot', t)
    shelf(cv, X, 2950, 380, 360, ('jug', 'book', 'teapot', 'bowl'), t)
    for i in range(10):
        PR.cushion(cv, 200 + i * 300, gy + 4, 1.6, t, col=X.A(['#a8443a', '#3e6b5a', '#2f4a62'][i % 3]), col2=X.A('#e2b54d'))
    cv.restore()
    _world(cv, cam)
    PR.rug(cv, sc.width / 2, H - 20, 3.2, t, w=330)
    PR.lantern(cv, sc.width / 2 - 600, 40, 1.1, t, lit=True, hang=True)
    PR.lantern(cv, sc.width / 2 + 600, 40, 1.1, t, lit=True, hang=True)
    cv.restore()
    if X.night:
        cv.drawRect(skia.Rect(0, 0, W, H), fill('#2a1a3a', .10, raw=True))


def _bg_kitchen(sc, cv, cam, t):
    X = sc.X; gy = sc.ground; _interior(sc, cv, cam, t, 'tiles', '#efdcb8', '#b8956a')
    _world(cv, cam * .9)
    window_in(cv, X, 1200, 220, 220, 260, t, sc.opts.get('view', 'sky'))
    for i in range(2): shelf(cv, X, 500, 300 + i * 150, 420, (('jug', 'bowl', 'honey_jar', 'milk_jar'), ('pot', 'basket', 'jug'))[i], t)
    # тандыр (глиняная печь)
    tx = 2000
    shape(cv, path_smooth([(tx - 150, gy), (tx - 140, gy - 200), (tx - 80, gy - 270), (tx + 80, gy - 270), (tx + 140, gy - 200), (tx + 150, gy)], True, .5), X.A('#c98a5a'))
    oval(cv, tx, gy - 268, 80, 16, X.A('#4a2a1a'))
    shape(cv, path_arch(tx - 50, gy - 120, tx + 50, gy), X.A('#3a1d12'))
    radial_glow(cv, tx, gy - 50, 120, '#ff9a3a', .25 + .05 * math.sin(t * 3))
    rect(cv, 2500, gy - 190, 3300, gy, X.A('#a8744a'), r=6)
    rect(cv, 2480, gy - 210, 3320, gy - 186, X.A('#d8c3a0'), r=4)
    PR.pot(cv, 2650, gy - 210, 1.0, t, steam=True); PR.bowl(cv, 2850, gy - 210, 1.2, t); PR.bread(cv, 3000, gy - 210, 1.2, t)
    PR.jug(cv, 3150, gy - 210, .9, t)
    cv.restore()


def _bg_bedroom(sc, cv, cam, t):
    X = sc.X; gy = sc.ground; _interior(sc, cv, cam, t, 'wood', '#dfe3d3', '#9fb0a0')
    _world(cv, cam * .9)
    window_in(cv, X, 1500, 230, 240, 320, t, 'night' if X.night else 'sky')
    curtain(cv, X, 1330, 1670, 210, 600, '#5a7aa0', t, sc.opts.get('curtain', .3))
    shelf(cv, X, 700, 360, 320, ('book', 'book', 'toy_camel', 'pot_plant'), t)
    PR.wall_clock(cv, 2300, 300, 1.4, t)
    cv.restore()
    _world(cv, cam)
    PR.rug(cv, sc.width / 2 + 200, H - 40, 2.4, t, col=X.A('#3e6b8a'), col2=X.A('#e2b54d'), col3=X.A('#a8443a'))
    if sc.opts.get('bed', True): PR.bed(cv, 1250, gy + 10, 1.25, t)
    PR.chest(cv, 2900, gy + 6, 1.4, t)
    PR.oil_lamp(cv, 2900, gy - 62, 1.3, t, lit=X.night)
    cv.restore()
    if X.night: cv.drawRect(skia.Rect(0, 0, W, H), fill('#1a1838', .16, raw=True))


def _bg_classroom(sc, cv, cam, t):
    X = sc.X; gy = sc.ground; _interior(sc, cv, cam, t, 'stone', '#efe2c4', '#b89a72')
    _world(cv, cam * .9)
    blackboard(cv, X, 1300, 230, 620, 280)
    window_in(cv, X, 2300, 230, 220, 300, t, 'palms'); window_in(cv, X, 400, 230, 220, 300, t, 'sky')
    shelf(cv, X, 2900, 300, 380, ('book', 'book', 'book', 'book_stand'), t)
    shelf(cv, X, 2900, 450, 380, ('book', 'jug', 'book', 'pot_plant'), t)
    cv.restore()



def _fg_classroom(sc, cv, cam, t):
    if sc.opts.get('desks', True):
        _world(cv, cam * 1.1)
        for i in range(5): desk(cv, sc.X, 700 + i * 620, H + 40, 1.5)
        cv.restore()


def _bg_mosque_yard(sc, cv, cam, t):
    X = sc.X; gy = sc.ground
    sky(cv, X, t, gy - 100, cam=cam)
    _world(cv, cam * .35)
    mosque(cv, X, 1300, gy - 120, 1.15)
    for i in range(6): tree(cv, X, 200 + i * 560, gy - 110, 300, t, 'cypress', seed=i)
    cv.restore()
    vgradient(cv, 0, gy - 122, W, gy, X.A('#9fb57a'), X.A('#93ab6e'))
    ground(cv, X, gy, 'tiles', cam, sc.seed)
    _world(cv, cam)
    for i in range(5): tree(cv, X, 300 + i * 850, gy + 30, 360, t, 'round', seed=i + 3)
    for i in range(8): bush(cv, X, 150 + i * 480, gy + 60, .9, flowers='#e45b4a' if i % 2 else None, seed=i)
    cv.restore()


def _bg_garden(sc, cv, cam, t):
    X = sc.X; gy = sc.ground
    sky(cv, X, t, gy - 150, cam=cam)
    hills(cv, X, gy - 140, mix('#8fb06a', X.P['haze'], .4), 60, .002, sc.seed, cam, .12)
    hills(cv, X, gy - 60, '#86ab60', 40, .003, sc.seed + 3, cam, .35)
    ground(cv, X, gy, 'grass', cam, sc.seed)
    _world(cv, cam)
    fence(cv, X, 0, sc.width, gy - 30)
    fr = ['#d9452f', '#ef9a2e', '#f2d24a', None, '#b2283a']
    for i in range(8): tree(cv, X, 200 + i * 480, gy - 10, rnd(i, sc.seed + 171, 330, 430), t, 'round', fruit=fr[i % 5], seed=i)
    for i in range(14): PR.flower(cv, 100 + i * 270 + 40 * math.sin(i), gy + 70 + (i % 3) * 30, 1.2, t, col=X.A(['#e45b4a', '#f2d24a', '#c4566a', '#ffffff'][i % 4]))
    cv.restore()


def _fg_garden(sc, cv, cam, t):
    X = sc.X
    _world(cv, cam * 1.3)
    grass_tufts(cv, X, 0, sc.width * 1.4, H + 6, t, 30, '#6f9a4e', sc.seed, 60)
    cv.restore()


def _bg_farm(sc, cv, cam, t):
    X = sc.X; gy = sc.ground
    sky(cv, X, t, gy - 160, cam=cam)
    hills(cv, X, gy - 150, mix('#a3b870', X.P['haze'], .4), 70, .0018, sc.seed, cam, .1)
    hills(cv, X, gy - 70, '#b8c27a', 35, .003, sc.seed + 2, cam, .3)
    _world(cv, cam * .3)
    for r in range(6):
        y = gy - 70 + r * 12; cv.drawLine(-200, y, sc.width, y, stroke(X.A('#9aa85a'), 4, .6))
    cv.restore()
    ground(cv, X, gy, 'dirt', cam, sc.seed)
    _world(cv, cam)
    shed(cv, X, 600, gy, 1.2)
    PR.haystack(cv, 1100, gy + 10, 1.4, t)
    fence(cv, X, 1400, 2600, gy - 10)
    well(cv, X, sc.width / 2 + 300, gy + 30, .9, t)
    PR.water_trough(cv, sc.width / 2 + 600, gy + 40, 1.2, t)
    tree(cv, X, 3300, gy, 420, t, 'olive', seed=4)
    cv.restore()


def _bg_rooftop(sc, cv, cam, t):
    X = sc.X; gy = sc.ground
    sky(cv, X, t, gy - 150, cam=cam)
    city_silhouette(cv, X, gy - 200, '#3a3f5c' if X.night else mix('#cfa883', X.P['haze'], .3), cam, .1, sc.seed, lights=True)
    _world(cv, cam * .25)
    mosque(cv, X, 1500, gy - 200, .55, far=True)
    cv.restore()
    vgradient(cv, 0, gy - 202, W, gy - 20, X.A('#3a3f5c' if X.night else '#cdb08a'), X.A('#30344c' if X.night else '#c2a47c'))
    rect(cv, -10, gy - 30, W + 10, H + 10, X.A('#cdb08a'), shade_on=False)
    _world(cv, cam)
    for i in range(6):
        x0, x1 = 300 + i * 640 - 640, 300 + i * 640
        if i: 
            pth = skia.Path(); pth.moveTo(x0, 120); pth.quadTo((x0 + x1) / 2, 170, x1, 120); cv.drawPath(pth, stroke('#3a2a20', 2))
        PR.lantern(cv, 300 + i * 640, 120, 1.0, t, lit=True, hang=True)
    PR.rug(cv, sc.width / 2, H - 30, 3.0, t)
    cv.restore()


def _fg_rooftop(sc, cv, cam, t):
    X = sc.X
    _world(cv, cam * 1.15)
    rect(cv, -200, H - 70, sc.width * 1.3, H + 10, X.A('#b8956a'), shade_on=False)
    n = int(sc.width * 1.3 / 70)
    for i in range(n): poly(cv, [(i * 70 - 200, H - 69), (i * 70 - 160, H - 69), (i * 70 - 180, H - 100)], X.A('#b8956a'))
    cv.restore()


def _bg_hills(sc, cv, cam, t):
    X = sc.X; gy = sc.ground
    sky(cv, X, t, gy - 200, cam=cam)
    hills(cv, X, gy - 240, mix('#9ab878', X.P['haze'], .5), 90, .0015, sc.seed, cam, .08)
    hills(cv, X, gy - 140, mix('#8db06a', X.P['haze'], .25), 70, .0022, sc.seed + 1, cam, .2)
    hills(cv, X, gy - 50, '#86ab60', 45, .003, sc.seed + 2, cam, .45)
    ground(cv, X, gy, 'grass', cam, sc.seed)
    vgradient(cv, 0, gy + 10, W, gy + 120, X.A('#d9c29a'), X.A('#cdb48a'))
    _world(cv, cam)
    for i in range(7): tree(cv, X, 250 + i * 560, gy - 10, rnd(i, sc.seed + 181, 280, 420), t, ['round', 'olive', 'cypress'][i % 3], seed=i)
    for i in range(6): bush(cv, X, 500 + i * 640, gy + 6, .8, flowers='#f2d24a' if i % 2 else None, seed=i)
    cv.restore()


def _bg_seashore(sc, cv, cam, t):
    X = sc.X; gy = sc.ground
    sky(cv, X, t, gy - 260, cam=cam)
    sea_y = gy - 260
    vgradient(cv, 0, sea_y, W, gy - 40, X.A('#4f9fc4'), X.A('#7cc0d8'))
    for r in range(7):
        y = sea_y + 14 + r * (r + 4) * 4
        for i in range(-1, 14):
            x = (i * 180 - cam * (.15 + .1 * r) + t * 20 * (1 + r * .2)) % (W + 360) - 180
            p = skia.Path(); p.moveTo(x, y); p.quadTo(x + 40, y - 6, x + 80, y)
            cv.drawPath(p, stroke('#ffffff', 2 + r * .4, .35, raw=True))
    _world(cv, cam * .3)
    boat(cv, X, 1400, sea_y + 70, .8, t)
    cv.restore()
    # пена у берега
    p = skia.Path(); p.moveTo(0, gy - 40)
    for xx in range(0, W + 41, 40): p.lineTo(xx, gy - 40 + 8 * math.sin(xx * .01 + t * 1.2))
    p.lineTo(W, H); p.lineTo(0, H); p.close()
    cv.drawPath(p, fill(X.A('#f4f0e6')))
    ground(cv, X, gy - 20, 'beach', cam, sc.seed)
    _world(cv, cam)
    palm(cv, X, 300, gy, 480, t, 10, 1); palm(cv, X, 3500, gy, 520, t, -8, 2)
    for i in range(5): PR.rock(cv, 600 + i * 700, gy + 60, .8, seed=i)
    cv.restore()


SCENES = {
    'desert':        (_bg_desert, _fg_desert, 900, 'пустыня: дюны, столовые горы, редкие пальмы, камни'),
    'oasis':         (_bg_oasis, _fg_desert, 880, 'оазис: пруд, пальмы, трава'),
    'village_street': (_bg_street, _fg_street, 930, 'улица деревни/города: глинобитные дома с дверями (spots door, door2), фонари, мостовая'),
    'market':        (_bg_market, _fg_street, 940, 'рынок (сук): прилавки с фруктами, тканями, кувшинами, финиками, хлебом'),
    'house_front':   (_bg_house_front, None, 940, 'большой дом крупно: дверь в центре мира (door_open), скамья, пальмы'),
    'courtyard':     (_bg_courtyard, None, 900, 'внутренний двор: арки, плитка, колодец (rope), лимонное дерево'),
    'majlis':        (_bg_majlis, None, 880, 'гостиная-маджлис: подушки вдоль стен, ковёр, окна, ниши, фонари'),
    'kitchen':       (_bg_kitchen, None, 880, 'кухня: полки с кувшинами, тандыр, стол с котлом'),
    'bedroom':       (_bg_bedroom, None, 880, 'детская/спальня: окно со шторами, полка, часы, сундук (кровать ставь пропом)'),
    'classroom':     (_bg_classroom, _fg_classroom, 880, 'класс/мактаб: пустая доска, полки с книгами, окна'),
    'mosque_yard':   (_bg_mosque_yard, None, 920, 'двор у мечети (мечеть вдали, уважительно), деревья, кусты'),
    'garden':        (_bg_garden, _fg_garden, 900, 'сад: фруктовые деревья, цветы, забор, трава'),
    'farm':          (_bg_farm, None, 910, 'ферма: сарай, стог, забор, колодец, поилка, поля'),
    'rooftop':       (_bg_rooftop, _fg_rooftop, 900, 'крыша дома вечером/ночью: город, фонари, мечеть вдали'),
    'hills_road':    (_bg_hills, None, 920, 'зелёные холмы и дорога, деревья'),
    'seashore':      (_bg_seashore, None, 920, 'берег моря: волны, лодка-дау, пальмы'),
}
