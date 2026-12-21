# -*- coding: utf-8 -*-
"""motionkit.props: предметы. Каждый предмет рисуется функцией f(cv, x, y, s=1, t=0, **kw),
где (x, y) — точка опоры (низ по центру), s — масштаб (1 = естественный размер рядом со
взрослым ростом ~450 px). Для предмета в руке героя передавай точку кисти и s≈0.8.

    from motionkit.props import prop, PROPS
    prop(cv, 'jug', x, ground_y, s=1.0)
    boy.draw(cv, x, gy, 330, p, held=lambda c, hx, hy: prop(c, 'cup', hx, hy + 14, .8))

Список: PROPS (имя -> (функция, описание)). Надписей и религиозных текстов на предметах нет.
"""
import math
import skia
from .core import (S, fill, stroke, shape, limb, taper, circle, oval, rect, poly, line, path_smooth, path_poly,
                   path_oval, path_circle, path_rrect, path_arch, shade, mix, lerp, clamp01, radial_glow, noise1,
                   ground_shadow, shadow_layer, band)

LWP = 1 / 400.0


class _P:
    def __init__(self, cv, x, y, s, shadow=True, sh_w=40):
        self.cv, self.x, self.y, self.s, self.shadow, self.sh_w = cv, x, y, s, shadow, sh_w

    def __enter__(self):
        if self.shadow and self.sh_w: ground_shadow(self.cv, self.x, self.y, self.sh_w * self.s, self.sh_w * self.s * .18, a=.18)
        self.cv.save(); self.cv.translate(self.x, self.y); self.cv.scale(self.s, self.s)
        self.L = shadow_layer(self.cv, self.s); self.L.__enter__(); return self.cv

    def __exit__(self, *a):
        self.L.__exit__(); self.cv.restore()


LW = 1.0 / 1.0   # предметы рисуются в px при s=1, обводка в px


def jug(cv, x, y, s=1, t=0, col='#c46f45', shadow=True, **k):
    """Глиняный кувшин для воды."""
    with _P(cv, x, y, s, shadow, 26) as c:
        body = path_smooth([(-10, 0), (-26, -22), (-22, -50), (-10, -62), (-8, -78), (8, -78), (10, -62), (22, -50), (26, -22), (10, 0)], True, .6)
        shape(c, body, col, lw=1)
        limb(c, [(16, -66), (34, -60), (26, -38)], 5, shade(col, .85), lw=1)
        oval(c, 0, -78, 10, 3.5, shade(col, .6), lw=1)
        c.drawLine(-22, -44, 22, -44, stroke(shade(col, .8), 3))


def pot(cv, x, y, s=1, t=0, col='#4a4440', steam=False, shadow=True, **k):
    """Котёл/кастрюля (steam=True — пар)."""
    with _P(cv, x, y, s, shadow, 40) as c:
        shape(c, path_smooth([(-34, -40), (34, -40), (30, -8), (20, 0), (-20, 0), (-30, -8)], True, .4), col, lw=1)
        rect(c, -38, -46, 38, -38, shade(col, 1.2), r=3, lw=1)
        for sx in (-44, 44): oval(c, sx, -40, 7, 4, shade(col, .8), lw=1)
        if steam:
            for i in range(3):
                ph = (t * .6 + i / 3) % 1
                c.drawPath(path_circle(-12 + i * 12 + 6 * math.sin(t * 2 + i), -54 - ph * 60, 6 + ph * 8), fill('#ffffff', .35 * (1 - ph)))


def bowl(cv, x, y, s=1, t=0, col='#e8d8b8', food='#d9a441', shadow=True, **k):
    """Миска (food=None — пустая)."""
    with _P(cv, x, y, s, shadow, 24) as c:
        if food: oval(c, 0, -16, 21, 7, food, lw=1)
        shape(c, path_smooth([(-24, -16), (24, -16), (16, -2), (0, 0), (-16, -2)], True, .5), col, lw=1)


def plate_dates(cv, x, y, s=1, t=0, n=7, shadow=True, **k):
    """Блюдо с финиками."""
    with _P(cv, x, y, s, shadow, 34) as c:
        oval(c, 0, -5, 34, 8, '#d8c3a0', lw=1)
        for i in range(n):
            dx = -22 + 44 * i / max(n - 1, 1); dy = -12 - 6 * math.sin(i * 2.1) - (6 if i % 2 else 0)
            oval(c, dx, dy, 7, 4.5, '#6b3518' if i % 3 else '#83431f', lw=1)


def basket(cv, x, y, s=1, t=0, fruit='#d9452f', col='#c49a5c', shadow=True, **k):
    """Корзина (fruit=None — пустая; цвет фруктов)."""
    with _P(cv, x, y, s, shadow, 36) as c:
        if fruit:
            for i in range(6): circle(c, -22 + i * 9, -42 - 6 * math.sin(i * 1.7), 10, shade(fruit, 1 - .05 * (i % 3)), lw=1)
        c.drawPath(path_arch(-30, -70, 30, -40), stroke(shade(col, .8), 4))
        body = path_poly([(-36, -42), (36, -42), (28, 0), (-28, 0)])
        shape(c, body, col, lw=1)
        c.save(); c.clipPath(body, doAntiAlias=True)
        for i in range(5): c.drawLine(-40, -36 + i * 9, 40, -36 + i * 9, stroke(shade(col, .82), 2))
        for i in range(-4, 5): c.drawLine(i * 9, -44, i * 7, 2, stroke(shade(col, .88), 1.5))
        c.restore()


