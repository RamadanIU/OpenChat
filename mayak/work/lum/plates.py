# -*- coding: utf-8 -*-
"""lum.plates — готовые живописные планы (кэшируются в work/cache). PAD — запас по краям для камеры."""
import os, hashlib, pickle
from .world import *
PAD = 200; PW = W + 2 * PAD
CACHE = os.path.join(os.path.dirname(__file__), '..', 'cache'); os.makedirs(CACHE, exist_ok=True)
_mem = {}
def cached(fn):
    def g(*a, **k):
        key = fn.__name__ + '_' + '_'.join(str(x) for x in a) + ''.join('_%s=%s' % x for x in sorted(k.items()))
        if key in _mem: return _mem[key]
        p = os.path.join(CACHE, key + '.pkl')
        if os.path.exists(p): r = pickle.load(open(p, 'rb'))
        else:
            r = fn(*a, **k); tmp = p + '.%d' % os.getpid(); pickle.dump(r, open(tmp, 'wb'), 4); os.replace(tmp, p)
        _mem[key] = r; return r
    g.raw = fn; return g

DEEP = {'night': '#061222', 'twi': '#0c2140', 'dusk': '#2a1c4a', 'lilac': '#2a2258', 'gold': '#1f5566', 'day': '#1a6a88', 'morn': '#3a7f9a'}
GR = {'day': ('#2f5d2e', '#5f9440', '#b7cf63'), 'gold': ('#4a5a2a', '#8f9440', '#f0cf6a'), 'dusk': ('#2a2a48', '#5a4468', '#c9728a'), 'twi': ('#0f2a3a', '#1f4a58', '#4f8090'), 'night': ('#081a28', '#12303f', '#2f5d70'), 'lilac': ('#2a2a50', '#5a4a78', '#cf86a0'), 'morn': ('#3a6a3a', '#7aa550', '#d9dc86')}
def lumc(c, L, m=.7): c = hx(c); return tuple(math.sqrt(min(1, (c[i] ** 2) * (L.sky[i] * .6 + L.gnd[i] * .25 + L.kc[i] * m))) for i in range(3))
def grc(L, m=(.12, .5, 1.0)): return tuple(lumc(c, L, k) for c, k in zip(('#3d6b34', '#6fa045', '#c2d468'), m))
FLW = ('#e9574a', '#f6c04a', '#f3ede0', '#b98ae0', '#ef8fb0', '#6fa8e8')

def haze_over(rgba, tod, k, y0=None, y1=None):
    c = np.array(hx(TOD[tod]['haze']), F); kk = k if y0 is None else k * np.clip((np.arange(rgba.shape[0], dtype=F) - y0) / (y1 - y0), 0, 1)[:, None, None]
    rgba[..., :3] = rgba[..., :3] * (1 - kk) + c * kk; return rgba

@cached
def sky_plate(tod, hz=640, seed=3, cl=1, paint_=3, milky=1.0):
    sets = {0: [], 1: [(560, 600, 900, 300), (1750, 570, 780, 230), (1180, 620, 800, 130)], 2: [(400, 610, 1000, 170), (1700, 615, 1100, 150)], 3: [(1500, 590, 1000, 330), (300, 615, 700, 160)]}
    k = hz / 640.; c = [(a, b * k, c_, d * k) for a, b, c_, d in sets[cl]]
    s = sky(PW, hz, tod, seed, c, .6 if tod not in ('night',) else .3, milky); s = kuwahara(s, paint_) if (paint_ and not TOD[tod]['stars']) else s
    return rgb8(s, seed)

def cliff(w, h, pts, L, tod, seed=0, cell=42, rough=9, moss='#6d8f4a', cols=('#a59486', '#5f5560'), top=None, hz_=.0, foot=None):
    """скала-полигон с травяной шапкой; top — линия верха [(x,y)..] -> rgba float"""
    m = mask_poly(w, h, pts, rough, seed); r = rockfield(w, h, L, seed, cell, cols[0], cols[1], moss=moss)
    if foot: yy = np.arange(h, dtype=F)[:, None]; k = sst(yy, foot - 60, foot + 30)[..., None]; r = r * (1 - k * .55)
    return np.dstack([r, m]).astype(F)

