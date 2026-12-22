# -*- coding: utf-8 -*-
"""Мир 3. Пластилин: «последним пирожком делятся»."""
from .clay import *
from . import plane
SKIN, SKIN2 = '#efb083', '#e9a676'
def arm(s, a, b, col, skin, r=.105, l=.36, bend=(0, -1, .3), hand=.125):
    a, b = np.array(a, float), np.array(b, float); d = b - a; L_ = np.linalg.norm(d); L2 = min(L_, 2 * l * .995); b = a + d / (L_ + 1e-9) * L2; m = (a + b) / 2; h = math.sqrt(max(0, l * l - (L2 / 2) ** 2)); q = np.array(bend, float); q -= d * (q @ d) / (d @ d + 1e-9); q /= np.linalg.norm(q) + 1e-9; e = m + q * h
    s.grp(.05); s.cap(a, e, r * 1.12, col, r); s.cap(e, b, r, col, r * .92); s.grp(.03); s.sph(b + (b - e) / (np.linalg.norm(b - e) + 1e-9) * .06, hand, skin); return b
def mouth(s, c, R_, k, w=.165, col='#7d2620', yaw=0.):
    """k 0 — улыбка-жгутик, 1 — открытый смеющийся рот; c — центр головы, R_ — радиус"""
    if k < .25:
        p = []
        for i in range(7): u = i / 6 * 2 - 1; x = u * w; y = -.185 + .085 * u * u; z = math.sqrt(max(.01, R_ * R_ - x * x - y * y)) + .004; p.append((c[0] + x, c[1] + y, c[2] + z))
        s.grp(.01); s.chain(p, .023, col, bump=0)
def pie_half(s, side, open_):
    s.push((0, 0, 0), None, 1.22); _pie(s, side, open_); s.pop()
def _pie(s, side, open_):
    """половинка пирожка: начинка на разломе"""
    s.grp(.03); s.ell((side * .16, 0, 0), (.21, .125, .14), '#dd9a45', rough=.4, spec=1.3); s.ell((side * .20, .03, .03), (.15, .11, .115), '#e8ad58', rough=.4)
    if open_ > .02: s.grp(.02); s.ell((side * .015, 0, 0), (.045, .10, .115), '#7b3f8c'); s.sph((-side * .01, .03, .05), .035, '#5d2b72'); s.sph((-side * .01, -.035, -.02), .035, '#8d4aa0')