def fruit(cv, x, y, s=1, t=0, kind='apple', shadow=False, **k):
    """kind: apple, orange, pomegranate, lemon, fig, grapes."""
    with _P(cv, x, y, s, shadow, 0) as c:
        col = {'apple': '#d9452f', 'orange': '#ef9a2e', 'pomegranate': '#b2283a', 'lemon': '#f2d24a', 'fig': '#6d3b62',
               'grapes': '#6f4a8a'}[kind]
        if kind == 'grapes':
            for i, (gx, gy) in enumerate([(0, -6), (-6, -14), (6, -14), (-10, -22), (0, -22), (10, -22), (-4, -30), (6, -30)]):
                circle(c, gx, gy, 5, shade(col, 1 - .04 * (i % 3)), lw=1)
            return
        circle(c, 0, -10, 10, col, lw=1)
        if kind == 'pomegranate':
            poly(c, [(-3, -20), (0, -25), (3, -20)], shade(col, .8), lw=1)
        else:
            c.drawLine(0, -19, 2, -25, stroke('#5a3a22', 2)); oval(c, 6, -23, 5, 2.5, '#6a9a4a', lw=1)


def watermelon(cv, x, y, s=1, t=0, cut=False, shadow=True, **k):
    with _P(cv, x, y, s, shadow, 34) as c:
        if cut:
            pth = skia.Path(); pth.addArc(skia.Rect(-34, -34, 34, 34), 0, 180); pth.close(); c.save(); c.translate(0, -2)
            shape(c, pth, '#3f7d3a', lw=1); c.drawPath(_half(28), fill('#f2f0d0')); c.drawPath(_half(25), fill('#e0454a'))
            for i in range(6): oval(c, -15 + i * 6, 8 + 5 * math.sin(i), 1.5, 2.5, '#2b1d16', lw=1)
            c.restore()
        else:
            oval(c, 0, -26, 38, 26, '#3f7d3a', lw=1)
            for i in range(-3, 4): c.drawPath(path_oval(i * 9, -26, 3, 24), fill('#2d5e2a', .7))


def _half(r):
    p = skia.Path(); p.addArc(skia.Rect(-r, -r, r, r), 0, 180); p.close(); return p


def bread(cv, x, y, s=1, t=0, shadow=True, **k):
    """Лепёшка/хлеб."""
    with _P(cv, x, y, s, shadow, 26) as c:
        oval(c, 0, -8, 26, 9, '#d9a55a', lw=1)
        for i in range(-2, 3): circle(c, i * 8, -10 - abs(i) * .5, 1.6, '#a8703a', lw=1)


def cup(cv, x, y, s=1, t=0, col='#e8f0f0', drink='#b8482a', steam=False, shadow=True, **k):
    """Стакан/чашка (чай)."""
    with _P(cv, x, y, s, shadow, 10) as c:
        shape(c, path_poly([(-9, -26), (9, -26), (7, 0), (-7, 0)]), col, a=.95, lw=1)
        if drink: c.drawPath(path_poly([(-8.3, -20), (8.3, -20), (7, -1), (-7, -1)]), fill(drink, .85))
        if steam:
            for i in range(2):
                ph = (t * .7 + i * .5) % 1
                c.drawPath(path_circle(-3 + i * 6 + 3 * math.sin(t * 3 + i), -32 - ph * 30, 3 + ph * 4), fill('#ffffff', .4 * (1 - ph)))


def teapot(cv, x, y, s=1, t=0, col='#d8b04a', shadow=True, **k):
    """Кофейник-далла."""
    with _P(cv, x, y, s, shadow, 22) as c:
        limb(c, [(16, -30), (34, -50), (44, -56)], 6, shade(col, .9), lw=1)
        shape(c, path_smooth([(-14, 0), (-20, -18), (-12, -34), (-8, -50), (-14, -60), (14, -60), (8, -50), (12, -34), (20, -18), (14, 0)], True, .55),
              col, lw=1)
        poly(c, [(-8, -60), (0, -74), (8, -60)], shade(col, 1.1), lw=1)
        limb(c, [(-14, -50), (-28, -40), (-18, -18)], 4, shade(col, .8), lw=1)


def lantern(cv, x, y, s=1, t=0, lit=True, col='#c99a3c', hang=False, shadow=True, **k):
    """Фонарь (lit — горит, мягкое мерцание). hang=True: (x,y) — точка подвеса сверху."""
    c0 = cv; c0.save()
    if hang:
        c0.drawLine(x, y, x, y + 30 * s, stroke('#3a2a20', 2 * s)); y = y + 30 * s + 80 * s; shadow = False
    fl = 1 + .06 * noise1(t * 5, 3) + .04 * math.sin(t * 13)
    if lit: radial_glow(c0, x, y - 40 * s, 120 * s * fl, '#ffcf6a', .35)
    with _P(cv, x, y, s, shadow, 16) as c:
        poly(c, [(-18, -12), (18, -12), (12, 0), (-12, 0)], shade(col, .8), lw=1)
        glass = path_poly([(-16, -12), (16, -12), (12, -58), (-12, -58)])
        shape(c, glass, '#ffe7a8' if lit else '#cfc6b4', a=.95, lw=1)
        if lit: radial_glow(c, 0, -34, 18 * fl, '#fff3c4', .9)
        for xx in (-6, 6): c.drawLine(xx, -12, xx * .75, -58, stroke(shade(col, .7), 2))
        poly(c, [(-16, -58), (16, -58), (0, -80)], col, lw=1)
        c.drawPath(path_circle(0, -84, 5), stroke(shade(col, .7), 2.5))
    c0.restore()


