# -*- coding: utf-8 -*-
"""motionkit.render: кадры → MP4 через ffmpeg, тест-кадры, контактный лист, фактура, склейка.

    from motionkit.render import render_clip, still, contact_sheet, make_texture, concat, mux
    def frame(cv, t): ...                   # рисует кадр в момент t (сек)
    render_clip('scenes/s03.mp4', frame, duration=6.4, fps=30)            # одна сцена
    render_clip('scenes/s03.mp4', frame, 6.4, texture='work/texture.png')  # с фактурой (в ffmpeg)
    still('test/s03_2.0.png', frame, 2.0); contact_sheet(glob('test/*.png'), 'test/sheet.jpg')

Параллельно по сценам: multiprocessing.Pool(2).starmap(render_scene_job, jobs)  (2 ядра).
Важно: для фактуры используется формат gbrp (rgb24 даёт зелёное видео).
"""
import os
import subprocess
import skia
from .core import W as _W, H as _H


def _surface(w, h):
    return skia.Surface(w, h)


def frame_image(frame_fn, t, w=_W, h=_H, scale=1.0):
    """Нарисовать кадр и вернуть skia.Image (для переходов между сценами)."""
    s = _surface(int(w * scale), int(h * scale)); c = s.getCanvas(); c.clear(skia.Color(0, 0, 0, 255))
    if scale != 1.0: c.scale(scale, scale)
    frame_fn(c, t)
    return s.makeImageSnapshot()


def still(path, frame_fn, t, w=_W, h=_H, scale=1.0):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    frame_image(frame_fn, t, w, h, scale).save(path)
    return path


def render_clip(path, frame_fn, duration, fps=30, w=_W, h=_H, out_w=None, out_h=None, texture=None, grain=0,
                crf=22, preset='veryfast', log=None):
    """Отрисовать клип. Холст всегда 1920×1080 (координаты библиотеки), out_w/out_h — итоговое разрешение
    (например 1280×720 для длинных историй: рисуется сразу в меньшем размере)."""
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    ow, oh = out_w or w, out_h or h; sc = ow / w
    n = int(round(duration * fps))
    tmp = path + '.tmp.mp4'
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', '%dx%d' % (ow, oh), '-r', str(fps), '-i', '-']
    if texture:
        cmd += ['-framerate', str(fps), '-loop', '1', '-i', texture, '-filter_complex',
                '[0:v]format=gbrp[a];[1:v]scale=%d:%d,format=gbrp[b];[a][b]blend=all_mode=multiply:shortest=1%s,format=yuv420p'
                % (ow, oh, (',noise=alls=%d:allf=t' % grain) if grain else '')]
    elif grain:
        cmd += ['-vf', 'noise=alls=%d:allf=t,format=yuv420p' % grain]
    cmd += ['-c:v', 'libx264', '-preset', preset, '-crf', str(crf), '-g', str(fps), '-keyint_min', str(fps), '-sc_threshold', '0',
            '-pix_fmt', 'yuv420p', '-r', str(fps), tmp]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    surf = _surface(ow, oh)
    for f in range(n):
        c = surf.getCanvas(); c.clear(skia.Color(0, 0, 0, 255)); c.save()
        if sc != 1.0: c.scale(sc, sc)
        frame_fn(c, f / fps); c.restore()
        pr.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType).tobytes())
        if log and f % (fps * 2) == 0: print('%s %d/%d' % (os.path.basename(path), f, n), file=log, flush=True)
    pr.stdin.close(); pr.wait()
    if pr.returncode != 0: raise RuntimeError('ffmpeg failed for ' + path)
    os.replace(tmp, path)
    return path


def contact_sheet(paths, out, cols=4, thumb_w=480):
    from PIL import Image, ImageDraw
    ims = [Image.open(p).convert('RGB') for p in paths]
    if not ims: return None
    th = int(thumb_w * ims[0].height / ims[0].width); rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * thumb_w, rows * (th + 22)), 'white'); d = ImageDraw.Draw(sheet)
    for i, (p, im) in enumerate(zip(paths, ims)):
        x, y = (i % cols) * thumb_w, (i // cols) * (th + 22)
        sheet.paste(im.resize((thumb_w, th)), (x, y)); d.text((x + 4, y + th + 4), os.path.basename(p), fill='black')
    sheet.save(out, quality=88); return out


def make_texture(path, kind='paper', w=_W, h=_H, strength=1.0, seed=1):
    """Фактура-множитель (0.6–1.0) для ffmpeg: paper | canvas | grain | watercolor."""
    import numpy as np
    rng = np.random.default_rng(seed)
    def blur_noise(scale):
        sw, sh = max(2, w // scale), max(2, h // scale)
        from PIL import Image
        n = (rng.random((sh, sw)) * 255).astype('uint8')
        return np.asarray(Image.fromarray(n).resize((w, h), Image.BICUBIC)).astype('float32') / 255
    if kind == 'paper':
        v = .55 * blur_noise(3) + .3 * blur_noise(40) + .15 * blur_noise(200); v = 1 - (1 - v) * .18 * strength
    elif kind == 'canvas':
        yy, xx = np.mgrid[0:h, 0:w]; weave = (np.sin(xx * 1.3) * np.sin(yy * 1.3) + 1) / 2
        v = 1 - (.08 * weave + .06 * blur_noise(2)) * strength
    elif kind == 'watercolor':
        v = .5 * blur_noise(60) + .5 * blur_noise(15); v = 1 - (1 - v) * .28 * strength
    else:
        v = 1 - blur_noise(1) * .12 * strength
    v = np.clip(v, .6, 1.0)
    from PIL import Image
    arr = (np.stack([v, v * .995, v * .985], -1) * 255).astype('uint8')
    Image.fromarray(arr).save(path); return path


def concat(paths, out):
    lst = out + '.list.txt'
    with open(lst, 'w') as f:
        for p in paths: f.write("file '%s'\n" % os.path.abspath(p))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', out], check=True)
    os.remove(lst); return out


def mux(video, audio, out):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', video, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    return out


def grab_frames(video, times, out_dir):
    """Вытащить кадры из готового MP4 для проверки."""
    os.makedirs(out_dir, exist_ok=True); res = []
    for t in times:
        p = os.path.join(out_dir, 'f_%07.2f.png' % t)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(t), '-i', video, '-frames:v', '1', p], check=True); res.append(p)
    return res
