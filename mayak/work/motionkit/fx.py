# -*- coding: utf-8 -*-
"""motionkit.fx: эффекты для смешных и выразительных моментов. Мягкие, без вспышек и стробоскопа.

p — прогресс эффекта 0..1 (обычно p = (t - t_start) / длительность), t — время сцены.

    fx.dust_puff(cv, x, gy, p)            # пыль при падении/приземлении
    fx.impact_star(cv, x, y, p)           # «бум»-звезда в момент удара (мягкие цвета)
    fx.dizzy_stars(cv, head_x, head_y-40, t)
    fx.sweat_drops(cv, x, y, p) ; fx.question(cv, x, y, p) ; fx.exclaim(cv, x, y, p)
    fx.thought_bubble(cv, x, y, 260, 170, p, draw_inside=lambda c, cx, cy: props.prop(c, 'ball', cx, cy+30))
"""
import math
import skia
from .core import (S, C, fill, stroke, shape, circle, oval, poly, path_smooth, path_poly, path_oval, path_circle,
                   shade, lerp, clamp01, smooth, ease_out, ease_out_back, noise1, rnd, radial_glow, band)
import os

_FONT_DIR = os.path.join(os.path.dirname(__file__), 'fonts')


def _font(size, name='BalsamiqSans-Bold.ttf'):
    return skia.Font(skia.Typeface.MakeFromFile(os.path.join(_FONT_DIR, name)), size)


def dust_puff(cv, x, y, p, s=1.0, col='#e9dcc4', n=7, seed=0):
    """Облачка пыли разлетаются в стороны и тают."""
    if not 0 <= p <= 1: return
    for i in range(n):
        a = math.pi * (i / (n - 1)) if n > 1 else 0
        d = ease_out(p) * (60 + rnd(i, seed + 1, 0, 50)) * s
        cx = x + math.cos(a) * d * (1.6 if i % 2 else 1.2) * (-1 if i % 2 else 1) * .7
        cy = y - math.sin(a) * d * .45 - 10 * s
        r = (14 + 26 * ease_out(p)) * s * rnd(i, seed + 2, .7, 1.2)
        cv.drawCircle(cx, cy, r, fill(col, .75 * (1 - p) ** 1.3))


def dust_trail(cv, positions, t, s=1.0, col='#e9dcc4'):
    """Пыль за бегущим: positions — список (x, y, t_прохождения)."""
    for (x, y, tp) in positions:
        age = t - tp
        if 0 <= age <= .6:
            u = age / .6; cv.drawCircle(x - 20 * u * s, y - 8 * s - 20 * u * s, (8 + 18 * u) * s, fill(col, .5 * (1 - u)))


def impact_star(cv, x, y, p, s=1.0, col='#ffd977', col2='#ffffff'):
    """Звезда удара: быстро раскрывается и мягко гаснет (без вспышки)."""
    if not 0 <= p <= 1: return
    k = ease_out_back(clamp01(p * 3)) * (1 - .2 * p); a = 1 - smooth(clamp01((p - .4) / .6))
    pts = []
    for i in range(16):
        r = (70 if i % 2 == 0 else 34) * k * s
        ang = i / 16 * math.tau + .2
        pts.append((x + math.cos(ang) * r, y + math.sin(ang) * r))
    cv.drawPath(path_poly(pts), fill(col, .9 * a))
    cv.drawCircle(x, y, 22 * k * s, fill(col2, .8 * a))


def impact_lines(cv, x, y, p, s=1.0, col='#5a4030', n=10):
    """Короткие линии удара вокруг точки."""
    if not 0 <= p <= 1: return
    a = 1 - p
    for i in range(n):
        ang = i / n * math.tau; r0 = (40 + 50 * ease_out(p)) * s; r1 = r0 + 26 * s * (1 - p)
        cv.drawLine(x + math.cos(ang) * r0, y + math.sin(ang) * r0, x + math.cos(ang) * r1, y + math.sin(ang) * r1, stroke(col, 4 * s, a))


def speed_lines(cv, x, y, w=300, h=160, t=0, direction=-1, a=.5, col='#ffffff', n=9):
    """Линии скорости за движущимся героем (direction -1: линии слева от него)."""
    for i in range(n):
        yy = y - h / 2 + h * rnd(i, 7); L = w * rnd(i, 8, .4, 1.0)
        off = ((t * 3 + rnd(i, 9)) % 1) * w * .3
        x0 = x + direction * (40 + off); x1 = x0 + direction * L
        cv.drawLine(x0, yy, x1, yy, stroke(col, 3, a * (1 - ((t * 3 + rnd(i, 9)) % 1))))


