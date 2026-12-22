# -*- coding: utf-8 -*-
"""tl.air — самолётик, нарисованный в каждой технике; перерисовка на лету; след."""
from .base import *
from . import plane
from .plane import CORAL
STY = ['ink', 'water', 'clay', 'paper', 'stitch', 'chalk', 'oil']
def _roi(T, sc=1., pad=70):
    q = [v for m in plane.mesh(T, sc) for v in m[1]]; xs, ys = [a[0] for a in q], [a[1] for a in q]; return int(max(0, min(xs) - pad)), int(max(0, min(ys) - pad)), int(min(W, max(xs) + pad)), int(min(H, max(ys) + pad))
def _alpha(p, grow=0.): 
    a = np.zeros((H, W, 4), np.uint8); c = surf(a).getCanvas(); c.drawPath(p, paint('#ffffff'));
    if grow: c.drawPath(p, paint('#ffffff', 1, w=grow * 2))
    return a[..., 3].astype(F) / 255.
def tail(T, L_=.5, n=16, off=.93):
    """точки следа позади хвоста, от самолёта назад"""
    o = []
    for i in range(n):
        tt = T - L_ * i / (n - 1); 
        if tt < plane.KEY[0][0]: break
        p, M = plane.frame(tt); q = p + M @ np.array([0, -.05, -off]); o.append((W / 2 + q[0] / q[2] * plane.FPX, H / 2 - q[1] / q[2] * plane.FPX))
    return o
