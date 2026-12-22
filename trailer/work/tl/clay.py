# -*- coding: utf-8 -*-
"""tl.clay — обёртка пластилинового рендера (clay.c) + объёмные буквы."""
import ctypes, os
from .base import *
from .type import font
_d = os.path.dirname(os.path.abspath(__file__))
def _lib():
    so = os.path.join(_d, 'libclay.so')
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(os.path.join(_d, 'clay.c')):
        import subprocess; tmp = so + '.%d' % os.getpid(); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', tmp, os.path.join(_d, 'clay.c'), '-lm'], check=True); os.replace(tmp, so)
    return ctypes.CDLL(so)
LIB = _lib(); fp = ctypes.POINTER(ctypes.c_float); ci = ctypes.c_int; cf = ctypes.c_float
LIB.render.argtypes = [fp, ci, fp, ci, ci, fp, cf, ci, ci, ci, ci, ci, ci, ci, fp]
NP = 48
def lin(c): return tuple(x ** 2.2 for x in hx(c))
def rot(rx=0, ry=0, rz=0):
    """градусы; локальная->мир"""
    a, b, c = (math.radians(q) for q in (rx, ry, rz)); X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); return Y @ X @ Z
I3 = np.eye(3)

class Clay:
    def __init__(s): s.P = []; s.g = 0; s.k = 0.; s.M = [(I3, np.zeros(3), 1.)]
    # --- стек преобразований (поворот, перенос, масштаб)
    def push(s, t=(0, 0, 0), r=None, sc=1.):
        R, T, S = s.M[-1]; r = I3 if r is None else r; s.M.append((R @ r, T + R @ (np.array(t, float) * S), S * sc)); return s
    def pop(s): s.M.pop(); return s
    def _w(s, p): R, T, S = s.M[-1]; return T + R @ (np.array(p, float) * S)
    def grp(s, k=0.): s.g += 1; s.k = k; return s
    def _add(s, ty, col, p, c, r, R=None, rough=.55, spec=1., bump=1., carve=False, glow=0., k=None):
        q = np.zeros(NP, F); q[0] = ty; q[1] = s.g; q[2] = (s.k if k is None else k) * s.M[-1][2]; q[3] = 1 if carve else 0; q[4:7] = lin(col); q[7] = rough; q[8] = spec; q[9] = bump; q[10:10 + len(p)] = p
        if R is not None: q[26:35] = R.T.ravel()
        q[35:38] = c; q[38] = r; q[39] = glow; s.P.append(q)
    def sph(s, p, r, col, **k): w = s._w(p); r *= s.M[-1][2]; s._add(0, col, [*w, r], w, r, **k)
    def ell(s, p, rad, col, r=None, **k): R, T, S = s.M[-1]; w = s._w(p); rr = [x * S for x in (rad if hasattr(rad, '__len__') else (rad,) * 3)]; s._add(1, col, [*w, *rr], w, max(rr), R=R @ (I3 if r is None else r), **k)
    def cap(s, a, b, r1, col, r2=None, **k):
        S = s.M[-1][2]; A, B = s._w(a), s._w(b); r2 = r1 if r2 is None else r2; r1 *= S; r2 *= S; s._add(2, col, [*A, *B, r1, r2], (A + B) / 2, np.linalg.norm(A - B) / 2 + max(r1, r2), **k)
    def chain(s, pts, r1, col, r2=None, **k):
        r2 = r1 if r2 is None else r2; n = len(pts) - 1
        for i in range(n): s.cap(pts[i], pts[i + 1], lerp(r1, r2, i / n), col, lerp(r1, r2, (i + 1) / n), **k)
    def tor(s, p, R0, r0, col, r=None, **k): R, T, S = s.M[-1]; w = s._w(p); s._add(3, col, [*w, R0 * S, r0 * S], w, (R0 + r0) * S, R=R @ (I3 if r is None else r), **k)
    def box(s, p, h, col, rd=.03, r=None, **k): R, T, S = s.M[-1]; w = s._w(p); s._add(4, col, [*w, *[x * S for x in h], rd * S], w, math.sqrt(sum(x * x for x in h)) * S, R=R @ (I3 if r is None else r), **k)
    def tri(s, a, b, c, th, col, **k): S = s.M[-1][2]; q = [s._w(x) for x in (a, b, c)]; m = sum(q) / 3; s._add(5, col, [*q[0], *q[1], *q[2], th * S], m, max(np.linalg.norm(x - m) for x in q) + th * S, **k)
    def wall(s, n, d, col, **k): n = np.array(n, float); n /= np.linalg.norm(n); s._add(6, col, [*n, d], (0, 0, 0), 0, **k)
    def letter(s, at, p, size, col, th=.06, rd=.03, r=None, **k):
        """at = (cx, cy, hw, hh) в атласе; size — мир на пиксель атласа"""
        R, T, S = s.M[-1]; w = s._w(p); sc = size * S; s._add(7, col, [*w, sc, at[0], at[1], at[2], at[3], th * S, rd * S], w, math.hypot(at[2] * sc, at[3] * sc) + th * S, R=R @ (I3 if r is None else r), **k)

