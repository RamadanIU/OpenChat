# -*- coding: utf-8 -*-
"""paper.py - бумажный вид в 2D (skia-python): вырезки со слоями, линией реза, бликом кромки,
мягкими тенями цвета мира, зерном, pop-up, tilt-shift и виньеткой.

Координаты везде ЛОГИЧЕСКИЕ: холст 1080x1920 (x вправо, y вниз). Реальный размер кадра
(1080x1920 или превью 540x960) задаёт только `set_render_scale()`/pipeline.

Главные вещи:
    sheet(canvas, path, color, ...)   - один лист бумаги (тень + срез + заливка + блик + линия реза)
    part(...)                         - мелкая накладка-слой внутри вырезки (тень короче, линия тоньше)
    rrect/blob/ellipse/scallop/cloud/ngon/poly/capsule/ribbon - формы с ручной неровностью
    bake(key, draw_fn, bbox)          - один раз отрисовать в спрайт, потом быстро рисовать с поворотом
    ease_*/spring/damped/lerp         - анимационные функции
    TiltShift, vignette, paper_texture, finish_still - пост-эффекты
"""
import math
import hashlib
import functools
import os

import numpy as np
import cv2
import skia

W, H = 1080, 1920
FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_BOLD = os.path.join(HERE, 'fonts', 'Comfortaa-Bold.ttf')
FONT_REG = os.path.join(HERE, 'fonts', 'Comfortaa-Regular.ttf')

# ------------------------------------------------------------------ палитра
PAL = {
    # бумага и чернила
    'cream':   '#F6EAD3',   # кремовая бумага (никогда не чисто белый)
    'paper':   '#EFDFC1',
    'ink':     '#4A2E1E',   # линия реза, чернила (никогда не чёрный)
    'umber':   '#2B1A0E',
    # основные пастели серии
    'sand':    '#E3C795',   # песочный
    'sand2':   '#D2AE76',
    'olive':   '#9BA066',   # оливковый
    'olive2':  '#7E8650',
    'terra':   '#C9714F',   # терракотовый
    'terra2':  '#A9573A',
    'sky':     '#9CC9DE',   # небесно-голубой
    'sky2':    '#7DB0CB',
    # герои
    'caramel': '#E5B887',   # кожа: светлая карамель
    'caramel2': '#D0A06E',
    'kamis':   '#A9D2EA',   # светло-голубой камис Юсуфа
    'white':   '#F4EEDF',   # тёплый белый (штаны, чалма, борода)
    'sandal':  '#8B5A3A',
    'pink':    '#EFB5BF',   # светло-розовый платок
    'pink2':   '#DF98A6',
    'peach':   '#F7C6A0',   # платье Марьям
    'peach2':  '#E9AE86',
    'beige':   '#D9C3A0',   # одежда Дедушки
    'vest':    '#6B4430',   # жилет
    'beads':   '#8A5B34',
    'ginger':  '#E58B3A',   # рыжий кот
    'ginger2': '#C96F26',
    'ginger_l': '#F3B06A',
    # эмоции фона
    'anger':   '#D9604C',
    'calm':    '#8EC3E3',
    'heavy':   '#3C3552',
    'glow':    '#FFD27A',
}


def hex2rgb(h):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def C(c):
    """Цвет -> (r,g,b): принимает '#hex', имя из PAL, кортеж."""
    if isinstance(c, str):
        if c in PAL:
            c = PAL[c]
        return hex2rgb(c)
    return (int(c[0]), int(c[1]), int(c[2]))


def mix(a, b, k):
    a, b = C(a), C(b)
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def shade(c, k=0.25):
    """Темнее в сторону тёплой умбры (не серый)."""
    return mix(c, PAL['umber'], k)


def tint(c, k=0.2):
    """Светлее в сторону кремового."""
    return mix(c, '#FFF7E8', k)


