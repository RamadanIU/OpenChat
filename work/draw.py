# -*- coding: utf-8 -*-
"""Бумажная вырезка «Резные наличники»: примитивы, герои (лицо: только рот), козы, предметы, декорации.
Координаты 1920x1080. Функций рисования глаз, носа и бровей здесь нет намеренно."""
import math, random, skia

W, H = 1920, 1080

# ---------- математика ----------
def clamp01(x): return max(0.0, min(1.0, x))
def ease(t): t = clamp01(t); return t * t * (3 - 2 * t)
def ease_out(t): t = clamp01(t); return 1 - (1 - t) ** 3
def ease_in(t): t = clamp01(t); return t ** 3
def ease_back(t, s=1.70158): t = clamp01(t) - 1; return 1 + t * t * ((s + 1) * t + s)
def damped(t, amp=1.0, freq=3.0, decay=4.0):
    if t < 0: return 0.0
    return amp * math.sin(t * freq * 2 * math.pi) * math.exp(-decay * t)
def lerp(a, b, k): return a + (b - a) * k
def seg(t, a, b): return clamp01((t - a) / max(1e-6, b - a))      # 0..1 на отрезке
def wob(t, f=0.5, a=1.0, ph=0.0): return a * math.sin(2 * math.pi * f * t + ph)

# ---------- цвет ----------
def hx(s, a=1.0):
    s = s.lstrip('#'); return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)
def mix(c1, c2, k):
    return tuple(lerp(c1[i], c2[i], k) for i in range(3)) + (lerp(c1[3], c2[3], k),)
def shade(c, k):   # k<1 темнее, k>1 светлее
    if k <= 1: return (c[0] * k, c[1] * k, c[2] * k, c[3])
    return mix(c, (255, 255, 255, c[3]), k - 1)
def C(c): return skia.Color(int(c[0]), int(c[1]), int(c[2]), int(255 * clamp01(c[3])))

PAL = dict(indigo=hx('23305E'), blue=hx('3D7CC9'), teal=hx('3FA9A0'), wood=hx('B97A45'), hay=hx('E8C468'),
           red=hx('C8413B'), cream=hx('F4E9D3'), green=hx('5E9E5A'), ink=hx('3A2A22'), white=hx('FBF7EE'))

# глобальный тон сцены (умножение цвета на свет настроения)
TINT = [None, 0.0]
def set_tint(c, k): TINT[0] = c; TINT[1] = k
def tinted(c):
    if TINT[0] is None or TINT[1] <= 0: return c
    t = TINT[0]; k = TINT[1]
    m = (c[0] * t[0] / 255, c[1] * t[1] / 255, c[2] * t[2] / 255, c[3])
    return mix(c, m, k)

_blur_cache = {}
def P(c, stroke=None, cap=True, blur=None, raw=False):
    p = skia.Paint(AntiAlias=True)
    p.setColor(C(c if raw else tinted(c)))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke)
        if cap: p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur:
        if blur not in _blur_cache: _blur_cache[blur] = skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur)
        p.setMaskFilter(_blur_cache[blur])
    return p

SH = dict(on=True, dx=5, dy=7, a=0.22, blur=5)
def fill(c, path, col, sh=1.0, stroke=None):
    """бумажная пластина: мягкая тень под ней + заливка"""
    if SH['on'] and sh > 0:
        c.save(); c.translate(SH['dx'] * sh, SH['dy'] * sh)
        sp = P((20, 14, 30, SH['a'] * min(1, sh)), stroke=stroke, blur=SH['blur'] * sh, raw=True)
        c.drawPath(path, sp); c.restore()
    c.drawPath(path, P(col, stroke=stroke))

def rr(x0, y0, x1, y1, r):
    p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)), r, r)); return p
def ov(cx, cy, rx, ry):
    p = skia.Path(); p.addOval(skia.Rect(cx - rx, cy - ry, cx + rx, cy + ry)); return p
def circ(cx, cy, r):
    p = skia.Path(); p.addCircle(cx, cy, r); return p
def poly(pts, close=True):
    p = skia.Path(); p.addPoly([skia.Point(x, y) for x, y in pts], close); return p
def capsule(x0, y0, x1, y1, w):
    """скруглённая палочка (конечность) из (x0,y0) в (x1,y1)"""
    p = skia.Path(); ang = math.atan2(y1 - y0, x1 - x0); L = math.hypot(x1 - x0, y1 - y0)
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect(-w / 2, -w / 2, L + w / 2, w / 2), w / 2, w / 2))
    m = skia.Matrix(); m.setRotate(math.degrees(ang)); m.postTranslate(x0, y0); p.transform(m); return p

def sky(c, top, bot, y0=0, y1=H):
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [C(tinted(top)), C(tinted(bot))]))
    c.drawRect(skia.Rect(-1800, -800, W + 1800, H + 800), p)

def glow(c, x, y, r, col, a=0.5):
    p = skia.Paint(AntiAlias=True)
    cc = col
    p.setShader(skia.GradientShader.MakeRadial(skia.Point(x, y), r, [C((cc[0], cc[1], cc[2], a)), C((cc[0], cc[1], cc[2], 0))]))
    c.drawCircle(x, y, r, p)

# ---------- шрифты ----------
_fonts = {}
def font(size, bold=True, serif=True):
    key = (size, bold, serif)
    if key not in _fonts:
        f = '/usr/share/fonts/truetype/dejavu/DejaVu%s%s.ttf' % ('Serif' if serif else 'Sans', '-Bold' if bold else '')
        _fonts[key] = skia.Font(skia.Typeface.MakeFromFile(f), size)
    return _fonts[key]
def text(c, s, x, y, size, col, bold=True, serif=True, align='center', sh=0.6):
    f = font(size, bold, serif); w = f.measureText(s)
    xx = x - w / 2 if align == 'center' else (x - w if align == 'right' else x)
    if sh: c.drawString(s, xx + 3 * sh, y + 4 * sh, f, P((20, 14, 30, 0.25), blur=3, raw=True))
    c.drawString(s, xx, y, f, P(col))
    return w

# ---------- орнамент ----------
def tulip(c, x, y, s, col, leaf=None):
    """народный тюльпанный мотив (растительный, без символики)"""
    p = skia.Path(); p.moveTo(x, y - 30 * s)
    p.cubicTo(x + 16 * s, y - 26 * s, x + 18 * s, y - 6 * s, x + 4 * s, y)
    p.lineTo(x - 4 * s, y); p.cubicTo(x - 18 * s, y - 6 * s, x - 16 * s, y - 26 * s, x, y - 30 * s); p.close()
    c.drawPath(p, P(col))
    c.drawPath(poly([(x - 10 * s, y - 24 * s), (x - 3 * s, y - 34 * s), (x, y - 22 * s)]), P(col))
    c.drawPath(poly([(x + 10 * s, y - 24 * s), (x + 3 * s, y - 34 * s), (x, y - 22 * s)]), P(col))
    lc = leaf or shade(PAL['green'], 0.9)
    c.drawLine(x, y, x, y + 22 * s, P(lc, stroke=3 * s))
    l = skia.Path(); l.moveTo(x, y + 18 * s); l.quadTo(x + 18 * s, y + 4 * s, x + 22 * s, y + 10 * s); l.quadTo(x + 12 * s, y + 20 * s, x, y + 18 * s); c.drawPath(l, P(lc))
    l = skia.Path(); l.moveTo(x, y + 14 * s); l.quadTo(x - 18 * s, y, x - 22 * s, y + 6 * s); l.quadTo(x - 12 * s, y + 16 * s, x, y + 14 * s); c.drawPath(l, P(lc))

def scallops(c, x0, x1, y, r, col, down=True):
    n = max(1, int((x1 - x0) / (2 * r)))
    rr_ = (x1 - x0) / (2 * n)
    p = skia.Path()
    for i in range(n):
        cx = x0 + rr_ * (2 * i + 1); p.addCircle(cx, y, rr_)
    c.save(); c.clipRect(skia.Rect(x0, y if down else y - rr_ - 2, x1, y + rr_ + 2 if down else y)); c.drawPath(p, P(col)); c.restore()