def kid(s, q, bb, x, girl, c1, c2, lean, tilt, nod, hands, mk, by=.66, stand=False):
    s.push((x, by + bb, 0), rot(rz=lean)); s.grp(.10)
    if girl: s.ell((0, .22, .02), (.36, .42, .32), c1); s.ell((0, -.05, .16), (.42, .28, .38), c1); s.pop(); s.push((x, 0, 0)); s.cap((-.15, .60, .40), (-.16, .26, .47), .19, c1, .235); s.cap((.15, .60, .40), (.16, .26, .47), .19, c1, .235); s.grp(.03); [s.ell((sx * .16, .06, .58), (.10, .075, .16), '#8a4b2f') for sx in (-1, 1)]; s.pop(); s.push((x, by + bb, 0), rot(rz=lean))
    else:
        s.ell((0, .20, .02), (.35, .41, .31), c1); s.pop(); s.push((x, 0, 0)); sw = .05 * math.sin(q * 6)
        for sx in (-1, 1) if stand else (): s.grp(.06); s.cap((sx * .15, .62, .04), (sx * .17, .16, .05), .145, c2, .13); s.grp(.03); s.ell((sx * .18, .06, .13), (.115, .085, .19), '#5b3a8c')
        for sx in () if stand else (-1, 1): s.grp(.06); s.cap((sx * .15, .70, .12), (sx * .17, .66, .46), .145, c2, .135); s.cap((sx * .17, .66, .46), (sx * .17, .26, .50 + sw * sx), .13, c2, .12); s.grp(.03); s.ell((sx * .17, .15, .58 + sw * sx), (.11, .09, .17), '#5b3a8c')
        s.pop(); s.push((x, by + bb, 0), rot(rz=lean)); s.grp(.02); s.cap((0, .56, .24), (0, .2, .345), .02, '#ffe9b8'); 
    s.push((0, .93, .03), rot(rx=nod, rz=tilt * .5, ry=tilt)); s.grp(.05); s.ell((0, 0, 0), (.46, .44, .43), SKIN if not girl else SKIN2)
    if mk > .25: s.ell((0, -.17, .43), (.15, .035 + .085 * mk, .16), '#6d1f1c', carve=True, k=.02, bump=0)
    if not girl: [s.ell((sx * .46, -.03, 0), (.07, .11, .09), SKIN) for sx in (-1, 1)]
    if mk > .25: s.grp(.02); s.ell((0, -.17 - .06 * mk, .345), (.085, .03 + .02 * mk, .06), '#e2685f', bump=0)
    mouth(s, (0, 0, 0), .435, mk)
    if girl:
        s.grp(.07); s.ell((0, .03, -.05), (.535, .53, .50), c2); s.ell((0, -.36, -.02), (.40, .24, .36), c2); s.ell((0, -.04, .46), (.385, .395, .38), c2, carve=True, k=.05); s.pop(); s.grp(.08); s.ell((0, .46, .10), (.41, .20, .335), c2); s.ell((.10, .34, .31), (.13, .15, .06), c2, rot(rz=12))
    else:
        s.grp(.06); s.ell((0, .10, -.09), (.48, .42, .42), '#5a3420'); s.ell((0, -.13, .30), (.40, .37, .30), '#5a3420', carve=True, k=.03)
        s.grp(.02); s.cap((0, .30, -.05), (0, .345, -.05), .315, '#ef5b34', .27); s.cap((0, .27, -.05), (0, .35, -.05), .345, '#ef5b34', .335) if False else None; s.tor((0, .315, -.05), .335, .04, '#ffd23f', rot(rx=90)); [s.cap((math.cos(a) * .27, .47, -.05 + math.sin(a) * .27), (math.cos(a) * .13, .575, -.05 + math.sin(a) * .13), .022, '#ffe9b8') for a in [k * math.pi / 4 for k in range(8)]]; s.pop()
    s.pop()
    for i, (sx, h) in enumerate(zip((-1, 1), hands)): arm(s, (x + sx * .30, by + .42 + bb, .06), h, c1, SKIN, bend=(sx * .7, -.75, .1))
def duck(s, D, ry, q, op, up, gulp, fl):
    s.push(D, rot(ry=ry)); s.grp(.14); s.ell((0, .33, 0), (.36, .31, .42), '#fff6e6'); s.ell((0, .44, -.40), (.12, .10, .18), '#fff6e6', rot(rx=35)); s.cap((0, .50, .22), (0, .84, .27), .135, '#fff6e6', .125)
    if 0 < gulp < 1: gy = lerp(.95, .45, sm(gulp)); s.sph((0, gy, .30), .175 * math.sin(math.pi * clamp01(gulp * 1.02)) ** .5 + .02, '#fff6e6')
    [(s.grp(.05), s.ell((sx * (.37 + .002 * fl), .38 + .003 * fl, -.02), (.09, .19, .28), '#ffe7c2', rot(rz=sx * (12 + fl)))) for sx in (-1, 1)]
    s.push((0, 1.0, .28), rot(rx=up)); s.grp(.05); s.sph((0, 0, 0), .225, '#fff6e6'); s.grp(.03); s.ell((0, .015 + .03 * op, .26), (.13, .035, .17), '#ff8a1f', rot(rx=-32 * op)); s.ell((0, -.045 - .05 * op, .235), (.11, .028, .145), '#f47414', rot(rx=34 * op)); s.grp(.03); [s.cap((dx, .20, -.02), (dx * 2.4, .33, -.08), .03, '#fff6e6', .018) for dx in (-.03, .03)]; s.pop(); s.pop()