def oil_lamp(cv, x, y, s=1, t=0, lit=True, shadow=True, **k):
    with _P(cv, x, y, s, shadow, 16) as c:
        if lit:
            fl = 1 + .1 * noise1(t * 6, 1)
            radial_glow(c, 18, -24, 60 * fl, '#ffcf6a', .35)
            shape(c, path_smooth([(16, -16), (21, -26 * fl), (24, -16)], True, .5), '#ffb53a', lw=1)
        shape(c, path_smooth([(-18, -8), (0, -16), (22, -12), (14, -2), (-12, -2)], True, .6), '#b8703e', lw=1)


def book(cv, x, y, s=1, t=0, col='#3e6b5a', open_=False, shadow=True, **k):
    """Книга (open_=True — раскрытая). Без надписей."""
    with _P(cv, x, y, s, shadow, 20) as c:
        if open_:
            for sd in (-1, 1):
                shape(c, path_smooth([(0, -2), (sd * 26, -8), (sd * 28, -26), (0, -20)], True, .3), '#f6efdf', lw=1)
                for i in range(3): c.drawLine(sd * 6, -18 + i * 4 + 2, sd * 22, -22 + i * 4 + 2, stroke('#c9bda6', 1.2))
            c.drawLine(0, -20, 0, -2, stroke(shade(col, .8), 2))
        else:
            rect(c, -22, -5, 22, 0, col, r=2, lw=1)
            rect(c, -19, -15, 21, -5, '#f6efdf', r=1, lw=1)
            for yy in (-12, -9): c.drawLine(-17, yy, 20, yy, stroke('#d8ccb4', 1))
            rect(c, -22, -20, 22, -15, col, r=2, lw=1); rect(c, -24, -20, -18, 0, shade(col, .85), r=3, lw=1)


def book_stand(cv, x, y, s=1, t=0, shadow=True, **k):
    """Подставка для книги (рехаль) с закрытой книгой — только уважительно, без надписей."""
    with _P(cv, x, y, s, shadow, 30) as c:
        for sd in (-1, 1): limb(c, [(sd * 24, 0), (-sd * 18, -40)], 6, '#8a5a34', lw=1)
        shape(c, path_poly([(-30, -38), (30, -38), (24, -52), (-24, -52)]), '#2f5b4a', lw=1)
        c.drawLine(-24, -46, 24, -46, stroke('#d4b25a', 2))


def ball(cv, x, y, s=1, t=0, col='#e45b4a', spin=0, shadow=True, **k):
    with _P(cv, x, y, s, shadow, 16) as c:
        circle(c, 0, -16, 16, col, lw=1)
        c.save(); c.translate(0, -16); c.rotate(spin)
        c.drawPath(path_oval(0, 0, 16, 6), stroke('#ffffff', 3, .8)); c.restore()


def kite(cv, x, y, s=1, t=0, col='#e8b63a', col2='#d9533e', shadow=False, **k):
    """Воздушный змей: (x,y) — центр змея. Хвост колышется."""
    with _P(cv, x, y, s, False, 0) as c:
        c.rotate(8 * math.sin(t * 1.3))
        pts = [(0, -40), (26, 0), (0, 50), (-26, 0)]
        shape(c, path_poly(pts), col, lw=1)
        c.drawPath(path_poly([(0, -40), (26, 0), (0, 0)]), fill(col2, .9)); c.drawPath(path_poly([(0, 50), (-26, 0), (0, 0)]), fill(col2, .9))
        tp = [(0, 50)] + [(10 * math.sin(t * 3 + i * .9), 50 + i * 16) for i in range(1, 7)]
        limb(c, tp, 2, '#5a4030', lw=1)
        for i in (2, 4, 6): oval(c, tp[i][0], tp[i][1], 6, 3, col2, lw=1)


def sack(cv, x, y, s=1, t=0, col='#c8ad7f', shadow=True, **k):
    """Мешок (зерно, мука)."""
    with _P(cv, x, y, s, shadow, 34) as c:
        shape(c, path_smooth([(-30, 0), (-34, -30), (-18, -58), (-8, -62), (0, -70), (8, -62), (18, -58), (34, -30), (30, 0)], True, .55), col, lw=1)
        c.drawLine(-12, -60, 12, -60, stroke(shade(col, .7), 3))


def coin(cv, x, y, s=1, t=0, spin=None, shadow=False, **k):
    """Монета (spin — угол вращения, для блеска и переворота)."""
    with _P(cv, x, y, s, shadow, 0) as c:
        sx = abs(math.cos(spin)) if spin is not None else 1
        oval(c, 0, -9, 9 * max(sx, .12), 9, '#e3b53c', lw=1)
        if sx > .3: c.drawPath(path_oval(0, -9, 5 * sx, 5), stroke('#b8892a', 1.5))


def coins_pile(cv, x, y, s=1, t=0, n=9, shadow=True, **k):
    with _P(cv, x, y, s, shadow, 26) as c:
        for i in range(n):
            r = i // 4; cx = -18 + (i % 4) * 12 + r * 6; cy = -4 - r * 6
            oval(c, cx, cy, 8, 3.5, '#e3b53c' if i % 2 else '#d6a832', lw=1)