def motion_arc(cv, pts, col='#ffffff', w=10, a=.5):
    """Дуга-след движения (взмах руки, полёт предмета): pts — последние положения."""
    if len(pts) < 2: return
    for i in range(1, len(pts)):
        k = i / (len(pts) - 1)
        cv.drawLine(pts[i - 1][0], pts[i - 1][1], pts[i][0], pts[i][1], stroke(col, w * k, a * k))


def sweat_drops(cv, x, y, p, s=1.0, col='#9fd3ee', n=3):
    """Капли пота отлетают от головы (x,y — макушка/висок)."""
    if not 0 <= p <= 1: return
    for i in range(n):
        ang = math.radians(-60 - 30 * i); d = ease_out(p) * 60 * s
        cx, cy = x + math.cos(ang) * d * (1 if i % 2 else -1), y + math.sin(ang) * d + 40 * p * p * s
        r = 7 * s
        pth = path_smooth([(cx, cy - r * 1.8), (cx + r, cy), (cx, cy + r), (cx - r, cy)], True, .6)
        cv.drawPath(pth, fill(col, 1 - p))


def tear_drops(cv, x, y, t, s=1.0, col='#9fd3ee'):
    """Слёзы капают вниз от лица (для cry). x,y — точка у лица."""
    for i in range(3):
        u = (t * 1.2 + i / 3) % 1
        cx, cy = x + (i - 1) * 6 * s, y + u * 90 * s
        r = 5 * s; pth = path_smooth([(cx, cy - r * 1.8), (cx + r, cy), (cx, cy + r), (cx - r, cy)], True, .6)
        cv.drawPath(pth, fill(col, .9 * (1 - u)))


def dizzy_stars(cv, x, y, t, r=55, s=1.0, col='#ffd977', n=4):
    """Звёздочки кружатся над головой (x,y — над макушкой)."""
    for i in range(n):
        a = t * 3 + i / n * math.tau
        cx, cy = x + math.cos(a) * r * s, y + math.sin(a) * r * .3 * s
        front = math.sin(a) > 0; sc = (1.0 if front else .7) * s
        star(cv, cx, cy, 13 * sc, col, a=.95 if front else .6, rot=t * 90)


def star(cv, x, y, r, col='#ffd977', a=1.0, rot=0, pts_n=5):
    pts = []
    for i in range(pts_n * 2):
        rr = r if i % 2 == 0 else r * .45; ang = math.radians(rot) + i * math.pi / pts_n - math.pi / 2
        pts.append((x + math.cos(ang) * rr, y + math.sin(ang) * rr))
    shape(cv, path_poly(pts), col, a, lw=r / 30)


def sparkle(cv, x, y, t, s=1.0, col='#fff3c4', n=5, spread=60, seed=0):
    """Мягкие искорки-блики (что-то ценное, чистое, «правильное»). Медленное мерцание."""
    for i in range(n):
        ph = (t * .8 + rnd(i, seed + 3)) % 1; k = math.sin(ph * math.pi)
        cx = x + rnd(i, seed + 4, -spread, spread) * s; cy = y + rnd(i, seed + 5, -spread, spread) * s
        r = 12 * k * s
        p = skia.Path(); p.moveTo(cx, cy - r); p.quadTo(cx, cy, cx + r * .35, cy); p.quadTo(cx, cy, cx, cy + r)
        p.quadTo(cx, cy, cx - r * .35, cy); p.quadTo(cx, cy, cx, cy - r)
        p2 = skia.Path(); p2.moveTo(cx - r, cy); p2.quadTo(cx, cy, cx, cy - r * .35); p2.quadTo(cx, cy, cx + r, cy)
        p2.quadTo(cx, cy, cx, cy + r * .35); p2.quadTo(cx, cy, cx - r, cy)
        cv.drawPath(p, fill(col, .9 * k)); cv.drawPath(p2, fill(col, .9 * k))


def _pop(p):
    return ease_out_back(clamp01(p * 2.5)) if p < .8 else 1 - smooth((p - .8) / .2) * .0


def question(cv, x, y, p, s=1.0, col='#3e6b8a', a=None):
    """Вопросительный знак выскакивает над головой. p 0..1 (держи p≈0.5, чтобы висел)."""
    if p < 0: return
    k = _pop(p); f = _font(90 * s * k + 1)
    cv.drawString('?', x - 22 * s * k, y, f, fill(col, 1 if a is None else a))


def exclaim(cv, x, y, p, s=1.0, col='#d9533e', a=None):
    if p < 0: return
    k = _pop(p); f = _font(96 * s * k + 1)
    cv.drawString('!', x - 12 * s * k, y, f, fill(col, 1 if a is None else a))


