# -*- coding: utf-8 -*-
"""motionkit.anim: универсальные анимации для ВСЕХ героев (один скелет).

Каждый клип — функция clip(t, **параметры) -> поза (dict), t — секунды от начала клипа.
Циклы (dur=None) идут бесконечно, разовые действия имеют длительность и после конца
держат последнюю позу.

    from motionkit import anim
    p = anim.walk(t, cad=1.0)                      # поза
    p = anim.layer(anim.idle(t), mouth='smile')    # поверх поменять детали
    seq = anim.Sequence([('idle', 1.0), ('walk', 3.0), ('trip_fall', None), ('lie_down_face', 1.0),
                         ('get_up', None), ('dust_off', None)], fade=.2)
    p = seq(t)                       # поза в момент t
    name, local_t = seq.at(t)        # какой клип сейчас идёт
    x = anim.Move([(0, 300), (1, 300), (4, 1200)])(t)  # перемещение по экрану

Список клипов: anim.CLIPS (имя -> (функция, длительность, описание)); anim.catalog() печатает его.
"""
import math
from .core import smooth, ease_in, ease_out, ease_out_back, ease_out_bounce, ease_out_elastic, clamp01, lerp, \
    noise1, damped, inv_lerp
from .character import BASE_POSE, pose

TAU = 2 * math.pi
NUM = [k for k, v in BASE_POSE.items() if isinstance(v, (int, float)) and not isinstance(v, bool)]


# ---------------------------------------------------------------- инструменты
def blend(a, b, k):
    """Смешать две позы (k=0 → a, k=1 → b)."""
    out = dict(a)
    for side in ('f', 'b'):     # цели рук (IK) переходят плавно через вес
        ta, tb = a.get('r' + side), b.get('r' + side)
        wa = a.get('r' + side + 'w', 1.0) if ta is not None else 0.0
        wb = b.get('r' + side + 'w', 1.0) if tb is not None else 0.0
        if ta is not None or tb is not None:
            tgt = (tb if k >= .5 else ta) if (ta is not None and tb is not None) else (ta if ta is not None else tb)
            w = wa + (wb - wa) * k
            if ta is not None and tb is not None and ta != tb:
                tgt = (ta, tb, k)          # смена цели: точка плавно переезжает
            out['r' + side], out['r' + side + 'w'] = tgt, w
    for key, vb in b.items():
        if key in ('rf', 'rb', 'rfw', 'rbw'): continue
        va = a.get(key, BASE_POSE.get(key))
        if key in NUM and isinstance(va, (int, float)) and isinstance(vb, (int, float)):
            out[key] = va + (vb - va) * k
        else:
            out[key] = vb if k >= .5 else va
    return out


def layer(p, **kw):
    """Заменить части позы: layer(p, mouth='smile', neck=10)"""
    q = dict(p); q.update(kw); return q


def add(p, **kw):
    """Прибавить к числовым частям позы: add(p, sf=20, lean=-5)"""
    q = dict(p)
    for k, v in kw.items(): q[k] = q.get(k, BASE_POSE.get(k, 0)) + v
    return q


UPPER = ('lean', 'neck', 'sf', 'ef', 'sb', 'eb', 'rf', 'rfw', 'rb', 'rbw', 'mouth', 'talk', 'look')


def combine(lower, upper, keys=UPPER, w=1.0):
    """Ноги и посадка от одной позы, верх тела от другой.
    combine(sit_floor(t), laugh(t)) — смеётся сидя; combine(walk(t), wave(t)) — машет на ходу."""
    q = dict(lower); u = dict(upper)
    part = {k: u[k] for k in keys if k in u}
    return blend(q, {**q, **part}, w) if w < 1 else {**q, **part}


EASES = {'smooth': smooth, 'linear': lambda u: clamp01(u), 'in': ease_in, 'out': ease_out,
         'back': ease_out_back, 'bounce': ease_out_bounce, 'elastic': ease_out_elastic,
         'hold': lambda u: 0.0 if u < 1 else 1.0, 'snap': lambda u: ease_out(u, 4)}


class Keys:
    """Ключевые позы: Keys([(0, {}), (0.3, dict(lean=20), 'out'), ...]). Ключ — отличия от базовой позы.
    Третий элемент — сглаживание на пути К этому ключу: smooth|linear|in|out|back|bounce|elastic|snap|hold."""
    def __init__(self, frames, base=None):
        b = base or {}
        self.f = [(fr[0], pose(**{**b, **fr[1]}), fr[2] if len(fr) > 2 else 'smooth') for fr in frames]
        self.dur = self.f[-1][0]

    def __call__(self, t):
        f = self.f
        if t <= f[0][0]: return dict(f[0][1])
        for i in range(1, len(f)):
            if t <= f[i][0]:
                t0, p0, _ = f[i - 1]; t1, p1, e = f[i]
                return blend(p0, p1, EASES[e]((t - t0) / (t1 - t0)))
        return dict(f[-1][1])


class Move:
    """Путь по экрану: Move([(t, x), ...], ease='smooth') -> x(t). Можно и для y, масштаба, камеры."""
    def __init__(self, keys, ease='smooth'):
        self.k = keys; self.e = EASES[ease] if isinstance(ease, str) else ease

    def __call__(self, t):
        k = self.k
        if t <= k[0][0]: return k[0][1]
        for i in range(1, len(k)):
            if t <= k[i][0]:
                (t0, a), (t1, b) = k[i - 1], k[i]
                u = self.e((t - t0) / (t1 - t0)) if t1 > t0 else 1
                if isinstance(a, tuple): return tuple(lerp(x, y, u) for x, y in zip(a, b))
                return lerp(a, b, u)
        return k[-1][1]

    def moving(self, t, eps=1e-3):
        """True, если в момент t объект движется (чтобы включать walk вместо idle)."""
        a, b = self(t - eps), self(t + eps)
        return abs((b if not isinstance(b, tuple) else b[0]) - (a if not isinstance(a, tuple) else a[0])) > 1e-4


