# -*- coding: utf-8 -*-
"""motionkit.text: субтитры и заставки. Все шрифты в fonts/ содержат кириллицу (OFL).

    from motionkit import text
    text.subtitle(cv, 'Али побежал к колодцу.', t - t_line, look='plate', font='Nunito')
    text.title_card(cv, 'Честный Али', p, look='scroll', font='MarckScript')

Шрифты (FONTS): Nunito (мягкий округлый), Rubik (чёткий), Comfortaa (геометричный, лёгкий),
BalsamiqSans (рукописный-детский), Neucha (рукописный), MarckScript (каллиграфичный курсив для
названий), AmaticSC (узкий рисованный, только для крупных надписей), PTSerif (книжный с засечками).
look: plate (плашка) | shadow (текст с тенью) | scroll (свиток-бумага) | ribbon (лента) | outline (обводка).
"""
import os
import skia
from .core import C, fill, stroke, shape, path_rrect, path_smooth, path_poly, shade, clamp01, smooth, ease_out_back, W, H

_DIR = os.path.join(os.path.dirname(__file__), 'fonts')
FONTS = {'Nunito': 'Nunito.ttf', 'Rubik': 'Rubik.ttf', 'Comfortaa': 'Comfortaa.ttf', 'BalsamiqSans': 'BalsamiqSans-Bold.ttf',
         'Neucha': 'Neucha.ttf', 'MarckScript': 'MarckScript-Regular.ttf', 'AmaticSC': 'AmaticSC-Bold.ttf', 'PTSerif': 'PTSerif-Bold.ttf'}
_TF = {}


def typeface(name='Nunito', weight=None):
    """weight: для переменных шрифтов (Nunito, Rubik, Comfortaa) — 300..900."""
    key = (name, weight)
    if key not in _TF:
        tf = skia.Typeface.MakeFromFile(os.path.join(_DIR, FONTS[name]))
        if weight is not None:
            try:
                tag = (ord('w') << 24) | (ord('g') << 16) | (ord('h') << 8) | ord('t')
                coords = skia.FontArguments.VariationPosition.Coordinates([skia.FontArguments.VariationPosition.Coordinate(tag, weight)])
                args = skia.FontArguments(); args.setVariationDesignPosition(skia.FontArguments.VariationPosition(coords))
                tf = tf.makeClone(args)
            except Exception:
                pass
        _TF[key] = tf
    return _TF[key]


def font(name='Nunito', size=48, weight=None):
    f = skia.Font(typeface(name, weight), size); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); return f


def wrap(txt, f, max_w):
    words, lines, cur = txt.split(), [], ''
    for w in words:
        test = (cur + ' ' + w).strip()
        if f.measureText(test) <= max_w or not cur: cur = test
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines


def subtitle(cv, txt, t, look='plate', font_name='Nunito', size=50, weight=800, color='#3a2a20', bg='#fff8ea',
             y=None, max_w=1500, fade=.25, dur=None, accent='#c9a24f', words=False):
    """Субтитр внизу кадра. t — секунд с момента появления строки (отрицательное — ещё нет).
    dur — сколько строка держится (для плавного ухода). words=True — слова проявляются по очереди за 70% dur."""
    if t < 0: return
    a = smooth(t / fade) if fade else 1.0
    if dur is not None: a *= 1 - smooth((t - dur + fade) / fade)
    if a <= 0: return
    f = font(font_name, size, weight); lines = wrap(txt, f, max_w)
    lh = size * 1.28; bh = lh * len(lines) + size * .7
    y = y if y is not None else H - 70 - bh
    bw = max(f.measureText(l) for l in lines) + size * 1.4
    x0 = (W - bw) / 2
    if look == 'plate':
        cv.drawPath(path_rrect(x0, y, x0 + bw, y + bh, size * .45), fill(bg, .9 * a, raw=True))
        cv.drawPath(path_rrect(x0 + 6, y + 6, x0 + bw - 6, y + bh - 6, size * .38), stroke(accent, 2.5, .6 * a, raw=True))
    elif look == 'scroll':
        _scroll(cv, x0, y, bw, bh, a, bg, accent)
    elif look == 'ribbon':
        cv.drawPath(path_poly([(x0 - 30, y), (x0 + bw + 30, y), (x0 + bw + 6, y + bh / 2), (x0 + bw + 30, y + bh), (x0 - 30, y + bh),
                               (x0 - 6, y + bh / 2)]), fill(bg, .92 * a, raw=True))
    n_words = sum(len(l.split()) for l in lines); shown = n_words
    if words and dur:
        shown = int(clamp01(t / (dur * .7)) * n_words) + 1
    k = 0
    for i, l in enumerate(lines):
        lw_ = f.measureText(l); xx = (W - lw_) / 2; yy = y + size * .35 + lh * (i + .78)
        if words and dur:
            ws = l.split(); vis = ' '.join(ws[:max(0, shown - k)]); k += len(ws); l = vis
            if not l: continue
        if look in ('shadow', 'outline', 'none'):
            if look == 'outline':
                cv.drawString(l, xx, yy, f, stroke(bg, size * .16, a, raw=True))
            else:
                cv.drawString(l, xx + 3, yy + 4, f, fill('#000000', .45 * a, raw=True))
        cv.drawString(l, xx, yy, f, fill(color, a, raw=True))


