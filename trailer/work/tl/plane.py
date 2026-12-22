# -*- coding: utf-8 -*-
"""tl.plane — сквозной герой трейлера: бумажный самолётик. Единый трёхмерный путь через весь фильм + сетка."""
from .base import *
FL = 1.6; FPX = FL * H; LEN = 2.0
CORAL = '#f0573d'
# T, x, y (экран, px), длина в px (через неё задаётся глубина), крен, град
KEY = []
def setkeys(k):
    global KEY; KEY = k; pos.cache_clear()
def _cr(K, t, j):
    t = min(max(t, K[0][0]), K[-1][0]); n = len(K); i = max(0, min(n - 2, next((q for q in range(n - 1) if t < K[q + 1][0]), n - 2))); a, b = K[i], K[i + 1]; h = b[0] - a[0]; u = (t - a[0]) / h
    f = lambda q: math.log(q[j]) if j == 3 else q[j]
    def tan(q):
        if q <= 0 or q >= n - 1: r = (f(K[min(q + 1, n - 1)]) - f(K[max(q - 1, 0)])) / max(1e-6, K[min(q + 1, n - 1)][0] - K[max(q - 1, 0)][0]); return r
        return (f(K[q + 1]) - f(K[q - 1])) / (K[q + 1][0] - K[q - 1][0])
    m0, m1 = tan(i), tan(i + 1); u2, u3 = u * u, u ** 3; r = (2 * u3 - 3 * u2 + 1) * f(a) + (u3 - 2 * u2 + u) * h * m0 + (-2 * u3 + 3 * u2) * f(b) + (u3 - u2) * h * m1
    return math.exp(r) if j == 3 else r
@functools.lru_cache(4096)
def pos(T):
    """место в координатах камеры: x вправо, y вверх, z от зрителя"""
    x, y, s = _cr(KEY, T, 1), _cr(KEY, T, 2), _cr(KEY, T, 3); z = FPX * LEN / s; return np.array([(x - W / 2) * z / FPX, -(y - H / 2) * z / FPX, z])
def frame(T, d=.045):
    """(место, матрица 3x3: столбцы — вправо, вверх, вперёд)"""
    p = pos(T); a, b = pos(T - d), pos(T + d); f = b - a; f[2] *= .55; n = np.linalg.norm(f)
    if n < 1e-6: f = np.array([1., .1, 0]); n = 1.
    f = f / n; up = np.array([0, 1., -.42]); r = np.cross(up, f); r /= np.linalg.norm(r) + 1e-9; u = np.cross(f, r)
    ro = math.radians(_cr(KEY, T, 4)); c, s = math.cos(ro), math.sin(ro); r2, u2 = r * c + u * s, u * c - r * s; return p, np.stack([r2, u2, f], 1)
V = dict(N=(0, 0, 1), L=(-.74, .16, -.95), R=(.74, .16, -.95), l=(-.075, .03, -1), r=(.075, .03, -1), K=(0, -.34, -.86), ml=(-.52, .12, -.965), mr=(.52, .12, -.965))
FACES = [('keel', 'N l K'), ('keel2', 'N r K'), ('wingL', 'N ml l'), ('tipL', 'N L ml'), ('wingR', 'N mr r'), ('tipR', 'N R mr')]
LIGHT = np.array([-.45, .78, -.43])
def mesh(T, scale=1., at=None, R=None):
    """[(имя, 3 точки экрана, глубина, свет 0..1, нормаль к зрителю?)] от дальних к ближним"""
    p, M = frame(T) if R is None else (at, R); o = []
    for nm, vs in FACES:
        q = [p + M @ (np.array(V[k]) * scale) for k in vs.split()]; n = np.cross(q[1] - q[0], q[2] - q[0]); n /= np.linalg.norm(n) + 1e-9
        if n[2] > 0: n = -n
        o.append((nm, [(W / 2 + a[0] / a[2] * FPX, H / 2 - a[1] / a[2] * FPX) for a in q], sum(a[2] for a in q) / 3, clamp01(.5 + .62 * float(n @ LIGHT))))
    o.sort(key=lambda a: -a[2] - (.02 if a[0].startswith('keel') else 0)); return o
def outline(T, scale=1.):
    p = skia.Path()
    for m in mesh(T, scale): p = skia.Op(p, poly(m[1]), skia.PathOp.kUnion_PathOp) or p
    return p