def turn(t, t0, dur=.35, f0=1.0, f1=-1.0):
    """Плавный разворот: face меняется 1 → -1 через «ребро» (подставляй в draw(face=...))."""
    u = smooth((t - t0) / dur); return lerp(f0, f1, u)


def stride_speed(ch, h, cad=.95, amp=22):
    """Скорость ходьбы (px/с), при которой ноги не скользят: x = x0 + speed * t."""
    L = (ch.b['thigh'] + ch.b['shin']) * h
    return 4 * L * math.sin(math.radians(amp)) * cad


# ---------------------------------------------------------------- циклы
def idle(t, energy=1.0, **kw):
    br = math.sin(TAU * t * .28); sw = noise1(t * .35, 3)
    return pose(lean=1.5 * sw * energy, neck=2 * noise1(t * .4, 5), sf=9 + 2 * br, sb=-7 - 2 * br, ef=12 + 3 * br,
                sq=1 + .008 * br, rot=.7 * sw, look=.45 + .12 * noise1(t * .25, 9), **kw)


def talk(t, **kw):
    p = idle(t)
    p.update(sf=22 + 22 * noise1(t * 1.3, 1), ef=50 + 35 * noise1(t * 1.1, 2), sb=-4 + 8 * noise1(t * .9, 4),
             eb=18 + 12 * noise1(t * .8, 6), neck=3 * noise1(t * 1.7, 8), lean=2 + 2 * noise1(t * .6, 2), talk=1.0)
    p.update(kw); return p


def walk(t, cad=.95, amp=22, **kw):
    ph = TAU * t * cad; s, c = math.sin(ph), math.cos(ph)
    p = pose(hf=amp * s + 2, hb=-amp * s + 2,
             kf=6 + 38 * max(0, c) ** 1.6, kb=6 + 38 * max(0, -c) ** 1.6,
             ff=10 * max(0, s) ** 2 - 8 * max(0, -s) ** 2, fb=10 * max(0, -s) ** 2 - 8 * max(0, s) ** 2,
             sf=6 - amp * .9 * s, sb=-4 + amp * .9 * s, ef=15 + 12 * max(0, -s), eb=15 + 12 * max(0, s),
             lean=4, neck=-1 + 2 * math.cos(2 * ph), look=.55, sq=1 + .012 * math.cos(2 * ph))
    p.update(kw); return p


def run(t, cad=1.45, amp=38, **kw):
    ph = TAU * t * cad; s, c = math.sin(ph), math.cos(ph)
    p = pose(hf=amp * s + 12, hb=-amp * s + 12, kf=18 + 85 * max(0, c) ** 1.2, kb=18 + 85 * max(0, -c) ** 1.2,
             sf=10 - 48 * s, sb=10 + 48 * s, ef=85, eb=85, lean=14, neck=-5, look=.65,
             air=.045 * max(0, math.sin(2 * ph + .6)), sq=1 + .03 * math.cos(2 * ph), ff=-10, fb=-10)
    p.update(kw); return p


def tiptoe(t, cad=.55, **kw):
    ph = TAU * t * cad; s, c = math.sin(ph), math.cos(ph)
    p = pose(hf=16 * s + 6, hb=-16 * s + 6, kf=20 + 45 * max(0, c), kb=20 + 45 * max(0, -c), ff=-25, fb=-25,
             lean=12, neck=4, sf=40 + 6 * s, ef=95, sb=30 - 6 * s, eb=100, look=.85, air=.01, sq=1 + .015 * math.cos(2 * ph))
    p.update(kw); return p


def carry(t, cad=.75, **kw):
    p = walk(t, cad, 14); p.update(sf=55, ef=38, sb=50, eb=42, lean=-4 + 2 * math.sin(TAU * t * cad * 2), mouth='flat')
    p.update(kw); return p


def sad_walk(t, cad=.55, **kw):
    p = walk(t, cad, 11); p.update(neck=24, lean=10, sf=4 - 6 * math.sin(TAU * t * cad), sb=0, ef=6, eb=6, mouth='frown')
    p.update(kw); return p


def hurry(t, cad=1.25, **kw):
    """Торопливый семенящий шаг (опаздывает)."""
    p = walk(t, cad, 26); p.update(lean=12, ef=70, eb=70, sf=10 - 35 * math.sin(TAU * t * cad), sb=10 + 35 * math.sin(TAU * t * cad))
    p.update(kw); return p


def hop(t, freq=2.0, **kw):
    u = abs(math.sin(math.pi * t * freq)); land = 1 - u
    p = pose(air=.07 * u, sf=150 + 12 * math.sin(TAU * t * freq), sb=140, ef=20, eb=25, hf=10 + 25 * land, kf=10 + 45 * land,
             hb=5 + 20 * land, kb=12 + 45 * land, sq=1 + .07 * (u - .5), mouth='grin', neck=-6)
    p.update(kw); return p


