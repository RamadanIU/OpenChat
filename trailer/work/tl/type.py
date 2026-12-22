# -*- coding: utf-8 -*-
"""tl.type — шрифты и пути букв"""
from .base import *
import os
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts'); _tf = {}
def font(name, size, wght=None):
    k = (name, wght)
    if k not in _tf:
        tf = skia.Typeface.MakeFromFile(os.path.join(FD, name))
        if tf is None: raise RuntimeError('шрифт ' + name)
        if wght:
            tag = (ord('w') << 24) | (ord('g') << 16) | (ord('h') << 8) | ord('t'); VP = skia.FontArguments.VariationPosition; a = skia.FontArguments(); a.setVariationDesignPosition(VP(VP.Coordinates([VP.Coordinate(tag, wght)]))); tf = tf.makeClone(a)
        _tf[k] = tf
    f = skia.Font(_tf[k], size); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); return f
def glyphs(txt, f, x=0., y=0., track=0.):
    """[(буква, путь, x, ширина)] — контуры в координатах строки"""
    o = []; ids = f.textToGlyphs(txt); wd = f.getWidths(ids)
    for c, g, w in zip(txt, ids, wd):
        p = f.getPath(g)
        if p is not None and not p.isEmpty(): m = skia.Matrix(); m.setTranslate(x, y); p = skia.Simplify(p) or p; p.transform(m); o.append((c, p, x, w))
        x += w + track
    return o
def twidth(txt, f, track=0.): return sum(f.getWidths(f.textToGlyphs(txt))) + track * (len(txt) - 1)