# ---------- наличник (окно) ----------
def window(c, x, y, w, h, light=None, frame=None, shutters=1.0, inside=False, curtain=None):
    """резное окно: x,y — центр стекла. light — цвет стекла. shutters: 1 открыты, 0 закрыты"""
    fr_ = frame or PAL['blue']; white = PAL['white']
    # верхний кокошник
    top = skia.Path(); top.moveTo(x - w * 0.72, y - h * 0.55); top.lineTo(x + w * 0.72, y - h * 0.55)
    top.lineTo(x + w * 0.6, y - h * 0.72); top.quadTo(x, y - h * 1.08, x - w * 0.6, y - h * 0.72); top.close()
    fill(c, top, fr_)
    c.drawPath(ov(x, y - h * 0.72, w * 0.18, h * 0.09), P(white))
    tulip(c, x, y - h * 0.7, w * 0.006 * 1.0 + 0.35, PAL['red'])
    fill(c, rr(x - w * 0.62, y - h * 0.58, x + w * 0.62, y + h * 0.62, 6), fr_)
    gl = light or hx('BFE3F2')
    c.drawPath(rr(x - w * 0.5, y - h * 0.5, x + w * 0.5, y + h * 0.5, 4), P(gl))
    if curtain:
        cp = skia.Path(); cp.moveTo(x - w * 0.5, y - h * 0.5); cp.lineTo(x - w * 0.12, y - h * 0.5); cp.quadTo(x - w * 0.3, y, x - w * 0.5, y + h * 0.3); cp.close()
        c.drawPath(cp, P(curtain))
        cp = skia.Path(); cp.moveTo(x + w * 0.5, y - h * 0.5); cp.lineTo(x + w * 0.12, y - h * 0.5); cp.quadTo(x + w * 0.3, y, x + w * 0.5, y + h * 0.3); cp.close()
        c.drawPath(cp, P(curtain))
    c.drawLine(x, y - h * 0.5, x, y + h * 0.5, P(fr_, stroke=w * 0.06))
    c.drawLine(x - w * 0.5, y - h * 0.08, x + w * 0.5, y - h * 0.08, P(fr_, stroke=w * 0.06))
    # подоконник
    fill(c, rr(x - w * 0.78, y + h * 0.58, x + w * 0.78, y + h * 0.7, 5), shade(fr_, 0.85))
    scallops(c, x - w * 0.7, x + w * 0.7, y + h * 0.7, w * 0.06, shade(fr_, 0.85))
    if not inside:
        for sd in (-1, 1):   # ставни
            ow = w * 0.5 * shutters
            x0 = x + sd * w * 0.62; x1 = x0 + sd * ow if shutters > 0.02 else x0
            if shutters < 0.98:
                x1 = x + sd * w * 0.62 + sd * w * 0.52 * shutters
            sp = rr(x0, y - h * 0.55, x0 + sd * w * 0.52 * max(0.05, shutters), y + h * 0.58, 4)
            fill(c, sp, PAL['teal'], sh=0.6)
            mx = x0 + sd * w * 0.26 * max(0.05, shutters)
            c.drawPath(ov(mx, y, w * 0.09 * max(0.2, shutters), h * 0.16), P(PAL['white']))

# ---------- дома и строения ----------
def logwall(c, x0, y0, x1, y1, col, step=34):
    c.drawRect(skia.Rect(x0, y0, x1, y1), P(col))
    y = y1 - step
    while y > y0 + 4:
        c.drawLine(x0, y, x1, y, P(shade(col, 0.82), stroke=3))
        y -= step
    for xx in (x0, x1):
        yy = y1 - step / 2
        while yy > y0:
            c.drawCircle(xx, yy, step * 0.42, P(shade(col, 1.08))); c.drawCircle(xx, yy, step * 0.2, P(shade(col, 0.85))); yy -= step

def house(c, x, ground, w=520, h=300, wall=None, roof=None, light=None, n_win=2, shutters=1.0, chimney_smoke=None, t=0.0):
    wall = wall or PAL['wood']; roof = roof or hx('5A6B8C')
    fill(c, rr(x - w / 2 - 6, ground - h, x + w / 2 + 6, ground, 4), shade(wall, 0.8))
    c.save(); logwall(c, x - w / 2, ground - h, x + w / 2, ground, wall); c.restore()
    rp = poly([(x - w / 2 - 50, ground - h + 4), (x, ground - h - h * 0.75), (x + w / 2 + 50, ground - h + 4)])
    fill(c, rp, roof)
    gp = poly([(x - w / 2 + 20, ground - h), (x, ground - h - h * 0.62), (x + w / 2 - 20, ground - h)])
    c.drawPath(gp, P(shade(wall, 0.9)))
    c.drawPath(circ(x, ground - h - h * 0.28, h * 0.1), P(light or PAL['blue']))
    # причелины с подзором
    scallops(c, x - w / 2 - 40, x + w / 2 + 40, ground - h + 6, 14, PAL['white'])
    if chimney_smoke is not None:
        cx = x + w * 0.25
        fill(c, rr(cx - 22, ground - h - h * 0.6, cx + 22, ground - h - h * 0.2, 3), hx('8C5A4A'))
        for k in range(4):
            ph = (t * 0.25 + k / 4) % 1
            c.drawCircle(cx + wob(t + k, 0.3, 14) + ph * 40, ground - h - h * 0.62 - ph * 180, 16 + ph * 26,
                         P((240, 240, 245, 0.55 * (1 - ph)), raw=True))
    gap = w / (n_win + 1)
    for i in range(n_win):
        window(c, x - w / 2 + gap * (i + 1), ground - h * 0.52, w * 0.17, h * 0.34, light=light, shutters=shutters)

def bathhouse(c, x, ground, w=430, h=230, t=0.0, smoke=False):
    wall = shade(PAL['wood'], 0.9)
    fill(c, rr(x - w / 2, ground - h, x + w / 2, ground, 4), wall)
    logwall(c, x - w / 2, ground - h, x + w / 2, ground, wall, step=30)
    # низкая крыша (по ней ходят козы): скаты от ROOF_L до ROOF_R
    rp = poly([(x - w / 2 - 40, ground - h + 8), (x, ground - h - 110), (x + w / 2 + 40, ground - h + 8)])
    fill(c, rp, hx('6E5A48'))
    for k in range(1, 6):
        yy = ground - h + 8 - k * 20
        half = (w / 2 + 40) * (1 - k * 20 / 118)
        c.drawLine(x - half, yy, x + half, yy, P(hx('5A4838'), stroke=2.5))
    fill(c, rr(x - 50, ground - 150, x + 30, ground, 4), hx('6B4A30'))   # дверь
    c.drawCircle(x + 15, ground - 75, 6, P(hx('3A2A22')))
    window(c, x + w * 0.3, ground - h * 0.55, 70, 56, light=hx('E9D9A8'), shutters=1.0)
def bath_roof_y(x, bx, ground, w=430, h=230):
    """высота поверхности крыши бани в точке x"""
    half = w / 2 + 40; apex = ground - h - 110; base = ground - h + 8
    k = 1 - min(1, abs(x - bx) / half); return lerp(base, apex, k)

def mosque(c, x, ground, s=1.0, light=None):
    """сельская мечеть: стены, зелёный купол, минарет. Без надписей."""
    wall = hx('EFE6D2'); green = hx('3E8A5A')
    fill(c, rr(x - 260 * s, ground - 230 * s, x + 260 * s, ground, 6), wall)
    for i in range(5):
        wx = x - 200 * s + i * 100 * s
        p = skia.Path(); p.moveTo(wx - 26 * s, ground - 60 * s); p.lineTo(wx - 26 * s, ground - 150 * s)
        p.quadTo(wx, ground - 200 * s, wx + 26 * s, ground - 150 * s); p.lineTo(wx + 26 * s, ground - 60 * s); p.close()
        c.drawPath(p, P(light or hx('9FC9DD')))
    fill(c, rr(x - 280 * s, ground - 250 * s, x + 280 * s, ground - 226 * s, 4), green)
    d = skia.Path(); d.moveTo(x - 130 * s, ground - 250 * s); d.cubicTo(x - 130 * s, ground - 380 * s, x - 20 * s, ground - 400 * s, x, ground - 440 * s)
    d.cubicTo(x + 20 * s, ground - 400 * s, x + 130 * s, ground - 380 * s, x + 130 * s, ground - 250 * s); d.close()
    fill(c, d, green)
    # минарет
    mx = x + 330 * s
    fill(c, rr(mx - 34 * s, ground - 560 * s, mx + 34 * s, ground, 4), wall)
    fill(c, rr(mx - 50 * s, ground - 470 * s, mx + 50 * s, ground - 446 * s, 4), green)
    sp = poly([(mx - 40 * s, ground - 560 * s), (mx, ground - 680 * s), (mx + 40 * s, ground - 560 * s)]); fill(c, sp, green)
    # полумесяц
    cr = skia.Path(); cr.addCircle(mx, ground - 708 * s, 16 * s)
    cut = skia.Path(); cut.addCircle(mx + 7 * s, ground - 712 * s, 13 * s)
    cr = skia.Op(cr, cut, skia.PathOp.kDifference_PathOp); c.drawPath(cr, P(hx('E8C468')))
    fill(c, rr(x - 46 * s, ground - 130 * s, x + 46 * s, ground, 30 * s), hx('7A5536'))

def birch(c, x, ground, h=520, t=0.0, s=1.0, leaves=None):
    sw = wob(t, 0.23, 6, x * 0.01)
    trunk = skia.Path(); trunk.moveTo(x - 14 * s, ground); trunk.quadTo(x - 6 * s + sw * 0.3, ground - h * 0.5, x + sw, ground - h)
    trunk.lineTo(x + 6 * s + sw, ground - h); trunk.quadTo(x + 8 * s + sw * 0.3, ground - h * 0.5, x + 14 * s, ground); trunk.close()
    fill(c, trunk, PAL['white'], sh=0.6)
    rnd = random.Random(int(x))
    for k in range(7):
        yy = ground - rnd.uniform(0.05, 0.9) * h
        c.drawLine(x - 8 * s, yy, x + rnd.uniform(-2, 8) * s, yy + 3, P(hx('3A3A3A'), stroke=4 * s))
    lc = leaves or PAL['green']
    for k in range(9):
        a = k / 9 * 2 * math.pi
        lx = x + sw + math.cos(a) * 110 * s + wob(t, 0.3, 5, k); ly = ground - h + 40 * s + math.sin(a) * 70 * s
        fill(c, ov(lx, ly, 80 * s, 56 * s), shade(lc, 0.9 + 0.1 * (k % 3)), sh=0.5)