def cheer(t, **kw):
    u = max(0, math.sin(TAU * t * 1.8))
    p = pose(sf=160 + 15 * u, sb=150 + 15 * u, ef=10, eb=15, air=.035 * u, sq=1 + .04 * u, mouth='grin', neck=-8, lean=-3)
    p.update(kw); return p


def laugh(t, **kw):
    b = math.sin(TAU * t * 2.3)
    p = pose(rf='belly', rb='belly', lean=-6 + 7 * b, neck=-12 + 6 * b, sf=25, ef=105, sb=18, eb=110, sq=1 + .025 * b, mouth='grin',
             hf=6, kf=8, hb=-4, kb=8)
    p.update(kw); return p


def cry(t, **kw):
    b = math.sin(TAU * t * 1.6)
    p = pose(rf='face', rb='face', lean=12, neck=26 + 3 * b, sf=40, ef=128, sb=30, eb=125, dy=.004 * b, sq=.97 + .012 * b, mouth='frown', look=.3)
    p.update(kw); return p


def sad(t, **kw):
    b = math.sin(TAU * t * .3)
    p = pose(lean=10, neck=24, sf=2, ef=6, sb=-2, eb=6, sq=.97 + .006 * b, mouth='frown', look=.35)
    p.update(kw); return p


def scared(t, **kw):
    sh = math.sin(TAU * t * 8.5)
    p = pose(lean=-6, hf=20, kf=32, hb=12, kb=32, sf=70, ef=105, sb=60, eb=115, dx=.0035 * sh, sq=.95,
             mouth='wavy', look=.25, neck=6)
    p.update(kw); return p


def think(t, **kw):
    tap = max(0, math.sin(TAU * t * 1.2)) ** 3
    p = pose(rf='chin', sf=68, ef=138 + 6 * tap, sb=30, eb=95, neck=-8 + 3 * math.sin(TAU * t * .3), lean=-2, look=.65,
             mouth='flat', rot=.6 * math.sin(TAU * t * .25))
    p.update(kw); return p


def wave(t, **kw):
    p = idle(t); p.update(sf=160, ef=22 + 28 * math.sin(TAU * t * 2.2), mouth='smile', neck=-4, look=.4)
    p.update(kw); return p


def point(t, **kw):
    p = idle(t); p.update(sf=88, ef=4, lean=5, neck=-3, look=.9, sb=-10)
    p.update(kw); return p


def look_around(t, **kw):
    p = idle(t); lk = .5 + .5 * math.sin(TAU * t * .35)
    p.update(look=lk, neck=4 * math.sin(TAU * t * .7), rf='brow', lean=3)
    p.update(kw); return p


def dizzy(t, **kw):
    w = TAU * t * .9
    p = pose(rot=7 * math.sin(w), dx=.02 * math.cos(w), lean=5 * math.sin(w / 2), neck=12 * math.sin(w + 1),
             sf=25 + 18 * math.sin(w + 2), sb=20 + 18 * math.sin(w), ef=30, eb=30, kf=22, kb=22, hf=12, hb=-6,
             mouth='wavy', look=.3 + .3 * math.sin(w))
    p.update(kw); return p


def knock(t, **kw):
    k = max(0, math.sin(TAU * t * 2.4)) ** 2
    p = pose(sf=72, ef=95 - 55 * k, lean=5 + 2 * k, sb=-5, look=.95, neck=-2)
    p.update(kw); return p


def eat(t, **kw):
    k = .5 - .5 * math.cos(TAU * t * .9)
    p = pose(rf='mouth', rfw=smooth(k), sf=26, ef=70, sb=20, eb=80, neck=lerp(2, -3, k), mouth='o' if k > .8 else 'line',
             talk=0 if k > .8 else .5, look=.7)
    p.update(kw); return p


def drink(t, **kw):
    s = math.sin(TAU * t * .5)
    p = pose(rf='mouth', sf=42, ef=138, sb=10, eb=40, neck=-18 - 4 * s, lean=-4, look=.8, mouth='o')
    p.update(kw); return p


def read(t, **kw):
    fl = max(0, noise1(t * .4, 3)) * 12
    p = pose(sf=36 + fl, ef=84, sb=30, eb=82, neck=18 + 2 * math.sin(TAU * t * .2), look=.75, mouth='line')
    p.update(kw); return p


def dua(t, **kw):
    """Руки подняты в мольбе (уважительно, без юмора)."""
    b = math.sin(TAU * t * .25)
    p = pose(sf=34, ef=100, sb=30, eb=102, neck=10, lean=3, sq=1 + .005 * b, look=.6, mouth='line')
    p.update(kw); return p


def sweep(t, **kw):
    s = math.sin(TAU * t * .9)
    p = pose(lean=24 + 4 * s, sf=32 + 22 * s, ef=22, sb=42 + 22 * s, eb=30, hf=14, kf=16, hb=-14, kb=12, look=.8, neck=10)
    p.update(kw); return p


def dig(t, **kw):
    s = math.sin(TAU * t * .8)
    p = pose(lean=30 + 14 * s, sf=52 + 30 * s, sb=42 + 30 * s, ef=30, eb=34, hf=18, kf=24 + 14 * s, hb=-12, kb=22 + 10 * s, neck=12)
    p.update(kw); return p


def push(t, cad=.5, **kw):
    p = walk(t, cad, 15); p.update(lean=32, sf=78, ef=14, sb=72, eb=18, hb=p['hb'] - 22, neck=-6, mouth='flat')
    p.update(kw); return p