def jitter(c, seed=0, amt=0.05):
    """Разброс тона листа +-amt по хэшу (не мерцает: зависит только от seed)."""
    h = int(hashlib.md5(repr(seed).encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    v = (h - 0.5) * 2 * amt
    c = C(c)
    if v >= 0:   # светлее и чуть теплее
        return (min(255, int(c[0] + (255 - c[0]) * v * 1.0)), min(255, int(c[1] + (255 - c[1]) * v * 0.9)),
                min(255, int(c[2] + (255 - c[2]) * v * 0.7)))
    v = -v
    return (int(c[0] * (1 - v)), int(c[1] * (1 - v * 1.05)), int(c[2] * (1 - v * 1.1)))


def rgba(c, a=1.0):
    c = C(c)
    return skia.Color(c[0], c[1], c[2], int(max(0, min(1, a)) * 255))


# ------------------------------------------------------------------ состояние
class _State:
    scale = 1.0        # выходных пикселей на логическую единицу (1.0 полный, 0.5 превью)
    oversample = 1.5   # во сколько раз спрайты запекаются крупнее (для zoom до 1.5 без мыла)
    baking = False     # внутри bake(): включено волокно бумаги (при прямой отрисовке выключено ради скорости)


STATE = _State()


def set_render_scale(s):
    STATE.scale = float(s)


def bake_res():
    return max(0.5, STATE.scale * STATE.oversample)


class World:
    """Цвет мира: тени всегда окрашены (никогда серые/чёрные)."""
    shadow = (96, 52, 26)
    cast_a = 0.30       # прозрачность падающей тени
    contact_a = 0.42    # контактной
    light = (-0.55, -0.83)   # откуда свет: сверху-слева; тени падают вправо-вниз


WORLD = World()


def set_world(shadow=None, cast_a=None, contact_a=None):
    if shadow is not None:
        WORLD.shadow = C(shadow)
    if cast_a is not None:
        WORLD.cast_a = cast_a
    if contact_a is not None:
        WORLD.contact_a = contact_a


# ------------------------------------------------------------------ easing
def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def clamp01(x):
    return 0.0 if x < 0 else (1.0 if x > 1 else x)


def lerp(a, b, k):
    return a + (b - a) * k


def remap(x, a, b, c=0.0, d=1.0, ease=None):
    k = clamp01((x - a) / (b - a)) if b != a else 1.0
    if ease:
        k = ease(k)
    return c + (d - c) * k


def smoothstep(a, b, x):
    t = clamp01((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def ease_in_out(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def ease_in(t):
    t = clamp01(t)
    return t * t * t


def ease_out(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 3


def ease_in_out_cubic(t):
    t = clamp01(t)
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def ease_out_back(t, s=1.70158):
    t = clamp01(t) - 1
    return 1 + t * t * ((s + 1) * t + s)


def ease_in_back(t, s=1.2):
    t = clamp01(t)
    return t * t * ((s + 1) * t - s)


def ease_out_elastic(t, amp=1.0, period=0.4):
    t = clamp01(t)
    if t in (0.0, 1.0):
        return t
    return amp * 2 ** (-10 * t) * math.sin((t - period / 4) * 2 * math.pi / period) + 1


def damped(t, amp=1.0, freq=3.0, decay=4.0):
    """Затухающее колебание около 0 (качание после удара)."""
    return amp * math.sin(t * freq * 2 * math.pi) * math.exp(-decay * t)


def spring(t, freq=3.2, zeta=0.32):
    """Реакция недодемпфированной пружины на ступеньку 0->1: пролетает за 1 и оседает."""
    if t <= 0:
        return 0.0
    w = freq * 2 * math.pi
    wd = w * math.sqrt(1 - zeta * zeta)
    return 1 - math.exp(-zeta * w * t) * (math.cos(wd * t) + zeta * w / wd * math.sin(wd * t))


def pingpong(t, period=1.0):
    k = (t / period) % 1.0
    return 1 - abs(2 * k - 1)


def wave(t, freq=1.0, phase=0.0):
    return math.sin((t * freq + phase) * 2 * math.pi)


def noise1(t, seed=0):
    """Гладкий одномерный шум -1..1 (для дрожи, покачивания)."""
    a = seed * 12.9898
    return (math.sin(t * 1.7 + a) * 0.5 + math.sin(t * 2.9 + a * 1.3) * 0.3 + math.sin(t * 4.3 + a * 0.7) * 0.2)


def keys(t, kf, ease=ease_in_out):
    """Кусочная анимация по ключам [(t0, v0), (t1, v1), ...] со сглаживанием."""
    if t <= kf[0][0]:
        return kf[0][1]
    for (t0, v0), (t1, v1) in zip(kf, kf[1:]):
        if t < t1:
            return lerp(v0, v1, ease((t - t0) / (t1 - t0)))
    return kf[-1][1]


def pop_scale(t, t0, dur=0.5, freq=3.0, zeta=0.35):
    """0 до t0, затем пружинящий рост до 1 с перелётом (pop-up на шарнире)."""
    return spring((t - t0) / dur * 1.0, freq=freq * 1.0, zeta=zeta) if t > t0 else 0.0


class popup:
    """with popup(canvas, x, y_base, t, t0): ... объект встаёт на шарнире от земли (y_base) с пружинкой.
    По вертикали растёт sy (0..1 с перелётом ~10%), по горизонтали почти не меняется;
    до t0 объект не рисуется (visible=False). Пример:
        with popup(c, 540, 1300, F.t, 1.2) as pu:
            if pu.visible: draw_something(c)"""

    def __init__(self, canvas, x, y_base, t, t0, dur=0.45, lean=0.0):
        self.c, self.x, self.y = canvas, x, y_base
        k = (t - t0) / dur
        self.visible = k > 0
        # пружинка: перелёт ~10-12 %, осядет за ~1 с
        s = spring(k * 1.9, freq=1.0, zeta=0.34) if k > 0 else 0.0
        self.sy = max(0.001, s)
        self.sx = 1.0 + (1.0 - min(1.0, self.sy)) * 0.04
        self.lean = lean

    def __enter__(self):
        self.c.save()
        self.c.translate(self.x, self.y)
        if self.lean:
            self.c.rotate(self.lean * (1 - min(1.0, self.sy)))
        self.c.scale(self.sx, self.sy)
        self.c.translate(-self.x, -self.y)
        return self

    def __exit__(self, *a):
        self.c.restore()


# ------------------------------------------------------------------ Paint-хелперы
def P(color, a=1.0, w=0.0, blur=0.0, shader=None):
    p = skia.Paint(AntiAlias=True)
    p.setColor(rgba(color, a))
    if w:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(w)
        p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if shader is not None:
        p.setShader(shader)
    return p


# ------------------------------------------------------------------ зерно/волокно
_FIB = {}


def _tile_noise(rng, sz, sigma):
    a = rng.random((sz, sz)).astype(np.float32)
    k = int(sigma * 4) | 1
    p = np.pad(a, ((k, k), (k, k)), mode='wrap')
    p = cv2.GaussianBlur(p, (0, 0), sigma)
    r = p[k:-k, k:-k]
    return (r - r.mean()) / (r.std() + 1e-6)


def fibre_image(sz=256, seed=7):
    if seed in _FIB:
        return _FIB[seed]
    rng = np.random.default_rng(seed)
    low = _tile_noise(rng, sz, 20)
    mid = _tile_noise(rng, sz, 3.0)
    fine = _tile_noise(rng, sz, 0.8)
    tex = 1.0 + 0.011 * low + 0.007 * mid + 0.018 * fine
    # несколько коротких волокон
    img = np.zeros((sz, sz), np.float32)
    for _ in range(26):
        x, y = rng.integers(0, sz, 2)
        a = rng.uniform(0, math.pi)
        l = rng.uniform(6, 18)
        cv2.line(img, (int(x), int(y)), (int(x + math.cos(a) * l), int(y + math.sin(a) * l)), 1.0, 1, cv2.LINE_AA)
    tex = tex - 0.05 * img
    t8 = np.clip(tex * 255 * 0.975, 0, 255).astype(np.uint8)
    rgba_a = np.dstack([t8, t8, t8, np.full_like(t8, 255)])
    im = skia.Image.fromarray(rgba_a, colorType=skia.kRGBA_8888_ColorType)
    _FIB[seed] = im
    return im


_SHADER_CACHE = {}


def paper_paint(color, seed=0, fibre=True, a=1.0):
    """Paint с цветом листа и волокном (множитель)."""
    col = C(color)
    p = skia.Paint(AntiAlias=True)
    if not fibre:
        p.setColor(rgba(col, a))
        return p
    key = ('fib', col, seed % 5)
    sh = _SHADER_CACHE.get(key)
    if sh is None:
        im = fibre_image(256, 7 + seed % 5)
        # волокно привязано к листу (локальные координаты), масштаб ~1.6 px
        fs = im.makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, skia.SamplingOptions(skia.FilterMode.kLinear),
                           skia.Matrix.Scale(1.7, 1.7))
        cs = skia.Shaders.Color(rgba(col, 1.0))
        sh = skia.Shaders.Blend(skia.BlendMode.kModulate, cs, fs)
        if len(_SHADER_CACHE) > 4000:
            _SHADER_CACHE.clear()
        _SHADER_CACHE[key] = sh
    p.setShader(sh)
    p.setAlphaf(a)
    return p


# ------------------------------------------------------------------ формы
def _resample_closed(pts, step=5.0):
    p = np.vstack([pts, pts[:1]])
    d = np.hypot(np.diff(p[:, 0]), np.diff(p[:, 1]))
    s = np.concatenate([[0], np.cumsum(d)])
    L = float(s[-1])
    n = max(16, int(L / step))
    u = np.linspace(0, L, n, endpoint=False)
    return np.stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])], 1), L


def _wobble(pts, L, wob, seed):
    n = len(pts)
    if wob <= 0:
        return pts
    rng = np.random.RandomState(abs(int(seed)) % (2 ** 31))
    t = np.linspace(0, 1, n, endpoint=False)
    disp = np.zeros(n)
    tot = 0.0
    for k, w in ((2, 1.0), (3, 0.8), (5, 0.55), (8, 0.3), (13, 0.15)):
        a = rng.uniform(0.5, 1.0) * w
        disp += a * np.sin(2 * np.pi * k * t + rng.uniform(0, 2 * np.pi))
        tot += a
    disp = disp / tot * wob * L * 0.5
    # дрожание руки (очень мелкое)
    disp += rng.normal(0, 0.15, n)
    tan = np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
    nrm = np.stack([-tan[:, 1], tan[:, 0]], 1)
    nrm /= (np.hypot(nrm[:, 0], nrm[:, 1])[:, None] + 1e-9)
    return pts + nrm * disp[:, None]


def _to_path(pts):
    path = skia.Path()
    path.moveTo(float(pts[0][0]), float(pts[0][1]))
    for x, y in pts[1:]:
        path.lineTo(float(x), float(y))
    path.close()
    return path


def outline(pts, wob=0.004, seed=0, step=5.0):
    """Произвольный замкнутый контур (Nx2) -> skia.Path с ручной неровностью."""
    pts = np.asarray(pts, dtype=np.float64)
    r, L = _resample_closed(pts, step)
    r = _wobble(r, L, wob, seed)
    return _to_path(r)


def _ell_pts(cx, cy, rx, ry, n=96, rot=0.0):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    x, y = rx * np.cos(a), ry * np.sin(a)
    if rot:
        c, s = math.cos(rot), math.sin(rot)
        x, y = x * c - y * s, x * s + y * c
    return np.stack([cx + x, cy + y], 1)


@functools.lru_cache(maxsize=4096)
def ellipse(cx, cy, rx, ry, wob=0.004, seed=0, rot=0.0):
    return outline(_ell_pts(cx, cy, rx, ry, rot=rot), wob, seed)


@functools.lru_cache(maxsize=4096)
def rrect(x, y, w, h, r=14.0, wob=0.004, seed=0):
    r = min(r, w / 2, h / 2)
    pts = []
    for (cx, cy, a0) in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for a in np.linspace(a0, a0 + 90, 10):
            pts.append((cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))))
    return outline(np.array(pts), wob, seed)