def scene(t, T=None):
    """t — местное время, 0 = начало мира"""
    s = Clay(); q = math.floor(t * 15 + 1e-6) / 15.
    # ---- земля, небо, холмы
    s.grp(.35); s.wall((0, 1, 0), 0, '#7fc043'); s.ell((-4.6, -.55, -2.6), (3.6, 1.7, 1.9), '#6bb23c'); s.ell((4.9, -.7, -3.2), (3.9, 2.1, 1.9), '#5aa53a')
    s.grp(.3).ell((.4, -1.2, -5.2), (6.4, 2.75, 1.4), '#4b9a48'); s.grp().wall((0, 0, 1), -7.2, '#4fb0e4', spec=.45)
    for i, (x, y, z, r) in enumerate([(-3.55, 3.05, -6.6, .5), (3.9, 2.55, -6.4, .42)]):
        d = .12 * math.sin(q * .9 + i); s.grp(.16); [s.ell((x + d + a * r, y + b * r, z), (c * r, c * r * .82, c * r * .6), '#fbf7ee') for a, b, c in ((-1.1, -.12, .72), (-.25, .2, 1.), (.75, .02, .85), (1.5, -.2, .5))]
    s.grp(.02); s.push((4.35, 3.72, -6.7), rot(rz=q * 26)); s.ell((0, 0, 0), (.52, .52, .22), '#ffc928', glow=.12); [s.cap((math.cos(a) * .68, math.sin(a) * .68, 0), (math.cos(a) * .98, math.sin(a) * .98, 0), .085, '#ffb21e', .045, glow=.1) for a in [i * math.pi / 5 for i in range(10)]]; s.pop()
    for x, z, h, c in ((-2.95, -1.7, 1.0, '#3f9a4a'), (2.95, -2.1, 1.15, '#2f8a55'), (4.3, -1.6, .85, '#8cc63e'), (-4.4, -2.4, 1.2, '#58ab3f')):
        sw = .05 * math.sin(q * 2.4 + x); s.grp(.08); s.cap((x, .2, z), (x + sw * .5, h + .35, z), .13, '#8b5a35', .10); s.grp(.13); [s.sph((x + sw + a * .5, h + .55 + b * .5, z + e * .4), .5 * r, c) for a, b, e, r in ((0, .35, 0, 1.0), (-.75, -.1, .1, .8), (.75, -.05, .1, .82), (0, -.2, .5, .75), (.2, .9, 0, .7))]
    for i in range(16):
        x = rnd(i, 3, -3.4, 3.4); z = rnd(i, 4, .55, 2.0) if i % 2 else rnd(i, 5, -1.6, -.7); c = ['#ff6f61', '#ffd23f', '#f7f3ea', '#c77dff'][i % 4]
        if abs(x) < 1.55 and z > 0: x = math.copysign(1.75 + abs(x) * .7, x)
        s.grp(.02); s.cap((x, 0, z), (x + .02 * math.sin(q * 3 + i), .2, z), .022, '#3c8a35'); y = .24; s.sph((x, y, z), .045, '#ffb000' if i % 4 != 1 else '#ffffff'); [s.sph((x + math.cos(a) * .075, y + math.sin(a) * .075, z - .01), .048, c) for a in [k * 1.2566 for k in range(5)]]
    # ---- бревно-скамейка
    s.grp(.05); s.cap((-1.55, .36, 0), (1.55, .36, 0), .31, '#9a6238'); s.grp(.02)
    for sx in (-1, 1): s.ell((sx * 1.84, .36, 0), (.05, .27, .27), '#e7bd84'); s.tor((sx * 1.88, .36, 0), .16, .018, '#b87f4a', rot(ry=90))
    s.grp(.04); s.cap((.95, .55, .12), (1.12, .86, .2), .06, '#8a5530', .045); s.ell((1.17, .93, .22), (.11, .06, .08), '#62b53d', rot(rz=30))
    # ---- время
    br = ss(.62, .80, q); give = ss(.92, 1.28, q); toss = inv(1.72, 1.98, q); bite = ss(1.70, 1.74, q); gulp = inv(1.98, 2.45, q); pop = back(inv(1.36, 1.62, q)); hop = abs(math.sin(q * 7)) * .02
    look = ss(1.42, 1.62, q) * (1 - .55 * ss(2.45, 2.75, q)); laugh = ss(1.98, 2.1, q)
    # ---- мальчик (слева), девочка (справа)
    bx, gx = -.78, .78; by = .66; bb = .015 * math.sin(q * 5) + .03 * laugh * abs(math.sin(q * 11))
    P = np.array([-.60 + .02 * math.sin(q * 9), 1.04 + bb, .62]); shake = .02 * math.sin(q * 60) * pulse(q, .45, .62, .1)
    pl = P + np.array([-.02 - .10 * br, .02 * br, 0]) + shake; gp = np.array([gx - .30, 1.02, .55]); pr = lerp(P + np.array([.02 + .12 * br, .02 * br, 0]) + shake, gp + np.array([-.05, 0, .02]), give) + np.array([0, .16 * math.sin(math.pi * give), .05 * math.sin(math.pi * give)])
    lb = look * 9
    boyL = lerp(pl, np.array([-.02, 1.55, .75]), 0); wave = 0
    tosshand = np.array([-.60, 1.04 + bb, .62]) + np.array([.18, .30, .1]) * pulse(q, 1.66, 1.76, .12)
    kid(s, q, bb, bx, False, '#22b3a6', '#3f5fae', -3 + 5 * give - 2 * look, 14 * (.4 + .3 * give) + 10 * look, 10 * (1 - give) + 9 * look - 9 * laugh, (pl if q < 1.6 else lerp(pl, tosshand + np.array([-.12, 0, 0]), ss(1.6, 1.72, q)), pr if give < .5 else lerp(gp + np.array([-.12, .06, .02]), np.array([-.26, 1.0 + bb, .60]), ss(1.10, 1.4, q))), max(.05, .55 * pulse(q, .95, 1.3, .15), .95 * laugh, .5 * pulse(q, 1.45, 1.7, .1)))
    kid(s, q, bb, gx, True, '#d6487e', '#7a4fc0', 3 - 3 * give + 2 * look, -14 + 4 * give - 8 * look, 8 + 8 * look - 10 * laugh, (gp + np.array([.02, -.02 + bb, .02]) if give > .05 or True else gp, gp + np.array([.26, 0, .02])), max(.05, .75 * pulse(q, 1.05, 1.4, .12), .85 * laugh))
    # ---- пирожок
    for side, p in ((-1, pl), (1, pr)):
        if side == -1 and bite > 0: s.push(p + np.array([0, .10, .08]), rot(rz=8), .82)
        else: s.push(p + np.array([side * .02, .10, .08]), rot(rz=side * 10 * br, ry=side * 16 * br))
        pie_half(s, side, br); s.pop()
    # крошки на разломе
    if .66 < q < 1.15:
        for i in range(7): a = q - .68; x = (rnd(i, 8) - .5) * 1.4 * a; y = 1.5 * a - 4.6 * a * a + .1; s.grp().sph(P + np.array([x, y, .15 + rnd(i, 9) * .5 * a]), .022 + .012 * rnd(i, 1), '#d9963f')
    # ---- утка между ними
    dy = -.95 + .95 * pop + .05 * math.sin(gulp * math.pi) * (gulp < 1) + (.10 * abs(math.sin((q - 2.45) * 9)) * (q > 2.45)); op = ss(1.46, 1.62, q) * (1 - ss(1.96, 2.02, q)); up = lerp(18, -34, ss(1.46, 1.64, q)) * (1 - ss(1.98, 2.12, q)) + 0
    if q > 1.3: duck(s, np.array([0.02, dy, 1.02]), 16, q, op, up, gulp, 25 * math.sin(q * 26) * ss(1.5, 1.6, q) * (1 - ss(1.9, 2.0, q)) + 40 * laugh * abs(math.sin(q * 13)) * (q > 2.4))
    if 0 < toss < 1:
        a = tosshand + np.array([.05, .12, .08]); b = np.array([.05, dy + 1.12, 1.44]); p = lerp(a, b, toss); p[1] += .55 * 4 * toss * (1 - toss) * .55; s.grp(.02).ell(p, (.075, .06, .06), '#dd9a45', rot(rz=toss * 400)); s.sph(p + np.array([.03, .02, .03]), .03, '#7b3f8c')
    # ---- буквы
    x = -len('Делятся') * .5 * .62
    tx, ap = ATLAS(); z0 = -2.4; ws = sum(ap[c][4] for c in 'Делятся') * .0072 + 6 * .035; x = -ws / 2 + .02
    for i, c in enumerate('Делятся'):
        a = ap[c]; k = inv(1.0 + i * .045, 1.32 + i * .045, q); wd = a[4] * .0072
        if k > 0:
            yy = 3.02 + (1 - back(k, 2.2)) * 1.9 + .02 * math.sin(q * 4 + i); s.grp().letter(a[:4], (x + wd / 2, yy, z0), .0072, ['#ffd02e', '#ff7a4d', '#ffd02e', '#ff5f7e', '#ffd02e', '#ff7a4d', '#ffd02e'][i], th=.13, rd=.07, r=rot(rz=[-5, 4, -3, 5, -4, 3, -5][i] * (1.2 - .2 * k), ry=(1 - sm(k)) * 80))
        x += wd + .035
    cm = cam((0.05 + .10 * math.sin(t * .9), 1.62 - .02 * t, 5.75 - .22 * t), (0, 1.36, 0), 1.6, ld=(-.55, .80, .62))
    return s, cm, q, tx