def fence(c, x0, x1, ground, h=120, col=None, step=36, t=0.0, bow=None):
    col = col or shade(PAL['wood'], 1.05)
    fill(c, rr(x0, ground - h * 0.75, x1, ground - h * 0.65, 3), shade(col, 0.85), sh=0.5)
    fill(c, rr(x0, ground - h * 0.3, x1, ground - h * 0.2, 3), shade(col, 0.85), sh=0.5)
    x = x0
    i = 0
    while x < x1:
        ang = 0
        if bow is not None: ang = bow(x)
        c.save(); c.translate(x + step * 0.35, ground); c.rotate(ang)
        p = poly([(-step * 0.35, 0), (-step * 0.35, -h + 14), (0, -h), (step * 0.35, -h + 14), (step * 0.35, 0)])
        fill(c, p, col if i % 2 else shade(col, 0.95), sh=0.6)
        c.restore(); x += step; i += 1

def gate(c, x, ground, open_=0.0, string=True, latch=False, sign=False, h=150):
    """калитка: шарнир слева в x, ширина 120; open_ 0..1 — поворот створки"""
    w = 120 * (1 - 0.85 * open_)
    fill(c, rr(x - 12, ground - h - 20, x + 6, ground, 3), shade(PAL['wood'], 0.7))
    fill(c, rr(x + 126, ground - h - 20, x + 144, ground, 3), shade(PAL['wood'], 0.7))
    door = rr(x + 4, ground - h, x + 4 + w, ground - 6, 4)
    fill(c, door, PAL['teal'])
    for k in range(1, 4):
        c.drawLine(x + 4 + w * k / 4, ground - h + 8, x + 4 + w * k / 4, ground - 12, P(shade(PAL['teal'], 0.8), stroke=3))
    if string and open_ < 0.05:
        c.drawPath(ov(x + 4 + w, ground - h * 0.6, 14, 9), P(hx('E9E1C9'), stroke=3))
        c.drawLine(x + 4 + w, ground - h * 0.6, x + 135, ground - h * 0.6, P(hx('E9E1C9'), stroke=3))
    if latch:
        fill(c, rr(x + w - 30, ground - h * 0.62, x + 150, ground - h * 0.54, 3), hx('5A5A62'))
        c.drawPath(circ(x + 150, ground - h * 0.58, 9), P(hx('5A5A62')))

def haystack(c, x, ground, w=300, h=230, puff=0.0, t=0.0):
    sx = 1 + 0.08 * puff; sy = 1 - 0.06 * puff
    c.save(); c.translate(x, ground); c.scale(sx, sy)
    p = skia.Path(); p.moveTo(-w / 2, 0); p.cubicTo(-w / 2, -h * 0.7, -w * 0.2, -h, 0, -h); p.cubicTo(w * 0.2, -h, w / 2, -h * 0.7, w / 2, 0); p.close()
    fill(c, p, PAL['hay'])
    rnd = random.Random(7)
    for k in range(26):
        xx = rnd.uniform(-w * 0.42, w * 0.42); yy = -rnd.uniform(0.05, 0.85) * h
        c.drawLine(xx, yy, xx + rnd.uniform(-18, 18), yy - rnd.uniform(6, 20), P(shade(PAL['hay'], 0.82), stroke=3))
    c.restore()

def woodpile(c, x, ground, w=260, rows=4):
    for r in range(rows):
        n = int(w / 46) - r
        for k in range(n):
            cx = x - (n - 1) * 23 + k * 46; cy = ground - 24 - r * 40
            c.drawPath(circ(cx, cy, 22), P(shade(PAL['wood'], 0.85)))
            c.drawPath(circ(cx, cy, 14), P(hx('E3B984')))
            c.drawPath(circ(cx, cy, 5), P(shade(PAL['wood'], 0.75)))

def ground_strip(c, y, col, path_col=None, t=0.0):
    c.drawRect(skia.Rect(-1800, y, W + 1800, H + 800), P(col))
    if path_col:
        p = skia.Path(); p.moveTo(-1800, y + 150); p.cubicTo(500, y + 60, 1100, y + 180, W + 1800, y + 90); p.lineTo(W + 1800, y + 170)
        p.cubicTo(1100, y + 260, 500, y + 140, -1800, y + 230); p.close(); c.drawPath(p, P(path_col))

def hills(c, y, col, amp=60, seed=1, x_off=0):
    rnd = random.Random(seed); p = skia.Path(); p.moveTo(-1800 + x_off, H + 600); p.lineTo(-1800 + x_off, y)
    x = -1800
    while x < W + 1800:
        nx = x + rnd.uniform(260, 420); p.quadTo(x + (nx - x) / 2 + x_off, y - rnd.uniform(0.3, 1) * amp, nx + x_off, y); x = nx
    p.lineTo(x + x_off, H + 600); p.close(); fill(c, p, col, sh=0.5)

def cloud(c, x, y, s=1.0, col=None):
    col = col or (255, 255, 255, 0.9)
    p = skia.Path()
    for dx, dy, r in ((0, 0, 50), (55, -20, 60), (115, 0, 48), (60, 18, 50)):
        p.addCircle(x + dx * s, y + dy * s, r * s)
    fill(c, p, col, sh=0.4)

def stars(c, n=60, seed=3, a=1.0, t=0.0):
    rnd = random.Random(seed)
    for k in range(n):
        x = rnd.uniform(0, W); y = rnd.uniform(0, H * 0.5); r = rnd.uniform(1.5, 3.5)
        tw = 0.6 + 0.4 * math.sin(t * rnd.uniform(0.5, 1.2) + k)
        c.drawCircle(x, y, r, P((255, 248, 220, a * tw), raw=True))

def moon(c, x, y, r=50, col=None):
    p = skia.Path(); p.addCircle(x, y, r); cut = skia.Path(); cut.addCircle(x + r * 0.45, y - r * 0.2, r * 0.85)
    p = skia.Op(p, cut, skia.PathOp.kDifference_PathOp); glow(c, x, y, r * 3, hx('FFF3C4'), 0.25); c.drawPath(p, P(col or hx('FFF0B8')))

def sun(c, x, y, r=70, col=None):
    glow(c, x, y, r * 3.2, col or hx('FFE6A0'), 0.45); c.drawPath(circ(x, y, r), P(col or hx('FFE08A')))

# ---------- интерьер ----------
def interior(c, wall=None, floor=None, floor_y=820):
    wall = wall or hx('C9935C')
    logwall(c, -1000, -600, W + 1000, floor_y, wall, step=48)
    c.drawRect(skia.Rect(-1000, floor_y, W + 1000, H + 600), P(floor or hx('8E6040')))
    for k in range(-6, 30):
        c.drawLine(k * 110, floor_y, k * 110 - 300, H + 300, P(shade(floor or hx('8E6040'), 0.86), stroke=3))
    fill(c, rr(-1000, floor_y - 14, W + 1000, floor_y + 4, 2), shade(wall, 0.7), sh=0.4)

def rug(c, x, y, w=300, h=90, col=None, angle=0):
    col = col or hx('8E2F3A')
    c.save(); c.translate(x, y); c.rotate(angle)
    fill(c, rr(-w / 2, -h / 2, w / 2, h / 2, 6), col, sh=0.4)
    c.drawPath(rr(-w / 2 + 12, -h / 2 + 10, w / 2 - 12, h / 2 - 10, 4), P(hx('E8C468'), stroke=4))
    # михраб-арка на коврике (простая форма, без надписей)
    a = skia.Path(); a.moveTo(w / 2 - 30, -h / 2 + 20); a.lineTo(w / 2 - 70, -h / 2 + 20); a.quadTo(w / 2 - 110, 0, w / 2 - 70, h / 2 - 20)
    a.lineTo(w / 2 - 30, h / 2 - 20); a.close(); c.drawPath(a, P(shade(col, 1.25)))
    c.restore()

def lamp(c, x, y, t=0.0, on=True):
    c.drawLine(x, y - 300, x, y - 40, P(hx('3A2A22'), stroke=3))
    if on: glow(c, x, y, 260 + wob(t, 0.7, 10), hx('FFD98A'), 0.45)
    p = skia.Path(); p.moveTo(x - 50, y); p.lineTo(x - 26, y - 46); p.lineTo(x + 26, y - 46); p.lineTo(x + 50, y); p.close()
    fill(c, p, hx('2F6E64'))
    c.drawPath(ov(x, y + 6, 18, 14), P(hx('FFF1BF') if on else hx('9A9A9A')))

def table(c, x, ground, w=360, h=150, col=None, cloth=None):
    col = col or shade(PAL['wood'], 0.85)
    for sx in (-1, 1):
        fill(c, rr(x + sx * (w / 2 - 30) - 9, ground - h, x + sx * (w / 2 - 30) + 9, ground, 3), shade(col, 0.85))
    fill(c, rr(x - w / 2, ground - h - 18, x + w / 2, ground - h, 4), col)
    if cloth:
        fill(c, rr(x - w / 2 - 10, ground - h - 22, x + w / 2 + 10, ground - h + 30, 5), cloth, sh=0.6)
        scallops(c, x - w / 2 - 10, x + w / 2 + 10, ground - h + 30, 12, cloth)
    return ground - h - 18

