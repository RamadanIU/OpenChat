# -*- coding: utf-8 -*-
"""motionkit.camera: камера (наезд, тряска, наклон) и переходы между сценами.

    from motionkit.camera import Camera, transition
    cam = Camera(zoom=1.0)
    with cam.view(cv, zoom=1 + .15 * k, focus=(hx, hy), shake=cam.shake(t, t_hit, .4, 12)):
        ...рисуй мир (фон, героев, передний план)...
    # субтитры рисуй ПОСЛЕ, вне камеры

    transition(cv, img_a, img_b, p, kind='iris', center=(x, y))   # a, b — skia.Image кадров
"""
import math
import skia
from contextlib import contextmanager
from .core import W, H, smooth, clamp01, noise1, lerp, fill, C, rgb


class Camera:
    @contextmanager
    def view(self, cv, zoom=1.0, focus=None, shake=(0, 0), rot=0.0):
        """zoom вокруг точки focus (по умолчанию центр кадра). shake=(dx,dy) px."""
        fx, fy = focus or (W / 2, H / 2)
        cv.save()
        cv.translate(shake[0], shake[1])
        if rot: cv.translate(W / 2, H / 2); cv.rotate(rot); cv.translate(-W / 2, -H / 2)
        cv.translate(fx, fy); cv.scale(zoom, zoom); cv.translate(-fx, -fy)   # точка focus остаётся на месте
        try: yield
        finally: cv.restore()

    @staticmethod
    def shake(t, t0, dur=.4, amp=10.0, freq=18.0):
        """Мягкая затухающая тряска после удара (не дольше ~0.5 с, амплитуда до 14 px)."""
        u = (t - t0) / dur
        if u < 0 or u > 1: return (0.0, 0.0)
        k = amp * (1 - u) ** 2
        return (k * noise1(t * freq, 1), k * noise1(t * freq, 2))

    @staticmethod
    def punch(t, t0, dur=.5, amount=.08):
        """Короткий «наезд-удар» камеры: возвращает добавку к zoom (комичный акцент)."""
        u = (t - t0) / dur
        if u < 0 or u > 1: return 0.0
        return amount * math.sin(math.pi * min(1, u * 2.5)) * (1 - u)


def _snap(img):
    return img


def transition(cv, a, b, p, kind='fade', center=None, color='#1a120c', direction=1):
    """Переход от кадра a к кадру b (skia.Image), p 0..1.
    kind: fade | dip (через цвет) | push | slide (b наезжает) | wipe (мягкий край) | iris (круг из точки)
          | iris_out_in (закрыть в точку и открыть) | blinds (жалюзи) | zoom (наезд с растворением)."""
    p = clamp01(p); e = smooth(p)
    if kind == 'push':
        cv.save(); cv.translate(-W * e * direction, 0); cv.drawImage(a, 0, 0); cv.translate(W * direction, 0); cv.drawImage(b, 0, 0); cv.restore()
    elif kind == 'slide':
        cv.drawImage(a, 0, 0); cv.save(); cv.translate(W * (1 - e) * direction, 0); cv.drawImage(b, 0, 0); cv.restore()
    elif kind == 'wipe':
        cv.drawImage(a, 0, 0)
        edge = W * 1.2 * e - W * .1
        pt = skia.Paint(AntiAlias=True)
        cv.saveLayer(None, None); cv.drawImage(b, 0, 0)
        mask = skia.Paint(); mask.setBlendMode(skia.BlendMode.kDstIn)
        mask.setShader(skia.GradientShader.MakeLinear([skia.Point(edge - 120, 0), skia.Point(edge + 120, 0)],
                                                     [skia.Color(0, 0, 0, 255), skia.Color(0, 0, 0, 0)]))
        cv.drawRect(skia.Rect(0, 0, W, H), mask); cv.restore()
    elif kind in ('iris', 'iris_out_in'):
        cx, cy = center or (W / 2, H / 2); R = math.hypot(max(cx, W - cx), max(cy, H - cy))
        if kind == 'iris':
            cv.drawImage(a, 0, 0); pth = skia.Path(); pth.addCircle(cx, cy, max(1, e * R))
            cv.save(); cv.clipPath(pth, doAntiAlias=True); cv.drawImage(b, 0, 0); cv.restore()
        else:
            img, r = (a, (1 - smooth(p * 2)) * R) if p < .5 else (b, smooth(p * 2 - 1) * R)
            cv.drawRect(skia.Rect(0, 0, W, H), fill(color, raw=True))
            pth = skia.Path(); pth.addCircle(cx, cy, max(0.5, r)); cv.save(); cv.clipPath(pth, doAntiAlias=True); cv.drawImage(img, 0, 0); cv.restore()
    elif kind == 'dip':
        img = a if p < .5 else b; k = 1 - abs(p * 2 - 1)
        cv.drawImage(img, 0, 0); cv.drawRect(skia.Rect(0, 0, W, H), fill(color, smooth(k), raw=True))
    elif kind == 'blinds':
        cv.drawImage(a, 0, 0); n = 8; hh = H / n
        cv.save(); pth = skia.Path()
        for i in range(n):
            k = smooth(clamp01(p * 1.6 - i * .6 / n)); pth.addRect(skia.Rect(0, i * hh, W, i * hh + hh * k))
        cv.clipPath(pth); cv.drawImage(b, 0, 0); cv.restore()
    elif kind == 'zoom':
        cv.save(); s = 1 + .25 * e; cv.translate(W / 2, H / 2); cv.scale(s, s); cv.translate(-W / 2, -H / 2); cv.drawImage(a, 0, 0); cv.restore()
        pp = skia.Paint(); pp.setAlphaf(e); cv.drawImage(b, 0, 0, skia.SamplingOptions(), pp)
    else:
        cv.drawImage(a, 0, 0); pp = skia.Paint(); pp.setAlphaf(e); cv.drawImage(b, 0, 0, skia.SamplingOptions(), pp)
