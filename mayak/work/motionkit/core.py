# -*- coding: utf-8 -*-
"""motionkit.core: цвета, стиль, кисти, примитивы, сглаживание, шум.

Всё рисование в библиотеке идёт через shape()/limb()/circle()/... отсюда, поэтому
текущий стиль (use_style) сразу меняет вид героев, фонов и предметов:
обводка, способ заливки (flat / soft / cel), насыщенность, теплота, яркость.
"""
import math
import skia

W, H = 1920, 1080

# ---------------------------------------------------------------- математика
def clamp01(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x

def clamp(x, a, b):
    return a if x < a else b if x > b else x

def lerp(a, b, k):
    return a + (b - a) * k

def inv_lerp(a, b, x):
    return clamp01((x - a) / (b - a)) if b != a else 0.0

def smooth(t):            # ease in-out (smoothstep)
    t = clamp01(t); return t * t * (3 - 2 * t)

ease_in_out = smooth

def ease_in(t, p=2.0):
    return clamp01(t) ** p

def ease_out(t, p=2.0):
    return 1 - (1 - clamp01(t)) ** p

def ease_out_back(t, s=1.70158):   # доводка с перелётом
    t = clamp01(t) - 1; return 1 + t * t * ((s + 1) * t + s)

def ease_in_back(t, s=1.70158):    # замах назад перед движением
    t = clamp01(t); return t * t * ((s + 1) * t - s)

def ease_out_bounce(t):
    t = clamp01(t); n, d = 7.5625, 2.75
    if t < 1 / d: return n * t * t
    if t < 2 / d: t -= 1.5 / d; return n * t * t + .75
    if t < 2.5 / d: t -= 2.25 / d; return n * t * t + .9375
    t -= 2.625 / d; return n * t * t + .984375

def ease_out_elastic(t):
    t = clamp01(t)
    if t in (0, 1): return t
    return 2 ** (-10 * t) * math.sin((t * 10 - .75) * (2 * math.pi) / 3) + 1

def damped(t, amp=1.0, freq=3.0, decay=4.0):   # затухающее колебание (отпружинивание)
    if t < 0: return 0.0
    return amp * math.sin(t * freq * 2 * math.pi) * math.exp(-decay * t)

def pulse(t, t0, t1, fade=0.2):    # 0→1→0 окно с мягкими краями
    return smooth(inv_lerp(t0 - fade, t0, t)) * (1 - smooth(inv_lerp(t1, t1 + fade, t)))

def osc(t, freq=1.0, phase=0.0):
    return math.sin((t * freq + phase) * 2 * math.pi)

def _hash(i, seed=0):
    x = (i * 374761393 + seed * 668265263) & 0xFFFFFFFF
    x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((x ^ (x >> 16)) & 0xFFFF) / 65535.0

def noise1(t, seed=0):   # гладкий шум -1..1
    i = math.floor(t); f = t - i; f = f * f * (3 - 2 * f)
    return lerp(_hash(i, seed), _hash(i + 1, seed), f) * 2 - 1

def rnd(i, seed=0, a=0.0, b=1.0):   # детерминированное «случайное» число
    return lerp(a, b, _hash(int(i), seed))

def rot2(x, y, deg):
    r = math.radians(deg); c, s = math.cos(r), math.sin(r)
    return x * c - y * s, x * s + y * c

# ---------------------------------------------------------------- цвет
def rgb(c):
    """'#rrggbb' | (r,g,b) | (r,g,b,a) -> (r,g,b) int"""
    if isinstance(c, str):
        c = c.lstrip('#')
        if len(c) == 3: c = ''.join(ch * 2 for ch in c)
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in c[:3])

def hexc(c):
    r, g, b = rgb(c); return '#%02x%02x%02x' % (r, g, b)

def mix(a, b, k):
    a, b = rgb(a), rgb(b); return tuple(int(round(lerp(a[i], b[i], k))) for i in range(3))

def shade(c, k):
    """k<1 темнее, k>1 светлее (к белому)."""
    r, g, b = rgb(c)
    if k <= 1: return (int(r * k), int(g * k), int(b * k))
    k = k - 1; return (int(r + (255 - r) * k), int(g + (255 - g) * k), int(b + (255 - b) * k))