def pull(t, cad=.5, **kw):
    p = walk(-t, cad, 12); p.update(lean=-20, sf=76, ef=8, sb=70, eb=12, hf=p['hf'] + 18, neck=-4, mouth='flat')
    p.update(kw); return p


def sit(t, seat=.25, **kw):
    """Сидит на стуле/скамье (seat — высота сиденья в долях роста, см. char.seat_height())."""
    b = math.sin(TAU * t * .28)
    p = pose(sw=1, seat=seat, hf=88, kf=88, hb=82, kb=86, sf=18, ef=68 + 2 * b, sb=12, eb=70, lean=2 + 1.5 * b,
             sq=1 + .006 * b, look=.45 + .1 * noise1(t * .3, 2))
    p.update(kw); return p


def sit_talk(t, seat=.25, **kw):
    p = sit(t, seat); p.update(sf=30 + 22 * noise1(t * 1.2, 1), ef=60 + 30 * noise1(t, 3), talk=1.0, neck=3 * noise1(t * 1.5, 4))
    p.update(kw); return p


def sit_floor(t, **kw):
    """Сидит на полу скрестив ноги (на ковре, в маджлисе)."""
    b = math.sin(TAU * t * .28)
    p = pose(hf=86, kf=172, hb=80, kb=176, ff=80, fb=80, sf=28, ef=58, sb=18, eb=60, lean=4 + 1.5 * b, sq=1 + .006 * b, look=.5)
    p.update(kw); return p


def sit_heels(t, **kw):
    """Сидит на коленях/пятках."""
    b = math.sin(TAU * t * .28)
    p = pose(hf=84, kf=176, hb=80, kb=178, sf=24, ef=62, sb=16, eb=60, lean=3 + 1.2 * b, sq=1 + .006 * b,
             ff=-75, fb=-75, look=.5)
    p.update(kw); return p


def sleep(t, **kw):
    """Лежит на спине и спит (дыхание)."""
    b = math.sin(TAU * t * .22)
    p = pose(rot=-90, hf=6, kf=12, hb=2, kb=14, sf=20, ef=40, sb=8, eb=30, sq=1 + .015 * b, mouth='o', look=.25)
    p.update(kw); return p


def lie_down_face(t, **kw):
    """Лежит ничком после падения, ноги чуть подрыгивают."""
    w = math.sin(TAU * t * 1.4)
    p = pose(rot=90, sf=172, ef=6, sb=176, eb=8, hf=0, kf=55 + 15 * w, hb=-4, kb=70 - 15 * w, mouth='wavy', look=.4, ff=10)
    p.update(kw); return p


def lie_down_back(t, **kw):
    """Лежит на спине после падения, ноги подняты."""
    w = math.sin(TAU * t * 1.2)
    p = pose(rot=-90, hf=50 + 6 * w, kf=40, hb=38 - 6 * w, kb=50, sf=40, ef=30, sb=20, eb=30, mouth='wavy', look=.3)
    p.update(kw); return p


def crawl(t, cad=.7, **kw):
    s = math.sin(TAU * t * cad)
    p = pose(rot=72, lean=0, neck=-48, sf=106 + 18 * s, sb=106 - 18 * s, ef=0, eb=0, hf=82 - 14 * s, kf=96,
             hb=82 + 14 * s, kb=96, hc=1.0, look=.8, ff=-60, fb=-60)
    p.update(kw); return p


def shiver_cold(t, **kw):
    sh = math.sin(TAU * t * 7)
    p = pose(sf=55, ef=125, sb=50, eb=125, lean=8, neck=12, dx=.003 * sh, kf=10, kb=10, sq=.96, mouth='wavy')
    p.update(kw); return p


def cross_arms(t, **kw):
    b = math.sin(TAU * t * .3); tap = max(0, math.sin(TAU * t * 1.6))
    p = pose(sf=42, ef=122, sb=46, eb=118, neck=4, lean=-2 + b, ff=12 * tap, mouth='frown', look=.5)
    p.update(kw); return p


def proud(t, **kw):
    b = math.sin(TAU * t * .3)
    p = pose(lean=-7, sf=-22, ef=110, sb=-25, eb=105, neck=-10, mouth='smirk', sq=1.02 + .005 * b, look=.6)
    p.update(kw); return p


def shy(t, **kw):
    s = math.sin(TAU * t * .6)
    p = pose(neck=20, sf=-28, ef=85, sb=-30, eb=82, rot=1.5 * s, lean=4, mouth='smile', look=.25, ff=-15 * max(0, s))
    p.update(kw); return p


def facepalm(t, **kw):
    p = pose(rf='brow', sf=82, ef=128, neck=18, lean=8, sb=0, eb=10, mouth='wavy', look=.5,
             rot=.8 * math.sin(TAU * t * .5))
    p.update(kw); return p


def shrug(t, **kw):
    p = pose(sf=18, ef=82, sb=24, eb=72, neck=-10, dy=-.006, mouth='flat', lean=-3, look=.35)
    p.update(kw); return p


# ---------------------------------------------------------------- разовые действия
_jump = Keys([(0, {}),
              (.28, dict(lean=18, hf=45, kf=80, hb=40, kb=80, sf=-35, sb=-45, ef=20, sq=.9, neck=8), 'out'),
              (.38, dict(lean=2, hf=5, kf=5, hb=-5, kb=8, sf=165, sb=150, ef=5, sq=1.12, ff=-25, fb=-25, mouth='o'), 'out'),
              (.62, dict(hf=50, kf=85, hb=30, kb=90, sf=140, sb=120, sq=1.0, mouth='grin')),
              (.86, dict(hf=20, kf=20, hb=10, kb=25, sf=70, sb=60, sq=1.04, mouth='grin')),
              (.94, dict(lean=15, hf=45, kf=80, hb=40, kb=80, sf=40, sb=20, sq=.85, mouth='grin'), 'in'),
              (1.3, dict(mouth='smile'), 'back')])