@functools.lru_cache(maxsize=4096)
def blob(cx, cy, rx, ry, seed=0, lobes=5, amt=0.07, wob=0.003, rot=0.0):
    """Округлая «картофельная» форма: эллипс с низкочастотными выпуклостями."""
    rng = np.random.RandomState(abs(int(seed)) % (2 ** 31))
    a = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    r = np.ones_like(a)
    for k in range(2, lobes + 1):
        r += amt * rng.uniform(-1, 1) / (k * 0.6) * np.sin(k * a + rng.uniform(0, 6.28))
    x, y = rx * r * np.cos(a), ry * r * np.sin(a)
    if rot:
        c, s = math.cos(rot), math.sin(rot)
        x, y = x * c - y * s, x * s + y * c
    return outline(np.stack([cx + x, cy + y], 1), wob, seed)


@functools.lru_cache(maxsize=2048)
def scallop(cx, cy, rx, ry, n=9, depth=0.1, seed=0, wob=0.002, rot=0.0, sharp=0.0):
    """Фестончатый контур (облако, пушистая шерсть, кроны): n округлых лопастей.
    sharp>0 делает лопасти острее (шерсть дыбом)."""
    a = np.linspace(0, 2 * np.pi, 40 * n, endpoint=False)
    k = np.abs(np.sin(a * n / 2)) ** (1.0 - sharp * 0.6)
    r = 1 - depth + depth * k
    x, y = rx * r * np.cos(a), ry * r * np.sin(a)
    if rot:
        c, s = math.cos(rot), math.sin(rot)
        x, y = x * c - y * s, x * s + y * c
    return outline(np.stack([cx + x, cy + y], 1), wob, seed, step=4)


def union(paths):
    out = skia.Path(paths[0])
    for p in paths[1:]:
        out = skia.Op(out, p, skia.PathOp.kUnion_PathOp)
    return out


@functools.lru_cache(maxsize=1024)
def cloud(cx, cy, w, h, seed=0):
    rng = np.random.RandomState(seed)
    circles = [(cx - w * 0.28, cy + h * 0.1, h * 0.38), (cx, cy - h * 0.12, h * 0.46), (cx + w * 0.27, cy + h * 0.06, h * 0.4)]
    ps = [skia.Path.Circle(x, y, r) for x, y, r in circles]
    ps.append(skia.Path.RRect(skia.RRect.MakeRectXY(skia.Rect(cx - w * 0.38, cy + h * 0.05, cx + w * 0.38, cy + h * 0.5), h * 0.22, h * 0.22)))
    return union(ps)