def zzz(cv, x, y, t, s=1.0, col='#6a7fb0'):
    """«З-з-з» сна поднимается."""
    for i in range(3):
        u = (t * .35 + i / 3) % 1
        f = _font((26 + 22 * u) * s)
        cv.drawString('z', x + 30 * u * s + 10 * math.sin(u * 6), y - 90 * u * s, f, fill(col, math.sin(u * math.pi)))


def hearts(cv, x, y, t, s=1.0, col='#e0606e', n=3):
    """Сердечки поднимаются (любовь к родителям, благодарность)."""
    for i in range(n):
        u = (t * .4 + i / n) % 1; cx = x + 30 * math.sin(u * 5 + i) * s; cy = y - 110 * u * s; r = (8 + 6 * u) * s
        p = skia.Path(); p.moveTo(cx, cy + r)
        p.cubicTo(cx - r * 1.8, cy - r * .4, cx - r * .6, cy - r * 1.6, cx, cy - r * .5)
        p.cubicTo(cx + r * .6, cy - r * 1.6, cx + r * 1.8, cy - r * .4, cx, cy + r)
        cv.drawPath(p, fill(col, .9 * math.sin(u * math.pi)))


def idea(cv, x, y, p, s=1.0, col='#ffd977'):
    """«Озарение»: тёплая искра-звезда с лучами над головой."""
    if p < 0: return
    k = ease_out_back(clamp01(p * 2.5))
    radial_glow(cv, x, y, 70 * k * s, col, .5)
    star(cv, x, y, 24 * k * s, col, rot=p * 40)
    for i in range(8):
        a = i / 8 * math.tau; r0, r1 = 34 * k * s, 52 * k * s
        cv.drawLine(x + math.cos(a) * r0, y + math.sin(a) * r0, x + math.cos(a) * r1, y + math.sin(a) * r1, stroke(col, 4 * s, .9))


def bump(cv, x, y, p, s=1.0, col='#e3a07a'):
    """Шишка на макушке после удара (вырастает с отскоком)."""
    if p < 0: return
    k = ease_out_back(clamp01(p * 2)); oval(cv, x, y - 10 * k * s, 14 * k * s, 12 * k * s, col, lw=s / 2)


def thought_bubble(cv, x, y, w, h, p, draw_inside=None, col='#ffffff', tail=(0, 0)):
    """Облако мыслей. (x,y) — центр облака; tail — смещение к голове героя (dx, dy).
    draw_inside(cv, cx, cy) рисует внутри (предмет мечты, воспоминание)."""
    if p <= 0: return
    k = ease_out_back(clamp01(p * 2)) if p < .9 else 1.0
    for i, u in enumerate((.25, .5, .75)):
        bx, by = x + tail[0] * (1 - u), y + h / 2 + tail[1] * (1 - u)
        cv.drawCircle(bx, by, (6 + 6 * i) * k, fill(col, .95))
    cv.save(); cv.translate(x, y); cv.scale(k, k)
    pts = []
    for i in range(10):
        a = i / 10 * math.tau; pts.append((math.cos(a) * w / 2, math.sin(a) * h / 2))
    for (px, py) in pts: cv.drawCircle(px * .8, py * .8, min(w, h) * .26, fill(col, .97))
    cv.drawPath(path_oval(0, 0, w * .45, h * .42), fill(col, .97))
    if draw_inside: draw_inside(cv, 0, 0)
    cv.restore()


def splash(cv, x, y, p, s=1.0, col='#8fcbe6', n=9, seed=0):
    """Брызги воды (плюх в лужу, пролил ведро)."""
    if not 0 <= p <= 1: return
    for i in range(n):
        ang = math.radians(rnd(i, seed + 6, 200, 340)); v = rnd(i, seed + 7, 120, 260) * s
        px = x + math.cos(ang) * v * p; py = y + math.sin(ang) * v * p + 400 * p * p * s
        cv.drawCircle(px, py, 7 * s * (1 - .5 * p), fill(col, 1 - p))
    cv.drawPath(path_oval(x, y, (30 + 90 * p) * s, (8 + 18 * p) * s), stroke(col, 4 * s, 1 - p))


def steam(cv, x, y, t, s=1.0, n=3, col='#ffffff'):
    for i in range(n):
        ph = (t * .6 + i / n) % 1
        cv.drawCircle(x + (i - 1) * 12 * s + 6 * math.sin(t * 2 + i), y - ph * 60 * s, (6 + ph * 10) * s, fill(col, .35 * (1 - ph)))