def scale(cv, x, y, s=1, t=0, tilt=0, shadow=True, **k):
    """Весы торговца. tilt: -1..1 перевес (честный вес = 0)."""
    with _P(cv, x, y, s, shadow, 30) as c:
        rect(c, -22, -6, 22, 0, '#7a5232', r=2, lw=1); limb(c, [(0, -6), (0, -80)], 5, '#8a6a3a', lw=1)
        a = 14 * tilt; c.save(); c.translate(0, -80); c.rotate(a)
        limb(c, [(-50, 0), (50, 0)], 4, '#b08a3a', lw=1)
        for sx in (-50, 50):
            c.save(); c.translate(sx, 0); c.rotate(-a)
            for dx in (-12, 12): c.drawLine(0, 0, dx, 34, stroke('#8a6a3a', 1.5))
            shape(c, path_smooth([(-18, 34), (18, 34), (10, 42), (-10, 42)], True, .3), '#c9a24a', lw=1)
            c.restore()
        c.restore()


def cart(cv, x, y, s=1, t=0, wheel=0, load=None, col='#9a6a3e', shadow=True, **k):
    """Тачка/тележка. wheel — угол колеса (крути пропорционально пути). load='fruit'|'sacks'|None."""
    with _P(cv, x, y, s, shadow, 70) as c:
        if load == 'fruit':
            for i in range(9): circle(c, -50 + i * 12, -64 - 6 * math.sin(i), 9, '#e8933a' if i % 2 else '#d9452f', lw=1)
        elif load == 'sacks':
            for i in range(3): oval(c, -40 + i * 38, -66, 22, 14, '#c8ad7f', lw=1)
        shape(c, path_poly([(-70, -60), (70, -60), (60, -24), (-60, -24)]), col, lw=1)
        for i in range(3): c.drawLine(-62 + i * 2, -48 + i * 10, 62 - i * 2, -48 + i * 10, stroke(shade(col, .8), 2))
        limb(c, [(60, -50), (110, -66)], 6, shade(col, .8), lw=1)
        c.save(); c.translate(-20, -24); c.rotate(math.degrees(wheel))
        circle(c, 0, 0, 24, '#5a4030', lw=1); circle(c, 0, 0, 18, shade(col, 1.1), lw=1)
        for i in range(4): c.drawLine(0, 0, 18 * math.cos(i * math.pi / 2), 18 * math.sin(i * math.pi / 2), stroke('#5a4030', 3))
        c.restore()


def bucket(cv, x, y, s=1, t=0, water=True, col='#8a6a4a', shadow=True, **k):
    with _P(cv, x, y, s, shadow, 22) as c:
        c.drawPath(path_arch(-22, -64, 22, -40), stroke('#5a4a3a', 2.5))
        b = path_poly([(-22, -42), (22, -42), (17, 0), (-17, 0)])
        shape(c, b, col, lw=1)
        for yy in (-32, -10): c.drawLine(-21, yy, 21, yy, stroke(shade(col, .6), 3))
        if water: oval(c, 0, -42, 21, 4, '#6fb3d2', lw=1)


def crate(cv, x, y, s=1, t=0, col='#b88a52', fill_=None, shadow=True, **k):
    """Ящик (fill_='apple'|'orange'|'lemon' — с фруктами)."""
    with _P(cv, x, y, s, shadow, 40) as c:
        if fill_:
            fc = {'apple': '#d9452f', 'orange': '#ef9a2e', 'lemon': '#f2d24a', 'pomegranate': '#b2283a'}.get(fill_, fill_)
            for i in range(7): circle(c, -30 + i * 10, -54 - 4 * math.sin(i * 1.9), 9, shade(fc, 1 - .05 * (i % 2)), lw=1)
        rect(c, -40, -52, 40, 0, col, r=2, lw=1)
        for yy in (-36, -18): c.drawLine(-40, yy, 40, yy, stroke(shade(col, .75), 2))
        c.drawLine(-40, -52, 40, 0, stroke(shade(col, .85), 3, .6))


def chest(cv, x, y, s=1, t=0, open_=0.0, col='#8a5232', shadow=True, **k):
    """Сундук (open_ 0..1 — крышка)."""
    with _P(cv, x, y, s, shadow, 46) as c:
        rect(c, -46, -48, 46, 0, col, r=3, lw=1)
        c.save(); c.translate(-46, -48); c.rotate(-100 * open_)
        shape(c, path_smooth([(0, 0), (0, -14), (46, -24), (92, -14), (92, 0)], True, .4), shade(col, 1.08), lw=1); c.restore()
        if open_ > .2: radial_glow(c, 0, -48, 50 * open_, '#ffd86a', .5 * open_)
        for xx in (-30, 30): c.drawLine(xx, -48, xx, 0, stroke('#c9a24a', 4))
        rect(c, -6, -40, 6, -28, '#c9a24a', r=2, lw=1)


def cushion(cv, x, y, s=1, t=0, col='#b5473a', col2='#e2b54d', shadow=True, **k):
    """Подушка для сидения (маджлис)."""
    with _P(cv, x, y, s, shadow, 46) as c:
        shape(c, path_smooth([(-48, 0), (-50, -20), (-30, -28), (30, -28), (50, -20), (48, 0)], True, .5), col, lw=1)
        c.drawLine(-44, -14, 44, -14, stroke(col2, 3))