@functools.lru_cache(None)
def ATLAS(): return atlas('Делятся')
def add_plane(s, cm, T, k=.5):
    """самолётик в пространстве камеры -> мир пластилина; k — масштаб глубины"""
    ro, tg = np.array(cm[:3], float), np.array(cm[3:6], float); f = tg - ro; f /= np.linalg.norm(f); r = np.cross(f, (0, 1, 0)); r /= np.linalg.norm(r); u = np.cross(r, f); B = np.stack([r, u, f], 1); p, M = plane.frame(T); p = p * k; q = {n: ro + B @ (p + M @ (np.array(v) * k)) for n, v in plane.V.items()}
    s.grp(.02)
    for nm, vs in plane.FACES: s.tri(*[q[n] for n in vs.split()], .028 * k * 2, plane.CORAL if nm.startswith('tip') else '#fdf8ee')
def render_(t, T=None, w=W, h=H, box=None):
    s, cm, q, tx = scene(t)
    o = render(s, cm, math.floor(q * 7.5) * .13, w, h, box, tex=tx); im = o[..., :3]
    return im, o[..., 4]
def finish(im, dep, near=5.0):
    """мягкая оптика макросъёмки: дальний план не в фокусе, тёплая виньетка"""
    c = np.clip((dep - 8.5) / 5.0, 0, 1); m = np.clip((dep - 8.0) / .5, 0, 1)[..., None]; k = c[..., None]; bg = im * m   # размывается только дальний план, без ореола от героев
    def bl(q): z = cv2.GaussianBlur(m, (0, 0), q)[..., None]; return np.where(z > .02, cv2.GaussianBlur(bg, (0, 0), q) / np.maximum(z, .02), im)
    b1, b2 = bl(2.4), bl(5.5); im = np.where(k < .5, lerp(im, b1, k * 2), lerp(b1, b2, k * 2 - 1))
    g = cv2.GaussianBlur(cv2.resize(np.clip(im - .72, 0, 1), (480, 270), interpolation=cv2.INTER_AREA), (0, 0), 9); im = im + cv2.resize(g, (im.shape[1], im.shape[0])) * .5
    h, w = im.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(F); v = 1.06 - .42 * (((xx / w - .5)) ** 2 + ((yy / h - .5)) ** 2) * 1.6; return np.clip(im * v[..., None] * np.array([1.02, 1., .97], F), 0, 1)