# ---------------------------------------------------------------- стиль
class Style:
    """Визуальная «манера». Персонажи и фоны те же, меняется подача.

    outline  – толщина обводки (в px на героя ростом 400px; 0 = без обводки)
    ink      – цвет обводки
    fill     – 'flat' плоская | 'soft' мягкий градиент | 'cel' резкая тень-полумесяц
    cel      – сила тени для 'cel' (0..1)
    shadow   – True: «вырезка из бумаги», под героями и предметами падающая тень
    sat, val, warm – насыщенность, яркость, теплота (-1..1) для ВСЕХ цветов
    tint, tint_k   – общий цветовой «фильтр» (например ночная синева)
    round    – скругление углов зданий и предметов (0..1)
    """
    def __init__(self, name='soft', outline=0.0, ink='#3b2a22', fill='soft', cel=0.5, shadow=False,
                 sat=1.0, val=1.0, warm=0.0, tint=None, tint_k=0.0, round=1.0, light=(-0.55, -0.85)):
        self.name, self.outline, self.ink, self.fill, self.cel = name, outline, ink, fill, cel
        self.shadow, self.sat, self.val, self.warm = shadow, sat, val, warm
        self.tint, self.tint_k, self.round, self.light = tint, tint_k, round, light

    def copy(self, **kw):
        s = Style(**self.__dict__); s.__dict__.update(kw); return s


PRESETS = {
    # мягкие объёмы, без обводки, лёгкий градиент — тёплая «вечерняя сказка»
    'soft':     Style('soft', outline=0, fill='soft'),
    # плоский современный моушн, чистые плоскости, без обводки
    'flat':     Style('flat', outline=0, fill='flat', sat=1.05),
    # книжная иллюстрация: тёмная обводка + резкая тень
    'ink':      Style('ink', outline=3.2, ink='#2b1d16', fill='cel', cel=.55),
    # аппликация из бумаги: плоско + падающие тени (добавь фактуру paper в рендере)
    'paper':    Style('paper', outline=0, fill='flat', shadow=True, sat=.9, round=.6),
    # пастель: светлее, мягче, менее насыщенно
    'pastel':   Style('pastel', outline=0, fill='soft', sat=.7, val=1.1),
    # графичный: толстая цветная обводка, cel-тень
    'bold':     Style('bold', outline=5.0, ink='#1f2a44', fill='cel', cel=.4, sat=1.1),
    # ночь / тайна: холодный общий фильтр
    'night':    Style('night', outline=0, fill='soft', tint='#24345e', tint_k=.38, val=.85),
    # тёплый закат / ретро: тёплый сдвиг, пониженная насыщенность
    'sunset':   Style('sunset', outline=1.6, ink='#4a2618', fill='soft', warm=.35, sat=.95),
}

_STYLE = [PRESETS['soft']]

def use_style(st):
    """use_style('ink') или use_style(Style(...)) или use_style(PRESETS['soft'].copy(sat=.8))"""
    _STYLE[0] = PRESETS[st] if isinstance(st, str) else st
    return _STYLE[0]

def S():
    return _STYLE[0]

def tint(c):
    st = S(); r, g, b = rgb(c)
    if st.sat != 1.0:
        l = .299 * r + .587 * g + .114 * b
        r, g, b = l + (r - l) * st.sat, l + (g - l) * st.sat, l + (b - l) * st.sat
    if st.warm:
        r += 22 * st.warm; b -= 22 * st.warm; g += 5 * st.warm
    if st.tint is not None and st.tint_k:
        tr, tg, tb = rgb(st.tint); k = st.tint_k
        r, g, b = lerp(r, r * tr / 255 * 1.6, k), lerp(g, g * tg / 255 * 1.6, k), lerp(b, b * tb / 255 * 1.6, k)
    if st.val != 1.0:
        if st.val > 1: k = st.val - 1; r, g, b = r + (255 - r) * k, g + (255 - g) * k, b + (255 - b) * k
        else: r, g, b = r * st.val, g * st.val, b * st.val
    return tuple(int(clamp(v, 0, 255)) for v in (r, g, b))

def C(c, a=1.0, raw=False):
    r, g, b = rgb(c) if raw else tint(c)
    return skia.Color(r, g, b, int(255 * clamp01(a)))

def fill(c, a=1.0, raw=False):
    p = skia.Paint(AntiAlias=True); p.setColor(C(c, a, raw)); return p

def stroke(c, w, a=1.0, cap='round', raw=False):
    p = skia.Paint(AntiAlias=True); p.setColor(C(c, a, raw)); p.setStyle(skia.Paint.kStroke_Style)
    p.setStrokeWidth(w)
    p.setStrokeCap({'round': skia.Paint.kRound_Cap, 'butt': skia.Paint.kButt_Cap, 'square': skia.Paint.kSquare_Cap}[cap])
    p.setStrokeJoin(skia.Paint.kRound_Join); return p

# ---------------------------------------------------------------- пути
def path_poly(pts, close=True):
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    if close: p.close()
    return p

