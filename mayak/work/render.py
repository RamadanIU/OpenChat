# -*- coding: utf-8 -*-
"""Рендер фильма: кадры по сквозной сетке 30 к/с, куски по ~8 с, переходы, субтитры.
python3 render.py            — весь фильм (докачка готовых кусков)
python3 render.py f T1 T2 …  — тест-кадры по глобальному времени в test/tNNN.jpg
python3 render.py redo A B   — удалить куски, задевающие секунды A..B, и дорендерить"""
import sys, os, json, subprocess, time, traceback
import numpy as np, cv2
cv2.setNumThreads(1)
FPS = 30; TL = json.load(open('timeline.json')); TOTAL = TL['total']; NF = round(TOTAL * FPS); CH = 240
SCN = [dict(t0=0., dur=TL['title'], ph=[])] + TL['sc']; ST = [s['t0'] for s in SCN]
TR = {0: ('fly', 1.3), 22: ('fly', 1.15), 7: ('fly', 1.15), 11: ('fly', 1.15), 13: ('dark', .9), 18: ('beam', 1.0), 19: ('beam', 1.0), 21: ('fly', 1.15)}      # индекс уходящей сцены (0 — заставка)
SUBS = None
def frame(f):
    global SUBS
    import film
    from lum.fx import subtitle, split_subs
    from lum.base import surf
    if SUBS is None: SUBS = [split_subs(s['ph']) if s['ph'] else [] for s in SCN]
    T = (f + .001) / FPS; k = max(i for i in range(len(ST)) if ST[i] <= T); t = T - ST[k]; im = film.SCENES[k](t)
    if k + 1 < len(ST):
        kind, d = TR.get(k, ('mix', .8)); left = ST[k + 1] - T
        if left < d:
            from stage import trans
            im = trans(kind, im, film.SCENES[k + 1](-left), 1 - left / d)
    im = np.ascontiguousarray(im[..., :3])
    if any(p['a'] - .15 <= t < p['b'] + .28 for p in SUBS[k]):
        b = np.dstack([im[930:1060], np.full((130, 1920), 255, np.uint8)]); b = np.ascontiguousarray(b); s = surf(b); c = s.getCanvas(); c.translate(0, -930); subtitle(c, SUBS[k], t); im[930:1060] = b[..., :3]
    return im
def chunk(i):
    out = f'scenes/c{i:03d}.mp4'
    if os.path.exists(out): return i, 0
    a, b = i * CH, min(NF, (i + 1) * CH); tmp = f'scenes/c{i:03d}.tmp.mp4'; t0 = time.time()
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', '30', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-threads', '1', '-preset', 'medium', '-crf', os.environ.get('CRF', '20'), '-g', '30', '-keyint_min', '30', '-sc_threshold', '0', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-r', '30', tmp], stdin=subprocess.PIPE)
    try:
        for f in range(a, b): p.stdin.write(frame(f).tobytes())
        p.stdin.close()
        if p.wait(): raise RuntimeError('ffmpeg')
    except Exception:
        p.kill(); return i, traceback.format_exc()
    os.replace(tmp, out); return i, time.time() - t0
def nchunks(): return (NF + CH - 1) // CH
def run():
    import multiprocessing as mp
    os.makedirs('scenes', exist_ok=True); todo = [i for i in range(nchunks()) if not os.path.exists(f'scenes/c{i:03d}.mp4')]; t0 = time.time(); print('кусков', len(todo), flush=True); bad = 0
    with mp.get_context('spawn').Pool(4, maxtasksperchild=5) as P:
        for n, (i, r) in enumerate(P.imap_unordered(chunk, todo)):
            if isinstance(r, str): bad += 1; print('ОШИБКА', i, r, flush=True)
            else: print(f'{n + 1}/{len(todo)} c{i:03d} {r:.0f}s  всего {time.time() - t0:.0f}s', flush=True)
    print('ГОТОВО' if not bad else f'ошибок {bad}', flush=True)
if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'f':
        for T in a[1:]: cv2.imwrite(f'test/t{float(T):07.2f}.jpg', frame(int(round(float(T) * FPS)))[..., ::-1], [1, 92])
    elif a and a[0] == 'redo':
        for i in range(int(float(a[1]) * FPS) // CH, int(float(a[2]) * FPS) // CH + 1):
            if os.path.exists(f'scenes/c{i:03d}.mp4'): os.remove(f'scenes/c{i:03d}.mp4')
        run()
    else: run()