def bench(c, x, ground, w=300, h=80, col=None):
    col = col or shade(PAL['wood'], 0.95)
    for sx in (-1, 1): fill(c, rr(x + sx * (w / 2 - 26) - 8, ground - h, x + sx * (w / 2 - 26) + 8, ground, 3), shade(col, 0.8))
    fill(c, rr(x - w / 2, ground - h - 14, x + w / 2, ground - h, 4), col)
    return ground - h - 14

def book_on_stand(c, x, y, s=1.0):
    """Коран на подставке-рехле: закрытый переплёт, без надписей"""
    fill(c, poly([(x - 60 * s, y), (x, y - 50 * s), (x + 60 * s, y), (x + 50 * s, y + 8 * s), (x, y - 36 * s), (x - 50 * s, y + 8 * s)]), shade(PAL['wood'], 0.75))
    fill(c, poly([(x - 48 * s, y - 14 * s), (x, y - 54 * s), (x + 48 * s, y - 14 * s), (x, y - 26 * s)]), hx('2F6E4F'))
    c.drawPath(poly([(x - 40 * s, y - 16 * s), (x, y - 48 * s), (x + 40 * s, y - 16 * s), (x, y - 28 * s)]), P(hx('C9A54A'), stroke=2.5 * s))

def notebook(c, x, y, s=1.0, words=(), underline=0.0, write=1.0, angle=0):
    """тетрадь Рамадана. words: [(слово, y-строка)]. write 0..1 — сколько написано у последнего слова"""
    c.save(); c.translate(x, y); c.rotate(angle); c.scale(s, s)
    fill(c, rr(-170, -110, 170, 110, 8), hx('2E5E8A'))
    fill(c, rr(-160, -102, -4, 102, 4), PAL['white'], sh=0.3); fill(c, rr(4, -102, 160, 102, 4), PAL['white'], sh=0.3)
    for k in range(7):
        yy = -80 + k * 28
        c.drawLine(-150, yy, -14, yy, P(hx('B9D4E6'), stroke=1.5)); c.drawLine(14, yy, 150, yy, P(hx('B9D4E6'), stroke=1.5))
    for n, (wd, side) in enumerate(words):
        cx = -82 if side == 0 else 82
        f = font(48, True, True); wdt = f.measureText(wd)
        k = write if n == len(words) - 1 else 1.0
        c.save(); c.clipRect(skia.Rect(cx - wdt / 2 - 4, -60, cx - wdt / 2 + wdt * k + 4, 30)); text(c, wd, cx, 6, 48, hx('1F2A4D'), sh=0); c.restore()
        if n == len(words) - 1 and underline > 0:
            for u in range(2):
                uk = clamp01(underline * 2 - u)
                if uk > 0: c.drawLine(cx - wdt / 2, 22 + u * 12, cx - wdt / 2 + wdt * uk, 22 + u * 12, P(PAL['red'], stroke=4))
    c.restore()

def alarm_clock(c, x, y, s=1.0, ang=0.0, col=None, ring=0.0):
    col = col or PAL['red']
    c.save(); c.translate(x, y); c.rotate(ang + damped(ring, 8, 6, 3)); c.scale(s, s)
    for sd in (-1, 1): c.drawLine(sd * 18, 22, sd * 26, 34, P(hx('3A2A22'), stroke=5))
    for sd in (-1, 1): fill(c, circ(sd * 20, -30, 12), shade(col, 0.85), sh=0.3)
    fill(c, circ(0, 0, 32), col, sh=0.5); c.drawPath(circ(0, 0, 24), P(PAL['white']))
    c.drawLine(0, 0, 0, -16, P(hx('3A2A22'), stroke=3)); c.drawLine(0, 0, 11, 4, P(hx('3A2A22'), stroke=3))
    c.restore()

def wall_clock(c, x, y, r=60, hh=12.0, mm=0.0):
    fill(c, circ(x, y, r), hx('2F6E64')); c.drawPath(circ(x, y, r * 0.82), P(PAL['white']))
    for k in range(12):
        a = k / 12 * 2 * math.pi; c.drawLine(x + math.sin(a) * r * 0.68, y - math.cos(a) * r * 0.68, x + math.sin(a) * r * 0.76, y - math.cos(a) * r * 0.76, P(hx('3A2A22'), stroke=3))
    a = (hh % 12 + mm / 60) / 12 * 2 * math.pi; c.drawLine(x, y, x + math.sin(a) * r * 0.42, y - math.cos(a) * r * 0.42, P(hx('3A2A22'), stroke=6))
    a = mm / 60 * 2 * math.pi; c.drawLine(x, y, x + math.sin(a) * r * 0.66, y - math.cos(a) * r * 0.66, P(hx('3A2A22'), stroke=4))

def phone(c, x, y, s=1.0, ang=0.0, glow_=True):
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    if glow_: glow(c, 0, 0, 90, hx('9FD8FF'), 0.35)
    fill(c, rr(-16, -28, 16, 28, 6), hx('2B2B33'), sh=0.4); c.drawPath(rr(-12, -22, 12, 22, 3), P(hx('8FD0F5')))
    c.restore()

def monitor(c, x, y, t=0.0, on=True):
    if on: glow(c, x, y, 380, hx('7FC4FF'), 0.35 + wob(t, 1.3, 0.04))
    fill(c, rr(x - 150, y - 100, x + 150, y + 80, 8), hx('2B2B33'))
    if on:
        c.drawPath(rr(x - 136, y - 88, x + 136, y + 66, 4), P(hx('6FB7F0')))
        # простая «игра»: бегущие кубики
        for k in range(5):
            px = x - 120 + ((t * 60 + k * 55) % 240); c.drawPath(rr(px, y + 20 - 18 * (k % 2), px + 22, y + 42 - 18 * (k % 2), 3), P(hx('F2C14E')))
        c.drawRect(skia.Rect(x - 136, y + 44, x + 136, y + 66), P(hx('4F9A5E')))
    fill(c, rr(x - 18, y + 80, x + 18, y + 120, 3), hx('2B2B33')); fill(c, rr(x - 70, y + 116, x + 70, y + 128, 4), hx('2B2B33'))

def bed(c, x, ground, w=520, col=None, blanket=None):
    col = col or shade(PAL['wood'], 0.8)
    fill(c, rr(x - w / 2, ground - 210, x - w / 2 + 30, ground, 6), col)
    fill(c, rr(x - w / 2, ground - 110, x + w / 2, ground - 50, 6), col)
    fill(c, rr(x - w / 2 + 34, ground - 150, x + w / 2 - 10, ground - 104, 10), PAL['white'])
    return ground - 140

def fridge(c, x, ground, open_=0.0, light=0.0, w=210, h=430):
    fill(c, rr(x - w / 2, ground - h, x + w / 2, ground, 16), hx('E6ECEF'))
    c.drawLine(x - w / 2, ground - h * 0.66, x + w / 2, ground - h * 0.66, P(hx('B8C2C8'), stroke=4))
    if open_ > 0:
        c.drawPath(rr(x - w / 2 + 12, ground - h * 0.64, x + w / 2 - 12, ground - 14, 8), P(hx('F6FBFF')))
        glow(c, x, ground - h * 0.35, 300, hx('DFF4FF'), 0.5 * light)
        for k in range(3): c.drawLine(x - w / 2 + 14, ground - h * 0.64 + 80 + k * 90, x + w / 2 - 14, ground - h * 0.64 + 80 + k * 90, P(hx('C9D6DD'), stroke=4))
        # банка катыка
        fill(c, rr(x + 20, ground - h * 0.64 + 22, x + 74, ground - h * 0.64 + 78, 8), PAL['white'], sh=0.3)
        c.drawPath(rr(x + 18, ground - h * 0.64 + 16, x + 76, ground - h * 0.64 + 30, 4), P(PAL['red']))
        dw = w * open_
        fill(c, rr(x - w / 2 - dw, ground - h * 0.66, x - w / 2, ground, 10), hx('D5DDE1'), sh=0.6)
    else:
        c.drawLine(x - w / 2 + 22, ground - h * 0.6, x - w / 2 + 22, ground - h * 0.4, P(hx('9AA6AD'), stroke=8))
    c.drawLine(x - w / 2 + 22, ground - h * 0.9, x - w / 2 + 22, ground - h * 0.74, P(hx('9AA6AD'), stroke=8))

def wardrobe(c, x, ground, w=260, h=520, open_=0.0):
    col = shade(PAL['wood'], 0.75)
    fill(c, rr(x - w / 2, ground - h, x + w / 2, ground, 8), col)
    if open_ > 0:
        c.drawPath(rr(x - w / 2 + 12, ground - h + 12, x + w / 2 - 12, ground - 12, 4), P(shade(col, 0.6)))
    else:
        c.drawLine(x, ground - h + 10, x, ground - 10, P(shade(col, 0.7), stroke=4))
        c.drawPath(circ(x - 16, ground - h / 2, 7), P(PAL['hay'])); c.drawPath(circ(x + 16, ground - h / 2, 7), P(PAL['hay']))