def path_smooth(pts, close=True, k=0.5):
    """Гладкий путь через точки (Catmull-Rom → кубики)."""
    n = len(pts); p = skia.Path(); p.moveTo(*pts[0])
    rng = range(n if close else n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if (close or i > 0) else pts[i]
        p1 = pts[i]; p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (close or i + 2 < n) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) * k / 3, p1[1] + (p2[1] - p0[1]) * k / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * k / 3, p2[1] - (p3[1] - p1[1]) * k / 3)
        p.cubicTo(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    if close: p.close()
    return p

def path_circle(x, y, r):
    p = skia.Path(); p.addCircle(x, y, r); return p

def path_oval(x, y, rx, ry):
    p = skia.Path(); p.addOval(skia.Rect(x - rx, y - ry, x + rx, y + ry)); return p

def path_rrect(x0, y0, x1, y1, r):
    p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect(x0, y0, x1, y1), r, r)); return p

def path_arch(x0, y0, x1, y1, pointed=False):
    """Арка: прямоугольник с полукруглым (или стрельчатым) верхом. y0 – верх арки."""
    w = x1 - x0; r = w / 2; p = skia.Path(); p.moveTo(x0, y1); p.lineTo(x0, y0 + r)
    if pointed:
        p.cubicTo(x0, y0 + r * .35, x0 + r * .55, y0 + r * .05, x0 + r, y0 - r * .15)
        p.cubicTo(x1 - r * .55, y0 + r * .05, x1, y0 + r * .35, x1, y0 + r)
    else:
        p.arcTo(skia.Rect(x0, y0, x1, y0 + w), 180, 180, False)
    p.lineTo(x1, y1); p.close(); return p

# ---------------------------------------------------------------- кисть стиля
def _ow(lw):
    return S().outline * lw

def shape(cv, path, color, a=1.0, lw=1.0, outline=True, shade_on=True, light=None):
    """Нарисовать заливку по текущему стилю. lw – масштаб обводки (≈ рост/400)."""
    st = S(); b = path.getBounds(); size = max(b.width(), b.height(), 1)
    lx, ly = light or st.light
    if st.fill == 'soft' and shade_on:
        cx, cy = b.centerX(), b.centerY(); d = size * .55
        p = skia.Paint(AntiAlias=True)
        p.setShader(skia.GradientShader.MakeLinear(
            [skia.Point(cx + lx * d, cy + ly * d), skia.Point(cx - lx * d, cy - ly * d)],
            [C(shade(color, 1.07), a), C(shade(color, .86), a)]))
        cv.drawPath(path, p)
    elif st.fill == 'cel' and shade_on:
        cv.drawPath(path, fill(shade(color, 1 - .28 * st.cel), a))
        cv.save(); cv.clipPath(path, doAntiAlias=True)
        k = size * .12; cv.translate(lx * k, ly * k); cv.drawPath(path, fill(color, a)); cv.restore()
    else:
        cv.drawPath(path, fill(color, a))
    if outline and st.outline > 0:
        cv.drawPath(path, stroke(st.ink, _ow(lw), a))

def limb(cv, pts, width, color, a=1.0, lw=1.0, cap='round', outline=True):
    """Толстая линия-конечность через точки (рука, нога, хвост, ветка)."""
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    st = S()
    if outline and st.outline > 0:
        cv.drawPath(p, stroke(st.ink, width + 2 * _ow(lw), a, cap))
    cv.drawPath(p, stroke(color, width, a, cap))

def taper(cv, a_pt, b_pt, w0, w1, color, a=1.0, lw=1.0, outline=True):
    """Сужающийся сегмент (рукав, лапа, ветка) с круглыми концами."""
    (x0, y0), (x1, y1) = a_pt, b_pt; dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) or 1e-6
    nx, ny = -dy / L, dx / L
    p = skia.Path(); p.moveTo(x0 + nx * w0 / 2, y0 + ny * w0 / 2); p.lineTo(x1 + nx * w1 / 2, y1 + ny * w1 / 2)
    ang = math.degrees(math.atan2(dy, dx))
    p.arcTo(skia.Rect(x1 - w1 / 2, y1 - w1 / 2, x1 + w1 / 2, y1 + w1 / 2), ang + 90, -180, False)
    p.lineTo(x0 - nx * w0 / 2, y0 - ny * w0 / 2)
    p.arcTo(skia.Rect(x0 - w0 / 2, y0 - w0 / 2, x0 + w0 / 2, y0 + w0 / 2), ang - 90, -180, False)
    p.close(); shape(cv, p, color, a, lw, outline)