def _round_poly_pts(points, r):
    pts = np.asarray(points, dtype=np.float64)
    n = len(pts)
    rr = r if isinstance(r, (list, tuple)) else [r] * n
    out = []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        v1, v2 = p0 - p1, p2 - p1
        l1, l2 = np.hypot(*v1), np.hypot(*v2)
        v1, v2 = v1 / l1, v2 / l2
        cosang = float(np.clip(np.dot(v1, v2), -1, 1))
        ang = math.acos(cosang)
        rad = rr[i]
        if rad <= 0 or ang < 1e-3 or abs(ang - math.pi) < 1e-3:
            out.append(p1)
            continue
        d = rad / math.tan(ang / 2)
        d = min(d, l1 * 0.5, l2 * 0.5)
        rad = d * math.tan(ang / 2)
        t1, t2 = p1 + v1 * d, p1 + v2 * d
        bis = v1 + v2
        bis /= np.hypot(*bis)
        cen = p1 + bis * (rad / math.sin(ang / 2))
        a1 = math.atan2(*(t1 - cen)[::-1])
        a2 = math.atan2(*(t2 - cen)[::-1])
        da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
        for a in np.linspace(a1, a1 + da, 8):
            out.append(cen + rad * np.array([math.cos(a), math.sin(a)]))
    return np.array(out)


@functools.lru_cache(maxsize=4096)
def poly(points, r=10.0, wob=0.004, seed=0):
    """Многоугольник со скруглёнными углами. points - tuple of (x,y)."""
    return outline(_round_poly_pts(points, r), wob, seed)


def ngon(cx, cy, rad, n=6, rot=0.0, r=6.0, wob=0.004, seed=0):
    pts = tuple((cx + rad * math.cos(rot + 2 * math.pi * i / n - math.pi / 2),
                 cy + rad * math.sin(rot + 2 * math.pi * i / n - math.pi / 2)) for i in range(n))
    return poly(pts, r, wob, seed)


@functools.lru_cache(maxsize=4096)
def capsule(x1, y1, x2, y2, r1, r2=None, wob=0.003, seed=0):
    """Скруглённая «сосиска» от точки до точки (с конусом r1->r2): конечности, хвосты, ножки."""
    r2 = r1 if r2 is None else r2
    pts = np.vstack([_ell_pts(x1, y1, r1, r1, 40), _ell_pts(x2, y2, r2, r2, 40)]).astype(np.float32)
    hull = cv2.convexHull(pts)[:, 0, :].astype(np.float64)
    return outline(hull, wob, seed, step=4)


@functools.lru_cache(maxsize=1024)
def ribbon(points, widths, wob=0.003, seed=0):
    """Лента вдоль ломаной points ((x,y)...) с шириной widths (одно число или по точкам) - хвост кота, шарф."""
    pts = np.asarray(points, dtype=np.float64)
    n = len(pts)
    wd = np.asarray(widths if hasattr(widths, '__len__') else [widths] * n, dtype=np.float64)
    # сгладить по кривой Катмулла-Рома
    ts = np.linspace(0, n - 1, (n - 1) * 8 + 1)
    xs = np.interp(ts, np.arange(n), pts[:, 0])
    ys = np.interp(ts, np.arange(n), pts[:, 1])
    ws = np.interp(ts, np.arange(n), wd)
    k = 5
    xs = np.convolve(np.pad(xs, k, mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), 'valid')
    ys = np.convolve(np.pad(ys, k, mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), 'valid')
    dx, dy = np.gradient(xs), np.gradient(ys)
    nl = np.hypot(dx, dy) + 1e-9
    nx, ny = -dy / nl, dx / nl
    left = np.stack([xs + nx * ws / 2, ys + ny * ws / 2], 1)
    right = np.stack([xs - nx * ws / 2, ys - ny * ws / 2], 1)
    # скруглённые концы
    tx, ty = dx / nl, dy / nl
    phis = np.linspace(0, np.pi, 10)[1:-1]
    end = np.array([(xs[-1] + ws[-1] / 2 * (nx[-1] * math.cos(f) + tx[-1] * math.sin(f)),
                     ys[-1] + ws[-1] / 2 * (ny[-1] * math.cos(f) + ty[-1] * math.sin(f))) for f in phis])
    start = np.array([(xs[0] + ws[0] / 2 * (-nx[0] * math.cos(f) - tx[0] * math.sin(f)),
                      ys[0] + ws[0] / 2 * (-ny[0] * math.cos(f) - ty[0] * math.sin(f))) for f in phis])
    body = np.vstack([left, end, right[::-1], start])
    return outline(body, wob, seed, step=4)


def xform(path, dx=0.0, dy=0.0, sx=1.0, sy=1.0, rot=0.0, cx=0.0, cy=0.0):
    """Копия path со сдвигом/поворотом/масштабом вокруг (cx,cy)."""
    m = skia.Matrix()
    m.postTranslate(-cx, -cy)
    m.postScale(sx, sy)
    m.postRotate(rot)
    m.postTranslate(cx + dx, cy + dy)
    q = skia.Path(path)
    q.transform(m)
    return q


# ------------------------------------------------------------------ листы бумаги
def edge_color(color):
    """Цвет линии реза: тёмная тёплая версия самого листа (не чёрный)."""
    return mix(shade(color, 0.62), PAL['ink'], 0.45)


_SH = skia.MaskFilter.MakeBlur  # короткий псевдоним


def cast_shadow(canvas, path, lift=6.0, color=None, alpha=1.0):
    """Контактная (узкая, тёмная) + падающая (широкая, мягкая) тень цвета мира.
    lift - «высота» листа над тем, что под ним (px): растёт - тень уходит вправо-вниз и мягчеет."""
    col = C(color) if color is not None else WORLD.shadow
    dx, dy = -WORLD.light[0], -WORLD.light[1]
    if lift > 0.5:
        canvas.save()
        canvas.translate(dx * lift, dy * lift)
        canvas.drawPath(path, P(col, WORLD.cast_a * alpha, blur=0.4 * lift + 1.2))
        canvas.restore()
    canvas.save()
    canvas.translate(dx * 1.1, dy * 1.5)
    canvas.drawPath(path, P(col, WORLD.contact_a * alpha, blur=1.3))
    canvas.restore()


