# -*- coding: utf-8 -*-
"""Финал: рассвет маслом, герои всех миров вместе, самолётик разворачивается в приглашение."""
from .oil import *
from .type import *
from .paper import Paper
from . import plane
# >>> Впишите сюда адрес канала, например '@имя' или 't.me/имя'. Пустая строка = на экране «ссылка в описании» <<<
ADDRESS = ''
T0 = 17.9                                   # абсолютное начало мира
def sticker(rgb, a, h, border=0, bc='#ffffff'):
    """вырезанная фигурка: обрезка, уменьшение до высоты h, бумажная кайма -> premul float RGBA"""
    ys = np.where((a > .05).any(1))[0]; xs = np.where((a > .05).any(0))[0]; y0, y1, x0, x1 = ys[0], ys[-1] + 1, xs[0], xs[-1] + 1; k = h; im = np.dstack([rgb * a[..., None], a])[y0:y1, x0:x1]; im = cv2.resize(im, (max(2, int((x1 - x0) * k)), max(2, int((y1 - y0) * k))), interpolation=cv2.INTER_AREA); p = border + 6; im = cv2.copyMakeBorder(im, p, p, p, p, cv2.BORDER_CONSTANT)
    if border: r = 2 * border + 1; m = cv2.dilate(im[..., 3], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))); m = np.clip(cv2.GaussianBlur(m, (0, 0), 1.1) * 1.6 - .3, 0, 1); bg = np.array([*hx(bc), 1.], F) * m[..., None]; im = im + bg * (1 - im[..., 3:])
    return im, (x0 * k - p, y0 * k - p, y1 * k + p)
def hero(i, t):
    """i — мир; -> (картинка premul, смещение по x от опорной точки, низ)"""
    q = math.floor(t * 15 + 1e-6) / 15.; hop = 26 * abs(math.sin(q * 6.4 + i))
    if i == 0:
        from .ink import Ink; from .s1_ink import boy
        I = Ink(int(q * 7.5)); m = np.zeros((H, W, 4), np.uint8); I.mc = surf(m).getCanvas(); I.layer(4, 0, 0); boy(I, 800, 960, .6 + .25 * math.sin(q * 6), .82 + .18 * math.sin(q * 6), q, 1.2, 1.); x = I.out(); a = m[..., 3].astype(F) / 255.; return sticker(x, a, .50, 9) + (800 * .50, 960 * .50 + 14 + hop)
    if i == 1:
        from .water import Water, wobble, develop; from .s2_water import granny
        A = Water(); A.M = np.zeros((H, W), F); granny(A, 800, 940, .5 + .16 * math.sin(q * 6), 0, q, (690 + 30 * math.sin(q * 10), 430), (900, 700 + 6 * math.sin(q * 6)), .85); return sticker(develop(wobble(A.D, 3.4, 22, int(q * 7.5) % 3)), np.clip(cv2.GaussianBlur(A.M, (0, 0), 1) * 1.3 - .15, 0, 1), .63, 9, '#fffaf0') + (800 * .63, 940 * .63 + 30 + hop * .25)
    if i == 2:
        from .s3_clay import solo
        x, a = solo(q, 620, 620); return sticker(x, a, .74) + (250 * .74, 560 * .74)
    if i == 3:
        from .s4_paper import _boy, cat
        P = Paper(); P.fr[:] = 0; cat(P, 1010, 940, .12, 0, q); _boy(P, 800, 920, 1, 0, q, 1., hop * 1.4, 1, .95, 8 * math.sin(q * 5)); x = P.fr.astype(F) / 255.; a = x[..., 3]; return sticker(x[..., :3] / np.maximum(a, 1e-3)[..., None], a, .72) + (870 * .72, 946 * .72)
    if i == 4:
        from .stitch import Stitch; from .s5_stitch import girl
        S = Stitch(np.zeros((H, W, 3), F)); S.fr[:] = 0; girl(S, 800, 900, q, 1.); x = S.fr.astype(F) / 255.; a = x[..., 3]; return sticker(x[..., :3] / np.maximum(a, 1e-3)[..., None], a, .92, 9, '#efe5d0') + (800 * .92, 905 * .92)
    from .chalk import Chalk; from .s6_chalk import kid, limb, SK, socks_cat
    C = Chalk(int(q * 7.5)); tb = (900, 780); kid(C, 760, 920, q, 1, (760 + 100, 790)); sh = (816, 750); up = (880 + 12 * math.sin(q * 12), 610); e, h = ik2(sh, up, 78, 76, -1); C.shape(limb(sh, e, h, 42, 36, 30), '#ffc95a', .9, 40, .4); C.shape(oval(*h, 17, 18), SK, 1., 0, .1, w=4)
    kitten(C, 1000, 918, q); a = np.clip(cv2.GaussianBlur(C.A[..., 3].astype(F) / 255., (0, 0), 3) * 6, 0, 1); a = np.clip(cv2.GaussianBlur(cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23))), (0, 0), 1.2) * 1.5 - .25, 0, 1); return sticker(C.out(.25), a, .82, 6, '#fbf6ea') + (862 * .82, 930 * .82)
