# -*- coding: utf-8 -*-
"""python3 render.py all [n]      — все кадры в chunks/cNN.mp4, n процессов
python3 render.py redo A B [n] — перерисовать куски, задевающие секунды A..B
python3 render.py join         — склейка кусков в video.mp4"""
import sys, os, subprocess, time, multiprocessing as mp
CH = 30
def chunk(i):
    import shots, numpy as np
    out = f'chunks/c{i:02d}.mkv'
    if os.path.exists(out): return i, 0
    NF = round(shots.TOT * 30); a, b = i * CH, min(NF, (i + 1) * CH); tmp = f'chunks/c{i:02d}.tmp.mkv'; t0 = time.time()
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-qp', '8', '-pix_fmt', 'yuv444p', '-threads', '1', tmp], stdin=subprocess.PIPE)
    for f in range(a, b): p.stdin.write(np.ascontiguousarray(shots.frame_mb(f)).tobytes())
    p.stdin.close(); assert p.wait() == 0; os.replace(tmp, out); return i, time.time() - t0
if __name__ == '__main__':
    import json; TOT = json.load(open('timeline.json'))['total']; NF = round(TOT * 30); n = (NF + CH - 1) // CH; cmd = sys.argv[1]
    if cmd == 'redo': a, b = float(sys.argv[2]), float(sys.argv[3]); [os.remove(f'chunks/c{i:02d}.mkv') for i in range(int(a * 30) // CH, min(n - 1, int(b * 30) // CH) + 1) if os.path.exists(f'chunks/c{i:02d}.mkv')]
    np_ = int(sys.argv[2]) if cmd == 'all' and len(sys.argv) > 2 else int(sys.argv[4]) if cmd == 'redo' and len(sys.argv) > 4 else 2
    if cmd != 'join':
        with mp.get_context('spawn').Pool(np_, maxtasksperchild=6) as P:
            for i, d in P.imap_unordered(chunk, range(n)):
                if d: print(i, round(d, 1), flush=True)
    open('list.txt', 'w').write(''.join(f"file 'chunks/c{i:02d}.mkv'\n" for i in range(n))); print('готово')