def sheet(canvas, path, color, seed=0, lift=6.0, edge=True, rim=True, fibre=None, shadow=True,
          line_w=None, tone=True, alpha=1.0, thick=True, rim_w=None, rim_a=0.9, line_a=0.88):
    """Лист бумаги: [тень] -> срез (толщина) -> тело с волокном -> блик на освещённой кромке -> линия реза.
    Свет сверху-слева, поэтому блик лежит на верхне-левых кромках, а тёмная фаска - на нижне-правых.
    Возвращает использованный цвет тела (для согласования деталей)."""
    col = jitter(color, seed) if tone else C(color)
    if fibre is None:
        fibre = STATE.baking
    if rim_w is None or line_w is None:
        bb = path.getBounds()
        big = max(bb.width(), bb.height())
        if rim_w is None:
            rim_w = clamp(1.7 + 0.004 * big, 1.8, 3.6)
        if line_w is None:
            line_w = clamp(1.8 + 0.004 * big, 2.0, 3.4)
    if shadow and lift > 0:
        cast_shadow(canvas, path, lift, alpha=alpha)
    if thick:
        canvas.save()
        canvas.translate(0.9, 1.3)
        canvas.drawPath(path, P(shade(col, 0.42), alpha))
        canvas.restore()
    canvas.drawPath(path, paper_paint(col, seed, fibre, alpha))
    if rim:
        canvas.save()
        canvas.clipPath(path, skia.ClipOp.kIntersect, True)
        # блик: внутри листа, но вне листа, сдвинутого вниз-вправо
        sh = skia.Path(path)
        m = skia.Matrix.Translate(rim_w * 0.8, rim_w * 1.0)
        sh.transform(m)
        canvas.save()
        canvas.clipPath(sh, skia.ClipOp.kDifference, True)
        canvas.drawPaint(P(tint(col, 0.6), rim_a * alpha))
        canvas.restore()
        # фаска на нижне-правых кромках (чуть темнее)
        sh2 = skia.Path(path)
        sh2.transform(skia.Matrix.Translate(-rim_w * 0.9, -rim_w * 1.1))
        canvas.clipPath(sh2, skia.ClipOp.kDifference, True)
        canvas.drawPaint(P(shade(col, 0.38), 0.30 * alpha))
        canvas.restore()
    if edge:
        canvas.drawPath(path, P(edge_color(col), line_a * alpha, w=line_w))
    return col


def part(canvas, path, color, seed=0, lift=2.2, line_w=None, **kw):
    """Накладка-слой внутри вырезки: тень короче, линия тоньше."""
    kw.setdefault('rim_w', 1.6)
    if line_w is None:
        bb = path.getBounds()
        line_w = clamp(1.4 + 0.003 * max(bb.width(), bb.height()), 1.6, 2.6)
    kw.setdefault('line_a', 0.7)
    kw.setdefault('thick', False)
    return sheet(canvas, path, color, seed=seed, lift=lift, line_w=line_w, **kw)


def ink(canvas, shape, w=2.2, color=None, a=0.85, close=False, dash=None):
    """Линия-чернила: shape - skia.Path или список точек (x,y). dash=(on,off) - строчка-стежок."""
    col = color if color is not None else PAL['ink']
    if not isinstance(shape, skia.Path):
        pts = list(shape)
        pth = skia.Path()
        pth.moveTo(*pts[0])
        for q in pts[1:]:
            pth.lineTo(*q)
        if close:
            pth.close()
        shape = pth
    pnt = P(col, a, w=w)
    if dash:
        pnt.setPathEffect(skia.DashPathEffect.Make(list(dash), 0))
    canvas.drawPath(shape, pnt)


def smooth_curve(points, n_per=8, closed=False):
    """Гладкая кривая (Catmull-Rom) через точки -> skia.Path (открытая)."""
    pts = np.asarray(points, dtype=np.float64)
    if len(pts) < 3:
        pth = skia.Path()
        pth.moveTo(*pts[0])
        pth.lineTo(*pts[-1])
        return pth
    ext = np.vstack([pts[0], pts, pts[-1]])
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for t in np.linspace(0, 1, n_per, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1])
    pth = skia.Path()
    pth.moveTo(*out[0])
    for q in out[1:]:
        pth.lineTo(*q)
    return pth


def ground_shadow(canvas, x, y, w, h=None, alpha=0.5):
    """Контактная тень-пятно под стоящим объектом (мягкий эллипс цвета мира)."""
    h = h if h is not None else w * 0.18
    canvas.drawOval(skia.Rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2), P(WORLD.shadow, alpha * WORLD.contact_a * 1.6, blur=max(2.0, h * 0.35)))


# ------------------------------------------------------------------ спрайты (запечённые вырезки)
_SAMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
_SAMP_LIN = skia.SamplingOptions(skia.FilterMode.kLinear)
_SAMP_NEAR = skia.SamplingOptions()