def rug(cv, x, y, s=1, t=0, w=260, col='#a8443a', col2='#e2b54d', col3='#2f4a62', shadow=False, **k):
    """Ковёр на полу (перспективный ромб-трапеция). (x,y) — центр ближнего края."""
    with _P(cv, x, y, s, False, 0) as c:
        d = 26; outer = path_poly([(-w / 2, 0), (w / 2, 0), (w / 2 - d, -d * 1.6), (-w / 2 + d, -d * 1.6)])
        shape(c, outer, col, lw=1)
        inner = path_poly([(-w / 2 + 16, -5), (w / 2 - 16, -5), (w / 2 - d - 10, -d * 1.6 + 6), (-w / 2 + d + 10, -d * 1.6 + 6)])
        c.drawPath(inner, stroke(col2, 3))
        for i in range(5):
            cx = -w / 3 + i * w / 6; c.drawPath(path_poly([(cx, -10), (cx + 10, -21), (cx, -32), (cx - 10, -21)]), fill(col3, .9))
        for i in range(int(w / 10)): c.drawLine(-w / 2 + i * 10 + 5, 0, -w / 2 + i * 10 + 5, 5, stroke(col2, 1.5))


def low_table(cv, x, y, s=1, t=0, col='#8a5a34', w=150, shadow=True, **k):
    """Низкий столик (сидят на полу)."""
    with _P(cv, x, y, s, shadow, w * .5) as c:
        for xx in (-w / 2 + 12, w / 2 - 12): rect(c, xx - 6, -40, xx + 6, 0, shade(col, .85), r=2, lw=1)
        shape(c, path_poly([(-w / 2 - 6, -40), (w / 2 + 6, -40), (w / 2 - 6, -52), (-w / 2 + 6, -52)]), shade(col, 1.12), lw=1)
        rect(c, -w / 2 - 6, -42, w / 2 + 6, -34, col, r=2, lw=1)


def table(cv, x, y, s=1, t=0, col='#8a5a34', w=200, shadow=True, **k):
    """Обычный стол (высота ~ по пояс взрослому)."""
    with _P(cv, x, y, s, shadow, w * .5) as c:
        for xx in (-w / 2 + 14, w / 2 - 14): rect(c, xx - 7, -150, xx + 7, 0, shade(col, .85), r=2, lw=1)
        shape(c, path_poly([(-w / 2 - 8, -150), (w / 2 + 8, -150), (w / 2 - 6, -166), (-w / 2 + 6, -166)]), shade(col, 1.12), lw=1)
        rect(c, -w / 2 - 8, -152, w / 2 + 8, -140, col, r=2, lw=1)


def chair(cv, x, y, s=1, t=0, col='#8a5a34', seat_h=115, shadow=True, **k):
    """Стул; сиденье на высоте seat_h px (для взрослого 450 px ≈ 0.25*450=115)."""
    with _P(cv, x, y, s, shadow, 34) as c:
        for xx in (-26, 26): rect(c, xx - 4, -seat_h, xx + 4, 0, shade(col, .85), r=2, lw=1)
        rect(c, -32, -seat_h - 8, 32, -seat_h + 2, col, r=3, lw=1)
        rect(c, -32, -seat_h * 2.1, -24, -seat_h, shade(col, .9), r=2, lw=1)
        rect(c, -32, -seat_h * 2.1, 6, -seat_h * 1.9, shade(col, .9), r=2, lw=1)


def bench(cv, x, y, s=1, t=0, col='#9a6a3e', w=220, seat_h=105, shadow=True, **k):
    """Скамья (seat_h — высота сиденья px)."""
    with _P(cv, x, y, s, shadow, w * .5) as c:
        for xx in (-w / 2 + 16, w / 2 - 16): rect(c, xx - 6, -seat_h, xx + 6, 0, shade(col, .8), r=2, lw=1)
        rect(c, -w / 2, -seat_h - 12, w / 2, -seat_h, col, r=4, lw=1)


def stool(cv, x, y, s=1, t=0, col='#9a6a3e', seat_h=80, shadow=True, **k):
    with _P(cv, x, y, s, shadow, 26) as c:
        for xx in (-18, 18): limb(c, [(xx, 0), (xx * .6, -seat_h)], 6, shade(col, .85), lw=1)
        oval(c, 0, -seat_h, 26, 8, col, lw=1)


def bed(cv, x, y, s=1, t=0, col='#8a5a34', sheet='#e8e0cc', blanket='#3e6b8a', w=330, shadow=True, **k):
    """Кровать (x — центр). Спящего героя клади с anim.sleep на высоту матраса (~70 px)."""
    with _P(cv, x, y, s, shadow, w * .5) as c:
        rect(c, -w / 2, -60, w / 2, 0, col, r=4, lw=1)
        rect(c, -w / 2 - 10, -120, -w / 2 + 8, 0, shade(col, .85), r=5, lw=1)
        rect(c, w / 2 - 8, -90, w / 2 + 10, 0, shade(col, .85), r=5, lw=1)
        rect(c, -w / 2 + 6, -76, w / 2 - 6, -58, sheet, r=8, lw=1)
        oval(c, -w / 2 + 50, -82, 38, 14, '#ffffff', lw=1)


def blanket_over(cv, x, y, s=1, t=0, w=230, col='#3e6b8a', breath=0.0, **k):
    """Одеяло ПОВЕРХ спящего (рисуй после героя). breath — подъём от дыхания."""
    with _P(cv, x, y, s, False, 0) as c:
        h = 34 + 4 * breath
        shape(c, path_smooth([(-w / 2, 0), (-w / 2 + 10, -h), (w / 2 - 30, -h - 8), (w / 2, -10), (w / 2, 4), (-w / 2, 4)], True, .4), col, lw=1)
        c.drawLine(-w / 2 + 6, -h + 6, -w / 2 + 6, 0, stroke(shade(col, 1.2), 5))