def draw(T, sty, q=0, tl=1.):
    """-> (rgb float, alpha float) в полном кадре"""
    ms = plane.mesh(T); U = plane.outline(T); size = plane.FPX * plane.LEN / plane.pos(T)[2]
    if sty == 'ink':
        from .ink import Ink
        I = Ink(q); I.layer(0, *[int(v) for v in ((-ms[0][1][0][0]) % 600, (-ms[0][1][0][1]) % 400)]); 
        for nm, f, z, l in ms: I.shape(poly(f), 1.0 if l > .62 else lerp(.55, .92, l), 2 if 'L' in nm else 0 if 'R' in nm else 5, .06, 4.4 * min(1.3, size / 300 + .3), jit=.9)
        x = I.out(.2); tip = _alpha(join([poly(f) for nm, f, z, l in ms if nm.startswith('tip')])); ln = I.L[..., 3:].astype(F) / 255.; k = tip[..., None] * .92; x = x * (1 - k) + x * np.array(hx(CORAL), F) * k * 1.04; tt = tail(T, .42, 14)
        return x, np.maximum(_alpha(U), ln[..., 0] * _alpha(U, 6))
    if sty == 'water':
        from .water import Water, wobble, develop
        A = Water(); o = (ms[0][1][0][0], ms[0][1][0][1])
        for nm, f, z, l in ms: A.wash(poly(f), '#8fb4dc' if not nm.startswith('tip') else CORAL, (.70 - .56 * l) if not nm.startswith('tip') else 1.1 - .2 * l, off=o, gap=1, edge=.8)
        return develop(wobble(A.D, 3., 22, q % 3)), _alpha(U, 5)
    if sty == 'clay':
        from .clay import Clay, cam, render; from .plane import FACES, V as VV
        s = Clay(); p, M = plane.frame(T); B = np.diag([1., 1., -1.]); v = {k: B @ (p + M @ np.array(a, float)) for k, a in VV.items()}; m0 = sum(v.values()) / len(v); s0 = p[2]; s.grp(.03); k = 6. / s0      # нормируем расстояние, чтобы фактура была одного масштаба
        for nm, vs in FACES: s.tri(*[v[n] * k for n in vs.split()], .05 * k, CORAL if nm.startswith('tip') else '#fbf4e6')
        cm = cam((0, 0, 0), (0, 0, -1), 1.6, ld=(-.5, .75, .6)); r = _roi(T); o = render(s, cm, q * .2, box=r, aa=2); return o[..., :3], o[..., 3]
    if sty == 'paper':
        from .paper import Paper, fibre
        P = Paper(); P.fr[:] = 0; h = min(46, size * .10); P.shadow(U, h, .34)
        for i, (nm, f, z, l) in enumerate(ms): P.n = 3 * i; P.piece(poly(f), shadec('#fdf6e8' if not nm.startswith('tip') else CORAL, .66 + .40 * l), 0, m=(20 * i, *f[0]), edge=1.)
        x = P.fr.astype(F) / 255.; a = x[..., 3]; return x[..., :3] / np.maximum(a, 1e-3)[..., None], a
    if sty == 'stitch':
        from .stitch import Stitch
        S = Stitch(np.zeros((H, W, 3), F)); S.fr[:] = 0; tt = tail(T, 1.0 * tl, 26); 
        if len(tt) > 3 and tl > .06: S.dash(tt, CORAL, 7, 22, 15, ph=(T * 300) % 37)
        S.c.drawPath(tr(U, xf(5, 9)), paint('#3a2716', .42, blur_=5))
        for i, (nm, f, z, l) in enumerate(ms): g = math.degrees(math.atan2(f[0][1] - f[2][1], f[0][0] - f[2][0])); S.satin(poly(f), shadec('#fbf3e2' if not nm.startswith('tip') else CORAL, .78 + .30 * l), g + (64 if 'L' in nm else -64), h=2, m=f[0], rim=False, tex=.8, seed=i)
        x = S.fr.astype(F) / 255.; a = x[..., 3]; return x[..., :3] / np.maximum(a, 1e-3)[..., None], a
    if sty == 'chalk':
        from .chalk import Chalk, sheet
        C = Chalk(q); tl *= clamp01((T - 15.62) / .75); tt = tail(T, .75 * tl, 20); 
        if len(tt) > 3 and tl > .06: C.line(tt, '#ffffff', 5, .75)
        for nm, f, z, l in ms: C.fill(poly(f), '#f3efe4' if not nm.startswith('tip') else CORAL, .60 + .4 * l, 40 if 'L' in nm else -30, .4); C.edge(poly(f), '#ffffff', 5, .95, False)
        x = C.out(.25); a = np.maximum(cv2.GaussianBlur(_alpha(U), (0, 0), .8), np.clip(C.A[..., 3].astype(F) / 255. * 1.5 - .35, 0, 1)); return x, a
    if sty == 'oil':
        from .oil import plane_oil
        return plane_oil(ms, U, size, T)
def over(im, T, sty, q, k=1., sty2=None, front=0.):
    """наложить самолёт; sty2+front — новая техника бежит от носа к хвосту"""
    r = _roi(T, 1., 30)
    if r[2] <= r[0] + 4 or r[3] <= r[1] + 4: return im
    x, a = draw(T, sty, q, 1 - sm(front * 1.4) if sty2 else 1.)
    if sty2 and front > .001:
        x2, a2 = draw(T, sty2, q); p, M = plane.frame(T); n, b = (p + M @ np.array([0, 0, 1.1])), (p + M @ np.array([0, 0, -1.1])); s = lambda v: np.array([W / 2 + v[0] / v[2] * plane.FPX, H / 2 - v[1] / v[2] * plane.FPX]); n, b = s(n), s(b); d = b - n; L2 = max(30. ** 2, float(d @ d)); yy, xx = np.mgrid[0:H, 0:W].astype(F); u = ((xx - n[0]) * d[0] + (yy - n[1]) * d[1]) / L2; m = np.clip((front * 1.35 - .15 - u) / .12 + .5, 0, 1); a0 = a; a = a0 * (1 - m) + a2 * m; x = (x * (a0 * (1 - m))[..., None] + x2 * (a2 * m)[..., None]) / np.maximum(a, 1e-3)[..., None]
    a = (a * k)[..., None]; return im * (1 - a) + x * a