class Sprite:
    """Запечённая в картинку вырезка (с линией реза, бликом, волокном). Рисуется быстро с поворотом/масштабом.
    Локальная система координат = координаты draw_fn при запекании (там и лежит шарнир (0,0))."""
    __slots__ = ('img', 'shimg', 'x0', 'y0', 'res', 'w', 'h', 'pad', 'samp', 'shres')

    def __init__(self, img, shimg, x0, y0, res, w, h, pad, samp=None, shres=None):
        self.img, self.shimg, self.x0, self.y0, self.res, self.w, self.h, self.pad = img, shimg, x0, y0, res, w, h, pad
        self.samp = samp or _SAMP
        self.shres = shres or res   # тень хранится в половинном разрешении (она размытая) - в 4 раза дешевле

    def draw(self, canvas, x=0.0, y=0.0, rot=0.0, sx=1.0, sy=1.0, alpha=1.0, shadow=1.0, flip=False, tintc=None, samp=None):
        """x,y - куда поставить шарнир (0,0) спрайта; rot в градусах; shadow=0 без тени (иначе множитель)."""
        r = self.res
        canvas.save()
        if shadow and self.shimg is not None:
            sdx, sdy = -WORLD.light[0] * 7.0 * shadow, -WORLD.light[1] * 7.0 * shadow
            canvas.translate(x + sdx, y + sdy)
            canvas.rotate(rot)
            canvas.scale(sx * (-1 if flip else 1), sy)
            canvas.scale(1 / self.shres, 1 / self.shres)
            canvas.drawImage(self.shimg, self.x0 * self.shres, self.y0 * self.shres, _SAMP_LIN, _shp(shadow * alpha))
            canvas.restore()
            canvas.save()
        canvas.translate(x, y)
        canvas.rotate(rot)
        canvas.scale(sx * (-1 if flip else 1), sy)
        canvas.scale(1 / r, 1 / r)
        sm = samp or self.samp
        if alpha < 0.999 or tintc is not None:
            pp = skia.Paint(AntiAlias=True)
            pp.setAlphaf(alpha)
            if tintc is not None:
                pp.setColorFilter(skia.ColorFilters.Blend(rgba(tintc[:3], tintc[3] if len(tintc) > 3 else 0.3), skia.BlendMode.kSrcATop))
            canvas.drawImage(self.img, self.x0 * r, self.y0 * r, sm, pp)
        else:
            canvas.drawImage(self.img, self.x0 * r, self.y0 * r, sm)
        canvas.restore()

    def draw_m(self, canvas, M, alpha=1.0, layer='both', shadow=1.0, tintc=None):
        """Нарисовать матрицей M (skia.Matrix, локальные координаты спрайта -> холст).
        layer: 'both' (тень на то, что под ним, + сам лист), 'main', 'shadow'."""
        r = self.res
        if layer != 'main' and shadow and self.shimg is not None:
            canvas.save()
            canvas.translate(-WORLD.light[0] * 7.0 * shadow, -WORLD.light[1] * 7.0 * shadow)
            canvas.concat(M)
            canvas.scale(1 / self.shres, 1 / self.shres)
            canvas.drawImage(self.shimg, self.x0 * self.shres, self.y0 * self.shres, _SAMP_LIN, _shp(shadow * alpha))
            canvas.restore()
        if layer != 'shadow':
            canvas.save()
            canvas.concat(M)
            canvas.scale(1 / r, 1 / r)
            if alpha < 0.999 or tintc is not None:
                pp = skia.Paint(AntiAlias=True)
                pp.setAlphaf(alpha)
                if tintc is not None:
                    pp.setColorFilter(skia.ColorFilters.Blend(rgba(tintc[:3], tintc[3] if len(tintc) > 3 else 0.3), skia.BlendMode.kSrcATop))
                canvas.drawImage(self.img, self.x0 * r, self.y0 * r, self.samp, pp)
            else:
                canvas.drawImage(self.img, self.x0 * r, self.y0 * r, self.samp)
            canvas.restore()

    def draw_floor_m(self, canvas, M, ground_y, flat=0.2, shear=0.3, alpha=1.0):
        """Тень на полу для спрайта с матрицей M: силуэт сплющен по вертикали и скошен вправо (свет слева)."""
        if self.shimg is None:
            return
        r = self.res
        canvas.save()
        canvas.concat(skia.Matrix.MakeAll(1, -shear, shear * ground_y, 0, flat, ground_y * (1 - flat), 0, 0, 1))
        canvas.concat(M)
        canvas.scale(1 / self.shres, 1 / self.shres)
        pp = skia.Paint(AntiAlias=True)
        pp.setAlphaf(alpha)
        canvas.drawImage(self.shimg, self.x0 * self.shres, self.y0 * self.shres, _SAMP_LIN, pp)
        canvas.restore()

    def draw_floor_shadow(self, canvas, x, y, ground_y, rot=0.0, sx=1.0, sy=1.0, flip=False, flat=0.22, shear=0.32,
                          alpha=1.0):
        """Падающая на пол тень: силуэт спрайта, сплющенный по вертикали и скошенный вправо (свет слева)."""
        if self.shimg is None:
            return
        r = self.res
        gy = ground_y
        canvas.save()
        m = skia.Matrix.MakeAll(1, -shear, shear * gy, 0, flat, gy * (1 - flat), 0, 0, 1)
        canvas.concat(m)
        canvas.translate(x, y)
        canvas.rotate(rot)
        canvas.scale(sx * (-1 if flip else 1), sy)
        canvas.scale(1 / self.shres, 1 / self.shres)
        pp = skia.Paint(AntiAlias=True)
        pp.setAlphaf(alpha)
        canvas.drawImage(self.shimg, self.x0 * self.shres, self.y0 * self.shres, _SAMP_LIN, pp)
        canvas.restore()


_BAKED = {}


def _shp(k=1.0):
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(clamp01(WORLD.cast_a * 1.45 * k))
    return p


SH_K = 0.5   # разрешение теней относительно спрайта


def _shadow_image(img_np_alpha, res, blur=5.0):
    """Из альфы строит размытую тень цвета мира: альфа = покрытие (прозрачность задаётся при рисовании),
    поэтому несколько теней в одном слое не накапливаются выше покрытия."""
    a = img_np_alpha.astype(np.float32) / 255.0
    a = cv2.GaussianBlur(a, (0, 0), blur * res)
    h0, w0 = a.shape
    a = cv2.resize(a, (max(1, int(round(w0 * SH_K))), max(1, int(round(h0 * SH_K)))), interpolation=cv2.INTER_AREA)
    col = WORLD.shadow
    al = np.clip(a * 255.0, 0, 255)
    out = np.zeros(a.shape + (4,), np.uint8)
    out[..., 0] = (col[0] * al / 255).astype(np.uint8)
    out[..., 1] = (col[1] * al / 255).astype(np.uint8)
    out[..., 2] = (col[2] * al / 255).astype(np.uint8)
    out[..., 3] = al.astype(np.uint8)
    return skia.Image.fromarray(out, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)