def pot_plant(cv, x, y, s=1, t=0, col='#c46f45', leaf='#5f9a4e', flower=None, shadow=True, **k):
    """Растение в горшке (flower='#e45b4a' — с цветами)."""
    with _P(cv, x, y, s, shadow, 22) as c:
        for i in range(7):
            a = -70 + i * 23 + 4 * math.sin(t * 1.3 + i)
            tip = (math.sin(math.radians(a)) * 46, -40 - math.cos(math.radians(a)) * 46)
            band(c, [(0, -34), ((tip[0]) * .5, -40 + (tip[1] + 40) * .6 - 6), tip], 10, 3, shade(leaf, 1 - .06 * (i % 3)), lw=1)
            if flower and i % 2 == 0: circle(c, tip[0], tip[1], 6, flower, lw=1)
        shape(c, path_poly([(-22, -38), (22, -38), (16, 0), (-16, 0)]), col, lw=1)
        rect(c, -25, -42, 25, -34, shade(col, 1.1), r=2, lw=1)


def flower(cv, x, y, s=1, t=0, col='#e45b4a', h=50, shadow=False, **k):
    with _P(cv, x, y, s, False, 0) as c:
        sw = 4 * math.sin(t * 1.5 + x * .01)
        limb(c, [(0, 0), (sw * .5, -h * .5), (sw, -h)], 3, '#5f9a4e', lw=1)
        oval(c, sw * .3 - 7, -h * .45, 8, 3.5, '#6aa858', lw=1)
        for i in range(5):
            a = i / 5 * math.tau; circle(c, sw + 7 * math.cos(a), -h + 7 * math.sin(a), 5.5, col, lw=1)
        circle(c, sw, -h, 4.5, '#f2d24a', lw=1)


def banana_peel(cv, x, y, s=1, t=0, shadow=True, **k):
    with _P(cv, x, y, s, shadow, 16) as c:
        for a in (-60, 0, 55):
            c.save(); c.rotate(a); shape(c, path_smooth([(-4, -2), (4, -2), (6, -18), (0, -24), (-6, -18)], True, .6), '#f2d24a', lw=1); c.restore()
        oval(c, 0, -3, 7, 4, '#d9b83a', lw=1)


def broom(cv, x, y, s=1, t=0, angle=0, shadow=False, **k):
    """Метла: (x,y) — точка хвата, angle — наклон (0 = щёткой вниз)."""
    with _P(cv, x, y, s, False, 0) as c:
        c.rotate(angle); limb(c, [(0, -60), (0, 80)], 5, '#9a6a3e', lw=1)
        shape(c, path_poly([(-6, 76), (6, 76), (18, 120), (-18, 120)]), '#d8b55a', lw=1)
        for i in range(-3, 4): c.drawLine(i * 2, 80, i * 5, 118, stroke('#b8953a', 1.5))


def shovel(cv, x, y, s=1, t=0, angle=0, shadow=False, **k):
    """Лопата: (x,y) — точка хвата."""
    with _P(cv, x, y, s, False, 0) as c:
        c.rotate(angle); limb(c, [(0, -50), (0, 80)], 5, '#9a6a3e', lw=1)
        shape(c, path_smooth([(-14, 78), (14, 78), (12, 108), (0, 118), (-12, 108)], True, .4), '#8a8f96', lw=1)


def umbrella(cv, x, y, s=1, t=0, col='#3e6b8a', shadow=False, **k):
    """Зонт: (x,y) — ручка."""
    with _P(cv, x, y, s, False, 0) as c:
        limb(c, [(0, 0), (0, -110)], 3.5, '#5a4030', lw=1)
        pth = skia.Path(); pth.moveTo(-70, -100)
        for i in range(4): pth.quadTo(-70 + i * 35 + 17, -92, -70 + (i + 1) * 35, -100)
        pth.cubicTo(70, -150, -70, -150, -70, -100); shape(c, pth, col, lw=1)


def wall_clock(cv, x, y, s=1, t=0, shadow=False, **k):
    """Настенные часы (без цифр); стрелки идут. (x,y) — центр."""
    with _P(cv, x, y, s, False, 0) as c:
        circle(c, 0, 0, 30, '#8a5a34', lw=1); circle(c, 0, 0, 25, '#f6efdf', lw=1)
        for i in range(12): a = i * math.pi / 6; c.drawLine(21 * math.cos(a), 21 * math.sin(a), 24 * math.cos(a), 24 * math.sin(a), stroke('#5a4030', 2))
        a1 = t * .1; a2 = t * 1.2
        c.drawLine(0, 0, 13 * math.sin(a1), -13 * math.cos(a1), stroke('#3a2a20', 3)); c.drawLine(0, 0, 19 * math.sin(a2), -19 * math.cos(a2), stroke('#3a2a20', 2))


def misbaha(cv, x, y, s=1, t=0, col='#6b3a2a', shadow=False, **k):
    """Чётки (висят из руки: (x,y) — точка хвата)."""
    with _P(cv, x, y, s, False, 0) as c:
        for i in range(17):
            a = i / 17 * math.tau; bx = 12 * math.sin(a) + 2 * math.sin(t * 2); by = 22 - 22 * math.cos(a)
            circle(c, bx, by, 3, col, lw=1)
        limb(c, [(0, 44), (0, 56)], 2, col, lw=1); circle(c, 0, 58, 3.5, col, lw=1)