def _scroll(cv, x0, y, bw, bh, a, bg, accent):
    cv.drawPath(path_rrect(x0, y, x0 + bw, y + bh, 8), fill(bg, .95 * a, raw=True))
    for sx in (x0 - 18, x0 + bw - 2):
        cv.drawPath(path_rrect(sx, y - 12, sx + 20, y + bh + 12, 10), fill(shade(bg, .82), a, raw=True))
        cv.drawPath(path_rrect(sx, y - 12, sx + 20, y + bh + 12, 10), stroke(accent, 2, .7 * a, raw=True))


def title_card(cv, title, p, look='scroll', font_name='MarckScript', size=120, color='#5a3a24', bg='#fbf1dc',
               accent='#c9a24f', subtitle_txt=None, y=None):
    """Название мультфильма. p 0..1 по длительности заставки (появление с отскоком, уход в конце)."""
    a = smooth(p / .15) * (1 - smooth((p - .85) / .15)); k = ease_out_back(clamp01(p / .25))
    f = font(font_name, size, 700 if font_name in ('Nunito', 'Rubik', 'Comfortaa') else None)
    lines = wrap(title, f, 1500); lh = size * 1.15
    y = y if y is not None else H / 2 - lh * len(lines) / 2
    cv.save(); cv.translate(W / 2, H / 2); cv.scale(.85 + .15 * k, .85 + .15 * k); cv.translate(-W / 2, -H / 2)
    bw = max(f.measureText(l) for l in lines) + size * 1.2; bh = lh * len(lines) + size * .6
    x0 = (W - bw) / 2; by = y - size * .2
    if look == 'scroll': _scroll(cv, x0, by, bw, bh, a, bg, accent)
    elif look == 'plate': cv.drawPath(path_rrect(x0, by, x0 + bw, by + bh, size * .3), fill(bg, .92 * a, raw=True))
    for i, l in enumerate(lines):
        xx = (W - f.measureText(l)) / 2; yy = y + lh * (i + .82)
        if look in ('shadow', 'none'): cv.drawString(l, xx + 4, yy + 5, f, fill('#000000', .4 * a, raw=True))
        cv.drawString(l, xx, yy, f, fill(color, a, raw=True))
    if subtitle_txt:
        f2 = font('Nunito', size * .32, 700); tw = f2.measureText(subtitle_txt); xx = (W - tw) / 2; yy = by + bh + size * .5
        cv.drawPath(path_rrect(xx - size * .3, yy - size * .36, xx + tw + size * .3, yy + size * .14, size * .2), fill(bg, .85 * a, raw=True))
        cv.drawString(subtitle_txt, xx, yy, f2, fill(color, a * .9, raw=True))
    cv.restore()


def label(cv, txt, x, y, size=40, font_name='BalsamiqSans', color='#3a2a20', a=1.0, center=True):
    f = font(font_name, size)
    xx = x - f.measureText(txt) / 2 if center else x
    cv.drawString(txt, xx, y, f, fill(color, a, raw=True))


def check_cyrillic(name):
    f = font(name, 20); alpha = 'абвгдеёжзийклмнопрстуфхцчшщъыьэюяАБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ«»—…'
    return [ch for ch in alpha if f.unicharToGlyph(ord(ch)) == 0]