def kitten(C, x, y, t):
    c = '#f3efe6'; hop = 14 * abs(math.sin(t * 7)); y -= hop; tl = 20 * math.sin(t * 7); C.shape(ribbon([(x + 44, y - 20), (x + 86, y - 44), (x + 84 + tl, y - 98)], 18, 13), '#c9c4bb', .92, 40, .3, w=4); C.shape(curve([(x - 56, y), (x - 52, y - 52), (x - 6, y - 80), (x + 40, y - 52), (x + 44, y)], k=.6), c, .95, 70, .3, w=4)
    from .s6_chalk import face_mouth
    m = xf(x - 8, y - 102, -8 + 5 * math.sin(t * 6)); q = lambda p: tr(p, m); [C.shape(q(curve([(sx * 38, -14), (sx * 42, -58), (sx * 8, -36)], k=.2)), c, .95, 60, .2, w=4) for sx in (-1, 1)]; C.shape(q(curve([(-46, 2), (-36, -30), (0, -40), (36, -30), (46, 2), (30, 28), (0, 36), (-30, 28)], k=.55)), c, .96, 10, .2, w=4); face_mouth(C, xf(*mp(m, 0, 12), 0), 18, .5); [C.line([mp(m, sx * 24, 12 + j * 6), mp(m, sx * 60, 6 + j * 13)], '#c9c4bb', 3, .9, False) for sx in (-1, 1) for j in (0, 1)]
SPOT = [(168, 1036, 0), (446, 1042, 1), (742, 1050, 2), (1090, 1050, 3), (1432, 1048, 4), (1700, 1050, 5)]
def put(x, im, X, Y, k=1., sq=1.):
    """x — кадр float; im premul; (X, Y) — левый верх"""
    h, w = im.shape[:2]; X, Y = int(round(X)), int(round(Y)); x0, y0, x1, y1 = max(0, X), max(0, Y), min(W, X + w), min(H, Y + h)
    if x1 <= x0 or y1 <= y0: return
    s = im[y0 - Y:y1 - Y, x0 - X:x1 - X]; x[y0:y1, x0:x1] = x[y0:y1, x0:x1] * (1 - s[..., 3:]) + s[..., :3]
CX, CY, SWD, SHT = 960, 300, 1260, 500
def sheet(u, t):
    """лист: u 0 — сложен стрелкой, .45 — крылья раскрыты, 1 — ровный лист"""
    P = Paper(); P.fr[:] = 0; w, h = SWD / 2, SHT / 2; al = lerp(.20, 1., sm(inv(0, .5, u))); cf = lerp(-1., 1., sm(inv(.42, 1., u))); yb = h; f0 = (0., -h); f1 = (-w, h - 26); sc = lerp(.72, 1., back(inv(.1, 1., u), 1.2)); rt = 1.1 * math.sin(t * 1.7) * ss(.9, 1, u); m = xf(CX, CY + 5 * math.sin(t * 2.1) * ss(.9, 1, u), rt, sc); hh = 26
    d = np.array([f1[0] - f0[0], f1[1] - f0[1]]); c = np.array([-w, -h]) - np.array(f0); ft = np.array(f0) + d * (c @ d) / (d @ d); cor = ft + (np.array([-w, -h]) - ft) * cf; pts = lambda q, s: [mp(m, p[0] * al * s, p[1]) for p in q]
    if u >= .995: P.piece(tr(rrect(-w, -h, w, h, 10), m), '#fff9ec', hh, m=(rt, CX, CY), edge=1.4)
    else:
        P.shadow(join([poly(pts([f0, f1, (-w, h), (0, h)], s)) for s in (1, -1)]), hh, .42)
        if cf > 0: P.shadow(join([poly(pts([f0, f1, tuple(cor)], s)) for s in (1, -1)]), hh, .3)
        for s in (1, -1):
            sd = lerp(.80 if s > 0 else 1.0, 1., sm(inv(0, .5, u))); P.n = 3; P.piece(poly(pts([f0, f1, (-w, h), (0, h)], s)), shadec('#fff9ec', sd), 0, m=(0, CX, CY)); P.n = 6; sh2 = lerp(.70, 1., abs(cf)) * sd; fl = poly(pts([f0, f1, tuple(cor)], s)); P.piece(fl, shadec('#fff9ec' if cf > 0 else '#fbf0dc', sh2), 5 if cf < 0 else 0, m=(0, CX, CY))
            if cf < 0: a, b = np.array(f0), np.array(f1); n = (cor - ft) / (np.linalg.norm(cor - ft) + 1e-6) * 74 * abs(cf); P.piece(poly(pts([tuple(a), tuple(b), tuple(b + n * .9)], s)), shadec(plane.CORAL, sh2), 0, m=(0, CX, CY))
    # сгибы и рамка
    k = ss(.82, 1., u)
    if k > 0:
        P.c.save(); P.c.clipPath(tr(rrect(-w + 4, -h + 4, w - 4, h - 4, 8), m), True)
        for s in (1, -1): P.c.drawPath(poly(pts([f0, f1], s), False), paint('#b08a6a', .20 * k, w=3)); P.c.drawPath(tr(poly(pts([f0, f1], s), False), xf(2, 2)), paint('#ffffff', .6 * k, w=2))
        P.c.drawPath(poly([mp(m, 0, -h), mp(m, 0, h)], False), paint('#b08a6a', .16 * k, w=3)); P.c.restore(); P.c.drawPath(tr(rrect(-w + 22, -h + 22, w - 22, h - 22, 8), m), paint(plane.CORAL, k, w=7)); P.c.drawPath(tr(rrect(-w + 34, -h + 34, w - 34, h - 34, 5), m), paint('#2467a8', .8 * k, w=2.5))
    return P, m
