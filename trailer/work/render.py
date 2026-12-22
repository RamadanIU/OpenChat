# -*- coding: utf-8 -*-
"""python3 render.py            — весь трейлер кусками (готовые куски не пересчитываются)
python3 render.py f T1 T2 …  — тест-кадры test/tNN.NN.jpg
python3 render.py redo A B   — пересчитать куски, задевающие секунды A..B"""
import sys, os, subprocess, time, traceback, multiprocessing as mp
import numpy as np, cv2
cv2.setNumThreads(1); FPS = 30; CH = 24; WORKERS = 2
def chunk(i):
    import film
    out = f'scenes/c{i:03d}.mp4'
    if os.path.exists(out): return i, 0
    tmp = f'scenes/c{i:03d}.tmp.mp4'; t0 = time.time(); p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', '30', '-i', '-', '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-threads', '1', '-pix_fmt', 'yuv444p', tmp], stdin=subprocess.PIPE)      # куски без потерь, сжатие один раз в конце
    try:
        for f in range(i * CH, min(film.NF, (i + 1) * CH)): p.stdin.write(film.frame(f).tobytes())
        p.stdin.close()
        if p.wait(): raise RuntimeError('ffmpeg')
    except Exception: p.kill(); return i, traceback.format_exc()
    os.replace(tmp, out); return i, time.time() - t0
def run(only=None):
    import film
    os.makedirs('scenes', exist_ok=True); n = (film.NF + CH - 1) // CH; todo = [i for i in range(n) if not os.path.exists(f'scenes/c{i:03d}.mp4')]; t0 = time.time(); print('кусков', len(todo), flush=True); bad = 0
    with mp.get_context('spawn').Pool(WORKERS, maxtasksperchild=8) as P:
        for k, (i, r) in enumerate(P.imap_unordered(chunk, todo)):
            if isinstance(r, str): bad += 1; print('ОШИБКА', i, r, flush=True)
            else: print(f'{k + 1}/{len(todo)} c{i:03d} {r:.0f}s  всего {time.time() - t0:.0f}s', flush=True)
    print('ГОТОВО' if not bad else f'ошибок {bad}', flush=True)
if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'f':
        import film
        for T in a[1:]: t0 = time.time(); cv2.imwrite(f'test/t{float(T):05.2f}.jpg', film.frame(int(round(float(T) * FPS)))[..., ::-1], [1, 93]); print(T, round(time.time() - t0, 1), flush=True)
    elif a and a[0] == 'redo':
        for i in range(int(float(a[1]) * FPS) // CH, int(float(a[2]) * FPS - .01) // CH + 1):
            if os.path.exists(f'scenes/c{i:03d}.mp4'): os.remove(f'scenes/c{i:03d}.mp4')
        run()
    else: run()