def jump(t, height=.35, **kw):
    p = _jump(t)
    if .38 < t < .92: u = (t - .38) / .54; p['air'] = height * 4 * u * (1 - u)
    p.update(kw); return p


_trip = Keys([(0, dict(hf=20, kf=10, hb=-20, kb=20, lean=4)),
              (.15, dict(lean=25, hf=-5, kf=10, hb=-35, kb=55, sf=60, sb=80, ef=30, mouth='o')),
              (.35, dict(lean=35, rot=25, sf=150, sb=170, ef=20, eb=40, hf=10, kf=30, hb=-40, kb=30, mouth='o', sq=1.05)),
              (.6, dict(rot=88, sf=170, sb=175, ef=5, eb=5, hf=0, kf=10, hb=-5, kb=15, mouth='o'), 'in'),
              (.66, dict(rot=90, sq=.84, kf=75, kb=95, sf=176, sb=178, mouth='wavy', ff=20), 'out'),
              (.85, dict(rot=90, sq=1.0, kf=40, kb=55, sf=172, sb=176, mouth='wavy')),
              (1.05, dict(rot=90, kf=60, kb=75, sf=172, sb=176, mouth='wavy', ff=10))])


def trip_fall(t, **kw):
    """Споткнулся и шлёпнулся ничком (удар на ~0.63 с). Дальше: lie_down_face → get_up."""
    p = _trip(t); p.update(kw); return p


_slip = Keys([(0, {}),
              (.12, dict(hf=70, kf=0, hb=50, kb=0, rot=-20, sf=120, sb=150, mouth='o', air=.05)),
              (.3, dict(rot=-60, air=.18, hf=80, hb=60, sf=160, sb=170, ef=30, mouth='o'), 'out'),
              (.55, dict(rot=-88, air=0, hf=60, kf=20, hb=45, sf=150, sb=150, mouth='o'), 'in'),
              (.62, dict(rot=-90, sq=.86, hf=75, kf=10, hb=70, kb=8, sf=120, sb=100, mouth='wavy'), 'out'),
              (.8, dict(rot=-90, hf=55, kf=30, hb=45, kb=40, sf=60, sb=40, mouth='wavy')),
              (1.1, dict(rot=-90, hf=50, kf=40, hb=38, kb=50, sf=40, ef=30, sb=20, eb=30, mouth='wavy'))])


def slip_back(t, **kw):
    """Поскользнулся и упал на спину (удар ~0.6 с). Дальше: lie_down_back → get_up_back."""
    p = _slip(t); p.update(kw); return p


_getup = Keys([(0, dict(rot=90, sf=172, ef=6, sb=176, eb=8, kf=55, kb=70, mouth='wavy')),
               (.45, dict(rot=58, sf=95, ef=0, sb=92, eb=0, hf=10, kf=95, hb=0, kb=100, hc=1, neck=-20, mouth='flat')),
               (.95, dict(rot=8, lean=22, hf=80, kf=88, hb=-8, kb=100, sf=45, ef=30, sb=20, eb=20, hc=0, mouth='flat')),
               (1.35, dict(lean=10, hf=18, kf=28, hb=-5, kb=18, sf=20, sb=10)),
               (1.7, dict(mouth='line'))])


def get_up(t, **kw):
    """Поднимается из положения ничком."""
    p = _getup(t); p.update(kw); return p


_getup_b = Keys([(0, dict(rot=-90, hf=50, kf=40, hb=38, kb=50, sf=40, ef=30, sb=20, eb=30, mouth='wavy')),
                 (.5, dict(rot=-20, lean=10, hf=85, kf=60, hb=80, kb=70, sf=-30, ef=0, sb=-40, eb=0, hc=1, mouth='flat')),
                 (1.0, dict(rot=8, lean=24, hf=80, kf=90, hb=-8, kb=100, sf=45, ef=30, sb=20, hc=0)),
                 (1.4, dict(lean=10, hf=18, kf=28, hb=-5, kb=18, sf=20, sb=10)),
                 (1.75, dict(mouth='line'))])


def get_up_back(t, **kw):
    """Поднимается с положения на спине."""
    p = _getup_b(t); p.update(kw); return p


def dust_off(t, **kw):
    """Отряхивается после падения (1.2 с)."""
    k = math.sin(TAU * t * 3) * (1 - clamp01(t / 1.2))
    p = pose(lean=14 + 4 * k, sf=50 + 25 * k, ef=40, sb=30 - 20 * k, eb=50, neck=14, mouth='flat', look=.6)
    if t > 1.2: p = blend(p, idle(t), clamp01((t - 1.2) / .3))
    p.update(kw); return p


def sit_down(t, seat=.25, **kw):
    """Садится на стул/скамью (1.2 с)."""
    p = Keys([(0, {}), (.5, dict(lean=25, hf=50, kf=60, hb=45, kb=60, sf=40, sb=30, ef=30, sw=.55, seat=seat)),
              (.9, dict(lean=5, hf=88, kf=88, hb=82, kb=86, sf=15, sb=10, ef=60, eb=60, sw=1, sq=.96, seat=seat), 'out'),
              (1.2, dict(hf=88, kf=88, hb=82, kb=86, sf=18, ef=68, sb=12, eb=70, lean=2, sw=1, seat=seat))])(t)
    p.update(kw); return p