def bake(key, draw_fn, bbox, shadow=True, blur=5.0, res=None, linear=False, opaque=False):
    """Запечь draw_fn(canvas) в спрайт. bbox=(x0,y0,x1,y1) в логических координатах draw_fn; (0,0) - шарнир.
    Результат кэшируется по (key, масштаб рендера). Рисует draw_fn в разрешении bake_res()."""
    res = res if res is not None else bake_res()
    ck = (key, round(res, 3), shadow, WORLD.shadow, opaque)
    sp = _BAKED.get(ck)
    if sp is not None:
        return sp
    pad = 20 if shadow else 4
    x0, y0, x1, y1 = bbox
    x0, y0, x1, y1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    wpx, hpx = int(math.ceil((x1 - x0) * res)), int(math.ceil((y1 - y0) * res))
    surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(wpx, hpx, skia.kRGBA_8888_ColorType, skia.kOpaque_AlphaType if opaque else skia.kPremul_AlphaType))
    cv = surf.getCanvas()
    cv.clear(skia.Color(236, 222, 190) if opaque else skia.ColorTRANSPARENT)
    cv.scale(res, res)
    cv.translate(-x0, -y0)
    STATE.baking = True
    try:
        draw_fn(cv)
    finally:
        STATE.baking = False
    img = surf.makeImageSnapshot()
    shimg = None
    if shadow:
        pm = skia.Pixmap()
        surf.peekPixels(pm)
        arr = np.array(pm, copy=False)
        shimg = _shadow_image(arr[..., 3].copy(), res, blur)
    if not linear:
        img = img.withDefaultMipmaps()
    sp = Sprite(img, shimg, x0, y0, res, x1 - x0, y1 - y0, pad, _SAMP_LIN if linear else _SAMP, res * SH_K)
    _BAKED[ck] = sp
    return sp


def clear_baked():
    _BAKED.clear()


# ------------------------------------------------------------------ аффинные матрицы (numpy 3x3) для марионеток
def T(x, y):
    return np.array([[1.0, 0, x], [0, 1.0, y], [0, 0, 1.0]])