@cached
def cape(tod, lamp=0, win=None):
    """мыс с маяком: слой PW×H (premul), карта травы, точки"""
    P_ = TOD[tod]; L = P_['L']; w, h = PW, H; win = win if win is not None else {'day': 0, 'gold': .25, 'morn': 0}.get(tod, 1.)
    top = [(1395, 548), (1460, 520), (1560, 508), (1700, 505), (1850, 492), (2000, 470), (2160, 452), (2330, 430)]
    pts = [(1395, 548), (1360, 585), (1352, 640), (1310, 690), (1270, 745), (1230, 790), (1330, 806), (1500, 822), (1700, 850), (1900, 870), (2100, 905), (2420, 960), (2420, 420)] + top[::-1][:-1]
    c = cliff(w, h, pts, L, tod, 11, 40, 7, foot=800, moss='#7f8a5a')
    # трава на плато: заливка + мазки
    gy = lambda x: float(np.interp(x, [p[0] for p in top], [p[1] for p in top])); arr, cv, _ = layer(w, h); fa, fx, _ = layer(w, h); G = grc(L)
    band = [(1385, 552)] + [(x, y - 4) for x, y in top] + [(2420, 420), (2420, 600), (2200, 560), (2050, 585), (1900, 560), (1780, 580), (1650, 552), (1540, 572), (1450, 548)]
    q = skia.Paint(AntiAlias=True); q.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 430), skia.Point(0, 600)], [sk(G[1]), sk(G[0])])); cv.drawPath(curve(band, True, .5), q)
    for r in range(5): grass(cv, 1390, 2330, lambda x, r=r: gy(x) + 4 + r * 13, 700, 15 + r * 2, G, 20 + r, flex=fx, wd=2.6, ydep=10)
    rng = np.random.default_rng(4)
    for i in range(420):       # свисающая трава по кромке
        x = rng.random() * 960 + 1395; y = gy(x) + 52 + 18 * math.sin(x * .021) + rng.random() * 14; cv.drawPath(curve([(x, y - 8), (x + rng.random() * 6 - 3, y + 8), (x + rng.random() * 12 - 6, y + 20 + 16 * rng.random())], False), paint(mixc(G[0], G[1], rng.random()), .9, 2.6))
    flowers(cv, 1420, 2330, lambda x: gy(x) + 16, 170, 6.5, [lumc(c_, L, .85) for c_ in FLW], 5, ydep=40, hgt=13, stem=G[0])
    for i, (tx, ts) in enumerate(((2010, 210), (2110, 270), (2235, 235))): tree(cv, tx, gy(tx) + 14, ts, L, 30 + i, flex=fx)
    for i, (tx, ts) in enumerate(((1935, 46), (1420, 34), (2060, 52), (1800, 34))): bush(cv, tx, gy(tx) + 12, ts, L, 40 + i, berries='#e9574a' if i % 2 else None)
    # тропинка
    cv.drawPath(curve([(1562, 512), (1600, 524), (1680, 536), (1790, 548), (1900, 552), (2100, 540), (2420, 520), (2420, 536), (2100, 556), (1900, 568), (1780, 562), (1660, 548), (1580, 532), (1536, 516)], True, .5), paint(lumc('#d9bd8c', L, .7), .85))
    land = c; gr = unpre(arr); land = comp(land, gr)
    if True:                  # мазок
        k = kuwahara(np.dstack([land[..., :3] * land[..., 3:], land[..., 3:]]), 2); land = np.dstack([k[..., :3] / np.maximum(k[..., 3:], 1e-3), k[..., 3]]).clip(0, 1)
    ll = L.copy(points=[]); info = {}
    def bld(g):
        cottage(g, 1742, 512, 205, win); info.update(lighthouse(g, 1545, 512, 440, lamp, win * .8))
    b, _ = gb_layer(w, 560, ll, bld, .05); b = np.vstack([b, np.zeros((h - 560, w, 4), F)]); land = comp(land, b)
    arr2, cv2_, _ = layer(w, h); grass(cv2_, 1480, 1880, lambda x: gy(x) + 14, 420, 15, G, 77, wd=2.4, ydep=8); flowers(cv2_, 1590, 1880, lambda x: gy(x) + 20, 60, 6.5, [lumc(c_, L, .85) for c_ in FLW], 8, ydep=8, hgt=13, stem=G[0]); land = comp(land, unpre(arr2))
    hk = {'gold': .10, 'dusk': .10, 'morn': .12}.get(tod, .05); land = haze_over(land, tod, hk)
    # скалы в море
    st = np.zeros((h, w, 4), F)
    for i, pp in enumerate(([(965, 780), (988, 742), (992, 700), (1022, 668), (1036, 622), (1058, 634), (1066, 676), (1094, 706), (1100, 748), (1128, 782)], [(1138, 794), (1152, 768), (1160, 740), (1186, 722), (1200, 752), (1222, 772), (1232, 798)], [(830, 744), (846, 724), (850, 700), (872, 684), (882, 706), (904, 722), (914, 748)])):
        r = cliff(w, h, pp, L, tod, 60 + i, 26, 5, moss=None, foot=760); st = comp(st, r)
    st = haze_over(st, tod, hk + .06)
    full = comp(st, land)
    m = full[..., 3]; d = cv2.distanceTransform((m[640:] < .5).astype(np.uint8), cv2.DIST_L2, 5)
    d[:, :1240] = np.where(np.arange(640, h)[:, None] < np.interp(np.arange(1240), [830, 914, 930, 965, 1128, 1138, 1239], [745, 745, 760, 778, 778, 792, 792])[None] - 4, 200, d[:, :1240]); info['flex'] = fa[..., 0][380:620]; info['dist'] = np.minimum(d, 200).astype(F); return pre8(full, 7), info

