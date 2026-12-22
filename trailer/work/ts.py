# -*- coding: utf-8 -*-
"""быстрый тест мира: python3 ts.py модуль масштаб t1 t2 … -> test/модуль.jpg (лист)"""
import sys, importlib, time; from tl.base import *
m = importlib.import_module('tl.' + sys.argv[1]); sc = float(sys.argv[2]); o = []
for t in map(float, sys.argv[3:]):
    a = time.time()
    if sys.argv[1] == 's3_clay' and sc < 1: im, d = m.render_(t, None, int(W * sc), int(H * sc)); im = m.finish(im, d)
    else: im = m.frame(t)
    im = (im * 255).astype(np.uint8) if im.dtype != np.uint8 else im; im = cv2.resize(im[..., :3], (int(W * sc), int(H * sc)), interpolation=cv2.INTER_AREA); o.append(im); print(t, round(time.time() - a, 2), flush=True)
c = 1 if len(o) == 1 else 2 if sc >= .45 else 3; 
while len(o) % c: o.append(o[-1] * 0)
cv2.imwrite(f'test/{sys.argv[1]}.jpg', np.vstack([np.hstack(o[i:i + c]) for i in range(0, len(o), c)])[..., ::-1], [1, 93])