def prayer_mat(cv, x, y, s=1, t=0, col='#2f6b5a', col2='#d4b25a', shadow=False, **k):
    """Молитвенный коврик на полу в перспективе (только уважительно). (x,y) — центр ближнего края."""
    with _P(cv, x, y, s, False, 0) as c:
        w, d = 110, 40
        shape(c, path_poly([(-w / 2, 0), (w / 2, 0), (w / 2 - 14, -d), (-w / 2 + 14, -d)]), col, lw=1)
        c.drawPath(path_poly([(-w / 2 + 8, -4), (w / 2 - 8, -4), (w / 2 - 18, -d + 4), (-w / 2 + 18, -d + 4)]), stroke(col2, 2))


def letter(cv, x, y, s=1, t=0, shadow=False, **k):
    """Письмо/конверт (x,y — центр)."""
    with _P(cv, x, y, s, False, 0) as c:
        rect(c, -22, -14, 22, 14, '#f4ecd8', r=2, lw=1)
        c.drawPath(path_poly([(-22, -14), (0, 3), (22, -14)], close=False), stroke('#c9b38a', 2))


def school_bag(cv, x, y, s=1, t=0, col='#3e6b8a', shadow=True, **k):
    with _P(cv, x, y, s, shadow, 22) as c:
        c.drawPath(path_arch(-12, -64, 12, -48), stroke(shade(col, .7), 4))
        rect(c, -22, -52, 22, 0, col, r=8, lw=1); rect(c, -16, -26, 16, -6, shade(col, 1.15), r=4, lw=1)


def sandals(cv, x, y, s=1, t=0, col='#7a5236', shadow=False, **k):
    """Пара сандалий у двери."""
    with _P(cv, x, y, s, False, 0) as c:
        for dx in (-14, 14):
            oval(c, dx, -3, 9, 4, col, lw=1); c.drawLine(dx - 5, -5, dx + 5, -5, stroke(shade(col, .7), 2))


def rock(cv, x, y, s=1, t=0, col='#a39a8c', shadow=True, seed=0, **k):
    with _P(cv, x, y, s, shadow, 30) as c:
        r = lambda i: 1 + .15 * math.sin(i * 2.7 + seed)
        shape(c, path_smooth([(-30 * r(1), 0), (-26 * r(2), -18 * r(3)), (-6, -30 * r(4)), (18 * r(5), -24), (30 * r(6), 0)], True, .6), col, lw=1)


def stone_small(cv, x, y, s=1, t=0, col='#8f8678', **k):
    with _P(cv, x, y, s, False, 0) as c:
        oval(c, 0, -5, 9, 6, col, lw=1)


def haystack(cv, x, y, s=1, t=0, col='#d9b55a', shadow=True, **k):
    with _P(cv, x, y, s, shadow, 80) as c:
        shape(c, path_smooth([(-80, 0), (-70, -50), (-30, -90), (20, -95), (65, -55), (82, 0)], True, .6), col, lw=1)
        for i in range(12):
            a = -60 + i * 11; c.drawLine(-60 + i * 11, -10 - (i % 3) * 20, -50 + i * 11, -30 - (i % 3) * 20, stroke(shade(col, .8), 2))


def campfire(cv, x, y, s=1, t=0, shadow=False, **k):
    """Костёр с мягким мерцанием (без вспышек)."""
    fl = 1 + .08 * noise1(t * 4, 2)
    radial_glow(cv, x, y - 30 * s, 170 * s * fl, '#ffb04a', .35)
    with _P(cv, x, y, s, False, 0) as c:
        for a in (-20, 20): c.save(); c.rotate(a); rect(c, -40, -8, 40, 2, '#6b4426', r=4, lw=1); c.restore()
        for i, (col, sc) in enumerate((('#e8582f', 1.0), ('#f2a23a', .7), ('#ffe08a', .42))):
            w = 26 * sc; h = 70 * sc * (1 + .12 * noise1(t * 6 + i, 5))
            sw = 6 * noise1(t * 3 + i * 2, 9)
            shape(c, path_smooth([(-w, 0), (-w * .8, -h * .4), (sw, -h), (w * .8, -h * .4), (w, 0)], True, .6), col, a=.95, lw=1, outline=False)


def tent(cv, x, y, s=1, t=0, col='#d8c3a0', col2='#9a5a3a', shadow=True, **k):
    """Шатёр/палатка бедуинов."""
    with _P(cv, x, y, s, shadow, 160) as c:
        shape(c, path_smooth([(-170, 0), (-150, -90), (-60, -130), (0, -150), (60, -130), (150, -90), (170, 0)], True, .4), col, lw=1)
        shape(c, path_poly([(-40, 0), (0, -110), (40, 0)]), '#3a2a20', lw=1)
        for xx in (-110, 110): c.drawLine(xx, -100, xx, 0, stroke(col2, 3))
        c.drawLine(-160, -60, 160, -60, stroke(col2, 6, .7))


def water_trough(cv, x, y, s=1, t=0, shadow=True, **k):
    with _P(cv, x, y, s, shadow, 80) as c:
        rect(c, -80, -36, 80, 0, '#a39a8c', r=4, lw=1)
        oval(c, 0, -36, 74, 6, '#6fb3d2', lw=1)
        c.drawPath(path_oval(-20 + 10 * math.sin(t), -36, 14, 2), stroke('#ffffff', 1.5, .6))


