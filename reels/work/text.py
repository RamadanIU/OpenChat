# -*- coding: utf-8 -*-
"""text — крупные слова из войлока: подложка, строчка, тень; появление с перелётом."""
from dolls import *
from sets import save_plate
def _font(size): f = skia.Font(skia.Typeface.MakeFromFile(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts/Rubik-860.ttf')), size); f.setSubpixel(True); return f
FT = {}
def font(size):
    if size not in FT: FT[size] = _font(size)
    return FT[size]
def tpath(s, size, track=.012):
    f = font(size); gl = f.textToGlyphs(s); ws = f.getWidths(gl); p = skia.Path(); x = 0
    for g_, w in zip(gl, ws):
        q = f.getPath(g_)
        if q is not None: p.addPath(q, x, 0)
        x += w + size * track
    return p, x - size * track
_SP = {}
def sprite(s, size=140, col='#fff3d9', back='#5b1f30', st=None):
    """-> (skia.Image, ширина слова, поле, базовая линия)"""
    k = (s, size, col, back, st)
    if k not in _SP:
        import hashlib; nm = 'txt5_' + hashlib.md5(repr(k).encode()).hexdigest()[:12]; p, w = tpath(s, size); pad = int(size * .34); hh = int(size * 1.12); fn = os.path.join(CD, nm + '.png')
        if not os.path.exists(fn):
            g = GB(int(w) + pad * 2, hh + pad * 2); M = T(pad, pad + size * .86); bw = size * .125
            sp = skia.Paint(AntiAlias=True); sp.setStyle(skia.Paint.kStrokeAndFill_Style); sp.setStrokeWidth(bw * 2); sp.setStrokeJoin(skia.Paint.kRound_Join); q = skia.Path(); sp.getFillPath(p, q); q = skia.Simplify(q) if hasattr(skia, 'Simplify') else q
            g.add(q, back, size * .10, M, mat(hair=.8, ta=.5, bk=2.6), ao=0); g.add(p, col, size * .10, M, mat(ts=.7, ta=.30, bk=1.6, hair=.35, sheen=.4), ao=.55, aos=size * .035, aod=(size * .018, size * .05))
            o = g.shade(DAY.cp(kc=(1.12, 1.04, .92), sky=(.46, .46, .50)), bbox=False)[0]; save_plate(nm, o)
        im = to_img(cv2.cvtColor(cv2.imread(fn, cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)); a = im.toarray(colorType=skia.kRGBA_8888_ColorType)[..., 3]; _SP[k] = (im, w, pad, pad + size * .86, to_img(np.dstack([np.zeros(a.shape + (3,), np.uint8), np.clip(blur(a.astype(F), size * .07) * .55, 0, 255).astype(np.uint8)])))
    return _SP[k]
def put_word(F_, s, cx, cy, size, t, col='#fff3d9', back='#5b1f30', rot=0., out=None, kind='pop', jit=0., amp=1.):
    """t — с момента появления; out — сколько секунд осталось до ухода"""
    if t < 0: return
    im, w, pad, bl, sh = sprite(s, size, col, back); k = back_(t / .26); a = 1.; r = rot; dx = dy = 0
    if kind == 'pop': k = lerp(.35, 1, k); r += (1 - out_(t / .4)) * -9
    elif kind == 'drop': k = 1; dy = -(1 - bounce(t / .34)) * 260
    elif kind == 'hold': k = 1
    elif kind == 'whisper': k = lerp(.8, 1, out_(t / .5)); a = ss(0, .18, t)
    k *= amp * (1 + .012 * math.sin(t * 3.1)); r += .7 * math.sin(t * 2.3) + jit * n1(t * 19, 3); dx += jit * 3 * n1(t * 23, 5)
    if out is not None and out < .12: k *= max(.01, out / .12)
    if k < .2: return
    c = F_.cv; c.save(); c.translate(cx + dx, cy + dy); c.rotate(r); c.scale(k, k); x0, y0 = -w / 2 - pad, -im.height() / 2; p = skia.Paint(); p.setAlphaf(clamp01(a)); c.drawImage(sh, x0 + size * .05, y0 + size * .13, CUB, p); c.drawImage(im, x0, y0, CUB, p); c.restore()
def back_(x, s=2.4): x = clamp01(x) - 1; return 1 + x * x * ((s + 1) * x + s)
def out_(x, p=3.): return 1 - (1 - clamp01(x)) ** p
def bounce(x):
    x = clamp01(x)
    if x < 1 / 2.75: return 7.5625 * x * x
    if x < 2 / 2.75: x -= 1.5 / 2.75; return 7.5625 * x * x + .75
    if x < 2.5 / 2.75: x -= 2.25 / 2.75; return 7.5625 * x * x + .9375
    x -= 2.625 / 2.75; return 7.5625 * x * x + .984375
def width(s, size): return tpath(s, size)[1]
_PB = {}
def badge(F_, d, cx, cy, t, col='#1f8a70', r=84):
    """круглая нашивка с цифрой"""
    if t < 0: return
    k = ('b', d, col, r)
    if k not in _PB:
        n = r * 2 + 60; g = GB(n, n); M = T(n / 2, n / 2); q = poly([((r + 6 * math.cos(i * math.pi)) * math.cos(i * math.pi / 16), (r + 6 * math.cos(i * math.pi)) * math.sin(i * math.pi / 16)) for i in range(32)]); g.add(curve([((r + (7 if i % 2 else -3)) * math.cos(i * math.pi / 14), (r + (7 if i % 2 else -3)) * math.sin(i * math.pi / 14)) for i in range(28)], True, .56), col, 20, M, FELT, ao=0); g.stitch(oval(0, 0, r * .80, r * .80), '#fff3d9', 6, (14, 9), M)
        p, w = tpath(d, r * 1.36); g.add(p, '#fff3d9', 13, mul(M, T(-w / 2, r * .48)), FELT2, ao=.55, aos=5, aod=(2, 6)); o = g.shade(DAY, bbox=False)[0]; a = o[..., 3].astype(F); _PB[k] = (to_img(o), to_img(np.dstack([np.zeros(a.shape + (3,), np.uint8), np.clip(blur(a, 8) * .55, 0, 255).astype(np.uint8)])))
    im, sh = _PB[k]; kk = back_(t / .28, 3.) if t < .28 else 1 + .02 * math.sin(t * 5); c = F_.cv; c.save(); c.translate(cx, cy); c.rotate((1 - out_(t / .45)) * -70 + 5 * math.sin(t * 2.7)); c.scale(max(kk, .01), max(kk, .01)); c.drawImage(sh, -im.width() / 2 + 5, -im.height() / 2 + 13, CUB); c.drawImage(im, -im.width() / 2, -im.height() / 2, CUB); c.restore()
if __name__ == '__main__':
    fr = Frame('#4f918c'); put_word(fr, 'КТО ВОРУЕТ', 505, 700, 132, 1); put_word(fr, 'НОСКИ?', 505, 860, 176, 1, '#ffcf4a'); badge(fr, '1', 200, 1100, 1); put_word(fr, 'БОСОЙ!', 600, 1100, 150, 1, '#fff3d9', '#1d5a55')
    g = GB(); grandpa(g, mul(T(540, 1700), S(.6))); pouf_feet(g, mul(T(540, 1740), S(.6)), dict(st=.6)); fr.put(g.shade(DAY)); cv2.imwrite('test/text.png', fr.finish()[..., ::-1])