def circle(cv, x, y, r, color, a=1.0, lw=1.0, outline=True, shade_on=True):
    shape(cv, path_circle(x, y, r), color, a, lw, outline, shade_on)

def oval(cv, x, y, rx, ry, color, a=1.0, lw=1.0, outline=True, shade_on=True):
    shape(cv, path_oval(x, y, rx, ry), color, a, lw, outline, shade_on)

def rect(cv, x0, y0, x1, y1, color, r=0, a=1.0, lw=1.0, outline=True, shade_on=True):
    r = r * S().round
    shape(cv, path_rrect(x0, y0, x1, y1, r) if r > 0 else path_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]),
          color, a, lw, outline, shade_on)

def poly(cv, pts, color, a=1.0, lw=1.0, outline=True, smooth_k=None, shade_on=True):
    shape(cv, path_smooth(pts, True, smooth_k) if smooth_k else path_poly(pts), color, a, lw, outline, shade_on)

def line(cv, x0, y0, x1, y1, color, w, a=1.0, cap='round'):
    cv.drawLine(x0, y0, x1, y1, stroke(color, w, a, cap))

def ground_shadow(cv, x, y, rx, ry=None, a=.22, color='#000000'):
    """Мягкая тень на земле под героем/предметом."""
    ry = ry or rx * .22
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeRadial(skia.Point(0, 0), 1.0,
        [skia.Color(*rgb(color), int(255 * a)), skia.Color(*rgb(color), 0)]))
    cv.save(); cv.translate(x, y); cv.scale(rx, ry); cv.drawCircle(0, 0, 1.0, p); cv.restore()

def vgradient(cv, x0, y0, x1, y1, c_top, c_bot, a=1.0, stops=None, colors=None):
    p = skia.Paint(AntiAlias=True)
    cols = [C(c, a) for c in (colors or [c_top, c_bot])]
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], cols, stops))
    cv.drawRect(skia.Rect(x0, y0, x1, y1), p)

def radial_glow(cv, x, y, r, color, a=.5):
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeRadial(skia.Point(x, y), r, [C(color, a), C(color, 0)]))
    cv.drawCircle(x, y, r, p)

class shadow_layer:
    """with shadow_layer(cv, scale): ... — для стиля 'paper' добавляет падающую тень всей группе."""
    def __init__(self, cv, scale=1.0, force=None):
        self.cv, self.scale, self.on = cv, scale, (S().shadow if force is None else force)
    def __enter__(self):
        if self.on:
            p = skia.Paint(); s = self.scale
            p.setImageFilter(skia.ImageFilters.DropShadow(5 * s, 6 * s, 3 * s, 3 * s, skia.Color(40, 25, 15, 95)))
            self.cv.saveLayer(None, p)
        return self
    def __exit__(self, *a):
        if self.on: self.cv.restore()


def band(cv, pts, w0, w1, color, a=1.0, lw=1.0, outline=True, curve=True):
    """Плавная лента переменной толщины через точки (шея, хвост, ветка, шарф, ручей).
    pts — опорные точки центральной линии, w0/w1 — толщина в начале и в конце."""
    if curve and len(pts) == 3:          # квадратичная кривая через контрольную точку
        (x0, y0), (cx, cy), (x1, y1) = pts
        pts = [((1 - u) ** 2 * x0 + 2 * (1 - u) * u * cx + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cy + u * u * y1)
               for u in [i / 10 for i in range(11)]]
    n = len(pts); left, right = [], []
    for i, (x, y) in enumerate(pts):
        a0 = pts[max(i - 1, 0)]; a1 = pts[min(i + 1, n - 1)]
        dx, dy = a1[0] - a0[0], a1[1] - a0[1]; L = math.hypot(dx, dy) or 1e-6
        w = lerp(w0, w1, i / (n - 1)) / 2; nx, ny = -dy / L * w, dx / L * w
        left.append((x + nx, y + ny)); right.append((x - nx, y - ny))
    p = skia.Path(); p.moveTo(*left[0])
    for q in left[1:]: p.lineTo(*q)
    (ex, ey) = pts[-1]; ang = math.degrees(math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0]))
    p.arcTo(skia.Rect(ex - w1 / 2, ey - w1 / 2, ex + w1 / 2, ey + w1 / 2), ang + 90, -180, False)
    for q in reversed(right): p.lineTo(*q)
    (sx, sy) = pts[0]; ang0 = math.degrees(math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0]))
    p.arcTo(skia.Rect(sx - w0 / 2, sy - w0 / 2, sx + w0 / 2, sy + w0 / 2), ang0 - 90, -180, False)
    p.close(); shape(cv, p, color, a, lw, outline)