def leaves(cv, t, x0=0, x1=1920, y0=-50, y1=1100, n=14, col='#8fb06a', seed=0, wind=1.0):
    """Падающие листья по кадру (осень, ветер в саду)."""
    for i in range(n):
        sp = rnd(i, seed + 8, 60, 120); ph = (t * sp / (y1 - y0) + rnd(i, seed + 9)) % 1
        x = lerp(x0, x1, rnd(i, seed + 10)) + 80 * math.sin(t * 1.3 + i) + wind * ph * 200
        y = lerp(y0, y1, ph)
        cv.save(); cv.translate(x, y); cv.rotate(t * 120 + i * 40)
        oval(cv, 0, 0, 12, 6, shade(col, 1 - .08 * (i % 3)), lw=.5); cv.restore()


def wind_streaks(cv, t, y0=200, y1=800, n=8, a=.35, col='#ffffff', seed=0):
    """Порывы ветра: плавные белые росчерки."""
    for i in range(n):
        ph = (t * .5 + rnd(i, seed + 11)) % 1; y = lerp(y0, y1, rnd(i, seed + 12))
        x = -400 + ph * 2700; L = 260
        p = skia.Path(); p.moveTo(x, y); p.cubicTo(x + L * .3, y - 20, x + L * .6, y + 20, x + L, y - 6)
        cv.drawPath(p, stroke(col, 3, a * math.sin(ph * math.pi)))


def rain(cv, t, n=120, a=.35, col='#cfe3f2', seed=0):
    for i in range(n):
        ph = (t * 1.6 + rnd(i, seed + 13)) % 1; x = rnd(i, seed + 14, -100, 2000); y = -60 + ph * 1200
        cv.drawLine(x, y, x - 8, y + 26, stroke(col, 2, a))


def light_rays(cv, x, y, t, r=900, col='#fff2c8', a=.22, n=7):
    """Мягкие лучи света сверху (утро, «свет» вместо изображения священного — только символически)."""
    for i in range(n):
        ang = math.radians(60 + i * 60 / (n - 1)) + .03 * math.sin(t * .4 + i)
        w = math.radians(3 + 2 * math.sin(t * .3 + i * 2))
        p = skia.Path(); p.moveTo(x, y)
        p.lineTo(x + math.cos(ang - w) * r, y + math.sin(ang - w) * r); p.lineTo(x + math.cos(ang + w) * r, y + math.sin(ang + w) * r); p.close()
        pt = skia.Paint(AntiAlias=True)
        pt.setShader(skia.GradientShader.MakeRadial(skia.Point(x, y), r, [C(col, a), C(col, 0)]))
        cv.drawPath(p, pt)
    radial_glow(cv, x, y, r * .3, col, a * 1.5)


def vignette(cv, a=.35, W=1920, H=1080, col='#1a120c'):
    """Затемнение краёв кадра (уют, ночь, воспоминание)."""
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeRadial(skia.Point(W / 2, H / 2), W * .62, [C(col, 0, raw=True), C(col, 0, raw=True), C(col, a, raw=True)], [0, .55, 1]))
    cv.drawRect(skia.Rect(0, 0, W, H), p)


def color_wash(cv, col='#ffb070', a=.12, W=1920, H=1080):
    """Лёгкая тонировка всего кадра (настроение: тепло к финалу, холод в момент «расплаты»)."""
    cv.drawRect(skia.Rect(0, 0, W, H), fill(col, a, raw=True))


FX = {
    'dust_puff': 'пыль при падении/приземлении (p)', 'dust_trail': 'пыль за бегущим', 'impact_star': 'звезда удара (p)',
    'impact_lines': 'линии удара (p)', 'speed_lines': 'линии скорости', 'motion_arc': 'след взмаха',
    'sweat_drops': 'капли пота (p)', 'tear_drops': 'слёзы капают', 'dizzy_stars': 'звёзды над головой',
    'star': 'звезда', 'sparkle': 'искорки-блики', 'question': '«?» над головой (p)', 'exclaim': '«!» над головой (p)',
    'zzz': 'сон «з-з-з»', 'hearts': 'сердечки', 'idea': 'озарение-искра (p)', 'bump': 'шишка на макушке (p)',
    'thought_bubble': 'облако мыслей с содержимым', 'splash': 'брызги (p)', 'steam': 'пар', 'leaves': 'падающие листья',
    'wind_streaks': 'порывы ветра', 'rain': 'дождь', 'light_rays': 'лучи света', 'vignette': 'виньетка',
    'color_wash': 'тонировка кадра',
}