def stand_up(t, seat=.25, **kw):
    """Встаёт со стула (1.0 с)."""
    p = Keys([(0, dict(hf=88, kf=88, hb=82, kb=86, sf=18, ef=68, sb=12, eb=70, lean=2, sw=1, seat=seat)),
              (.4, dict(lean=30, hf=70, kf=80, hb=65, kb=80, sf=50, ef=30, sb=40, sw=.9, seat=seat)),
              (.75, dict(lean=8, hf=10, kf=12, hb=-5, kb=10, sf=10, sw=0, sq=1.04, seat=seat), 'out'),
              (1.0, dict(seat=seat))])(t)
    p.update(kw); return p


def sit_floor_down(t, **kw):
    """Садится на пол скрестив ноги (1.4 с)."""
    p = Keys([(0, {}), (.55, dict(lean=20, hf=60, kf=110, hb=50, kb=110, sf=50, sb=40, ef=30)),
              (1.1, dict(hf=86, kf=172, hb=80, kb=176, ff=80, fb=80, sf=28, ef=58, sb=18, eb=60, lean=4, sq=.96), 'out'),
              (1.4, dict(hf=86, kf=172, hb=80, kb=176, ff=80, fb=80, sf=28, ef=58, sb=18, eb=60, lean=4))])(t)
    p.update(kw); return p


def surprise(t, **kw):
    """Вздрогнул от неожиданности (0.9 с, пик 0.25 с)."""
    p = Keys([(0, {}), (.12, dict(lean=6, kf=20, kb=20, hf=12, hb=8, sq=.94)),
              (.25, dict(sq=1.15, air=.07, lean=-12, sf=150, sb=140, ef=20, eb=25, mouth='o', neck=-10), 'out'),
              (.5, dict(sq=.93, lean=-6, sf=70, sb=60, ef=60, eb=60, mouth='o'), 'in'),
              (.9, dict(lean=-5, sf=62, ef=64, sb=50, eb=60, mouth='o'), 'back')])(t)
    p.update(kw); return p


def double_take(t, **kw):
    """«Двойной взгляд»: отвернулся, потом резко обратно (1.4 с, пик 0.55 с)."""
    p = Keys([(0, dict(look=.5)), (.3, dict(look=.1, neck=4)),
              (.55, dict(look=1.0, sq=1.12, dy=-.03, mouth='o', lean=-8, sf=40, ef=70), 'snap'),
              (1.4, dict(look=.9, mouth='o', lean=-4, sf=30, ef=60), 'back')])(t)
    p.update(kw); return p


def pick_up(t, **kw):
    """Наклоняется и поднимает предмет с земли (1.4 с, касание 0.5–0.8 с). Держит предмет в передней руке."""
    p = Keys([(0, {}), (.5, dict(lean=68, hf=32, kf=36, hb=22, kb=40, sf=4, ef=4, sb=-10, eb=10, neck=10, look=.8)),
              (.8, dict(lean=66, hf=32, kf=36, hb=22, kb=40, sf=6, ef=8, sb=-10, eb=10, neck=10, look=.8)),
              (1.4, dict(sf=42, ef=70, look=.6), 'back')])(t)
    p.update(kw); return p


def give(t, **kw):
    """Протягивает предмет передней рукой (1.0 с)."""
    p = Keys([(0, {}), (.6, dict(hf=16, kf=8, hb=-12, kb=10, lean=10, sf=82, ef=10, look=.9, mouth='smile'), 'back'),
              (1.0, dict(hf=16, kf=8, hb=-12, kb=10, lean=8, sf=80, ef=12, look=.9, mouth='smile'))])(t)
    p.update(kw); return p


def receive(t, **kw):
    """Принимает предмет двумя руками (1.0 с)."""
    p = Keys([(0, {}), (.55, dict(sf=72, ef=30, sb=66, eb=34, lean=8, look=.9, mouth='smile'), 'out'),
              (1.0, dict(sf=50, ef=70, sb=45, eb=72, lean=0, mouth='smile'))])(t)
    p.update(kw); return p


def throw(t, **kw):
    """Бросает (0.9 с, отпускание ~0.42 с)."""
    p = Keys([(0, {}), (.3, dict(sf=-60, ef=70, lean=-10, hf=18, hb=-14, sb=40, neck=-4), 'out'),
              (.42, dict(sf=150, ef=0, lean=15, hf=14, hb=-20, sb=-20), 'snap'),
              (.9, dict(sf=60, ef=20, lean=6, hf=12, hb=-16), 'smooth')])(t)
    p.update(kw); return p


def catch(t, **kw):
    """Ловит (1.0 с, поимка ~0.45 с): руки вперёд, удар, отшатнулся."""
    p = Keys([(0, {}), (.35, dict(sf=82, ef=10, sb=78, eb=12, lean=6, mouth='o')),
              (.45, dict(sf=60, ef=60, sb=55, eb=64, lean=-12, sq=.9, dx=-.04, mouth='o'), 'snap'),
              (1.0, dict(sf=50, ef=72, sb=46, eb=74, lean=-2, dx=-.05, mouth='smile'), 'back')])(t)
    p.update(kw); return p