def coat(c, x, y, sway=0.0, col=None):
    """пальто на вешалке: x,y — крючок"""
    col = col or hx('6D5A8A')
    c.save(); c.translate(x, y); c.rotate(sway)
    c.drawLine(-40, 18, 0, 0, P(hx('3A2A22'), stroke=4)); c.drawLine(40, 18, 0, 0, P(hx('3A2A22'), stroke=4))
    p = skia.Path(); p.moveTo(-50, 20); p.lineTo(50, 20); p.lineTo(64, 250); p.lineTo(-64, 250); p.close(); fill(c, p, col)
    for sd in (-1, 1):
        sl = skia.Path(); sl.moveTo(sd * 46, 24); sl.lineTo(sd * 74, 30 + abs(sway) * 2); sl.lineTo(sd * 70 + sd * sway * 3, 210); sl.lineTo(sd * 52, 206); sl.close(); fill(c, sl, shade(col, 0.9), sh=0.4)
    c.drawLine(0, 30, 0, 245, P(shade(col, 0.75), stroke=3))
    c.restore()

def boot(c, x, y, s=1.0, ang=0.0, col=None):
    col = col or hx('4A3226')
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    p = skia.Path(); p.moveTo(-14, -50); p.lineTo(14, -50); p.lineTo(16, -12); p.lineTo(40, -6); p.quadTo(44, 6, 36, 8); p.lineTo(-16, 8); p.close(); fill(c, p, col, sh=0.5)
    c.restore()

def sock(c, x, y, s=1.0, ang=0.0, col=None, shiver=0.0):
    col = col or hx('5C8FD6')
    c.save(); c.translate(x + shiver, y); c.rotate(ang); c.scale(s, s)
    p = skia.Path(); p.moveTo(-14, -60); p.lineTo(14, -60); p.lineTo(14, -6); p.quadTo(14, 14, 36, 14); p.quadTo(48, 16, 46, 26); p.quadTo(40, 34, 20, 32)
    p.lineTo(-4, 32); p.quadTo(-16, 30, -14, 10); p.close(); fill(c, p, col, sh=0.4)
    c.drawLine(-14, -48, 14, -48, P(PAL['white'], stroke=5)); c.drawLine(-14, -38, 14, -38, P(PAL['white'], stroke=5))
    c.restore()

def bucket(c, x, y, s=1.0, ang=0.0, oats=True, upside=False):
    c.save(); c.translate(x, y); c.rotate(ang + (180 if upside else 0)); c.scale(s, s)
    p = poly([(-36, -50), (36, -50), (28, 10), (-28, 10)]); fill(c, p, hx('8A97A3'), sh=0.5)
    c.drawLine(-34, -36, 34, -36, P(hx('6E7B87'), stroke=3))
    a = skia.Path(); a.addArc(skia.Rect(-36, -86, 36, -14), 180, 180); c.drawPath(a, P(hx('5A5A62'), stroke=3))
    if oats and not upside: c.drawPath(ov(0, -50, 34, 8), P(hx('D9C08A')))
    c.restore()

def ladder(c, x0, y0, x1, y1, w=60):
    ang = math.atan2(y1 - y0, x1 - x0); nx, ny = -math.sin(ang) * w / 2, math.cos(ang) * w / 2
    col = shade(PAL['wood'], 0.9)
    fill(c, capsule(x0 + nx, y0 + ny, x1 + nx, y1 + ny, 10), col, sh=0.5); fill(c, capsule(x0 - nx, y0 - ny, x1 - nx, y1 - ny, 10), col, sh=0.5)
    L = math.hypot(x1 - x0, y1 - y0); n = int(L / 50)
    for k in range(1, n):
        f = k / n; cx, cy = lerp(x0, x1, f), lerp(y0, y1, f); c.drawLine(cx + nx, cy + ny, cx - nx, cy - ny, P(col, stroke=8))

def kazan(c, x, ground, s=1.0, t=0.0, steam=1.0, fire=1.0):
    # очаг и огонь (мягкое пламя)
    fill(c, rr(x - 170 * s, ground - 110 * s, x + 170 * s, ground, 10), hx('8C6E5A'))
    for k in range(5):
        fx = x - 90 * s + k * 45 * s; fh = (40 + 18 * math.sin(t * 5 + k * 1.7)) * s * fire
        if fire > 0:
            p = skia.Path(); p.moveTo(fx - 18 * s, ground - 100 * s); p.quadTo(fx - 10 * s, ground - 100 * s - fh * 0.6, fx + wob(t, 1.5, 5, k), ground - 100 * s - fh)
            p.quadTo(fx + 10 * s, ground - 100 * s - fh * 0.6, fx + 18 * s, ground - 100 * s); p.close(); c.drawPath(p, P(hx('F2A03D', 0.95)))
    p = skia.Path(); p.moveTo(x - 220 * s, ground - 220 * s); p.cubicTo(x - 220 * s, ground - 60 * s, x + 220 * s, ground - 60 * s, x + 220 * s, ground - 220 * s); p.close()
    fill(c, p, hx('3B3B42'))
    fill(c, rr(x - 236 * s, ground - 234 * s, x + 236 * s, ground - 212 * s, 8), hx('4A4A52'))
    if steam > 0:
        for k in range(5):
            ph = (t * 0.3 + k / 5) % 1
            c.drawCircle(x - 120 * s + k * 60 * s + wob(t + k, 0.4, 15), ground - 240 * s - ph * 220 * s, (20 + 30 * ph) * s, P((250, 250, 250, 0.45 * (1 - ph) * steam), raw=True))

def plate_echpochmak(c, x, y, n=5, s=1.0, crumb=False, steam=0.0, t=0.0):
    fill(c, ov(x, y, 110 * s, 26 * s), PAL['white'], sh=0.5); c.drawPath(ov(x, y, 90 * s, 18 * s), P(hx('E6DCC8')))
    pos = [(-50, -8), (0, -12), (50, -8), (-25, -36), (25, -36), (0, -60)]
    for k in range(min(n, 6)):
        dx, dy = pos[k]; cx, cy = x + dx * s, y + dy * s
        fill(c, poly([(cx - 30 * s, cy + 12 * s), (cx + 30 * s, cy + 12 * s), (cx, cy - 30 * s)]), hx('D4913F'), sh=0.4)
        c.drawPath(circ(cx, cy - 2 * s, 5 * s), P(hx('8A5A2A')))
    if crumb and n == 0: c.drawPath(circ(x + 14 * s, y - 6 * s, 5 * s), P(hx('D4913F')))
    if steam > 0:
        for k in range(3):
            ph = (t * 0.4 + k / 3) % 1
            c.drawCircle(x - 30 * s + k * 30 * s + wob(t + k, 0.5, 6), y - 70 * s - ph * 90 * s, (8 + 14 * ph) * s, P((255, 255, 255, 0.5 * (1 - ph) * steam), raw=True))

def dates_water(c, x, y, s=1.0):
    fill(c, ov(x, y, 60 * s, 14 * s), PAL['white'], sh=0.4)
    for k in range(4): c.drawPath(ov(x - 30 * s + k * 20 * s, y - 8 * s, 10 * s, 6 * s), P(hx('6B3A22')))
    fill(c, rr(x + 70 * s, y - 50 * s, x + 100 * s, y + 6 * s, 6), (190, 225, 245, 0.85), sh=0.3)

def lantern(c, x, y, on=1.0, t=0.0):
    c.drawLine(x, y - 40, x, y - 18, P(hx('3A2A22'), stroke=2))
    if on > 0: glow(c, x, y, 110, hx('FFD27A'), 0.5 * on * (0.9 + 0.1 * math.sin(t * 3 + x)))
    fill(c, ov(x, y, 20, 26), mix(hx('C8413B'), hx('FFD27A'), on * 0.6), sh=0.3)

def scarf_item(c, x, y, s=1.0, ang=0.0, flutter=0.0):
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    p = skia.Path(); p.moveTo(-70, 0); p.lineTo(70, 0); p.quadTo(30 + flutter * 10, 50, 0, 90 + flutter * 6); p.quadTo(-30 + flutter * 10, 50, -70, 0); p.close()
    fill(c, p, hx('E7A33E'), sh=0.4)
    c.drawPath(skia.Path(p), P(PAL['red'], stroke=6)); tulip(c, 0, 46, 0.6, PAL['red'])
    c.restore()

def sign(c, x, y, s=1.0, ang=0.0, lines=('Козы,', 'не открывайте!'), bite=0.0):
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    p = rr(-170, -70, 170, 70, 8)
    if bite > 0:
        b = skia.Path(); b.addCircle(170, 70, 34 * bite); p = skia.Op(p, b, skia.PathOp.kDifference_PathOp)
    fill(c, p, PAL['cream'])
    text(c, lines[0], 0, -12, 40, PAL['red'], serif=False, sh=0); text(c, lines[1], 0, 38, 36, PAL['red'], serif=False, sh=0)
    c.restore()

def flask(c, x, y, s=1.0, ang=0.0):
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    fill(c, rr(-44, -110, 44, 0, 14), hx('8FA8B8')); fill(c, rr(-18, -132, 18, -106, 5), hx('5F7A8B'))
    c.drawLine(-44, -70, 44, -70, P(hx('6F8898'), stroke=4)); c.drawLine(-44, -36, 44, -36, P(hx('6F8898'), stroke=4))
    c.restore()

