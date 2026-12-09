import sys, os, math, subprocess, json, skia, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film
from draw import W, H, ease, set_tint
RW, RH = 1280, 720; S = RW / W; FPS = film.FPS; TR = film.TR
TLS = film.TL['scenes']; TITLE = film.TL['title']
def entry(k): return TITLE if k < 0 else TLS[k]

def frame(c, k, tg):
    e = entry(k); t = tg - e['t_start']
    c.clear(skia.ColorWHITE)
    tr0 = e.get('t_trans0')
    if tr0 is None or tg < tr0 or k + 1 >= len(TLS):
        c.save(); c.scale(S, S); film.draw_scene(c, k, t); c.restore(); return
    p = min(1.0, (tg - tr0) / TR); n = entry(k + 1); tn = tg - n['t_start']
    kind = 'fade' if k < 0 else film.TRANS.get(k, 'shutter')
    if kind == 'shutter':
        c.save(); c.scale(S, S)
        if p < 0.5: film.draw_scene(c, k, t)
        else: film.draw_scene(c, k + 1, tn)
        film.shutters_overlay(c, p); c.restore()
    elif kind == 'push':
        e_ = ease(p)
        c.save(); c.translate(-RW * e_, 0); c.scale(S, S); film.draw_scene(c, k, t); c.restore()
        c.save(); c.translate(RW * (1 - e_), 0); c.scale(S, S); film.draw_scene(c, k + 1, tn); c.restore()
    else:
        c.save(); c.scale(S, S); film.draw_scene(c, k, t); c.restore()
        c.saveLayerAlpha(skia.Rect(0, 0, RW, RH), int(255 * ease(p)))
        c.clear(skia.ColorWHITE); c.save(); c.scale(S, S); film.draw_scene(c, k + 1, tn); c.restore(); c.restore()

def make_texture(path='texture.png'):
    rng = np.random.default_rng(3)
    low = rng.random((RH // 24 + 2, RW // 24 + 2)).astype(np.float32)
    from PIL import Image
    low = np.array(Image.fromarray((low * 255).astype(np.uint8)).resize((RW, RH), Image.BICUBIC)).astype(np.float32) / 255
    fine = rng.random((RH, RW)).astype(np.float32)
    fib = np.array(Image.fromarray((rng.random((RH // 2, RW // 2)) * 255).astype(np.uint8)).resize((RW, RH), Image.BILINEAR)).astype(np.float32) / 255
    v = 0.955 + 0.03 * low + 0.012 * fine + 0.008 * fib
    v = np.clip(v, 0.9, 1.0)
    Image.fromarray((np.stack([v, v, v * 0.995], -1) * 255).astype(np.uint8)).save(path)

def render_scene(k, out_dir='scenes'):
    e = entry(k); f0 = round(e['t_start'] * FPS); f1 = round(e['t_end'] * FPS)
    name = os.path.join(out_dir, 'a_title.mp4' if k < 0 else 's%02d.mp4' % k)
    if os.path.exists(name): return name
    tmp = name + '.tmp.mp4'
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', '%dx%d' % (RW, RH), '-r', str(FPS), '-i', '-',
           '-framerate', str(FPS), '-loop', '1', '-i', 'texture.png',
           '-filter_complex', '[0:v]format=gbrp[a];[1:v]format=gbrp[b];[a][b]blend=all_mode=multiply:shortest=1,noise=alls=3:allf=t,format=yuv420p',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-g', '30', '-keyint_min', '30', '-sc_threshold', '0', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    surf = skia.Surface(RW, RH); c = surf.getCanvas()
    for f in range(f0, f1):
        frame(c, k, f / FPS)
        pr.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType).tobytes())
    pr.stdin.close(); pr.wait()
    if pr.returncode != 0: raise SystemExit('ffmpeg fail %s' % name)
    os.replace(tmp, name); print('done', name, f1 - f0, flush=True); return name

def still(k, tl, path):
    e = entry(k); surf = skia.Surface(RW, RH); c = surf.getCanvas(); frame(c, k, e['t_start'] + tl); surf.makeImageSnapshot().save(path)

if __name__ == '__main__':
    if sys.argv[1] == 'all':
        os.makedirs('scenes', exist_ok=True)
        if not os.path.exists('texture.png'): make_texture()
        from multiprocessing import Pool
        ks = [-1] + list(range(len(TLS)))
        # длинные сцены первыми
        ks.sort(key=lambda k: -(entry(k)['t_end'] - entry(k)['t_start']))
        with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 4) as p: p.map(render_scene, ks)
    elif sys.argv[1] == 'one':
        os.makedirs('scenes', exist_ok=True)
        if not os.path.exists('texture.png'): make_texture()
        render_scene(int(sys.argv[2]))