def knockback(t, **kw):
    """Получил толчок/врезался: отлетает назад и пружинит (0.9 с)."""
    p = Keys([(0, {}), (.12, dict(rot=-22, dx=-.08, air=.05, sf=110, sb=130, ef=30, mouth='o', sq=1.08), 'snap'),
              (.4, dict(rot=-8, dx=-.16, air=0, sq=.9, sf=60, sb=70, mouth='o'), 'in'),
              (.9, dict(dx=-.17, mouth='wavy'), 'back')])(t)
    p['rot'] += damped(t - .4, 4, 3, 5)
    p.update(kw); return p


def tumble(t, **kw):
    """Кувырок вперёд (1.0 с)."""
    u = smooth(t / 1.0)
    p = pose(rot=360 * u, hf=lerp(0, 90, math.sin(math.pi * u)), kf=lerp(0, 140, math.sin(math.pi * u)),
             hb=lerp(0, 85, math.sin(math.pi * u)), kb=lerp(0, 140, math.sin(math.pi * u)),
             sf=lerp(9, 70, math.sin(math.pi * u)), ef=90, sb=60, eb=90, neck=30 * math.sin(math.pi * u),
             mouth='o' if .1 < u < .9 else 'grin')
    p.update(kw); return p


def stretch_yawn(t, **kw):
    """Потягивается и зевает (2.0 с)."""
    p = Keys([(0, {}), (.7, dict(sf=172, sb=168, ef=10, eb=10, lean=-10, neck=-14, sq=1.05, mouth='o', ff=-20, fb=-20)),
              (1.4, dict(sf=175, sb=170, ef=8, eb=8, lean=-12, neck=-16, sq=1.06, mouth='o', ff=-25, fb=-25)),
              (2.0, dict(mouth='line'), 'smooth')])(t)
    p.update(kw); return p


def wipe_sweat(t, **kw):
    """Вытирает пот со лба (1.2 с) — «фух, обошлось»."""
    p = Keys([(0, dict(rf='brow', rfw=0)), (.35, dict(rf='brow', rfw=1, neck=6, mouth='flat')),
              (.75, dict(rf='forehead', rfw=1, neck=4, mouth='flat'), 'smooth'),
              (1.2, dict(rf='forehead', rfw=0, mouth='smile', sf=20, ef=20))])(t)
    p.update(kw); return p


def bow_greet(t, **kw):
    """Лёгкий наклон головы при приветствии, рука к груди (1.2 с)."""
    p = Keys([(0, dict(rf='chest', rfw=0)), (.5, dict(rf='chest', rfw=1, neck=18, lean=10, mouth='smile')),
              (.8, dict(rf='chest', rfw=1, neck=18, lean=10, mouth='smile')),
              (1.2, dict(rf='chest', rfw=0, mouth='smile', sf=20, ef=60))])(t)
    p.update(kw); return p


def oops_freeze(t, **kw):
    """Замер в нелепой позе «ой» (0.6 с) — пауза перед кульминацией шутки."""
    p = Keys([(0, {}), (.15, dict(sf=110, ef=40, sb=-40, eb=60, hf=30, kf=50, hb=-10, kb=10, lean=-6, mouth='o',
                                 sq=1.04, ff=-10), 'snap'),
              (.6, dict(sf=112, ef=42, sb=-42, eb=60, hf=30, kf=50, hb=-10, kb=10, lean=-6, mouth='o', sq=1.04, ff=-10))])(t)
    p.update(kw); return p


def bump_head(t, **kw):
    """Ударился головой/врезался лбом и сел (1.4 с, удар 0.15 с)."""
    p = Keys([(0, dict(lean=6)), (.15, dict(rot=-12, sq=.88, mouth='o', sf=60, sb=70), 'snap'),
              (.55, dict(rot=-4, hf=86, kf=162, hb=80, kb=168, rf='top', sb=18, eb=60, mouth='wavy', neck=10), 'in'),
              (1.4, dict(hf=86, kf=162, hb=80, kb=168, rf='top', sb=18, eb=60, mouth='wavy', neck=10))])(t)
    p.update(kw); return p