def turnik(c, x, ground, w=300, h=420, sway=0.0):
    col = hx('5A5A62')
    fill(c, capsule(x - w / 2, ground, x - w / 2, ground - h, 16), col); fill(c, capsule(x + w / 2, ground, x + w / 2, ground - h, 16), col)
    c.save(); c.translate(0, sway); fill(c, capsule(x - w / 2, ground - h, x + w / 2, ground - h, 12), hx('8A8A92')); c.restore()

def camel(c, x, ground, s=1.0, t=0.0):
    """верблюдица: силуэт, на морде только линия рта"""
    col = hx('C99A5E'); dk = shade(col, 0.8)
    c.save(); c.translate(x, ground); c.scale(s, s)
    for lx, a in ((-60, 0), (-40, 3), (50, -2), (70, 2)): fill(c, capsule(lx, -150, lx + a * 3, 0, 18), dk, sh=0.4)
    b = skia.Path(); b.moveTo(-110, -150); b.cubicTo(-110, -220, -60, -250, -30, -210); b.cubicTo(0, -260, 60, -240, 90, -170); b.lineTo(100, -140); b.lineTo(-110, -130); b.close(); fill(c, b, col)
    nk = skia.Path(); nk.moveTo(80, -170); nk.cubicTo(130, -170, 140, -240, 150, -270); nk.lineTo(178, -262); nk.cubicTo(165, -220, 140, -150, 100, -140); nk.close(); fill(c, nk, col)
    fill(c, ov(178, -270, 34, 20), col); c.drawLine(196, -258, 210, -258, P(hx('3A2A22'), stroke=3))
    fill(c, ov(160, -288, 7, 12), dk)
    c.restore()

def lineup_rope(c, x0, y0, x1, y1, sag=30):
    p = skia.Path(); p.moveTo(x0, y0); p.quadTo((x0 + x1) / 2, (y0 + y1) / 2 + sag, x1, y1); c.drawPath(p, P(hx('E9E1C9'), stroke=3))

# ---------- герои ----------
SKIN = hx('D9A27A'); SKIN_K = hx('E2B08A'); INK = hx('3A2422')
CHAR = {
    'ramadan': dict(h=400, body=hx('2E6B4F'), pants=hx('2B2F3A'), skin=SKIN, head='tubeteika', hat=hx('1F2A4D'), trim=hx('E8C468'), beard=hx('2A1E18'), build=1.25, tunic=0.62, shoes=hx('2A1E18')),
    'dinar':   dict(h=360, body=hx('E07B2E'), pants=hx('6B6F7A'), skin=SKIN_K, head='tuft', hair=hx('1E1A1A'), build=0.92, tunic=0.48, hood=True, shoes=hx('3A3A44')),
    'zarina':  dict(h=350, body=hx('8E3B6E'), pants=hx('8E3B6E'), skin=SKIN_K, head='scarf', scarf=hx('F1E4C8'), trim=hx('C8413B'), build=1.0, dress=True, shoes=hx('5A2A40')),
    'umar':    dict(h=210, body=hx('E8B931'), pants=hx('3D7CC9'), skin=SKIN_K, head='curls', hair=hx('3A2418'), build=0.95, tunic=0.5, kid=True, shoes=hx('3A3A44')),
    'gulsum':  dict(h=320, body=hx('2D3F73'), pants=hx('2D3F73'), skin=hx('D2A07E'), head='scarf', scarf=hx('FBF7EE'), trim=hx('9FB4D9'), build=1.05, dress=True, shoes=hx('2A2A30')),
    'imam':    dict(h=390, body=hx('C9CBD0'), pants=hx('C9CBD0'), skin=hx('D2A07E'), head='turban', hat=hx('FBF7EE'), beard=hx('E8E6E0'), build=1.1, dress=True, shoes=hx('3A2A22')),
    'neighbor1': dict(h=370, body=hx('7A6A4F'), pants=hx('3A3A44'), skin=SKIN, head='cap', hat=hx('4A4A55'), build=1.05, tunic=0.55, shoes=hx('2A1E18')),
    'neighbor2': dict(h=340, body=hx('3F7F7A'), pants=hx('3F7F7A'), skin=hx('D9A882'), head='scarf', scarf=hx('D9B65E'), trim=hx('8E3B3B'), build=1.0, dress=True, shoes=hx('2A2A30')),
}

def pose_walk(ph, amp=1.0):
    s = math.sin(ph)
    return dict(leg_f=26 * s * amp, leg_b=-26 * s * amp, arm_f=(-22 * s) * amp, arm_b=(22 * s) * amp, bob=-abs(math.cos(ph)) * 0.018 * amp)