def frame(t, T=None):
    im, d = render_(t, T); return finish(im, d)
def solo(t, w=700, h=700):
    """герои для финала: мальчик машет, утка хлопает крыльями"""
    q = math.floor(t * 15 + 1e-6) / 15.; s = Clay(); hop = .16 * abs(math.sin(q * 6.2)); bb = hop; wv = .16 * math.sin(q * 13); s.push((-.35, 0, 0)); kid(s, q, bb, 0, False, '#22b3a6', '#3f5fae', 3 * math.sin(q * 6), 10, -6, (np.array([-.62 + wv * .3, 2.0 + bb, .30]), np.array([.62 + wv, 1.95 + bb, .30])), .95, .62, True); s.pop(); duck(s, np.array([.72, .02, .55]), -18, q, .5 + .5 * math.sin(q * 11), -14 + 8 * math.sin(q * 5), 2, 40 * abs(math.sin(q * 11)))
    for p in s.P:                              # ноги не отрываются от тела в прыжке
        pass
    cm = cam((0, 1.25, 6.2), (0, 1.12, 0), 2.05, ld=(-.35, .62, .90), sky=(.33, .38, .46)); o = render(s, cm, math.floor(q * 7.5) * .13, w, h, aa=2); return o[..., :3], o[..., 3]
