# контактный лист: python3 sheet.py out.jpg s00:1,5,9 s01:2,4 ...
import sys, time, traceback
from multiprocessing import Pool
def go(a):
    n, t = a; t0 = time.time()
    try:
        import film; import cv2; o = getattr(film, n)(t); return n, t, cv2.resize(o, (640, 360), interpolation=cv2.INTER_AREA), round(time.time() - t0, 2), None
    except Exception: return n, t, None, 0, traceback.format_exc()[-900:]
if __name__ == '__main__':
    from PIL import Image, ImageDraw
    J = [(s.split(':')[0], float(x)) for s in sys.argv[2:] for x in s.split(':')[1].split(',')]
    with Pool(4) as p: R = p.map(go, J, max(1, len(J) // 16))
    nc = 3; S = Image.new('RGB', (640 * nc, 360 * ((len(R) + nc - 1) // nc))); d = ImageDraw.Draw(S); seen = set()
    for i, (n, t, m, dt, e) in enumerate(R):
        x, y = i % nc * 640, i // nc * 360
        if e: 
            if (n, e[-80:]) not in seen: print(n, t, e); seen.add((n, e[-80:]))
            continue
        S.paste(Image.fromarray(m), (x, y)); d.text((x + 6, y + 4), '%s %.1f (%.2fs)' % (n, t, dt), fill=(255, 255, 255))
    S.save(sys.argv[1], quality=88)