def figure(c, who, x, y, face=1, pose=None, t=0.0, talk=0.0, mouth='line', back=False, scale=1.0, extra=None):
    """y — земля. Лицо: только рот. pose: lean, arm_f/arm_b=(плечо, локоть), leg_f/leg_b, head, bob, sx, sy, curls"""
    sp = CHAR[who]; pose = pose or {}; extra = extra or {}
    h = sp['h'] * scale; kid = sp.get('kid'); R = (0.17 if kid else 0.115) * h; bw = 0.13 * h * sp['build']
    c.save(); c.translate(x, y + pose.get('bob', 0) * h)
    c.scale(face * pose.get('sx', 1.0), pose.get('sy', 1.0))
    c.rotate(pose.get('lean', 0))
    hip = -0.46 * h; sh_y = -(h - 2 * R - 0.03 * h); neck = sh_y + 0.01 * h
    leg_w = 0.075 * h * (1.1 if kid else 1.0)
    # ноги
    def leg(ang, front):
        a = math.radians(ang); L = -hip - leg_w * 0.4
        x0, y0 = (0.04 if front else -0.04) * h * sp['build'], hip
        x1, y1 = x0 + math.sin(a) * L, y0 + math.cos(a) * L
        col = sp['pants'] if front else shade(sp['pants'], 0.85)
        fill(c, capsule(x0, y0, x1, y1, leg_w), col, sh=0.5)
        if not (extra.get('no_shoe_front') and front):
            fill(c, rr(x1 - leg_w * 0.55, y1 - leg_w * 0.35, x1 + leg_w * 1.15, y1 + leg_w * 0.45, leg_w * 0.4), sp['shoes'], sh=0.4)
        else:
            fill(c, rr(x1 - leg_w * 0.5, y1 - leg_w * 0.3, x1 + leg_w * 1.0, y1 + leg_w * 0.4, leg_w * 0.4), hx('5C8FD6'), sh=0.4)   # носок
    def arm(key, front):
        v = pose.get(key, (6 if front else -6, 12)); a1, bend = (v, 12) if isinstance(v, (int, float)) else v
        a1r = math.radians(a1); a2r = math.radians(a1 + bend)
        x0 = (0.75 if front else -0.75) * bw * (0.2 if back else 1) * (1 if front else 1); y0 = sh_y + 0.04 * h
        if not front: x0 = -0.5 * bw
        else: x0 = 0.5 * bw
        L1, L2 = 0.2 * h, 0.18 * h
        ex, ey = x0 + math.sin(a1r) * L1, y0 + math.cos(a1r) * L1
        hx_, hy_ = ex + math.sin(a2r) * L2, ey + math.cos(a2r) * L2
        col = sp['body'] if front else shade(sp['body'], 0.85)
        aw = 0.07 * h
        fill(c, capsule(x0, y0, ex, ey, aw), col, sh=0.5); fill(c, capsule(ex, ey, hx_, hy_, aw * 0.92), col, sh=0.5)
        c.drawPath(circ(hx_, hy_, aw * 0.62), P(sp['skin']))
        return hx_, hy_
    if not back: arm('arm_b', False)
    lk = 0.35 if sp.get('dress') else 1.0
    leg(pose.get('leg_b', 0) * lk, False); leg(pose.get('leg_f', 0) * lk, True)
    # тело
    if sp.get('dress'):
        bot = -0.04 * h; flare = 1.55
    else:
        bot = hip + (1 - sp['tunic']) * 0.0 + 0.12 * h * sp['tunic']; flare = 1.25
    tp = skia.Path(); tp.moveTo(-bw * 0.62, sh_y); tp.quadTo(-bw * 0.8, sh_y - 0.02 * h, -bw * 0.5, sh_y - 0.03 * h)
    tp.lineTo(bw * 0.5, sh_y - 0.03 * h); tp.quadTo(bw * 0.8, sh_y - 0.02 * h, bw * 0.62, sh_y)
    tp.cubicTo(bw * 0.7, (sh_y + bot) / 2, bw * 0.62 * flare, bot - 0.05 * h, bw * 0.62 * flare, bot)
    tp.lineTo(-bw * 0.62 * flare, bot); tp.cubicTo(-bw * 0.62 * flare, bot - 0.05 * h, -bw * 0.7, (sh_y + bot) / 2, -bw * 0.62, sh_y); tp.close()
    fill(c, tp, sp['body'])
    if sp.get('trim') and not sp.get('dress'):
        c.drawLine(-bw * 0.6 * flare, bot - 0.02 * h, bw * 0.6 * flare, bot - 0.02 * h, P(sp['trim'], stroke=0.015 * h))
    if who == 'ramadan':
        c.drawLine(0.1 * bw, sh_y - 0.02 * h, 0.1 * bw, sh_y + 0.16 * h, P(shade(sp['body'], 0.8), stroke=0.012 * h))
        c.drawLine(-bw * 0.66, hip + 0.02 * h, bw * 0.66, hip + 0.02 * h, P(hx('1F3F30'), stroke=0.025 * h))   # пояс
    if extra.get('apron'):
        ap = rr(-bw * 0.5, sh_y + 0.08 * h, bw * 0.75, bot - 0.06 * h, 0.04 * h); fill(c, ap, PAL['white'], sh=0.4)
    if sp.get('hood') and not back:
        c.drawPath(ov(-0.4 * R, neck - 0.02 * h, R * 0.9, R * 0.45), P(shade(sp['body'], 0.85)))
    if back and sp.get('hood'):
        c.drawPath(ov(0, neck + 0.03 * h, R * 1.0, R * 0.7), P(shade(sp['body'], 0.85)))
    # голова
    c.save(); c.translate(0, neck); c.rotate(pose.get('head', 0)); hy = -R * 1.0
    if extra.get('hay_hair'):
        pass
    head_type = sp['head']
    if head_type == 'scarf':
        sc = sp['scarf']
        cape = skia.Path(); cape.moveTo(-R * 1.15, hy); cape.quadTo(-R * 1.45, hy + R * 1.4, -R * 1.0, hy + R * 2.0); cape.lineTo(R * 1.0, hy + R * 2.0)
        cape.quadTo(R * 1.45, hy + R * 1.4, R * 1.15, hy); cape.close(); fill(c, cape, sc)
        fill(c, circ(0, hy, R * 1.18), sc)
        c.drawPath(skia.Path(cape), P(sp['trim'], stroke=0.012 * h))
        if not back:
            c.drawPath(ov(R * 0.32, hy + R * 0.12, R * 0.62, R * 0.78), P(sp['skin']))
    elif head_type == 'turban':
        c.drawPath(circ(0, hy, R), P(sp['skin']))
        if sp.get('beard'):
            c.save(); c.clipPath(circ(0, hy, R * 1.02), doAntiAlias=True); c.drawPath(ov(R * 0.25, hy + R * 0.95, R * 0.95, R * 0.55), P(sp['beard'])); c.restore()
            c.drawPath(ov(R * 0.25, hy + R * 1.05, R * 0.6, R * 0.55), P(sp['beard']))
        tb = ov(0, hy - R * 0.55, R * 1.2, R * 0.72); fill(c, tb, sp['hat'], sh=0.5)
        c.drawLine(-R * 1.0, hy - R * 0.45, R * 1.0, hy - R * 0.75, P(shade(sp['hat'], 0.88), stroke=0.012 * h))
    else:
        c.drawPath(circ(0, hy, R), P(sp['skin']))
        if sp.get('beard'):
            c.save(); c.clipPath(circ(0, hy, R * 1.02), doAntiAlias=True)
            c.drawPath(ov(R * 0.2, hy + R * 0.98, R * 0.98, R * 0.5), P(sp['beard'])); c.restore()
            c.drawPath(ov(R * 0.25, hy + R * 0.92, R * 0.55, R * 0.3), P(sp['beard']))
        if head_type == 'tubeteika':
            cap = skia.Path(); cap.addArc(skia.Rect(-R * 0.98, hy - R * 1.25, R * 0.98, hy + R * 0.2), 180, 180); cap.close(); fill(c, cap, sp['hat'], sh=0.4)
            c.drawLine(-R * 0.95, hy - R * 0.5, R * 0.95, hy - R * 0.5, P(sp['trim'], stroke=0.012 * h))
            for k in range(3): c.drawPath(circ(-R * 0.45 + k * R * 0.45, hy - R * 0.78, R * 0.08), P(sp['trim']))
        elif head_type == 'cap':
            cap = skia.Path(); cap.addArc(skia.Rect(-R, hy - R * 1.1, R, hy + R * 0.3), 180, 180); cap.close(); fill(c, cap, sp['hat'], sh=0.4)
            c.drawPath(rr(0, hy - R * 0.5, R * 1.5, hy - R * 0.36, 4), P(sp['hat']))
        elif head_type == 'tuft':
            hair = skia.Path(); hair.addArc(skia.Rect(-R * 1.02, hy - R * 1.04, R * 1.02, hy + R * 0.5), 175, 175); hair.close(); c.drawPath(hair, P(sp['hair']))
            for k, (dx, hgt) in enumerate(((-0.3, 0.55), (0.05, 0.75), (0.4, 0.5))):
                wv = wob(t, 0.8, 0.06, k) * R
                c.drawPath(poly([(dx * R - R * 0.18, hy - R * 0.85), (dx * R + wv + R * 0.1, hy - R * (0.95 + hgt)), (dx * R + R * 0.22, hy - R * 0.85)]), P(sp['hair']))
            if back: c.drawPath(circ(0, hy, R * 0.98), P(sp['hair']))
        elif head_type == 'curls':
            bnc = pose.get('curls', 0.0)
            for k in range(9):
                a = math.pi * (1.05 + k / 8 * 0.95)
                cx_ = math.cos(a) * R * 0.95; cy_ = hy + math.sin(a) * R * 0.95
                sp_ = 1 + 0.25 * math.sin(t * 7 + k) * bnc
                c.drawPath(circ(cx_, cy_ - abs(bnc) * R * 0.15 * math.sin(t * 9 + k * 1.3), R * 0.28 * sp_), P(sp['hair']))
                c.drawPath(circ(cx_, cy_ - abs(bnc) * R * 0.15 * math.sin(t * 9 + k * 1.3), R * 0.12 * sp_), P(shade(sp['hair'], 1.35), stroke=R * 0.06))
            if back: c.drawPath(circ(0, hy, R * 0.98), P(sp['hair']))
        if back and head_type in ('tubeteika', 'cap'):
            c.drawPath(circ(0, hy + R * 0.05, R * 0.98), P(shade(sp['skin'], 0.93)))
            cap = skia.Path(); cap.addArc(skia.Rect(-R * 0.98, hy - R * 1.25, R * 0.98, hy + R * 0.2), 180, 180); cap.close(); c.drawPath(cap, P(sp['hat']))
    # рот (единственная черта лица)
    if not back:
        mx, my = R * 0.5, hy + R * 0.48
        if head_type == 'scarf': mx, my = R * 0.5, hy + R * 0.5
        ta = talk * (0.5 + 0.5 * math.sin(t * 15))
        mcol = INK if not sp.get('beard') else hx('6A3A30')
        if who in ('ramadan', 'imam'): my = hy + R * 0.42
        if mouth == 'o' or ta > 0.1:
            k = max(ta, 0.45 if mouth == 'o' else 0.2)
            c.drawPath(ov(mx, my + R * 0.04, R * 0.12, R * (0.05 + 0.13 * k)), P(mcol))
        elif mouth == 'smile':
            pth = skia.Path(); pth.addArc(skia.Rect(mx - R * 0.22, my - R * 0.18, mx + R * 0.22, my + R * 0.1), 20, 140); c.drawPath(pth, P(mcol, stroke=R * 0.07))
        elif mouth == 'frown':
            pth = skia.Path(); pth.addArc(skia.Rect(mx - R * 0.2, my, mx + R * 0.2, my + R * 0.24), 200, 140); c.drawPath(pth, P(mcol, stroke=R * 0.07))
        elif mouth == 'wavy':
            pth = skia.Path(); pth.moveTo(mx - R * 0.2, my); pth.quadTo(mx - R * 0.1, my - R * 0.08, mx, my); pth.quadTo(mx + R * 0.1, my + R * 0.08, mx + R * 0.2, my); c.drawPath(pth, P(mcol, stroke=R * 0.06))
        else:
            c.drawLine(mx - R * 0.17, my, mx + R * 0.17, my, P(mcol, stroke=R * 0.07))
    if extra.get('hay_hair'):
        for k in range(6):
            a = math.pi * (1.1 + k / 6 * 0.8); c.drawLine(math.cos(a) * R, hy + math.sin(a) * R, math.cos(a) * R * 1.4, hy + math.sin(a) * R * 1.35, P(PAL['hay'], stroke=R * 0.08))
    c.restore()
    hand = arm('arm_f', True)
    c.restore()
    return hand

def hand_pos(who, x, y, face, pose, front=True):
    """мировые координаты кисти (для предметов в руке)"""
    sp = CHAR[who]; h = sp['h']; kid = sp.get('kid'); R = (0.17 if kid else 0.115) * h; bw = 0.13 * h * sp['build']
    sh_y = -(h - 2 * R - 0.03 * h)
    v = pose.get('arm_f' if front else 'arm_b', (6, 12)); a1, bend = (v, 12) if isinstance(v, (int, float)) else v
    a1r = math.radians(a1); a2r = math.radians(a1 + bend)
    x0 = (0.5 if front else -0.5) * bw; y0 = sh_y + 0.04 * h
    ex, ey = x0 + math.sin(a1r) * 0.2 * h, y0 + math.cos(a1r) * 0.2 * h
    hx_, hy_ = ex + math.sin(a2r) * 0.18 * h, ey + math.cos(a2r) * 0.18 * h
    L = math.radians(pose.get('lean', 0)); rx = hx_ * math.cos(L) - hy_ * math.sin(L); ry = hx_ * math.sin(L) + hy_ * math.cos(L)
    return x + face * rx * pose.get('sx', 1), y + pose.get('bob', 0) * h + ry * pose.get('sy', 1)