# ---------------------------------------------------------------- реестр
CLIPS = {
    # имя: (функция, длительность или None для цикла, описание)
    'idle': (idle, None, 'стоит, дышит, слегка покачивается'),
    'talk': (talk, None, 'говорит с жестами (рот двигается)'),
    'walk': (walk, None, 'ходьба; cad – шагов-циклов в сек (0.6 медленно, 1.2 быстро); скорость anim.stride_speed'),
    'run': (run, None, 'бег'),
    'hurry': (hurry, None, 'торопливый семенящий шаг'),
    'tiptoe': (tiptoe, None, 'крадётся на цыпочках'),
    'carry': (carry, None, 'идёт и несёт что-то перед собой двумя руками'),
    'sad_walk': (sad_walk, None, 'грустно бредёт'),
    'hop': (hop, None, 'радостно подпрыгивает на месте'),
    'cheer': (cheer, None, 'ликует, руки вверх'),
    'laugh': (laugh, None, 'смеётся, держась за живот'),
    'cry': (cry, None, 'плачет, закрыв лицо руками'),
    'sad': (sad, None, 'грустит, голова опущена'),
    'scared': (scared, None, 'испугался, дрожит, сжался'),
    'think': (think, None, 'думает, рука у подбородка'),
    'wave': (wave, None, 'машет рукой'),
    'point': (point, None, 'показывает рукой вперёд'),
    'look_around': (look_around, None, 'осматривается, приложив руку ко лбу'),
    'dizzy': (dizzy, None, 'кружится голова, шатается (добавь fx.dizzy_stars)'),
    'knock': (knock, None, 'стучит в дверь'),
    'eat': (eat, None, 'ест, подносит руку ко рту'),
    'drink': (drink, None, 'пьёт из чашки (предмет в руке через held)'),
    'read': (read, None, 'читает книгу, держа двумя руками'),
    'dua': (dua, None, 'дуа: руки подняты в мольбе (только уважительно)'),
    'sweep': (sweep, None, 'подметает (метла в руках)'),
    'dig': (dig, None, 'копает лопатой'),
    'push': (push, None, 'толкает тяжёлое (ящик, тележку)'),
    'pull': (pull, None, 'тянет на себя (верёвку, упрямого осла)'),
    'sit': (sit, None, 'сидит на стуле/скамье; seat=char.seat_height()'),
    'sit_talk': (sit_talk, None, 'сидит и разговаривает'),
    'sit_floor': (sit_floor, None, 'сидит на полу, скрестив ноги'),
    'sit_heels': (sit_heels, None, 'сидит на коленях'),
    'sleep': (sleep, None, 'спит лёжа на спине'),
    'lie_down_face': (lie_down_face, None, 'лежит ничком (после trip_fall)'),
    'lie_down_back': (lie_down_back, None, 'лежит на спине, ноги вверх (после slip_back)'),
    'crawl': (crawl, None, 'ползёт на четвереньках (малыш, ищет под столом)'),
    'shiver_cold': (shiver_cold, None, 'мёрзнет, обнял себя'),
    'cross_arms': (cross_arms, None, 'руки скрещены, недоволен, постукивает ногой'),
    'proud': (proud, None, 'гордо выпятил грудь, руки на поясе (для порицаемой гордыни)'),
    'shy': (shy, None, 'смущается, руки за спиной'),
    'facepalm': (facepalm, None, 'рука ко лбу: «ой, что я наделал»'),
    'shrug': (shrug, None, 'пожимает плечами: «не знаю»'),
    'jump': (jump, 1.3, 'прыжок с замахом и приземлением; height – высота в долях роста'),
    'trip_fall': (trip_fall, 1.05, 'споткнулся и упал ничком (удар ~0.63 с)'),
    'slip_back': (slip_back, 1.1, 'поскользнулся и упал на спину (удар ~0.6 с)'),
    'get_up': (get_up, 1.7, 'встаёт после падения ничком'),
    'get_up_back': (get_up_back, 1.75, 'встаёт после падения на спину'),
    'dust_off': (dust_off, 1.5, 'отряхивается'),
    'sit_down': (sit_down, 1.2, 'садится на стул/скамью'),
    'stand_up': (stand_up, 1.0, 'встаёт со стула'),
    'sit_floor_down': (sit_floor_down, 1.4, 'садится на пол'),
    'surprise': (surprise, .9, 'вздрогнул от неожиданности'),
    'double_take': (double_take, 1.4, 'двойной взгляд: «что?!»'),
    'pick_up': (pick_up, 1.4, 'поднимает предмет с земли'),
    'give': (give, 1.0, 'протягивает предмет'),
    'receive': (receive, 1.0, 'принимает предмет двумя руками'),
    'throw': (throw, .9, 'бросает'),
    'catch': (catch, 1.0, 'ловит'),
    'knockback': (knockback, .9, 'отлетает назад от толчка/столкновения'),
    'tumble': (tumble, 1.0, 'кувырок'),
    'stretch_yawn': (stretch_yawn, 2.0, 'потягивается, зевает'),
    'wipe_sweat': (wipe_sweat, 1.2, 'вытирает пот: «фух»'),
    'bow_greet': (bow_greet, 1.2, 'приветствие: рука к груди, лёгкий наклон головы'),
    'oops_freeze': (oops_freeze, .6, 'замер в нелепой позе «ой» (пауза перед шуткой)'),
    'bump_head': (bump_head, 1.4, 'врезался лбом и сел, держится за голову'),
}


def get(name):
    return CLIPS[name][0]


def catalog():
    for k, (f, d, desc) in CLIPS.items():
        print('%-15s %-6s %s' % (k, ('%.2fs' % d) if d else 'цикл', desc))


class Sequence:
    """Цепочка клипов с плавными стыками.
    Sequence([('idle', 1.0), ('walk', 3.0, dict(cad=1.1)), ('trip_fall', None), ...], fade=.2)
    Длительность None = родная длительность разового клипа. Элемент может быть функцией вместо имени."""
    def __init__(self, items, fade=.2):
        self.items = []; t = 0.0
        for it in items:
            name, dur = it[0], it[1]; kw = it[2] if len(it) > 2 else {}
            fn = get(name) if isinstance(name, str) else name
            if dur is None: dur = CLIPS[name][1]
            self.items.append((t, dur, fn, kw, name)); t += dur
        self.dur, self.fade = t, fade

    def at(self, t):
        for t0, d, fn, kw, name in self.items:
            if t < t0 + d: return name, t - t0
        t0, d, fn, kw, name = self.items[-1]; return name, t - t0

    def __call__(self, t):
        idx = len(self.items) - 1
        for i, (t0, d, fn, kw, name) in enumerate(self.items):
            if t < t0 + d: idx = i; break
        t0, d, fn, kw, name = self.items[idx]; lt = t - t0
        p = fn(lt, **kw)
        if idx > 0 and lt < self.fade:
            pt0, pd, pfn, pkw, _ = self.items[idx - 1]
            prev = pfn(t - pt0, **pkw)
            p = blend(prev, p, smooth(lt / self.fade))
        return p