def honey_jar(cv, x, y, s=1, t=0, shadow=True, **k):
    with _P(cv, x, y, s, shadow, 14) as c:
        rect(c, -14, -34, 14, 0, '#e8a83a', r=6, a=.95, lw=1); rect(c, -15, -40, 15, -32, '#b88a5a', r=2, lw=1)


def milk_jar(cv, x, y, s=1, t=0, shadow=True, **k):
    with _P(cv, x, y, s, shadow, 14) as c:
        shape(c, path_smooth([(-12, 0), (-16, -24), (-8, -38), (8, -38), (16, -24), (12, 0)], True, .5), '#f6f3ea', lw=1)
        oval(c, 0, -38, 8, 3, '#e8e2d2', lw=1)


def egg(cv, x, y, s=1, t=0, **k):
    with _P(cv, x, y, s, False, 0) as c:
        oval(c, 0, -8, 6, 8, '#f6efe2', lw=1)


def plate_food(cv, x, y, s=1, t=0, food='#e6c25a', shadow=True, **k):
    """Большое блюдо с едой (рис с мясом и т.п.)."""
    with _P(cv, x, y, s, shadow, 46) as c:
        oval(c, 0, -6, 48, 11, '#e0d6c2', lw=1)
        shape(c, path_smooth([(-36, -8), (-20, -26), (0, -32), (22, -26), (36, -8)], True, .5), food, lw=1)
        for i in range(4): oval(c, -16 + i * 11, -24 - 3 * math.sin(i * 2), 6, 4, '#a8603a', lw=1)


def toy_camel(cv, x, y, s=1, t=0, shadow=True, **k):
    """Игрушечный деревянный верблюд на колёсиках."""
    with _P(cv, x, y, s, shadow, 24) as c:
        for xx in (-14, 14): circle(c, xx, -6, 6, '#5a4030', lw=1)
        rect(c, -22, -26, 22, -10, '#c4925a', r=6, lw=1); oval(c, -2, -28, 11, 9, '#c4925a', lw=1)
        limb(c, [(18, -20), (26, -38)], 7, '#c4925a', lw=1); oval(c, 30, -40, 7, 4, '#c4925a', lw=1)


PROPS = {
    'jug': (jug, 'глиняный кувшин'), 'pot': (pot, 'котёл (steam=True)'), 'bowl': (bowl, 'миска'),
    'plate_dates': (plate_dates, 'блюдо фиников'), 'basket': (basket, 'корзина (fruit=цвет|None)'),
    'fruit': (fruit, 'фрукт: kind=apple|orange|pomegranate|lemon|fig|grapes'), 'watermelon': (watermelon, 'арбуз (cut=True)'),
    'bread': (bread, 'лепёшка'), 'cup': (cup, 'стакан чая (steam=True)'), 'teapot': (teapot, 'кофейник-далла'),
    'lantern': (lantern, 'фонарь (lit, hang)'), 'oil_lamp': (oil_lamp, 'масляная лампа'),
    'book': (book, 'книга (open_=True)'), 'book_stand': (book_stand, 'подставка-рехаль с закрытой книгой'),
    'ball': (ball, 'мяч (spin)'), 'kite': (kite, 'воздушный змей'), 'sack': (sack, 'мешок'),
    'coin': (coin, 'монета (spin)'), 'coins_pile': (coins_pile, 'горка монет'), 'scale': (scale, 'весы (tilt)'),
    'cart': (cart, 'тачка (wheel, load)'), 'bucket': (bucket, 'ведро'), 'crate': (crate, 'ящик (fill_)'),
    'chest': (chest, 'сундук (open_)'), 'cushion': (cushion, 'подушка'), 'rug': (rug, 'ковёр на полу'),
    'low_table': (low_table, 'низкий столик'), 'table': (table, 'стол'), 'chair': (chair, 'стул (seat_h)'),
    'bench': (bench, 'скамья (seat_h)'), 'stool': (stool, 'табурет'), 'bed': (bed, 'кровать'),
    'blanket_over': (blanket_over, 'одеяло поверх спящего'), 'pot_plant': (pot_plant, 'растение в горшке (flower)'),
    'flower': (flower, 'цветок'), 'banana_peel': (banana_peel, 'банановая кожура (для slip_back)'),
    'broom': (broom, 'метла (angle)'), 'shovel': (shovel, 'лопата'), 'umbrella': (umbrella, 'зонт'),
    'wall_clock': (wall_clock, 'настенные часы без цифр'), 'misbaha': (misbaha, 'чётки'),
    'prayer_mat': (prayer_mat, 'молитвенный коврик (уважительно)'), 'letter': (letter, 'письмо'),
    'school_bag': (school_bag, 'сумка ученика'), 'sandals': (sandals, 'сандалии у двери'), 'rock': (rock, 'камень'),
    'stone_small': (stone_small, 'камешек'), 'haystack': (haystack, 'стог сена'), 'campfire': (campfire, 'костёр'),
    'tent': (tent, 'шатёр'), 'water_trough': (water_trough, 'поилка'), 'honey_jar': (honey_jar, 'банка мёда'),
    'milk_jar': (milk_jar, 'кувшин молока'), 'egg': (egg, 'яйцо'), 'plate_food': (plate_food, 'блюдо с едой'),
    'toy_camel': (toy_camel, 'игрушечный верблюд'),
}


def prop(cv, name, x, y, s=1.0, t=0.0, **kw):
    return PROPS[name][0](cv, x, y, s, t, **kw)
