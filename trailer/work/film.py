# -*- coding: utf-8 -*-
"""Трейлер канала: шесть миров, один самолётик. frame(номер кадра) -> uint8 1080×1920×3"""
import functools, math, importlib, numpy as np
from tl.base import *
from tl import plane, air, trans
import keys
plane.setkeys(keys.K); FPS = 30; TOTAL = 24.0; NF = 720
#         модуль, техника самолётика, начало мира
WORLD = [('s1_ink', 'ink', 0.), ('s2_water', 'water', 2.05), ('s3_clay', 'clay', 5.6), ('s4_paper', 'paper', 8.0), ('s5_stitch', 'stitch', 11.15), ('s6_chalk', 'chalk', 14.95), ('s7_final', 'oil', 17.9)]
#        начало, конец, функция
TRN = [(2.05, 2.72, 'wet'), (5.60, 6.18, 'peel'), (8.00, 8.70, 'cut'), (11.15, 11.80, 'hoop'), (14.95, 15.60, 'unravel'), (17.90, 18.62, 'dust')]
@functools.lru_cache(3)
def world(i, k):
    """кадр мира i; k — номер кадра на «пленке» мира. Рисованные миры живут на 15 к/с, камера и самолётик — на 30"""
    m = importlib.import_module('tl.' + WORLD[i][0]); im = m.frame(k / FPS - WORLD[i][2], k / FPS); im = im.astype(F); im.setflags(write=False); return im
HOLD = {0: 2, 1: 2, 2: 2, 3: 1, 4: 2, 5: 2, 6: 2}     # раз во сколько кадров перерисовывается мир
def W_(i, f):
    s = round(WORLD[i][2] * FPS); h = HOLD[i]; return world(i, s + (f - s) // h * h)
def frame(f):
    T = f / FPS; i = max(k for k in range(7) if WORLD[k][2] <= T + 1e-6); q = f // 4; sty, sty2, fr = WORLD[i][1], None, 0.; im = W_(i, f)
    if i and T < TRN[i - 1][1]:
        a, b, fn = TRN[i - 1]; u = clamp01((T - a) / (b - a)); A = W_(i - 1, f); fn_ = getattr(trans, fn); im = fn_(A, im, u, T, trans.pxy(TRN[3][0])) if fn == 'hoop' else fn_(A, im, u, T); sty, sty2, fr = WORLD[i - 1][1], WORLD[i][1], ss(.12, .80, u)
    k = 1 - ss(19.12, 19.22, T)
    if k > 0: im = air.over(im, T, sty, q, k, sty2, fr)
    if i == 6: im = importlib.import_module('tl.s7_final').overlay(im, T)
    return dither(np.clip(im, 0, 1), f, .8)
