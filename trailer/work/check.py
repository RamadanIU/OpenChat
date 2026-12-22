# -*- coding: utf-8 -*-
"""Проверка готового MP4: цвет, статичность, вспышки"""
import cv2, numpy as np, subprocess, sys
p = sys.argv[1]; w, h = 480, 270
r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', p, '-vf', f'scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
a = np.frombuffer(r, np.uint8).reshape(-1, h, w).astype(np.float32); print('кадров', len(a)); m = a.mean((1, 2)); d = np.abs(np.diff(a, axis=0)).mean((1, 2))
print('средняя яркость мин/макс', m.min().round(1), m.max().round(1)); j = np.abs(np.diff(m)); k = np.argsort(-j)[:8]; print('скачки яркости за кадр:', [(round(i / 30, 2), round(float(j[i]), 1)) for i in sorted(k)])
# вспышка: яркость ушла и вернулась за <=0.33 с больше чем на 10%
fl = [round(i / 30, 2) for i in range(1, len(m) - 10) for q in range(2, 10) if min(abs(m[i] - m[i - 1]), abs(m[i:i + q].mean() - m[i + q])) > 20 and (m[i] - m[i - 1]) * (m[i + q] - m[i]) < 0]; print('вспышки:', sorted(set(fl)))
run = best = 0; at = 0
for i, v in enumerate(d):
    run = run + 1 if v < .25 else 0
    if run > best: best, at = run, i
print('самый длинный почти статичный участок, с:', round(best / 30, 2), 'около', round(at / 30, 2)); s = np.array([d[i:i + 30].mean() for i in range(0, len(d) - 29, 15)]); print('движение по полсекундам мин:', s.min().round(2), 'в', s.argmin() * .5, '| медиана', np.median(s).round(2))