def words(P, m, T):
    """надписи на приглашении: крупно и ровно"""
    def row(tx, fn, sz, y, col, t0, dt, h=4, dx=0.):
        f = font(fn, sz); w = twidth(tx, f); n = len(tx)
        for i, (ch, p, gx, gw) in enumerate(glyphs(tx, f, -w / 2 + dx, y)):
            k = inv(t0 + i * dt, t0 + .22 + i * dt, T)
            if k <= 0: continue
            b = p.getBounds(); cx, cy = (b.fLeft + b.fRight) / 2, y; s = back(k, 2.); mm = skia.Matrix(); mm.preConcat(m); mm.preTranslate(cx, cy); mm.preScale(max(.01, s), max(.01, s)); mm.preTranslate(-cx, -cy); P.n = i; P.piece(tr(p, mm), col, h, m=(0, 0, 0), edge=.8, sh=.32)
    row('Ждём вас', 'NunitoBlack.ttf', 172, -58, plane.CORAL, 19.67, .020, 6); row('в нашем Телеграме', 'NunitoBlack.ttf', 108, 72, '#1f5f9f', 19.80, .018, 5); row('полезное для ваших детей', 'NunitoBlack.ttf', 62, 168, '#2f8a5a', 20.12, .02, 3)
def tag(P, T):
    """ярлык с адресом под листом"""
    k = back(inv(21.28, 21.58, T), 2.2)
    if k <= .01: return
    tx = ADDRESS or 'ссылка в описании'; f = font('NunitoBlack.ttf', 66); w = twidth(tx, f); br = 1 + .022 * math.sin((T - 21.5) * 5.2) * ss(21.6, 21.9, T); m = xf(CX, 612, -1.2, k * br); hw = w / 2 + (96 if not ADDRESS else 54); P.piece(tr(rrect(-hw, -52, hw, 52, 52), m), plane.CORAL, 14, m=(0, CX, 612), edge=1.4)
    for i, (ch, p, gx, gw) in enumerate(glyphs(tx, f, -w / 2 - (24 if not ADDRESS else 0), 22)): P.c.drawPath(tr(p, m), paint('#fffaf0'))
    if not ADDRESS: d = 7 * math.sin(T * 7); a = xf(w / 2 + 30, d); mm = mcp(m); mm.preConcat(a); P.c.drawPath(tr(curve([(-9, -30), (9, -30), (9, 2), (27, 2), (0, 34), (-27, 2), (-9, 2)], k=.02), mm), paint('#fffaf0'))
def scene(t, T=None):
    T = t + T0 if T is None else T; q = math.floor(t * 15 + 1e-6) / 15.; O = dawn(q); x = O.out(.75).copy()
    x = x * (1 - .10 * ss(1.2, 2., t))      # фон чуть отступает, чтобы читались герои и лист
    for n, (hx_, hy, i) in enumerate(SPOT):
        k = inv(.62 + .11 * n, .98 + .11 * n, t)
        if k <= 0: continue
        im, (ox, oy, ob), ax, ay = hero(i, q + n * .17); rise = (1 - back(k, 1.9)) * 470; X = hx_ + ox - ax; Y = hy + oy - ay + rise; h, w = im.shape[:2]
        sh = cv2.GaussianBlur(cv2.copyMakeBorder(im[..., 3], 30, 30, 30, 30, cv2.BORDER_CONSTANT), (0, 0), 9) * .42; put(x, np.dstack([np.zeros((h + 60, w + 60, 3), F) + np.array([.10, .07, .16], F) * sh[..., None], sh]), X - 30 + 9, Y - 30 + 14); put(x, im, X, Y)
    return x
def overlay(x, T):
    """лист и надписи поверх кадра"""
    u = inv(19.12, 19.72, T)
    if u <= 0: return x
    P, m = sheet(u, T - 19.72); words(P, m, T); tag(P, T); a = P.fr.astype(F) / 255.; k = ss(19.10, 19.22, T); return x * (1 - a[..., 3:] * k) + a[..., :3] * k
def frame(t, T=None): return np.clip(overlay(scene(t, T), t + T0 if T is None else T), 0, 1)