def R(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def Sc(sx, sy=None):
    sy = sx if sy is None else sy
    return np.array([[sx, 0, 0], [0, sy, 0], [0, 0, 1.0]])


def skm(M):
    """numpy 3x3 -> skia.Matrix"""
    return skia.Matrix.MakeAll(float(M[0, 0]), float(M[0, 1]), float(M[0, 2]), float(M[1, 0]), float(M[1, 1]),
                               float(M[1, 2]), 0, 0, 1)


def apply_m(M, x=0.0, y=0.0):
    v = M @ np.array([x, y, 1.0])
    return float(v[0]), float(v[1])


# ------------------------------------------------------------------ текст
_FONTS = {}


def font(size, bold=True):
    k = (round(size, 1), bold)
    f = _FONTS.get(k)
    if f is None:
        tf = skia.Typeface.MakeFromFile(FONT_BOLD if bold else FONT_REG)
        f = skia.Font(tf, size)
        f.setSubpixel(True)
        f.setEdging(skia.Font.Edging.kAntiAlias)
        _FONTS[k] = f
    return f


def text_width(txt, size, bold=True):
    return font(size, bold).measureText(txt)


def draw_text(canvas, txt, x, y, size, color=None, align='center', bold=True, alpha=1.0, emboss=True):
    """Текст чернилами (шрифт Comfortaa с кириллицей). y - базовая линия."""
    f = font(size, bold)
    wdt = f.measureText(txt)
    if align == 'center':
        x -= wdt / 2
    elif align == 'right':
        x -= wdt
    col = color if color is not None else PAL['ink']
    if emboss:   # светлая «выпрессовка» на 1px вниз - как печать на картоне
        canvas.drawString(txt, x + 0.8, y + 1.2, f, P(tint(PAL['paper'], 0.5), 0.55 * alpha))
    canvas.drawString(txt, x, y, f, P(col, alpha))
    return wdt


def wrap_text(txt, size, max_w, bold=True):
    words = txt.split()
    lines, cur = [], ''
    for w_ in words:
        t = (cur + ' ' + w_).strip()
        if text_width(t, size, bold) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def fit_lines(txt, max_w, sizes=(76, 72, 68, 64, 60, 56), max_lines=2, bold=True):
    """Подбирает размер и переносы, чтобы влезть в max_lines строк шириной max_w. Возвращает (size, lines)."""
    for s in sizes:
        ls = wrap_text(txt, s, max_w, bold)
        if len(ls) <= max_lines:
            return s, balance_lines(ls, s, max_w, bold)
    s = sizes[-1]
    return s, wrap_text(txt, s, max_w, bold)[:max_lines]


def balance_lines(lines, size, max_w, bold=True):
    """Для двух строк: выравнивает длину (последняя строка не должна быть словом-сироткой)."""
    if len(lines) != 2:
        return lines
    words = ' '.join(lines).split()
    best, bd = lines, 1e9
    for i in range(1, len(words)):
        a, b = ' '.join(words[:i]), ' '.join(words[i:])
        wa, wb = text_width(a, size, bold), text_width(b, size, bold)
        if max(wa, wb) <= max_w and abs(wa - wb) < bd:
            best, bd = [a, b], abs(wa - wb)
    return best


def label_card(canvas, lines, cx, cy, size=70, pad=(46, 34), color='cream', seed=3, lift=9, text_color=None,
               line_gap=1.18, min_w=0, angle=0.0, r=34):
    """Бумажная карточка с текстом (плашка для родителей, подписи). Возвращает (x0,y0,x1,y1)."""
    if isinstance(lines, str):
        lines = [lines]
    wmax = max(text_width(l, size) for l in lines)
    wdt = max(wmax + pad[0] * 2, min_w)
    hgt = size * line_gap * (len(lines) - 1) + size * 0.95 + pad[1] * 2
    x0, y0 = cx - wdt / 2, cy - hgt / 2
    canvas.save()
    if angle:
        canvas.rotate(angle, cx, cy)
    sheet(canvas, rrect(x0, y0, wdt, hgt, r, seed=seed), color, seed=seed, lift=lift, line_w=3.2)
    # внутренняя «строчка» - тонкая линия-рамка (накладной слой)
    ink(canvas, rrect(x0 + 13, y0 + 13, wdt - 26, hgt - 26, r - 10, wob=0.002, seed=seed + 1), w=1.6, color=shade(PAL['sand2'], 0.1), a=0.55, close=True)
    ty = cy - (len(lines) - 1) * size * line_gap / 2 + size * 0.34
    for i, l in enumerate(lines):
        draw_text(canvas, l, cx, ty + i * size * line_gap, size, color=text_color)
    canvas.restore()
    return (x0, y0, x0 + wdt, y0 + hgt)


# ------------------------------------------------------------------ пост-эффекты
class TiltShift:
    """Tilt-shift: резкая полоса вокруг focus (доля высоты), сверху/снизу размытие растёт плавно.
    Работает на месте над uint8 массивом (H,W,4|3). Размытие считается только там, где нужно,
    на уменьшенных копиях. Замер: ~25-35 мс на 1080x1920."""

    def __init__(self, w, h, focus=0.52, band=0.46, ramp=0.42, max_blur=10.0, scale=1.0):
        self.w, self.h = w, h
        ys = np.arange(h) / h
        d = np.abs(ys - focus) - band / 2
        a = np.clip(d / ramp, 0, 1)
        a = a * a * (3 - 2 * a)
        a = np.where(ys > focus, np.minimum(1.0, a * 1.2), a)   # передний план размывается быстрее
        self.sig = [max(0.5, s * scale) for s in (max_blur * 0.2, max_blur * 0.5, max_blur)]
        self.bh = max(8, int(32 * scale))
        amt = a * 3.0
        self.plan = []
        for y0 in range(0, h, self.bh):
            y1 = min(h, y0 + self.bh)
            m = float(amt[y0:y1].mean())
            if m < 0.03:
                continue
            k = int(min(2, math.floor(m)))
            self.plan.append((y0, y1, k, m - k))
        self.regions = []
        if self.plan:
            ys_need = [p[0] for p in self.plan]
            s0 = prev = ys_need[0]
            for y in ys_need[1:]:
                if y - prev > self.bh:
                    self.regions.append((s0, prev + self.bh))
                    s0 = y
                prev = y
            self.regions.append((s0, min(h, prev + self.bh)))

    def __call__(self, arr):
        h, w = arr.shape[:2]
        if not self.plan:
            return arr
        src = arr[..., :3]
        for (ra, rb) in self.regions:
            m = int(self.sig[2] * 2) + 2
            ca, cb = max(0, ra - m), min(h, rb + m)
            crop = np.ascontiguousarray(src[ca:cb])
            ch = cb - ca
            sm = cv2.resize(crop, (max(2, w // 2), max(2, ch // 2)), interpolation=cv2.INTER_AREA)
            b1 = cv2.GaussianBlur(sm, (0, 0), self.sig[0] / 2)
            b2 = cv2.GaussianBlur(sm, (0, 0), self.sig[1] / 2)
            q = cv2.resize(sm, (max(2, w // 4), max(2, ch // 4)), interpolation=cv2.INTER_AREA)
            b3 = cv2.GaussianBlur(q, (0, 0), self.sig[2] / 4)
            up = [crop] + [cv2.resize(b, (w, ch), interpolation=cv2.INTER_LINEAR) for b in (b1, b2, b3)]
            for (y0, y1, k, f) in self.plan:
                if y0 < ra or y1 > rb:
                    continue
                arr[y0:y1, :, :3] = cv2.addWeighted(up[k][y0 - ca:y1 - ca], 1 - f, up[k + 1][y0 - ca:y1 - ca], f, 0)
        return arr


_VIG = {}


def vignette_mask(w, h, strength=0.20, warm=0.04):
    """Float32 (h,w,3) множитель: мягкое виньетирование к углам (тёплое, не чёрное)."""
    key = (w, h, strength, warm)
    if key in _VIG:
        return _VIG[key]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = (xx / w - 0.5) * 2, (yy / h - 0.5) * 2
    r2 = (nx * nx * 0.9 + ny * ny * 0.55)
    v = 1 - strength * np.clip(r2, 0, 1.6) ** 1.35
    m = np.dstack([v * (1 - warm * 0.2), v * (1 - warm * 0.55 * (1 - v)), v * (1 - warm * 1.2 * (1 - v))]).astype(np.float32)
    _VIG[key] = m
    return m


def paper_texture(w=W, h=H, seed=11, grain=0.03, vig=0.15):
    """RGBA uint8 текстура-множитель: зерно бумаги * виньетка. Накладывается ffmpeg-ом: multiply в gbrp."""
    rng = np.random.default_rng(seed)
    tile = _tile_noise(rng, 512, 0.9) * 0.6 + _tile_noise(rng, 512, 6.0) * 0.4
    reps = (h // 512 + 1, w // 512 + 1)
    g = np.tile(tile, reps)[:h, :w]
    tex = 1.0 - grain * 0.25 + grain * 0.5 * g
    m = vignette_mask(w, h, vig)
    out = np.clip(tex[..., None] * m, 0, 1)
    o8 = (out * 255).astype(np.uint8)
    return np.dstack([o8, np.full((h, w), 255, np.uint8)])


def finish_still(arr_rgb, tilt=True, vignette=True, tex=None, focus=0.52, band=0.46, max_blur=10.0):
    """Для PNG-стоп-кадров: tilt-shift + зерно/виньетка так же, как у видео. arr: (h,w,3|4) uint8 копия."""
    h, w = arr_rgb.shape[:2]
    out = arr_rgb.copy()
    if tilt:
        TiltShift(w, h, focus, band, max_blur=max_blur, scale=w / 1080).__call__(out)
    if vignette:
        t = tex if tex is not None else paper_texture(w, h)
        out[..., :3] = (out[..., :3].astype(np.uint16) * t[..., :3].astype(np.uint16) // 255).astype(np.uint8)
    return out


# ------------------------------------------------------------------ сервис
def make_surface(w=W, h=H, scale=None):
    """RGBA-поверхность поверх numpy массива. Возвращает (surface, canvas, arr). Канвас уже масштабирован под scale."""
    s = STATE.scale if scale is None else scale
    pw, ph = int(round(w * s)), int(round(h * s))
    arr = np.zeros((ph, pw, 4), np.uint8)
    surf = skia.Surface(arr)
    cv = surf.getCanvas()
    cv.scale(pw / w, ph / h)
    return surf, cv, arr


def save_png(arr, path):
    import PIL.Image
    PIL.Image.fromarray(arr[..., :3]).save(path)