@cached
def far_land(tod, hz=640, seed=5):
    """дальние берега в дымке"""
    c = TOD[tod]['haze']; dk = TOD[tod]['cl'][0]; o = np.zeros((hz + 4, PW, 4), F)
    for i, (y0, amp, cell, k) in enumerate(((hz - 26, 34, 520, .72), (hz - 12, 20, 380, .5))):
        r, _ = ridge(PW, hz + 4, y0, amp, cell, seed + i * 3, mixc(dk, c, k), mixc(dk, c, min(1, k + .25)), 60, rough=5); r[..., 3] *= sst(np.abs(np.arange(PW) - (PW * (.12 if i else .30))), PW * .52, PW * .2)[None]; o = comp(o, r)
    return pre8(o, 3)

@cached
def fore_grass(tod, seed=1, h=420, base=300, hgt=150, n=1500, side='both', blur_=3.0, dark=.55, fl=60):
    """передний план: крупная трава и цветы (не в фокусе)"""
    L = TOD[tod]['L']; w = W + 2 * PAD + 200; arr, cv, _ = layer(w, h); fa, fx, _ = layer(w, h); G = tuple(shadec(c, dark) for c in grc(L))
    def yf(x):
        u = x / w; v = {'both': 1 - abs(u * 2 - 1) ** 1.5, 'left': sm(u * 1.25), 'right': sm((1 - u) * 1.25), 'flat': .35}[side]; return base + v * (h - base + 60) + 10 * math.sin(x * .013)
    pts = [(0, h + 20)] + [(x, yf(x) + 10) for x in range(0, w + 60, 60)] + [(w, h + 20)]; cv.drawPath(poly(pts), paint(shadec(G[0], .8)))
    for r in range(3): grass(cv, 0, w, lambda x, r=r: yf(x) + r * 26 + 14, n // 3, hgt * (1 - r * .12), G, seed + r, flex=fx, wd=7, ydep=18)
    if fl: flowers(cv, 0, w, lambda x: yf(x) + 10, fl, 17, [shadec(lumc(c_, L, .85), min(1, dark + .25)) for c_ in FLW], seed + 9, ydep=40, hgt=hgt * .9, flex=fx, stem=G[0])
    o = cv2.GaussianBlur(arr, (0, 0), blur_) if blur_ else arr; f = cv2.GaussianBlur(fa[..., 0], (0, 0), blur_) if blur_ else fa[..., 0]; return o.copy(), f.copy()