ATL = None
def atlas(texts, fname='NunitoBlack.ttf', wght=None, px=150, pad=26):
    """поле расстояний букв. texts: строка всех нужных букв -> (tex, {буква: (cx, cy, hw, hh, adv)})"""
    f = font(fname, px, wght); ch = []; [ch.append(c) for c in texts if c != ' ' and c not in ch]; adv = [f.measureText(c) for c in ch]; W_ = int(sum(adv) + (len(ch) + 1) * 2 * pad) + 8; H_ = int(px * 1.25) + 2 * pad
    a = np.zeros((H_, W_, 4), np.uint8); c = surf(a).getCanvas(); x = pad; pos = {}; by = pad + px * .98
    for q, ad in zip(ch, adv): c.drawString(q, x, by, f, paint('#ffffff')); pos[q] = (x + ad / 2, H_ / 2, ad / 2 + pad * .8, H_ / 2 - 2, ad); x += ad + 2 * pad
    m = a[..., 3]; big = cv2.resize(m, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC) > 127; big = big.astype(np.uint8); d = (cv2.distanceTransform(1 - big, cv2.DIST_L2, 5) - cv2.distanceTransform(big, cv2.DIST_L2, 5)) / 2; d = cv2.GaussianBlur(cv2.resize(d.astype(F), (W_, H_), interpolation=cv2.INTER_AREA), (0, 0), 1.2)
    return np.ascontiguousarray(d.astype(F)), pos
_zero = np.zeros((4, 4), F)
def cam(ro, tg, fl=1.6, roll=0., ld=(-.5, .8, .55), lc=(1.18, 1.03, .84), sky=(.27, .34, .45), gnd=(.22, .17, .12), bg0=(.6, .8, 1.), bg1=(.25, .5, .9), tmax=40.):
    return np.array([*ro, *tg, fl, roll, *ld, *lc, *sky, *gnd, *bg0, *bg1, tmax], F)
def render(sc, cm, seed=0., w=W, h=H, box=None, aa=1, tex=None):
    """-> float h×w×5 (rgb, alpha, глубина)"""
    P = np.stack(sc.P).astype(F); P = np.ascontiguousarray(P); out = np.zeros((h, w, 5), F); tx = _zero if tex is None else tex; x0, y0, x1, y1 = box or (0, 0, w, h); p = lambda a: a.ctypes.data_as(fp)
    LIB.render(p(P), len(P), p(tx), tx.shape[1], tx.shape[0], p(cm), seed, w, h, max(0, int(x0)), max(0, int(y0)), min(w, int(x1)), min(h, int(y1)), aa, p(out)); return out
def project(cm, p, w=W, h=H):
    ro, tg = np.array(cm[:3], float), np.array(cm[3:6], float); f = tg - ro; f /= np.linalg.norm(f); up = np.array([math.sin(cm[7]), math.cos(cm[7]), 0]); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f); d = np.array(p, float) - ro; z = d @ f
    return w / 2 + (d @ r) / z * cm[6] * h, h / 2 - (d @ u) / z * cm[6] * h, z