# ---------- козы ----------
GOATS = {
    'bubenchik': dict(body=hx('9A9AA2'), dark=hx('6E6E78'), horn=hx('D9C9A3'), horns='curl', s=1.0),
    'romashka':  dict(body=hx('F7F3EA'), dark=hx('D8D0C0'), horn=hx('D9C9A3'), horns='small', s=0.92, flower=True),
    'sosulka':   dict(body=hx('BCCBD6'), dark=hx('8FA2B0'), horn=hx('E3D8BE'), horns='small', s=0.88),
    'pushinka':  dict(body=hx('F2E2C2'), dark=hx('D8C29A'), horn=hx('E3D8BE'), horns='none', s=0.9, fluffy=True),
    'sultan':    dict(body=hx('2E2A2C'), dark=hx('1A1718'), horn=hx('C9B48A'), horns='big', s=1.1),
}
GOAT_ORDER = ['bubenchik', 'romashka', 'sosulka', 'pushinka', 'sultan']

def goat(c, name, x, y, face=1, t=0.0, walk=0.0, gallop=0.0, head=0.0, chew=0.0, jump=0.0, scale=1.0, bucket_on=0.0, scarf_on=False, stand_up=0.0, sx=1.0, sy=1.0, flower=True):
    """y — земля под копытами. Морда: только линия рта"""
    g = GOATS[name]; s = g['s'] * scale
    c.save(); c.translate(x, y - jump); c.scale(face * s * sx, s * sy)
    c.rotate(-stand_up * 35)
    ph = t * (7 if gallop else 5)
    def leg(lx, ph_off, front, dk):
        if gallop: a = 32 * math.sin(ph + ph_off) * gallop
        else: a = 22 * math.sin(ph + ph_off) * walk
        a += (-25 if front else 25) * clamp01(jump / 60.0) if jump else 0
        ar = math.radians(a); x1 = lx + math.sin(ar) * 92; y1 = -92 + math.cos(ar) * 92
        fill(c, capsule(lx, -96, x1, y1, 15), g['dark'] if dk else g['body'], sh=0.4)
        c.drawPath(rr(x1 - 9, y1 - 6, x1 + 9, y1 + 6, 3), P(hx('3A2E28')))
    bob = -abs(math.sin(ph)) * 8 * (walk + gallop)
    c.translate(0, bob)
    leg(-58, 0, False, True); leg(52, math.pi, True, True)
    # хвост
    tw = wob(t, 3.0, 10)
    tl = skia.Path(); tl.moveTo(-82, -140); tl.quadTo(-104, -170 + tw, -98, -184 + tw); tl.quadTo(-86, -168, -76, -146); tl.close(); fill(c, tl, g['body'], sh=0.4)
    # тело
    body = ov(0, -130, 90, 44); fill(c, body, g['body'])
    if g.get('fluffy'):
        for k in range(8): c.drawPath(circ(-70 + k * 20, -168 + 6 * math.sin(k * 1.7), 18), P(shade(g['body'], 1.08)))
    leg(-40, math.pi, False, False); leg(66, 0, True, False)
    if scarf_on:
        sp_ = skia.Path(); sp_.moveTo(-60, -170); sp_.quadTo(0, -186, 70, -160); sp_.lineTo(40, -100 + wob(t, 1.3, 6)); sp_.quadTo(-20, -96, -70, -110 + wob(t, 1.1, 6)); sp_.close()
        fill(c, sp_, hx('E7A33E'), sh=0.4); c.drawPath(skia.Path(sp_), P(PAL['red'], stroke=5))
    # шея и голова
    c.save(); c.translate(70, -150); c.rotate(head)
    nk = skia.Path(); nk.moveTo(-26, 24); nk.lineTo(4, -54); nk.lineTo(44, -40); nk.lineTo(30, 30); nk.close(); fill(c, nk, g['body'], sh=0.4)
    c.save(); c.translate(30, -60); c.rotate(28); c.scale(1.35, 1.35)
    # уши
    fill(c, ov(-26, -6, 22, 9), g['dark'], sh=0.3)
    # рога
    hc = g['horn']
    if g['horns'] == 'curl':
        hp = skia.Path(); hp.moveTo(-4, -22); hp.cubicTo(-30, -70, -70, -40, -50, -18); c.drawPath(hp, P(hc, stroke=11))
    elif g['horns'] == 'big':
        hp = skia.Path(); hp.moveTo(-2, -22); hp.cubicTo(-20, -96, -90, -80, -86, -30); c.drawPath(hp, P(hc, stroke=14))
    elif g['horns'] == 'small':
        hp = skia.Path(); hp.moveTo(-2, -22); hp.quadTo(-10, -50, -26, -52); c.drawPath(hp, P(hc, stroke=9))
    hd = skia.Path(); hd.moveTo(-26, -20); hd.cubicTo(-10, -34, 30, -30, 54, -6); hd.cubicTo(62, 6, 52, 18, 40, 18); hd.cubicTo(10, 22, -24, 16, -26, -20); hd.close()
    fill(c, hd, g['body'])
    # бородка
    c.drawPath(poly([(20, 16), (34, 18), (24, 44 + chew * 4)]), P(g['dark']))
    # рот (жуёт)
    ch = 0.5 + 0.5 * math.sin(t * 16) if chew else 0
    if ch > 0.5: c.drawPath(ov(46, 10, 7, 3 + 4 * ch), P(INK))
    else: c.drawLine(38, 10, 52, 8, P(INK, stroke=3))
    if g.get('flower') and flower: tulip(c, -14, -26, 0.45, hx('F2D04A'), leaf=hx('5E9E5A'))
    if bucket_on > 0:
        c.save(); c.translate(6, -16); c.rotate(-20 + damped(bucket_on - 1, 12, 2.5, 2.5) if bucket_on >= 1 else -20); bucket(c, 0, 12, 0.95, 180, oats=False); c.restore()
    c.restore(); c.restore()
    c.restore()

# ---------- частицы и эффекты ----------
def dust(c, x, y, t, dur=0.8, n=6, s=1.0, col=None):
    if t < 0 or t > dur: return
    k = t / dur; col = col or (235, 222, 190, 0.7)
    for i in range(n):
        a = math.pi * (1.0 + i / (n - 1)) if n > 1 else math.pi * 1.5
        r = (30 + 70 * ease_out(k)) * s
        c.drawCircle(x + math.cos(a) * r, y + math.sin(a) * r * 0.45, (14 + 12 * k) * s, P((col[0], col[1], col[2], col[3] * (1 - k)), raw=True))

def hay_burst(c, x, y, t, dur=1.4, n=16):
    if t < 0 or t > dur: return
    rnd = random.Random(11)
    for i in range(n):
        vx = rnd.uniform(-260, 260); vy = rnd.uniform(-520, -220); rot = rnd.uniform(-400, 400)
        px = x + vx * t; py = y + vy * t + 600 * t * t
        c.save(); c.translate(px, py); c.rotate(rot * t); c.drawLine(-14, 0, 14, 0, P((232, 196, 104, 1 - t / dur), stroke=5, raw=True)); c.restore()

def stars_burst(c, x, y, t, dur=1.0, n=5, s=1.0):
    """маленькие кружащиеся «звёздочки» после удара (мягкие, без вспышек)"""
    if t < 0 or t > dur: return
    for i in range(n):
        a = t * 4 + i / n * 2 * math.pi
        px = x + math.cos(a) * 60 * s; py = y + math.sin(a) * 18 * s
        st = skia.Path()
        for k in range(10):
            r = (12 if k % 2 == 0 else 5) * s; aa = k / 10 * 2 * math.pi - math.pi / 2
            (st.moveTo if k == 0 else st.lineTo)(px + math.cos(aa) * r, py + math.sin(aa) * r)
        st.close(); c.drawPath(st, P((242, 208, 74, 1 - t / dur), raw=True))

def speed_lines(c, x, y, t, dur=0.5, n=4, length=120, face=1):
    if t < 0 or t > dur: return
    for i in range(n):
        yy = y + (i - n / 2) * 26
        c.drawLine(x - face * 30, yy, x - face * (30 + length * (1 - t / dur)), yy, P((255, 255, 255, 0.7 * (1 - t / dur)), stroke=5, raw=True))

def frost(c, x, y, t, n=8):
    for i in range(n):
        a = i / n * 2 * math.pi + t
        c.drawCircle(x + math.cos(a) * 50, y + math.sin(a) * 40 - (t * 30 % 40), 5, P((220, 240, 255, 0.8), raw=True))

def zzz(c, x, y, t):
    for k in range(3):
        ph = (t * 0.5 + k / 3) % 1
        text(c, 'z', x + ph * 60 + wob(t, 0.6, 8, k), y - ph * 120, 34 + 20 * ph, (255, 255, 255, 1 - ph), serif=False, sh=0)

def thought_bubble(c, x, y, rx, ry, k=1.0):
    p = skia.Path(); p.addOval(skia.Rect(x - rx * k, y - ry * k, x + rx * k, y + ry * k))
    fill(c, p, PAL['cream'])
    return p
