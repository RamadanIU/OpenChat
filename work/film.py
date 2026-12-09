# -*- coding: utf-8 -*-
"""Сцены мультфильма «Козы на крыше бани». render(i, t) рисует сцену i в локальное время t."""
import json, math, re, skia
from draw import *

TL = json.load(open('timeline.json')); SC = json.load(open('scenes.json'))
FPS = TL['fps']; TR = TL['TR']

def letters(s): return len(re.findall(r'[А-Яа-яЁёA-Za-z0-9]', s))

class Loc:
    def __init__(self, e, text):
        self.t0 = e['t_start']; self.D = e['t_end'] - e['t_start']
        self.v0 = e['t_voice0'] - self.t0; self.v1 = e['t_voice1'] - self.t0
        self.S = [(x['t0'] - self.t0, x['t1'] - self.t0, x['text']) for x in e['sents']]
        self.g = (e['t_gag'] - self.t0) if 't_gag' in e else None
        self.text = text
        self.off = []; pos = 0
        for a, b, s in self.S:
            k = text.find(s, pos); self.off.append(k if k >= 0 else pos); pos = (k if k >= 0 else pos) + len(s)
    def s(self, j): return self.S[j][0]
    def e(self, j): return self.S[j][1]
    def at(self, phrase, frac=0.0, n=1):
        """время, когда звучит phrase (frac — доля внутри фразы)"""
        k = -1
        for _ in range(n): k = self.text.find(phrase, k + 1)
        if k < 0: raise KeyError(phrase)
        for j in range(len(self.S) - 1, -1, -1):
            if self.off[j] <= k: break
        a, b, s = self.S[j]; inner = k - self.off[j]
        f = (letters(s[:inner]) + letters(phrase) * frac) / max(1, letters(s))
        return a + clamp01(f) * (b - a)
    def span(self, p1, p2=None):
        a = self.at(p1); b = self.at(p2, 1.0) if p2 else self.at(p1, 1.0); return (a, b)

LOC = {e['i']: Loc(e, SC[e['i']]['text']) for e in TL['scenes']}

def talk(t, *spans):
    for a, b in spans:
        if a <= t <= b: return 1.0
    return 0.0

def cam(c, x=960, y=540, z=1.0, shake=0.0, t=0.0):
    c.translate(W / 2 + shake * math.sin(t * 47), H / 2 + shake * math.cos(t * 39)); c.scale(z, z); c.translate(-x, -y)

SKY = {'predawn': ('1B2550', '44558C'), 'dawn': ('51679E', 'F2C9A0'), 'morning': ('9ACDEB', 'F7EBD5'), 'day': ('86C1E6', 'EAF4F2'),
       'evening': ('6C5D9A', 'F3B27A'), 'sunset': ('4E4583', 'F59A5A'), 'night': ('121A3A', '2C3A6A'), 'cold': ('6F7E93', 'B9C3CC')}
GROUND = hx('7FB06A'); PATH = hx('E6D2A8')

def outdoor(c, t, mood, far_mosque=True, clouds=True, hill_y=640, x_shift=0):
    a, b = SKY[mood]; sky(c, hx(a), hx(b), -300, 760)
    if mood in ('predawn', 'night'):
        stars(c, 70, a=1.0, t=t); moon(c, 1500, 170, 46)
    elif mood in ('dawn',):
        sun(c, 1400, 640, 80, hx('FFD7A0'))
    elif mood in ('sunset', 'evening'):
        sun(c, 1500, 560, 90, hx('FFC27A'))
    else:
        sun(c, 1600, 150, 60)
    if clouds and mood not in ('predawn', 'night'):
        for k in range(3): cloud(c, ((k * 700 + t * 12) % 2600) - 400, 150 + k * 60, 0.9 + 0.2 * k, (255, 255, 255, 0.85))
    hills(c, hill_y - 40, mix(hx('8DB87A'), hx(b), 0.45), amp=70, seed=5, x_off=-x_shift * 0.2)
    if far_mosque:
        c.save(); c.translate(-x_shift * 0.25, 0); mosque(c, 260, hill_y - 20, 0.28); c.restore()
    hills(c, hill_y, hx('8DB87A'), amp=50, seed=2, x_off=-x_shift * 0.4)

def rooster(c, x, y, s=1.0, sleep=True, t=0.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    fill(c, ov(0, -40, 40, 30), hx('C8413B'), sh=0.4)
    tail = skia.Path(); tail.moveTo(-30, -50); tail.cubicTo(-80, -110, -90, -40, -36, -30); tail.close(); fill(c, tail, hx('2F6E4F'), sh=0.3)
    if sleep: fill(c, circ(26, -46, 16), hx('C8413B'), sh=0.3)
    else:
        fill(c, circ(30, -78, 16), hx('C8413B'), sh=0.3); c.drawPath(poly([(22, -96), (30, -110), (38, -96)]), P(hx('E8413B')))
    c.drawLine(-6, -12, -6, 0, P(hx('E8B931'), stroke=4)); c.drawLine(8, -12, 8, 0, P(hx('E8B931'), stroke=4))
    c.restore()

def washbasin(c, x, ground, pour=0.0, t=0.0):
    fill(c, rr(x - 70, ground - 150, x + 70, ground, 6), shade(PAL['wood'], 0.8))
    fill(c, ov(x, ground - 160, 80, 20), hx('B8C2C8'))
    fill(c, rr(x - 26, ground - 300, x + 26, ground - 230, 10), hx('9AA6AD'))
    c.drawLine(x, ground - 230, x, ground - 215, P(hx('9AA6AD'), stroke=8))
    if pour > 0:
        for k in range(5):
            yy = ground - 212 + ((t * 300 + k * 12) % 50); c.drawCircle(x + wob(t, 3, 1.5, k), yy, 3.5, P((170, 210, 240, 0.9), raw=True))

def kettle(c, x, ground, lid=0.0):
    fill(c, ov(x, ground - 40, 60, 42), hx('C8413B'))
    c.drawPath(poly([(x + 50, ground - 50), (x + 90, ground - 80), (x + 92, ground - 70), (x + 56, ground - 30)]), P(hx('C8413B')))
    c.save(); c.translate(x - 30, ground - 78); c.rotate(-60 * lid); fill(c, ov(30, 0, 34, 10), shade(hx('C8413B'), 0.85), sh=0.3); c.restore()
    a = skia.Path(); a.addArc(skia.Rect(x - 40, ground - 120, x + 40, ground - 50), 200, 140); c.drawPath(a, P(hx('3A2A22'), stroke=6))

def oven(c, x, ground, fire=1.0, t=0.0, trays=0):
    fill(c, rr(x - 220, ground - 420, x + 220, ground, 12), hx('F1EADB'))
    fill(c, rr(x - 120, ground - 300, x + 120, ground - 120, 60), hx('3A2A22'))
    if fire > 0:
        glow(c, x, ground - 200, 160, hx('FFB25A'), 0.55 * fire)
        for k in range(4):
            fh = 40 + 15 * math.sin(t * 6 + k)
            c.drawPath(ov(x - 60 + k * 40, ground - 150 - fh / 2, 16, fh / 2), P(hx('F2A03D')))
    c.drawPath(rr(x - 230, ground - 440, x + 230, ground - 410, 8), P(hx('D9CDB5')))

def tray(c, x, y, n, s=1.0, hot=0.0, t=0.0):
    fill(c, rr(x - 150 * s, y - 10 * s, x + 150 * s, y + 10 * s, 5), hx('8A97A3'), sh=0.4)
    for k in range(n):
        cx = x - 120 * s + (k % 5) * 60 * s; cy = y - 12 * s - (k // 5) * 30 * s
        fill(c, poly([(cx - 24 * s, cy), (cx + 24 * s, cy), (cx, cy - 34 * s)]), hx('D4913F'), sh=0.3)
    if hot > 0:
        for k in range(3):
            ph = (t * 0.4 + k / 3) % 1; c.drawCircle(x - 60 + k * 60, y - 60 - ph * 80, 10 + 12 * ph, P((255, 255, 255, 0.45 * (1 - ph) * hot), raw=True))

def shelf(c, x, y, w=260):
    fill(c, rr(x - w / 2, y - 12, x + w / 2, y + 6, 3), shade(PAL['wood'], 0.8))
    for sd in (-1, 1): c.drawPath(poly([(x + sd * (w / 2 - 30), y + 6), (x + sd * (w / 2 - 30), y + 50), (x + sd * (w / 2 - 70), y + 6)]), P(shade(PAL['wood'], 0.7)))

def door(c, x, ground, open_=0.0, w=180, h=400, light=None):
    fill(c, rr(x - w / 2 - 14, ground - h - 14, x + w / 2 + 14, ground, 4), shade(PAL['wood'], 0.7))
    c.drawPath(rr(x - w / 2, ground - h, x + w / 2, ground, 2), P(light or hx('2A2228')))
    if open_ < 1:
        dw = w * (1 - open_)
        fill(c, rr(x - w / 2, ground - h, x - w / 2 + dw, ground, 3), shade(PAL['wood'], 0.95), sh=0.6)
        if dw > 40: c.drawPath(circ(x - w / 2 + dw - 24, ground - h / 2, 8), P(PAL['hay']))

def kitchen(c, t, mood='evening', dim=0.0, gate_goat=0.0, win_light=None):
    interior(c, wall=hx('D2A06B'), floor=hx('8E6040'), floor_y=830)
    gl = win_light or {'evening': hx('F5B27A'), 'night': hx('2C3A6A'), 'predawn': hx('3E4F86'), 'dawn': hx('F2C9A0')}.get(mood, hx('BFE3F2'))
    window(c, 1480, 420, 300, 300, light=gl, inside=True, curtain=hx('F1E4C8'))
    # за окном: калитка
    c.save(); c.clipPath(rr(1330, 270, 1630, 570, 4), doAntiAlias=True)
    c.drawRect(skia.Rect(1330, 480, 1630, 570), P(mix(GROUND, gl, 0.4)))
    gate(c, 1420, 560, 0.0, string=False, latch=True, h=110)
    if gate_goat > 0:
        goat(c, 'bubenchik', 1600 - 60 * gate_goat, 560, face=-1, t=t, scale=0.55, head=-10 + 15 * math.sin(t * 3) * gate_goat)
    c.restore()
    fill(c, rr(140, 300, 420, 340, 4), shade(PAL['wood'], 0.8));
    for k in range(3): fill(c, ov(190 + k * 90, 280, 30, 22), [PAL['red'], PAL['teal'], PAL['hay']][k], sh=0.3)
    lamp(c, 960, 160, t, on=True)

def dinar_room(c, t, mood='night', light=None):
    interior(c, wall=hx('B9875A'), floor=hx('7E5638'), floor_y=830)
    gl = {'night': hx('1C2650'), 'predawn': hx('3E4F86'), 'day': hx('CDEBFA'), 'dawn': hx('F2C9A0')}[mood]
    window(c, 1450, 400, 260, 260, light=gl, inside=True, curtain=hx('3F7F7A'))
    if mood == 'night':
        c.save(); c.clipPath(rr(1320, 270, 1580, 530, 4), doAntiAlias=True); stars(c, 12, seed=8, t=t); moon(c, 1520, 330, 26); c.restore()

def lineup(c, who_list, t):
    for (who, x, y, face, pose, tk, mouth) in who_list:
        figure(c, who, x, y, face=face, pose=pose, t=t, talk=tk, mouth=mouth)

# ====================== СЦЕНЫ ======================

def sc_title(c, t, D):
    outdoor(c, t, 'dawn')
    ground_strip(c, 760, GROUND, PATH)
    house(c, 520, 780, chimney_smoke=1, t=t, light=hx('FFD98A'))
    bathhouse(c, 1350, 800, t=t)
    birch(c, 960, 800, 480, t=t, s=0.9)
    fence(c, -50, 900, 850, 110); haystack(c, 1720, 860, 240, 190)
    for k, n in enumerate(GOAT_ORDER):
        goat(c, n, 200 + k * 150 + t * 20, 1010, face=1, t=t + k, walk=0.6, scale=0.6)
    k = ease_back(seg(t, 0.5, 1.4))
    c.save(); c.translate(960, 460 - (1 - k) * 60); c.scale(lerp(0.85, 1, k), lerp(0.85, 1, k))
    a = clamp01(seg(t, 0.4, 1.0))
    pl = rr(-620, -120, 620, 120, 18)
    if a > 0:
        fill(c, pl, (61, 124, 201, a)); c.drawPath(rr(-596, -96, 596, 96, 12), P((251, 247, 238, a), stroke=5))
        for sd in (-1, 1): tulip(c, sd * 540, 30, 1.1, (200, 65, 59, a), leaf=(94, 158, 90, a))
        text(c, 'Козы на крыше бани', 0, 34, 92, (251, 247, 238, a))
    c.restore()
    # ставни распахиваются
    op = ease(seg(t, 0.0, 1.1))
    if op < 1:
        for sd in (-1, 1):
            w = W / 2 * (1 - op)
            x0 = 0 if sd < 0 else W - w
            fill(c, rr(x0, -20, x0 + w, H + 20, 6), PAL['teal'])
            if w > 200:
                cx = x0 + w / 2; c.drawPath(ov(cx, H / 2, w * 0.18, 180), P(PAL['white'])); tulip(c, cx, H / 2 + 30, 2.2, PAL['red'])

def sc0(c, t, L):
    pan = lerp(0, 700, ease(seg(t, 0, L.s(1))))
    z = 1.0 + 0.12 * ease(seg(t, L.s(2), L.D))
    camx = 960 + pan - 300 * ease(seg(t, L.s(2), L.D))
    c.save(); cam(c, camx, 540, z)
    outdoor(c, t, 'morning', x_shift=pan)
    ground_strip(c, 760, GROUND, PATH)
    house(c, 420, 780, chimney_smoke=1, t=t)
    house(c, 1150, 760, w=420, h=260, wall=shade(PAL['wood'], 1.1), roof=hx('4F7A6A'), t=t)
    birch(c, 1550, 800, 520, t=t)
    bathhouse(c, 2050, 820, t=t); woodpile(c, 1800, 840, 200, 3); haystack(c, 2380, 860, 260, 200)
    fence(c, -200, 900, 880, 110, t=t)
    # мечтательные пузыри-дразнилки
    for k, (ph, x, y) in enumerate((('крыше бани', 1950, 330), ('носок', 1250, 320))):
        ta = L.at(ph) - 0.3; a = ease_back(seg(t, ta, ta + 0.6)) * (1 - ease(seg(t, L.s(1) + 1.5, L.s(1) + 2.3)))
        if a > 0.01:
            c.save(); c.translate(x, y); c.scale(1.5 * a, 1.5 * a)
            thought_bubble(c, 0, 0, 200, 150)
            c.save(); c.clipPath(ov(0, 0, 190, 140), doAntiAlias=True)
            if k == 0:
                c.drawRect(skia.Rect(-200, -150, 200, 150), P(hx('CFE6F2')))
                bathhouse(c, 0, 140, 260, 120, t=t)
                goat(c, 'bubenchik', -40, bath_roof_y(-40, 0, 140, 260, 120) + 4, face=1, t=t, scale=0.45)
                goat(c, 'sultan', 50, bath_roof_y(50, 0, 140, 260, 120) + 4, face=-1, t=t, scale=0.4)
            else:
                c.drawRect(skia.Rect(-200, -150, 200, 150), P(hx('E9E4DA')))
                fridge(c, -10, 150, open_=1.0, light=1.0, w=160, h=300)
                sock(c, -20, 40, 1.2, ang=-10, shiver=math.sin(t * 40) * 3)
            c.restore(); c.restore()
    # Умар у забора
    ua = ease_out(seg(t, L.s(1) - 0.5, L.s(1) + 0.6))
    ux = lerp(camx - 1100, camx - 250, ua)
    arms = lerp(8, 120, ease_back(seg(t, L.at('видел'), L.at('видел') + 0.5)))
    pt = ease(seg(t, L.s(2), L.s(2) + 0.6))
    pose = pose_walk(ux / 30, 1 - ua) if ua < 1 else {}
    pose.update(arm_f=(lerp(arms, 100, pt), -10), arm_b=(-arms * (1 - pt), -10), curls=1.0, head=-5 * pt)
    figure(c, 'umar', ux, 990, face=1 if pt < 0.5 else -1, pose=pose, t=t, mouth='smile' if ua >= 1 else 'line')
    c.restore()

def sc1(c, t, L):
    z = 1.0 + 0.05 * seg(t, 0, L.D)
    c.save(); cam(c, 960, 540, z)
    interior(c, wall=hx('8E6A4A'))
    window(c, 1450, 400, 280, 280, light=hx('1C2650'), inside=True, curtain=hx('2F6E64'))
    c.save(); c.clipPath(rr(1310, 260, 1590, 540, 4), doAntiAlias=True); stars(c, 14, seed=4, t=t)
    mg = ease(seg(t, L.s(1), L.s(1) + 1.0)) * (1 - ease(seg(t, L.e(1), L.e(1) + 1)))
    glow(c, 1500, 330, 120, hx('FFF3C4'), 0.3 + 0.4 * mg); moon(c, 1500, 330, 30)
    c.drawRect(skia.Rect(1310, 470, 1590, 540), P(hx('2A3866'))); fence(c, 1300, 1600, 540, 50, step=24)
    rooster(c, 1400, 492, 0.5, sleep=True, t=t)
    zzz(c, 1430, 450, t) if L.s(2) < t < L.e(2) + 1 else None
    c.restore()
    lamp(c, 760, 230, t, on=True)
    washbasin(c, 400, 830, pour=1.0 if L.at('омовение') < t < L.at('омовение') + 3.0 else 0, t=t)
    rug(c, 1080, 900, 360, 110)
    # Рамадан: представление → омовение → молитва (со спины, спокойно)
    t_w = L.at('омовение') - 1.2; t_p = L.at('вставал на молитву') - 0.3
    if t < t_w:
        x = 900; pose = dict(arm_f=(20 + 10 * math.sin(t * 0.8), 30), head=3 * math.sin(t * 0.6))
        figure(c, 'ramadan', x, 980, face=-1 if t > L.s(2) else 1, pose=pose, t=t, mouth='smile')
    elif t < t_p:
        k = ease(seg(t, t_w, t_w + 1.0)); x = lerp(900, 520, k)
        pose = pose_walk(x / 35, 1 - k) if k < 1 else dict(arm_f=(60 + 8 * math.sin(t * 4), 70), arm_b=(40, 80), lean=8)
        figure(c, 'ramadan', x, 980, face=-1, pose=pose, t=t)
    else:
        k = ease(seg(t, t_p, t_p + 1.4)); x = lerp(520, 1080, k)
        if k < 1: figure(c, 'ramadan', x, 980 - 0, face=1, pose=pose_walk(x / 35, 1), t=t)
        else: figure(c, 'ramadan', 1080, 940, face=1, pose=dict(arm_f=(25, 60), arm_b=(25, 60)), t=t, back=True)
    c.restore()

def sc2(c, t, L):
    zk = ease(seg(t, L.s(2) - 0.8, L.s(2) + 0.6))
    c.save(); cam(c, lerp(960, 1000, zk), lerp(540, 700, zk), lerp(1.0, 1.9, zk))
    interior(c, wall=hx('8E6A4A'))
    lamp(c, 1000, 300, t, on=True)
    ty = table(c, 1000, 900, 520, 130)
    book_on_stand(c, 800, ty, 1.2)
    if t < L.s(1) + 0.3:
        figure(c, 'ramadan', 640, 960, face=1, pose=dict(arm_f=(60, 40), arm_b=(50, 50), lean=6, head=8 + 2 * math.sin(t)), t=t, back=False, mouth='line', talk=0.0)
    else:
        figure(c, 'ramadan', 640, 960, face=1, pose=dict(arm_f=(75 + 6 * math.sin(t * 6) * (L.at('сабр') < t < L.e(3)), 45), arm_b=(50, 50), lean=10, head=12), t=t)
    wk = ease(seg(t, L.at('сабр') - 0.3, L.at('сабр') + 0.9))
    uk = seg(t, L.at('подчеркнул'), L.at('подчеркнул') + 1.4)
    if t > L.s(1):
        nb_in = ease_out(seg(t, L.s(1), L.s(1) + 0.8))
        notebook(c, 1080, ty - 40 + (1 - nb_in) * 60, 0.75, words=[('сабр', 1)] if wk > 0 else [], write=wk, underline=uk)
    c.restore()

def sc3(c, t, L):
    ground_y = 930
    shake = 0
    g = L.g
    c.save(); cam(c, 960, 540, 1.0 + 0.08 * ease(seg(t, g - 1.5, g)) - 0.08 * ease(seg(t, g + 0.8, g + 2)))
    outdoor(c, t, 'dawn', hill_y=620)
    ground_strip(c, 760, GROUND)
    house(c, 300, 780, chimney_smoke=1, t=t, light=hx('FFD98A'))
    turnik(c, 1050, 900, sway=damped(t - L.s(2), 4, 4, 1.5) if L.s(2) < t < L.e(2) + 1 else 0)
    # забор кланяется волной
    def bow(x):
        if t < g - 0.2: return 0
        d = (x - 1400) / 600; tt = t - g - d * 0.5
        return -18 * damped(tt, 1, 1.0, 1.4) if tt > 0 else 0
    fence(c, 1280, 2100, 880, 130, bow=bow)
    # Рамадан по фазам
    S = L.S
    if t < L.s(1):
        k = ease(seg(t, 0.2, L.s(1))); x = lerp(-150, 760, k)
        figure(c, 'ramadan', x, ground_y, face=1, pose=pose_walk(x / 35, 1 if k < 1 else 0), t=t)
    elif t < L.s(2):  # отжимания
        ph = math.sin((t - L.s(1)) * 3.2)
        lean = 74 - 4 * ph
        figure(c, 'ramadan', 700, ground_y, face=1, pose=dict(lean=lean, arm_f=(lean, -40 + 40 * ph), arm_b=(lean, -40 + 40 * ph), leg_f=0, leg_b=0), t=t)
    elif t < L.s(3):  # подтягивания
        ph = 0.5 - 0.5 * math.cos((t - L.s(2)) * 3.0)
        bar_y = 900 - 420; h = 400
        y = bar_y + h * 0.95 - ph * 120 + 40
        figure(c, 'ramadan', 1050, y, face=1, pose=dict(arm_f=(178, -60 * ph), arm_b=(182, 60 * ph), leg_f=10, leg_b=-6), t=t, back=True)
    elif t < L.s(4):  # фляга
        tt = t - L.s(3); up = 0.5 - 0.5 * math.cos(tt * 2.6)
        pose = dict(arm_f=(170 - 40 * (1 - up), 10), arm_b=(170 - 40 * (1 - up), 10))
        figure(c, 'ramadan', 800, ground_y, face=1, pose=pose, t=t, mouth='smile')
        hxp, hyp = hand_pos('ramadan', 800, ground_y, 1, pose)
        flask(c, hxp - 10, hyp + 10 - 30 * math.sin(tt * 2.6) ** 2, 1.0, ang=wob(tt, 0.6, 10))
    elif t < L.s(5):  # плечом в забор
        k = ease(seg(t, L.s(4), g - 0.2)); x = lerp(800, 1230, k)
        lean = 12 * ease(seg(t, g - 0.5, g - 0.1)) * (1 - ease(seg(t, g + 0.2, g + 0.8)))
        figure(c, 'ramadan', x, ground_y, face=1, pose=dict(pose_walk(x / 35, 1 - k), lean=lean), t=t, mouth='o' if t > g + 0.3 else 'line')
    else:  # помогает старушке с сумками
        k = seg(t, L.s(5), L.D); x = lerp(500, 1150, k)
        figure(c, 'gulsum', x + 160, ground_y, face=1, pose=dict(pose_walk(x / 25, 0.6), lean=8), t=t, mouth='smile')
        pose = pose_walk(x / 35, 1); pose['arm_f'] = (20, 20)
        figure(c, 'ramadan', x, ground_y, face=1, pose=pose, t=t, mouth='smile')
        hp = hand_pos('ramadan', x, ground_y, 1, pose)
        for sx in (0, 1):
            fill(c, rr(hp[0] - 34 + sx * 20, hp[1] + 4, hp[0] + 30 + sx * 20, hp[1] + 80, 10), [hx('C8413B'), hx('3D7CC9')][sx], sh=0.5)
    c.restore()

def sc4(c, t, L):
    pan = 0
    c.save(); cam(c, 960, 540, 1.0)
    outdoor(c, t, 'morning')
    ground_strip(c, 760, GROUND, PATH)
    # дом Рамадана слева (окно Динара светится), дом Зарины справа
    house(c, 150, 760, w=420, h=280, light=hx('8FD0F5'), t=t)
    glow(c, 150 + 105, 760 - 140, 160, hx('7FC4FF'), 0.25 + 0.3 * ease(seg(t, L.s(2), L.s(2) + 0.8)))
    house(c, 1450, 760, w=520, h=300, wall=shade(PAL['wood'], 1.1), roof=hx('4F7A6A'), t=t, chimney_smoke=1)
    fence(c, 420, 1150, 860, 110); gate(c, 1150, 860)
    figure(c, 'zarina', 1250, 990, face=-1, pose=dict(arm_f=(30 * ease(seg(t, L.s(1), L.s(1) + 0.5)), 30)), t=t, mouth='smile', talk=0)
    figure(c, 'umar', 1360, 990, face=-1, pose=dict(curls=1.0, bob=-0.03 * abs(math.sin(t * 5)) * (L.at('кудряшки') < t < L.at('кудряшки') + 2.5)), t=t, mouth='smile')
    for k, n in enumerate(GOAT_ORDER):
        nm = ['Бубенчик', 'Ромашка', 'Сосулька', 'Пушинка', 'Султан'][k]
        ta = L.at(nm) - 0.15; a = ease_back(seg(t, ta, ta + 0.5))
        if a > 0.01:
            goat(c, n, 1350 + k * 110 + (1 - a) * 300, 1060 - (k % 2) * 40, face=-1, t=t + k, walk=0.3 * (1 - a), scale=0.6, jump=30 * damped(t - ta, 1, 1.2, 3) if t > ta else 0)
    # Динар в окне — силуэт на фоне экрана
    if t > L.s(2):
        figure(c, 'dinar', 255, 760 - 80, face=-1, pose=dict(arm_f=(70, 50)), t=t, scale=0.32, back=False)
    # спор
    if t > L.s(3):
        k = ease(seg(t, L.s(3), L.s(3) + 0.8))
        rx = lerp(-200, 760, k)
        argue = L.at('спорить') <= t
        droop = ease(seg(t, L.s(4), L.s(4) + 1.0))
        figure(c, 'ramadan', rx, 1000, face=1, pose=dict(pose_walk(rx / 35, 1 - k), arm_f=(lerp(10, 60, k), 30)), t=t, talk=talk(t, (L.s(3), L.at('советов', 1))))
        if t > L.s(3) + 0.5:
            figure(c, 'dinar', 560, 1000, face=-1 if not argue else 1, pose=dict(arm_f=(-30 if argue else 10, 120 if argue else 10), arm_b=(30 if argue else 0, 120 if argue else 10), head=20 * droop, lean=-6 if argue and droop < 0.5 else 4 * droop), t=t,
                   talk=talk(t, (L.at('спорить') - 0.2, L.e(3))), mouth='frown' if droop > 0.5 else 'line')
    c.restore()

def sc5(c, t, L):
    c.save(); cam(c, 960 + 60 * seg(t, 0, L.D), 540, 1.02)
    outdoor(c, t, 'sunset', far_mosque=False)
    ground_strip(c, 760, hx('C9B48A'))
    mosque(c, 760, 780, 0.9, light=hx('FFD98A'))
    # «призраки» будущих столов
    k = ease(seg(t, L.at('накормить'), L.at('накормить') + 1.5))
    for r in range(2):
        for q in range(3):
            x = 1200 + q * 220 + r * 60; y = 880 + r * 90
            c.save(); c.translate(x, y); c.scale(0.5, 0.5)
            p = rr(-180, -30, 180, 0, 6); c.drawPath(p, P((255, 255, 255, 0.5 * k), stroke=5))
            c.restore()
    figure(c, 'imam', 520, 1000, face=1, pose=dict(arm_f=(40 + 10 * math.sin(t * 2), 40)), t=t, talk=talk(t, (L.s(0) + 2, L.e(2))), scale=1.0)
    figure(c, 'ramadan', 820, 1000, face=-1, pose=dict(arm_f=(10, 70), arm_b=(10, 70), head=6), t=t, mouth='smile' if t > L.s(2) else 'line')
    # пузырь: одинокое окошко Гульсум-апа
    a = ease_back(seg(t, L.s(1), L.s(1) + 0.6)) * (1 - ease(seg(t, L.s(2) + 0.5, L.s(2) + 1.2)))
    if a > 0.01:
        c.save(); c.translate(1350, 360); c.scale(a, a); thought_bubble(c, 0, 0, 230, 170)
        c.save(); c.clipPath(ov(0, 0, 220, 160), doAntiAlias=True); c.drawRect(skia.Rect(-240, -180, 240, 180), P(hx('2C3A6A')))
        house(c, 0, 170, w=260, h=160, light=hx('FFD98A'), n_win=1, t=t)
        glow(c, 0, 90, 90, hx('FFD98A'), 0.4)
        figure(c, 'gulsum', 0, 140, face=1, pose=dict(head=15, lean=6), t=t, scale=0.28, back=True)
        c.restore(); c.restore()
    c.restore()

def sc6(c, t, L):
    c.save(); cam(c, 960, 540, 1.0)
    outdoor(c, t, 'evening', far_mosque=False)
    ground_strip(c, 760, hx('C9B48A'))
    mosque(c, 400, 780, 0.7, light=hx('FFD98A'))
    # мечта: длинный стол и фонари
    k = ease(seg(t, 0.3, L.e(0)))
    for i in range(6):
        on = ease(seg(t, 0.5 + i * 0.5, 1.2 + i * 0.5))
        lantern(c, 900 + i * 170, 520 + 20 * math.sin(i), on * k, t)
        if i < 5: lineup_rope(c, 900 + i * 170, 480, 1070 + i * 170, 480, 20)
    c.save(); c.translate(0, (1 - k) * 40)
    ty = table(c, 1330, 920, 900, 120, cloth=(244, 233, 211, 1.0))
    c.restore()
    alone = ease(seg(t, L.s(1), L.s(1) + 0.6))
    figure(c, 'ramadan', 700, 1000, face=1, pose=dict(arm_f=(lerp(30, 95, alone), lerp(30, -10, alone)), arm_b=(lerp(10, 60, alone), 0), head=lerp(-5, 10, alone)), t=t, mouth='smile' if alone < 0.5 else 'line')
    a = ease_back(seg(t, L.s(2), L.s(2) + 0.6))
    if a > 0.01:
        for q, (x, who) in enumerate(((1150, 'dinar'), (1550, 'zarina'))):
            aa = ease_back(seg(t, L.s(2) + q * 0.9, L.s(2) + q * 0.9 + 0.6))
            if aa < 0.01: continue
            c.save(); c.translate(x, 330); c.scale(aa, aa); thought_bubble(c, 0, 0, 170, 140)
            c.save(); c.clipPath(ov(0, 0, 162, 132), doAntiAlias=True); c.drawRect(skia.Rect(-200, -200, 200, 200), P(hx('F7EBD5')))
            if who == 'dinar':
                figure(c, 'dinar', 0, 150, face=1, pose=dict(arm_f=(140, 20), arm_b=(140, 20)), t=t, scale=0.5, mouth='smile')
                bench(c, 0, -10, 220, 40)
            else:
                figure(c, 'zarina', -40, 150, face=1, pose=dict(arm_f=(80, -30)), t=t, scale=0.5, mouth='smile')
                plate_echpochmak(c, 60, 10, 6, 0.7)
            c.restore(); c.restore()
    c.restore()

def kitchen_trio(c, t, L, spans, mood='evening', ramadan_pose=None, dinar_pose=None, zarina_pose=None, dinar_mouth='line', zarina_mouth='line', ram_mouth='line'):
    ty = table(c, 960, 900, 560, 140, cloth=hx('F1E4C8'))
    plate_echpochmak(c, 900, ty - 4, 3, 0.6)
    figure(c, 'dinar', 620, 990, face=1, pose=dinar_pose or dict(arm_f=(80, 60), lean=-8), t=t, talk=talk(t, *spans.get('dinar', [])), mouth=dinar_mouth)
    if not dinar_pose or dinar_pose.get('phone', True):
        dp = dinar_pose or dict(arm_f=(80, 60), lean=-8)
        hp = hand_pos('dinar', 620, 990, 1, dp); phone(c, hp[0] + 6, hp[1] - 10, 0.9, ang=-20)
    figure(c, 'zarina', 1320, 990, face=-1, pose=zarina_pose or dict(arm_f=(-20, 140), arm_b=(-20, 140)), t=t, talk=talk(t, *spans.get('zarina', [])), mouth=zarina_mouth)
    figure(c, 'ramadan', 960, 1010, face=-1 if (t * 0.25) % 2 < 1 else 1, pose=ramadan_pose or dict(arm_f=(60, 40)), t=t, talk=talk(t, *spans.get('ramadan', [])), mouth=ram_mouth)

def sc7(c, t, L):
    c.save(); cam(c, 960, 560, 1.02)
    kitchen(c, t, 'evening')
    # загибает пальцы на каждой просьбе
    marks = [L.at('сухур'), L.at('таскать'), L.at('выключи'), L.at('угощение'), L.at('закрой калитку')]
    cnt = sum(1 for m in marks if t > m)
    tick = max([damped(t - m, 1, 2.5, 5) for m in marks if t > m] or [0])
    rp = dict(arm_f=(70 + 20 * tick, 50 - cnt * 6), arm_b=(30, 60), head=-3)
    face_r = -1 if t < L.at('Зарина') else 1
    ty = table(c, 960, 900, 560, 140, cloth=hx('F1E4C8'))
    plate_echpochmak(c, 900, ty - 4, 3, 0.6)
    dp = dict(arm_f=(80, 60), lean=-8)
    figure(c, 'dinar', 620, 990, face=1, pose=dp, t=t, mouth='line')
    hp = hand_pos('dinar', 620, 990, 1, dp); phone(c, hp[0] + 6, hp[1] - 10, 0.9, ang=-20)
    figure(c, 'zarina', 1320, 990, face=-1, pose=dict(arm_f=(-20, 140), arm_b=(-20, 140)), t=t)
    figure(c, 'ramadan', 960, 1010, face=face_r, pose=rp, t=t, talk=talk(t, (L.s(1), L.D)))
    c.restore()

def sc8(c, t, L):
    c.save(); cam(c, 960, 560, 1.02)
    set_tint(hx('6B5A80'), 0.35); kitchen(c, t, 'evening')
    ty = table(c, 960, 900, 560, 140, cloth=hx('F1E4C8'))
    figure(c, 'dinar', 620, 990, face=1, pose=dict(arm_f=(80, 60), lean=-8), t=t)
    figure(c, 'zarina', 1320, 990, face=-1, pose=dict(arm_f=(-20, 140), arm_b=(-20, 140), head=-6), t=t)
    figure(c, 'ramadan', 960, 1010, face=-1, pose=dict(arm_f=(40, 50), head=-8), t=t, talk=talk(t, (L.s(0), L.D)))
    set_tint(None, 0)
    a = ease(seg(t, 0.0, 0.8))
    c.save(); c.translate(960, 400); c.scale(lerp(0.6, 1, a), lerp(0.6, 1, a))
    bub = ov(0, 0, 560, 300); fill(c, bub, (244, 233, 211, a))
    c.save(); c.clipPath(ov(0, 0, 540, 284), doAntiAlias=True)
    sky(c, hx('F2B06A'), hx('F7D9A8'), -300, 100)
    sun(c, 300, 40, 60, hx('FFE3A0'))
    for k in range(3):
        d = skia.Path(); d.moveTo(-700, 300); d.quadTo(-300 + k * 300, 40 + k * 30, 700, 300); d.close(); fill(c, d, mix(hx('E8B97A'), hx('D49A5A'), k / 2), sh=0.4)
    # колышек и верёвка: привязывают на «сначала привяжи»
    tie = ease(seg(t, L.at('сначала привяжи'), L.at('сначала привяжи') + 1.2))
    fill(c, rr(-120, 110, -104, 230, 3), hx('6B4A30'))
    camel(c, 60, 240, 0.85, t)
    if tie > 0:
        p = skia.Path(); p.moveTo(-112, 140); p.quadTo(-60, 200, lerp(-112, 40, tie), lerp(140, 30, tie)); c.drawPath(p, P(hx('7A5A3A'), stroke=5))
    c.restore(); c.restore()
    c.restore()

def sc9(c, t, L):
    c.save(); cam(c, 960, 560, 1.02)
    kitchen(c, t, 'evening', gate_goat=ease(seg(t, L.s(0) + 1.0, L.s(0) + 2.5)))
    snort = damped(t - L.at('фыркнула'), 1, 2, 4) if t > L.at('фыркнула') else 0
    sigh = ease(seg(t, L.s(3) + 0.3, L.s(3) + 1.2))
    ty = table(c, 960, 900, 560, 140, cloth=hx('F1E4C8'))
    dp = dict(arm_f=(80, 60), lean=-8)
    figure(c, 'dinar', 620, 990, face=1, pose=dp, t=t)
    hp = hand_pos('dinar', 620, 990, 1, dp); phone(c, hp[0] + 6, hp[1] - 10, 0.9, ang=-20)
    figure(c, 'zarina', 1320, 990, face=-1, pose=dict(arm_f=(100 + 30 * snort, -40), arm_b=(-20, 140), head=-15 * snort - 8), t=t, talk=talk(t, (L.s(0), L.e(2))), mouth='line')
    figure(c, 'ramadan', 960, 1010, face=1, pose=dict(arm_f=(10, 20), arm_b=(10, 20), head=12 * sigh, sy=1 - 0.03 * sigh), t=t, talk=talk(t, (L.s(3), L.at('калитки', 1))))
    c.restore()

def sc10(c, t, L):
    c.save(); cam(c, 900, 560, 1.05)
    kitchen(c, t, 'evening')
    ty = table(c, 960, 900, 560, 140, cloth=hx('F1E4C8'))
    one = ease_back(seg(t, L.at('Один!') - 0.2, L.at('Один!') + 0.3))
    dp = dict(arm_f=(80, 60), arm_b=(lerp(10, 165, one), lerp(10, -10, one)), lean=-14)
    figure(c, 'dinar', 620, 990, face=1, pose=dp, t=t, talk=talk(t, (L.s(0), L.e(3))), mouth='smile')
    hp = hand_pos('dinar', 620, 990, 1, dp); phone(c, hp[0] + 6, hp[1] - 10, 0.9, ang=-20)
    # лесенка уровней растёт на «ещё сто»
    st = ease(seg(t, L.at('ещё сто') - 0.5, L.at('ещё сто') + 1.5))
    n = int(1 + st * 14)
    for k in range(n):
        fill(c, rr(560 + k * 26, 640 - k * 40, 640 + k * 26, 670 - k * 40, 6), mix(hx('F2C14E'), hx('3FA9A0'), k / 14), sh=0.4)
    figure(c, 'zarina', 1320, 990, face=-1, pose=dict(arm_f=(-20, 140), arm_b=(-20, 140)), t=t)
    figure(c, 'ramadan', 960, 1010, face=-1, pose=dict(arm_f=(40, 60), head=-6), t=t, talk=talk(t, (L.s(4), L.e(5))))
    c.restore()

def sc11(c, t, L):
    dim = ease(seg(t, L.s(6), L.D))
    c.save(); cam(c, 960, 560, 1.02 - 0.06 * dim)
    set_tint(hx('3A4A80'), 0.45 * dim)
    kitchen(c, t, 'evening' if dim < 0.5 else 'night', gate_goat=ease(seg(t, L.s(6) + 0.5, L.s(6) + 2.0)))
    jump = ease_back(seg(t, L.s(0) - 0.1, L.s(0) + 0.3))
    ty = table(c, 960, 900, 560, 140, cloth=hx('F1E4C8'))
    figure(c, 'dinar', 620, 990, face=1, pose=dict(arm_f=(-30, 130), arm_b=(30, 130), lean=-4, bob=-0.04 * damped(t - L.s(0), 1, 2, 4)), t=t, talk=talk(t, (L.s(0), L.e(2))), mouth='frown')
    figure(c, 'zarina', 1320, 990, face=-1, pose=dict(arm_f=(-20, 140), arm_b=(-20, 140), bob=-0.04 * damped(t - L.s(0), 1, 2, 4)), t=t, talk=talk(t, (L.s(0), L.e(2))), mouth='frown')
    figure(c, 'ramadan', 960, 1010, face=1, pose=dict(arm_f=(20, 70), arm_b=(20, 70)), t=t, talk=talk(t, (L.s(3), L.e(5))))
    set_tint(None, 0)
    c.restore()

def sc12(c, t, L):
    g = L.g
    p0 = max(g + 1.3, L.s(1) - 0.6); pan = ease(seg(t, p0, p0 + 1.2))
    c.save(); cam(c, lerp(960, 2900, pan), 540, 1.0)
    # комната Динара ночью (слева), двор (справа)
    c.save(); c.clipRect(skia.Rect(-400, -400, 1920 + 200, 1500))
    dinar_room(c, t, 'night')
    spin = ease(seg(t, g - 1.2, g + 0.6)); wall_clock(c, 400, 260, 70, hh=lerp(23.0, 27.0, spin), mm=(lerp(0, 240, spin)) % 60)
    tbl = table(c, 300, 900, 300, 110)
    for k in range(10):
        ta = 0.6 + k * 0.38; a = ease_back(seg(t, ta, ta + 0.3))
        if a > 0.01: alarm_clock(c, 200 + k * 26, tbl - 30 - (1 - a) * 40, 0.55, col=[PAL['red'], PAL['teal'], PAL['hay']][k % 3])
    monitor(c, 1000, 640, t, on=True); table(c, 1000, 900, 420, 110)
    sit = t > 0.6 + 10 * 0.38 + 0.4
    if not sit:
        figure(c, 'dinar', 420, 980, face=-1, pose=dict(arm_f=(80, 20)), t=t)
    else:
        bobk = 0.02 * math.sin(t * 6)
        figure(c, 'dinar', 860, 990, face=1, pose=dict(arm_f=(80, 30 + 20 * math.sin(t * 9)), arm_b=(70, 40), lean=-6 + 3 * math.sin(t * 1.3), bob=bobk), t=t, mouth='o' if g < t < g + 1.5 else 'line')
    c.restore()
    # двор Зарины ночью
    c.save(); c.clipRect(skia.Rect(1960, -600, 5000, 1700)); c.translate(1920 + 40, 0)
    set_tint(hx('3A4A90'), 0.55)
    sky(c, hx('121A3A'), hx('2C3A6A'), -300, 760); stars(c, 50, t=t); moon(c, 1500, 180, 40)
    hills(c, 640, hx('8DB87A'), amp=50, seed=2)
    ground_strip(c, 760, GROUND)
    house(c, 1500, 760, w=520, h=300, wall=shade(PAL['wood'], 1.1), roof=hx('4F7A6A'), light=hx('FFD98A'), t=t)
    fence(c, 300, 760, 880, 110); fence(c, 1000, 1300, 880, 110)
    wrap = ease(seg(t, L.s(1) + 0.5, L.s(1) + 2.8))
    gate(c, 840, 880, 0.0, string=wrap > 0.5)
    set_tint(None, 0)
    glow(c, 1500 - 90, 760 - 156, 120, hx('FFD98A'), 0.4); glow(c, 1500 + 90, 760 - 156, 120, hx('FFD98A'), 0.4)
    wave = ease_back(seg(t, L.at('И так сойдёт'), L.at('И так сойдёт') + 0.5))
    set_tint(hx('3A4A90'), 0.45)
    figure(c, 'zarina', 1050, 990, face=-1, pose=dict(arm_f=(lerp(80 + 15 * math.sin(t * 9) * (wrap < 1), 150, wave), lerp(20, -30, wave)), arm_b=(60, 30), head=-8), t=t, talk=talk(t, (L.at('И так сойдёт'), L.at('сойдёт', 1))), mouth='smile' if wave > 0.5 else 'line')
    set_tint(None, 0)
    c.restore()
    c.restore()

def sc13(c, t, L):
    g = L.g
    c.save(); cam(c, 960, 560, 1.0 + 0.1 * ease(seg(t, g - 1, g)) - 0.1 * ease(seg(t, g + 1, g + 2.5)))
    dinar_room(c, t, 'predawn')
    door(c, 260, 830, open_=max(ease(seg(t, L.at('дважды') - 0.3, L.at('дважды') + 0.4)) * (1 - ease(seg(t, L.at('дважды') + 1.5, L.at('дважды') + 2.0))),
                                 ease(seg(t, L.at('Динар, пора') - 0.6, L.at('Динар, пора'))) * (1 - ease(seg(t, L.e(1) + 0.3, L.e(1) + 0.8)))), light=hx('FFD98A'))
    bed(c, 980, 830, 600)
    # Динар под одеялом: видна голова на подушке; на «повернулся на другой бок» одеяло перекатывается волной
    roll = ease(seg(t, g - 0.4, g + 0.5))
    vict = (L.at('Минуточку') < t < L.at('побеждён', 1))
    c.save(); c.translate(1120, 700); c.rotate(-84)
    figure(c, 'dinar', 0, 0, face=1 if roll < 0.5 else -1, pose=dict(arm_f=(10, 10)), t=t, scale=0.8, talk=talk(t, (L.at('Минуточку'), L.at('побеждён', 1))), mouth='wavy')
    c.restore()
    c.save(); c.translate(980, 700)
    hump = math.sin(roll * math.pi)
    bl = skia.Path(); bl.moveTo(-130, 20); bl.cubicTo(-100, -80 - 50 * hump, 150, -90 + 40 * hump, 300, -10); bl.lineTo(300, 40); bl.lineTo(-130, 40); bl.close()
    fill(c, bl, hx('3F7F7A'))
    for k in range(3): tulip(c, 0 + k * 100, 10, 0.8, hx('E8B931'))
    c.restore()
    if vict:
        wv = math.sin(t * 7)
        fill(c, capsule(930, 660, 930 + 20 * wv, 550, 24), hx('E07B2E'), sh=0.5); c.drawPath(circ(930 + 20 * wv, 540, 16), P(SKIN_K))
    if L.s(2) - 1 < t < L.at('Минуточку'): zzz(c, 900, 560, t)
    # Рамадан в дверях
    peek = t > L.at('дважды') - 0.3 and t < L.e(1) + 0.8
    if peek:
        figure(c, 'ramadan', 300, 1000, face=1, pose=dict(lean=8, arm_f=(30, 40)), t=t, talk=talk(t, (L.at('Динар, пора'), L.at('сухур', 1))))
    if t > L.s(3):
        k = ease(seg(t, L.s(3), L.at('накрыл')))
        x = lerp(500, 1500, k)
        tb = table(c, 1600, 900, 320, 110)
        if t > L.at('накрыл'):
            plate_echpochmak(c, 1600, tb - 4, 3, 0.55); dates_water(c, 1520, tb - 6, 0.6)
        k2 = ease(seg(t, L.at('ушёл'), L.at('ушёл') + 1.6))
        x = lerp(x, -200, k2) if k2 > 0 else x
        sigh = ease(seg(t, L.at('вздохнул') - 0.2, L.at('вздохнул') + 0.6)) * (1 - ease(seg(t, L.at('накрыл') - 0.3, L.at('накрыл'))))
        moving = (0 < k < 1) or (0 < k2 < 1)
        figure(c, 'ramadan', x, 1000, face=-1 if k2 > 0 else 1, pose=dict(pose_walk(x / 35, 1 if moving else 0), head=14 * sigh, sy=1 - 0.03 * sigh), t=t)
        if sigh > 0.05:
            c.save(); c.translate(x, 480); c.scale(sigh, sigh); fill(c, rr(-90, -36, 90, 36, 12), PAL['white']); text(c, 'сабр', 0, 14, 40, hx('1F2A4D'), sh=0); c.restore()
    c.restore()

def sc14(c, t, L):
    g = L.g
    unroll = ease(seg(t, L.at('список') - 0.2, L.at('список') + 1.6))
    c.save(); cam(c, 960 + 80 * seg(t, 0, L.D), 540, 1.0)
    outdoor(c, t, 'day', far_mosque=False)
    ground_strip(c, 760, hx('D9C49A'))
    mosque(c, 500, 780, 0.8)
    kazan(c, 1380, 880, 0.9, t, steam=0.0, fire=0.0)
    # стопки столов и скамеек
    for k in range(6): fill(c, rr(1650, 900 - k * 34, 2050, 920 - k * 34, 4), shade(PAL['wood'], 0.85 + 0.03 * (k % 2)))
    for k in range(7): fill(c, rr(1700 - 10 * (k % 2), 760 - k * 26, 1980, 778 - k * 26, 4), shade(PAL['wood'], 0.95))
    # список дел разворачивается
    ln = 60 + 720 * unroll
    fill(c, rr(800, 560, 950, 560 + ln, 6), PAL['white'], sh=0.6)
    for k in range(int(ln / 30)): c.drawLine(820, 590 + k * 30, 930 - (k * 37) % 40, 590 + k * 30, P(hx('9AA6AD'), stroke=4))
    fill(c, ov(875, 560 + ln, 80, 22), shade(PAL['white'], 0.92), sh=0.4)
    call1 = L.at('позвонил Динару'); call2 = L.at('Позвонил Зарине')
    pose = dict(arm_f=(40, 30))
    if call1 - 0.3 < t < L.at('Ну что ж'):
        pose = dict(arm_f=(150, -150), head=-6)
    lift = ease_back(seg(t, g - 0.4, g + 0.3))
    sleeves = ease(seg(t, L.at('закатал'), L.at('закатал') + 0.8))
    if t > L.at('закатал') - 0.2:
        pose = dict(arm_f=(lerp(40, 70, lift) + 20 * math.sin(t * 8) * sleeves * (1 - lift), lerp(60, 10, lift)), arm_b=(lerp(-40, 70, lift), lerp(60, 10, lift)))
    figure(c, 'ramadan', 1100, 990, face=-1, pose=pose, t=t, mouth='line' if t < L.at('Ну что ж') else 'smile', talk=talk(t, L.span('Ну что ж')))
    if call1 - 0.3 < t < L.at('Ну что ж'):
        hp = hand_pos('ramadan', 1100, 990, -1, pose); phone(c, hp[0], hp[1] - 10, 1.0, glow_=False)
        if call1 < t < call2: text(c, '...', 1000, 520, 60, hx('3A2A22'))
        if t > call2: text(c, '— — —', 1000, 520, 48, hx('C8413B'))
    if lift > 0.01:
        for sd, ang in ((-1, 0), (1, 0)):
            hp = hand_pos('ramadan', 1100, 990, -1, pose, front=sd > 0)
            c.save(); c.translate(hp[0], hp[1] - 20 + 6 * damped(t - g, 1, 3, 4)); c.rotate(sd * 4)
            table(c, 0, 80, 230, 70); c.restore()
    c.restore()

def sc15(c, t, L):
    c.save(); cam(c, 960, 560, 1.0)
    dinar_room(c, t, 'day')
    # солнечный луч
    p = skia.Path(); p.moveTo(1330, 300); p.lineTo(1580, 300); p.lineTo(900, 900); p.lineTo(600, 900); p.close()
    c.drawPath(p, P((255, 240, 180, 0.35), raw=True))
    bed(c, 980, 830, 600)
    tbl = table(c, 300, 900, 300, 110)
    for k in range(10):
        c.save(); c.translate(200 + k * 26, tbl - 18); c.rotate(90 * (k % 2) - 45); alarm_clock(c, 0, 0, 0.5, col=[PAL['red'], PAL['teal'], PAL['hay']][k % 3]); c.restore()
    wall_clock(c, 420, 260, 70, hh=12, mm=40)
    wake = ease(seg(t, L.s(1), L.s(1) + 1.0))
    look = ease(seg(t, L.at('часы') - 0.2, L.at('часы') + 0.5))
    drop = ease(seg(t, L.at('Сердце') - 0.1, L.at('Сердце') + 0.6))
    if wake < 0.5:
        c.save(); c.translate(1120, 700); c.rotate(-84); figure(c, 'dinar', 0, 0, face=1, t=t, scale=0.8, mouth='line'); c.restore()
        c.save(); c.translate(980, 700)
        bl = skia.Path(); bl.moveTo(-130, 20); bl.cubicTo(-100, -80, 150, -90, 300, -10); bl.lineTo(300, 40); bl.lineTo(-130, 40); bl.close(); fill(c, bl, hx('3F7F7A'))
        c.restore()
    else:
        figure(c, 'dinar', 860, 800, face=-1 if look > 0.5 else 1, pose=dict(arm_f=(lerp(20, 40, drop), lerp(10, 100, drop)), leg_f=82, leg_b=78, head=lerp(-6, 18, drop) - 10 * look * (1 - drop), sy=0.95 - 0.05 * drop), t=t, scale=0.8,
               mouth='o' if look > 0.5 and drop < 0.5 else ('frown' if drop > 0.5 else 'line'))
        c.save(); c.translate(980, 700)
        bl = skia.Path(); bl.moveTo(-60, 20); bl.cubicTo(-40, -40, 150, -60, 300, -10); bl.lineTo(300, 40); bl.lineTo(-60, 40); bl.close(); fill(c, bl, hx('3F7F7A'))
        c.restore()
    c.restore()

def sc16(c, t, L):
    c.save(); cam(c, 960, 560, 1.0)
    dinar_room(c, t, 'day')
    washbasin(c, 400, 830, pour=1.0 if L.at('омовение') < t < L.at('омовение') + 3.0 else 0, t=t)
    rug(c, 1150, 900, 360, 110)
    tp = L.at('встал') - 0.4
    if t < tp:
        figure(c, 'dinar', 520, 980, face=-1, pose=dict(arm_f=(60 + 8 * math.sin(t * 4), 70), arm_b=(40, 80), lean=8) if t > L.at('омовение') - 0.5 else dict(head=10), t=t)
    else:
        k = ease(seg(t, tp, tp + 1.3)); x = lerp(520, 1150, k)
        if k < 1: figure(c, 'dinar', x, 980, face=1, pose=pose_walk(x / 30, 1), t=t)
        else:
            dua = L.at('попросил') < t
            figure(c, 'dinar', 1150, 940, face=1, pose=dict(arm_f=(140, -40), arm_b=(140, -40), head=8) if dua else dict(arm_f=(25, 60), arm_b=(25, 60)), t=t, back=True)
    c.restore()

def sc17(c, t, L):
    g = L.g
    c.save()
    zk = ease(seg(t, g - 0.6, g)) * (1 - ease(seg(t, L.D - 2.5, L.D - 1.0)))
    cam(c, lerp(960, 1450, zk), lerp(560, 580, zk), lerp(1.0, 1.35, zk), shake=6 * max(0, damped(t - g, 1, 3, 6)), t=t)
    dinar_room(c, t, 'day')
    bed(c, 600, 830, 520)
    wardrobe(c, 1050, 830, open_=1.0 if L.at('в шкафу') - 0.2 < t < L.at('в чайнике') else 0.0)
    tbl = table(c, 1300, 900, 200, 100)
    kettle(c, 1300, tbl, lid=ease(seg(t, L.at('в чайнике') - 0.2, L.at('в чайнике') + 0.3)) * (1 - ease(seg(t, L.at('наконец'), L.at('наконец') + 0.3))))
    fo = ease_out(seg(t, g - 0.5, g - 0.1))
    fridge(c, 1620, 830, open_=fo, light=fo)
    # Динар мечется
    stops = [(L.at('вскочил'), 800, 'stand'), (L.at('под кроватью') - 0.3, 760, 'crouch'), (L.at('в шкафу') - 0.4, 1050, 'look'),
             (L.at('в чайнике') - 0.4, 1220, 'look'), (L.at('наконец') - 0.3, 1440, 'fridge')]
    cur = stops[0]; prev = stops[0]
    for s_ in stops:
        if t >= s_[0]: prev = cur; cur = s_
    kk = ease(seg(t, cur[0], cur[0] + 0.35)); x = lerp(prev[1], cur[1], kk)
    mode = cur[2]
    if mode == 'crouch':
        pose = dict(lean=60, arm_f=(70, 0), arm_b=(60, 0), leg_f=-50, leg_b=-30, bob=0.12)
    elif mode == 'look':
        pose = dict(lean=15, arm_f=(120, 10), head=10)
    elif mode == 'fridge':
        sh_ = max(0, damped(t - g, 1, 4, 3))
        pose = dict(arm_f=(lerp(80, 120, ease(seg(t, g + 0.3, g + 0.8))), 0), lean=-8 - 10 * sh_, head=-12 * sh_)
    else:
        pose = dict(arm_f=(30, 30))
    if 0 < kk < 1: pose.update(pose_walk(x / 20, 1))
    figure(c, 'dinar', x, 990, face=1, pose=pose, t=t, mouth='o' if g < t < g + 2.5 else 'line', extra={'no_shoe_front': True})
    if t > g - 0.1:
        out = ease_back(seg(t, g + 0.3, g + 0.9))
        if mode == 'fridge' and out > 0:
            hp = hand_pos('dinar', x, 990, 1, pose)
            sock(c, lerp(1650, hp[0], out), lerp(560, hp[1] + 40, out), 1.2, ang=lerp(0, 10, out), shiver=math.sin(t * 50) * 4)
            frost(c, lerp(1650, hp[0], out), lerp(540, hp[1], out), t)
        else:
            sock(c, 1650, 560, 1.2, shiver=math.sin(t * 50) * 4); frost(c, 1650, 540, t)
    c.restore()

def sc18(c, t, L):
    g = L.g
    out_t = L.at('Наконец дверь') + 0.6
    if t < out_t:
        c.save(); cam(c, 960, 560, 1.0)
        dinar_room(c, t, 'day')
        wardrobe(c, 900, 830, open_=1.0)
        coat(c, 860, 340, sway=damped(t - g, 8, 1.5, 2) if t > g else 0)
        coat(c, 960, 340, sway=0, col=hx('8A6A48'))
        door(c, 1500, 830, open_=ease(seg(t, L.at('Наконец дверь'), out_t)), light=hx('CDEBFA'))
        boot(c, 600, 880, 1.2, ang=80)
        bow_ = ease(seg(t, g - 1.0, g - 0.3)) * (1 - ease(seg(t, g + 1.5, g + 2.2)))
        k = ease(seg(t, 0, 0.8))
        if t < g + 2.2:
            x = lerp(500, 700, k)
            figure(c, 'dinar', x, 990, face=1, pose=dict(lean=25 * bow_, arm_f=(20 + 40 * bow_, 40), head=10 * bow_), t=t, talk=talk(t, L.span('вежливо спрашивал', 'где тут дверь')), extra={'no_shoe_front': True})
        else:
            k2 = ease(seg(t, g + 2.2, out_t)); x = lerp(700, 1500, k2)
            figure(c, 'dinar', x, 990, face=1, pose=pose_walk(x / 25, 1.3), t=t, extra={'no_shoe_front': True})
        c.restore()
    else:
        tt = t - out_t
        c.save(); cam(c, 960 + 200 * seg(t, out_t, L.D), 540, 1.0)
        outdoor(c, t, 'day')
        ground_strip(c, 760, GROUND, PATH)
        house(c, 300, 780, t=t)
        fence(c, 600, 2300, 880, 110)
        x = lerp(500, 1900, seg(t, out_t, L.D))
        wob_ = math.sin(tt * 9)
        pose = pose_walk(x / 25, 1.2); pose['sy'] = 1 - 0.06 * abs(wob_) * (t > L.at('Ноги')); pose['lean'] = 8 * wob_ * (t > L.at('Ноги'))
        pose['leg_f'] *= 1.3; pose['leg_b'] *= 1.3
        figure(c, 'dinar', x, 990, face=1, pose=pose, t=t, extra={'no_shoe_front': True}, mouth='wavy' if t > L.at('Ноги') else 'line')
        dust(c, x - 40, 990, (tt * 2.5) % 0.8, 0.8, 4, 0.6)
        c.restore()

def gate_yard(c, t, mood='morning'):
    outdoor(c, t, mood)
    ground_strip(c, 760, GROUND, PATH)
    house(c, 450, 760, w=520, h=300, wall=shade(PAL['wood'], 1.1), roof=hx('4F7A6A'), t=t, chimney_smoke=1)
    fence(c, -100, 860, 880, 110); fence(c, 1004, 1500, 880, 110)

def sc19(c, t, L):
    c.save(); cam(c, 960 + 200 * ease(seg(t, L.s(3), L.D)), 540, 1.0)
    gate_yard(c, t)
    pull = L.at('потянул'); opn = ease(seg(t, L.at('калитка открылась') - 0.2, L.at('калитка открылась') + 0.6))
    gate(c, 860, 880, opn, string=t < pull + 0.6)
    house(c, 2300, 760, w=420, h=260, t=t)
    fence(c, 1500, 2050, 880, 110)
    # Зарина спешит с подносом
    zk = seg(t, 0.2, L.e(1))
    zx = lerp(300, 1700, zk)
    zp = pose_walk(zx / 22, 1.2); zp['arm_f'] = (80, -10); zp['arm_b'] = (80, -10)
    if zk < 1:
        figure(c, 'zarina', zx, 1000, face=1, pose=zp, t=t, extra={'apron': True})
        hp = hand_pos('zarina', zx, 1000, 1, zp); plate_echpochmak(c, hp[0] + 20, hp[1] - 6, 6, 0.6)
    # Бубенчик тянет верёвочку
    bx = 900
    if t < L.s(3):
        tug = math.sin((t - pull) * 10) * (pull < t < pull + 0.8)
        goat(c, 'bubenchik', bx + 120, 1000, face=-1, t=t, head=-15 + 12 * tug, chew=0)
        if pull - 0.2 < t < pull + 0.7:
            c.drawLine(bx + 30, 830, bx - 10 + 10 * tug, 860, P(hx('E9E1C9'), stroke=3))
    # козы выходят строем
    if t > L.s(3) - 0.5:
        for k, n in enumerate(GOAT_ORDER):
            st_ = L.s(3) - 0.5 + k * 0.5; tt = t - st_
            if tt < 0:
                goat(c, n, 760 - k * 130, 1000, face=1, t=t + k, scale=0.75); continue
            x = 900 + tt * 220
            goat(c, n, x, 1000 + (k % 2) * 30, face=1, t=t, walk=1.0, scale=0.75)
    c.restore()

def gulsum_yard(c, t):
    outdoor(c, t, 'day')
    ground_strip(c, 760, GROUND, PATH)
    house(c, 1350, 760, w=480, h=280, wall=hx('C99A6A'), roof=hx('6A5A8C'), t=t)
    fence(c, -200, 700, 880, 110)
    c.drawLine(200, 560, 800, 540, P(hx('E9E1C9'), stroke=4))
    for x in (200, 800): fill(c, rr(x - 8, 540, x + 8, 880, 3), shade(PAL['wood'], 0.7))

def sc20(c, t, L):
    g = L.g
    c.save(); cam(c, 960, 560, 1.0 + 0.15 * ease(seg(t, g - 2.5, g - 1.5)) - 0.15 * ease(seg(t, g + 1.0, g + 2.0)))
    gulsum_yard(c, t)
    by = bench(c, 960, 960, 360, 90)
    eaten = ease(seg(t, L.at('Через минуту') - 0.5, g))
    n = 6 - int(eaten * 6.999)
    hop = damped(t - g, 1, 3, 3) if t > g else 0
    plate_echpochmak(c, 960, by - 6, n, 0.75, crumb=True, steam=0.5 * (1 - eaten), t=t)
    if n == 0: c.drawPath(circ(975, by - 12 - 30 * abs(hop), 5), P(hx('D4913F')))
    # платок на верёвке
    take = L.at('стянула')
    if t < take:
        scarf_item(c, 520, 548, 0.9, flutter=math.sin(t * 2))
    # козы окружают скамейку
    pos = [(720, 1010, 1), (1200, 1010, -1), (850, 1060, 1), (1080, 1060, -1), (1320, 1040, -1)]
    for k, n_ in enumerate(GOAT_ORDER):
        ax = ease(seg(t, 0.2 + k * 0.3, 1.5 + k * 0.3))
        x0, y0, f = pos[k]
        x = lerp(x0 - f * 500, x0, ax)
        if n_ == 'sosulka' and t > take - 1.0:
            # к верёвке, затем гордое дефиле
            k1 = ease(seg(t, take - 1.0, take)); k2 = seg(t, take + 0.6, L.D)
            x = lerp(lerp(x0, 560, k1), 1500, ease(k2)); y = lerp(y0, 960, k1)
            goat(c, n_, x, y, face=1 if k2 > 0 else -1, t=t, walk=1.0 if (0 < k1 < 1 or k2 > 0) else 0, scale=0.75, head=-25 if t < take + 0.4 and k1 >= 1 else -5, scarf_on=t > take + 0.3, stand_up=0.6 * ease(seg(t, take - 0.3, take)) * (1 - ease(seg(t, take, take + 0.4))))
            continue
        chew = 1 if L.at('Через минуту') - 0.5 < t < g + 0.4 else 0
        goat(c, n_, x, y0, face=f, t=t + k, walk=1.0 if ax < 1 else 0, scale=0.75, chew=chew, head=-20 * chew + 6 * math.sin(t * 3 + k))
    c.restore()

def bath_set(c, t, mood='day', hay_puff=0.0, smoke=False):
    outdoor(c, t, mood)
    ground_strip(c, 780, GROUND)
    birch(c, 250, 820, 520, t=t)
    woodpile(c, 640, 880, 280, 4)
    bathhouse(c, 1100, 880, t=t)
    haystack(c, 1620, 900, 300, 230, puff=hay_puff)
    fence(c, -200, 400, 900, 110); fence(c, 1800, 2300, 900, 110)
BX, BG = 1100, 880

def goat_on_roof(c, name, x, t, face=1, **kw):
    y = bath_roof_y(x, BX, BG) + 6
    goat(c, name, x, y, face=face, t=t, scale=0.6, **kw)

def sc21(c, t, L):
    g = L.g
    c.save(); cam(c, 1000, 540, 1.0 + 0.12 * ease(seg(t, g - 1.0, g - 0.2)) - 0.12 * ease(seg(t, g + 1.2, g + 2.2)), shake=4 * max(0, damped(t - g, 1, 3, 5)), t=t)
    bath_set(c, t)
    calls = [L.at('сладким'), L.at('строгим'), L.at('шёпотом')]
    zx = lerp(-150, 520, ease(seg(t, 0, 1.6)))
    mode = sum(1 for m in calls if t > m - 0.2)
    shake_b = L.at('потрясла') < t < L.at('Бубенчик так') + 0.2
    if t < L.at('взяла ведро'):
        pose = [dict(arm_f=(30, 30)), dict(arm_f=(120, 40), arm_b=(-10, 130), lean=-4), dict(arm_f=(150, -60), arm_b=(60, 40), lean=10), dict(arm_f=(160, -150), lean=25, sy=0.9)][mode]
    else:
        pose = dict(arm_f=(90 + 25 * math.sin(t * 14) * shake_b, -10))
    if zx < 520: pose = pose_walk(zx / 20, 1.3)
    figure(c, 'zarina', zx, 1000, face=1, pose=pose, t=t, talk=talk(t, (calls[0], L.e(1))), extra={'apron': True}, mouth='smile' if mode == 1 else ('line' if mode != 2 else 'frown'))
    hp = hand_pos('zarina', zx, 1000, 1, pose)
    fly = seg(t, g - 0.5, g)
    if t > L.at('взяла ведро') and t < g - 0.5:
        bucket(c, hp[0] + 10, hp[1] + 20, 0.8, ang=10 * math.sin(t * 14) * shake_b)
    elif g - 0.5 <= t < g:
        bx_ = lerp(hp[0] + 10, 820, fly); by_ = lerp(hp[1] + 20, 860, fly) - 180 * math.sin(fly * math.pi)
        bucket(c, bx_, by_, 0.8, ang=fly * 540)
    # козы: идут дальше, потом Бубенчик с каской на поленницу и крышу, остальные следом
    climb0 = L.at('С этой каской'); climb_end = L.at('За ним полезли')
    for k, n in enumerate(GOAT_ORDER):
        if n == 'bubenchik':
            if t < climb0:
                x = 860; goat(c, n, x, 1010, face=-1 if t < g - 0.8 else 1, t=t, scale=0.6, head=-30 if g - 0.9 < t < g - 0.4 else 0, bucket_on=(t - g + 1) if t > g else 0)
            else:
                k1 = seg(t, climb0, climb_end)
                path = [(860, 1010), (640, 880 - 4 * 40 + 6), (900, bath_roof_y(900, BX, BG) + 6), (1060, bath_roof_y(1060, BX, BG) + 6)]
                q = min(2.999, k1 * 3); i = int(q); f = ease(q - i)
                x = lerp(path[i][0], path[i + 1][0], f); y = lerp(path[i][1], path[i + 1][1], f) - 60 * math.sin(f * math.pi) * (i < 2)
                goat(c, n, x, y, face=1 if path[i + 1][0] > path[i][0] else -1, t=t, scale=0.6, walk=0.8, bucket_on=2.0)
            continue
        if t < climb_end:
            x = 950 + k * 110 + min(1, max(0, t - L.at('пошли дальше'))) * 120 * (t > L.at('пошли дальше'))
            goat(c, n, x, 1010 + (k % 2) * 30, face=1, t=t + k, scale=0.6, head=-10 if mode >= 1 and t < L.at('пошли дальше') else 0, walk=0.6 if L.at('пошли дальше') < t < L.at('пошли дальше') + 1 else 0)
        else:
            k1 = seg(t, climb_end + k * 0.35, climb_end + k * 0.35 + 1.6)
            x0 = 950 + k * 110 + 120
            if k1 <= 0: goat(c, n, x0, 1010 + (k % 2) * 30, face=-1, t=t + k, scale=0.6); continue
            path = [(x0, 1010), (640, 880 - 4 * 40 + 6), (880 + k * 40, bath_roof_y(880 + k * 40, BX, BG) + 6)]
            q = min(1.999, k1 * 2); i = int(q); f = ease(q - i)
            x = lerp(path[i][0], path[i + 1][0], f); y = lerp(path[i][1], path[i + 1][1], f) - 50 * math.sin(f * math.pi)
            goat(c, n, x, y, face=1 if path[i + 1][0] > path[i][0] else -1, t=t + k, scale=0.6, walk=0.8)
    if t > g: stars_burst(c, 860, 820, t - g, 0.9, 4, 0.7)
    c.restore()

ROOF_X = {'bubenchik': 1060, 'romashka': 920, 'sosulka': 960, 'pushinka': 1000, 'sultan': 1150}

def roof_goats(c, t, which, wiggle=0.0, freeze=False):
    for k, n in enumerate(GOAT_ORDER):
        if n not in which: continue
        x = ROOF_X[n]
        goat_on_roof(c, n, x, 0 if freeze else t + k, face=1 if k % 2 else -1, bucket_on=2.0 if n == 'bubenchik' else 0, head=6 * math.sin(t * 2 + k) * (not freeze), jump=0 if freeze else 6 * abs(math.sin(t * 3 + k)) * wiggle)

def sc22(c, t, L):
    g = L.g
    sw = L.s(5) - 0.2
    if t < sw:
        c.save(); cam(c, 1000, 560, 1.0)
        bath_set(c, t)
        roof_goats(c, t, GOAT_ORDER, wiggle=1.0)
        figure(c, 'zarina', 640, 1010, face=1, pose=dict(arm_f=(140, -40), arm_b=(140, -40) if t > L.s(3) else (20, 20)), t=t, extra={'apron': True}, mouth='frown')
        jump = abs(math.sin(t * 6)) * (t < L.e(0) + 0.5)
        pose = dict(curls=1.0, bob=-0.12 * jump, arm_f=(160 * (t < L.e(0)), 0), arm_b=(150 * (t < L.e(0)), 0))
        if t > L.s(2) + 0.4: pose = dict(curls=0.6, arm_f=(150, -150))
        figure(c, 'umar', 420, 1020, face=1, pose=pose, t=t, talk=talk(t, (L.s(0), L.at('как в горах', 1)), (L.s(3), L.e(4))), mouth='smile')
        if t > L.s(2) + 0.4:
            hp = hand_pos('umar', 420, 1020, 1, pose); phone(c, hp[0], hp[1] - 6, 0.7, glow_=False)
        c.restore()
    else:
        tt = t - sw
        put = ease(seg(tt, 0, 0.8))
        run0 = L.at('побежал'); k = seg(t, run0, L.D - 0.2)
        x = 900 + 1500 * (ease_in(k / 0.3) * 0.3 if k < 0.3 else k)
        camx = max(960, x - 250)
        c.save(); cam(c, camx, 540, 1.0)
        outdoor(c, t, 'day', far_mosque=False, x_shift=camx - 960)
        ground_strip(c, 760, hx('D9C49A'))
        mosque(c, 400, 780, 0.7)
        kazan(c, 1700, 880, 0.7, t, steam=0, fire=0)
        for q in range(4): fence(c, 2000 + q * 500, 2400 + q * 500, 880, 100)
        table(c, 1010, 1000, 230, 70)
        # тень отстаёт и вприпрыжку догоняет
        catch = ease(seg(t, g - 0.5, g + 0.5))
        lag = 0 if t < run0 else lerp(min(260, (t - run0) * 300), 0, catch)
        sx = x - lag - (0 if t < run0 else 0)
        hopy = -abs(math.sin(t * 14)) * 14 * (g - 0.5 < t < g + 0.5)
        c.drawPath(ov(sx + 20, 1012 + hopy * 0.2, 110, 16), P((40, 30, 50, 0.32), raw=True))
        if t < run0:
            pose = dict(lean=30 * (1 - put) + 6, arm_f=(70 - 40 * put, 10))
            figure(c, 'ramadan', 900, 1000, face=1, pose=pose, t=t)
        else:
            pose = pose_walk(x / 18, 1.6); pose['lean'] = 14
            figure(c, 'ramadan', x, 1000, face=1, pose=pose, t=t)
            speed_lines(c, x - 60, 760, (t * 3) % 0.5, 0.5, 4, 160)
        if g - 0.5 < t < g + 0.8: dust(c, sx, 1012, t - (g - 0.5), 0.8, 5, 0.6)
        c.restore()

def sc23(c, t, L):
    g = L.g
    c.save(); cam(c, 1100, 540, 1.0 + 0.1 * ease(seg(t, g - 0.8, g)) - 0.1 * ease(seg(t, g + 1.5, g + 2.5)), shake=5 * max(0, damped(t - g, 1, 3, 5)), t=t)
    puff = max(0, damped(t - g, 1, 2.5, 3)) if t > g else 0
    bath_set(c, t, hay_puff=puff)
    # соседи
    a = ease(seg(t, 0, 1.2))
    figure(c, 'neighbor1', lerp(1950, 1880, a), 1010, face=-1, pose=dict(arm_f=(20, 60)), t=t)
    figure(c, 'neighbor2', lerp(2150, 2040, a), 1010, face=-1, pose=dict(arm_f=(100, -60) if t < g + 2 else (20, 30)), t=t, mouth='o' if g < t < g + 2 else 'line')
    # ведро на земле
    if t < g - 0.2: bucket(c, 1420, 1030, 0.8, oats=False)
    else: bucket(c, 1420 + 60 * ease_out(seg(t, g - 0.2, g + 0.3)), 1030, 0.8, ang=90 * ease_out(seg(t, g - 0.2, g + 0.3)), oats=False)
    # Динар бежит, спотыкается, ныряет в стог
    trip = g - 0.55
    if t < trip:
        k = seg(t, max(0, trip - 2.4), trip); x = lerp(700, 1380, k)
        figure(c, 'dinar', x, 1010, face=1, pose=pose_walk(x / 22, 1.3), t=t, extra={'no_shoe_front': True})
    elif t < g:
        f = seg(t, trip, g); x = lerp(1380, 1580, f); y = 1010 - 200 * math.sin(f * math.pi) + f * 30
        figure(c, 'dinar', x, y, face=1, pose=dict(lean=lerp(10, 95, f), arm_f=(170, 0), arm_b=(170, 0), leg_f=-20, leg_b=20), t=t, mouth='o', extra={'no_shoe_front': True})
    else:
        # торчат только ноги
        kick = math.sin((t - g) * 8) * max(0, 1 - (t - g) / 3)
        c.save(); c.translate(1620, 780); c.rotate(160)
        for sd in (-1, 1):
            fill(c, capsule(sd * 14, 0, sd * 14 + kick * 10 * sd, 150, 26), hx('6B6F7A'), sh=0.4)
        boot(c, 14 + kick * 10, 160, 1.0, ang=0)
        sock(c, -14 - kick * 10, 150, 0.6, ang=180)
        c.restore()
        hay_burst(c, 1620, 760, t - g, 1.4, 18)
    # Рамадан с лестницей снимает коз
    lad = L.at('приставил')
    rx = lerp(-200, 840, ease(seg(t, 0, lad)))
    if t < lad + 0.6:
        figure(c, 'ramadan', rx, 1010, face=1, pose=pose_walk(rx / 25, 1.4 if t < lad else 0), t=t)
    else:
        ladder(c, 860, 1010, 980, bath_roof_y(980, BX, BG) + 30)
    removed = []
    lift0 = L.at('стал снимать'); lift1 = L.at('Оставался')
    order = ['romashka', 'sosulka', 'pushinka', 'bubenchik']
    for k, n in enumerate(order):
        tk = lerp(lift0, lift1, (k + 1) / 4)
        if t > tk: removed.append(n)
    roof_goats(c, t, [n for n in GOAT_ORDER if n not in removed], wiggle=0.5)
    for k, n in enumerate(removed):
        goat(c, n, 560 - k * 110, 1030 + (k % 2) * 20, face=-1, t=t + k, scale=0.6, bucket_on=2.0 if n == 'bubenchik' else 0)
    if t > lad + 0.6:
        climb = ease(seg(t, lad + 0.6, lift0))
        ry = lerp(1010, 830, climb)
        holding = any(lerp(lift0, lift1, k / 4) - 0.1 < t < lerp(lift0, lift1, (k + 1) / 4) for k in range(4)) and t > lift0
        pose = dict(arm_f=(150 if not holding else 60, -20 if not holding else 40), arm_b=(140, -10))
        figure(c, 'ramadan', 900, ry, face=1, pose=pose, t=t, back=t < lift0)
        if holding:
            k = min(3, int((t - lift0) / ((lift1 - lift0) / 4)))
            hp = hand_pos('ramadan', 900, ry, 1, pose)
            goat(c, order[k], hp[0] - 10, hp[1] + 60, face=-1, t=0, scale=0.45, sx=1, sy=1, bucket_on=2.0 if order[k] == 'bubenchik' else 0)
    if t > L.at('Оставался'):
        c.save(); goat_on_roof(c, 'sultan', ROOF_X['sultan'], t, face=-1, head=-20, sy=0.92); c.restore()
    c.restore()

def bath_after(c, t, tint_k=0.0, dinar_hay=True, sultan=True, ramadan_pose=None, ram_face=-1, ram_on_ladder=True, ram_talk=0.0, ram_mouth='line', ram_back=False):
    set_tint(hx('6E7F99'), tint_k)
    bath_set(c, t, 'cold' if tint_k > 0.3 else 'day')
    figure(c, 'neighbor1', 1880, 1010, face=-1, pose=dict(arm_f=(20, 60)), t=t)
    figure(c, 'neighbor2', 2040, 1010, face=-1, pose=dict(arm_f=(20, 30)), t=t)
    for k, n in enumerate(['romashka', 'sosulka', 'pushinka', 'bubenchik']):
        goat(c, n, 560 - k * 110, 1030 + (k % 2) * 20, face=-1, t=t + k, scale=0.6, bucket_on=2.0 if n == 'bubenchik' else 0)
    if sultan: goat_on_roof(c, 'sultan', ROOF_X['sultan'], t, face=-1, head=-20, sy=0.92)
    ladder(c, 860, 1010, 980, bath_roof_y(980, BX, BG) + 30)
    if ram_on_ladder:
        figure(c, 'ramadan', 900, 830, face=ram_face, pose=ramadan_pose or dict(arm_f=(150, -20), arm_b=(140, -10)), t=t, talk=ram_talk, mouth=ram_mouth, back=ram_back)
    return

def sc24(c, t, L):
    k = ease(seg(t, L.s(0), L.s(1) + 0.4))
    c.save(); cam(c, lerp(1100, 950, k), lerp(540, 600, k), lerp(1.0, 1.15, k))
    marks = [L.at('Я же говорил'), L.at('Верблюдицу'), L.at('Калитку'), L.at('Будильник'), L.at('Сколько можно')]
    jab = max([damped(t - m, 1, 2.5, 5) for m in marks if t > m] or [0])
    turned = t > L.s(1) - 0.2
    pose = dict(arm_f=(150 + 20 * jab, -30), arm_b=(140, -10)) if not turned else dict(arm_f=(110 + 40 * jab, -20 - 20 * jab), arm_b=(140, -10), lean=-6)
    bath_after(c, t, tint_k=0.6 * k, ramadan_pose=pose, ram_face=1 if not turned else -1, ram_talk=talk(t, (L.s(1), L.D)), ram_mouth='frown', ram_back=not turned)
    # Зарина и Динар
    figure(c, 'zarina', 600, 1010, face=1, pose=dict(arm_f=(140, -40), arm_b=(140, -40), head=-4) if t < L.s(1) else dict(arm_f=(10, 20), head=10), t=t, extra={'apron': True})
    figure(c, 'dinar', 1560, 1010, face=-1, pose=dict(arm_f=(30, 40), head=6), t=t, extra={'no_shoe_front': True, 'hay_hair': True})
    figure(c, 'umar', 420, 1020, face=1, pose=dict(curls=0.2), t=t)
    set_tint(None, 0)
    c.restore()

def sc25(c, t, L):
    c.save(); cam(c, 950, 600, 1.15)
    bath_after(c, t, tint_k=0.6, ramadan_pose=dict(arm_f=(110, -20), arm_b=(140, -10), lean=-6), ram_face=-1)
    figure(c, 'zarina', 600, 1010, face=1, pose=dict(arm_f=(10, 20), head=22, sy=0.97), t=t, extra={'apron': True}, mouth='frown')
    look = ease(seg(t, L.at('Динар сидел'), L.at('Динар сидел') + 0.8))
    dp = dict(arm_f=(lerp(30, 70, look), lerp(40, 60, look)), head=lerp(6, 25, look))
    figure(c, 'dinar', 1560, 1010, face=-1, pose=dp, t=t, extra={'no_shoe_front': True, 'hay_hair': True}, mouth='frown')
    if look > 0:
        hp = hand_pos('dinar', 1560, 1010, -1, dp); boot(c, hp[0], hp[1] + 10, 0.8, ang=-20)
    uk = ease(seg(t, L.at('Только Умар'), L.at('спросил снизу')))
    ux = lerp(420, 780, uk)
    up = pose_walk(ux / 15, 1) if 0 < uk < 1 else {}
    up.update(curls=0.3, head=-25 * (uk >= 1))
    if uk >= 1: up['arm_f'] = (130, -20)
    figure(c, 'umar', ux, 1020, face=1, pose=up, t=t, talk=talk(t, (L.s(4), L.e(5))))
    set_tint(None, 0)
    c.restore()

def sc26(c, t, L):
    warm = ease(seg(t, L.at('Терпение') - 0.3, L.at('Терпение') + 1.5))
    down = ease(seg(t, L.at('Он снял'), L.at('Он снял') + 2.2))
    c.save(); cam(c, lerp(950, 900, down), lerp(600, 560, down), lerp(1.15, 1.05, down))
    froz = ease(seg(t, L.s(0), L.s(0) + 0.4))
    if down < 0.01:
        pose = dict(arm_f=(lerp(110, 30, ease(seg(t, L.s(1), L.s(1) + 1))), -20), arm_b=(140, -10), lean=-6, head=lerp(0, 18, ease(seg(t, L.s(1), L.s(1) + 1))))
        bath_after(c, t, tint_k=0.6 * (1 - warm), ramadan_pose=pose, ram_face=-1, ram_talk=talk(t, (L.s(1), L.e(2))), ram_mouth='line')
    else:
        bath_after(c, t, tint_k=0.0, sultan=False, ram_on_ladder=False)
        k1 = ease(seg(t, L.at('Он снял'), L.at('Он снял') + 1.6))
        ry = lerp(830, 1010, k1); rx = lerp(900, 880, k1)
        bow = ease(seg(t, L.at('Простите меня') - 0.3, L.at('Простите меня') + 0.6))
        figure(c, 'ramadan', rx, ry, face=-1, pose=dict(arm_f=(60 + 20 * (1 - k1), 40), lean=12 * bow, head=15 * bow), t=t, talk=talk(t, (L.at('Простите меня'), L.D)), mouth='line')
        if k1 < 1:
            hp = hand_pos('ramadan', rx, ry, -1, dict(arm_f=(60 + 20 * (1 - k1), 40)))
            goat(c, 'sultan', hp[0], hp[1] + 60, face=-1, t=0, scale=0.5)
        else:
            goat(c, 'sultan', 1160, 1040, face=-1, t=t, scale=0.6)
    # «сабр» тихо светится
    sa = ease_back(seg(t, L.at('Сабр') - 0.2, L.at('Сабр') + 0.5)) * (1 - ease(seg(t, L.e(2) + 1.0, L.e(2) + 1.8)))
    if sa > 0.01:
        c.save(); c.translate(900, 470); c.scale(sa, sa); glow(c, 0, 0, 200, hx('FFE6A0'), 0.4)
        fill(c, rr(-140, -50, 140, 50, 14), PAL['white']); text(c, 'сабр', 0, 20, 58, hx('1F2A4D'), sh=0); c.restore()
    figure(c, 'zarina', 600, 1010, face=1, pose=dict(arm_f=(10, 20), head=lerp(22, 5, down), sy=0.97), t=t, extra={'apron': True})
    figure(c, 'dinar', 1560, 1010, face=-1, pose=dict(arm_f=(70, 60), head=lerp(25, 5, down)), t=t, extra={'no_shoe_front': True, 'hay_hair': True})
    figure(c, 'umar', 780, 1020, face=1, pose=dict(curls=0.3, head=-25 * (1 - down)), t=t, mouth='smile' if warm > 0.5 else 'line')
    c.restore()

def sc27(c, t, L):
    c.save(); cam(c, 1000, 560, 1.05)
    bath_after(c, t, tint_k=0.0, sultan=False, ram_on_ladder=False)
    goat(c, 'sultan', 1160, 1040, face=-1, t=t, scale=0.6)
    figure(c, 'ramadan', 880, 1010, face=1 if t > L.s(3) else -1, pose=dict(arm_f=(20, 30)), t=t, mouth='smile' if t > L.s(3) + 1 else 'line')
    zs = ease(seg(t, L.s(1), L.s(1) + 0.8))
    figure(c, 'zarina', lerp(600, 720, zs), 1010, face=1, pose=dict(pose_walk(600 / 20, 0), arm_f=(lerp(10, 50, zs), 40), head=8), t=t, talk=talk(t, (L.s(1), L.e(2))), extra={'apron': True})
    out = ease(seg(t, L.s(3) - 0.3, L.s(3) + 1.0))
    shake_ = math.sin(t * 12) * (L.at('вынимая сено') < t < L.at('вынимая сено') + 1.6)
    dx = lerp(1560, 1080, out)
    hand = ease_back(seg(t, L.at('Давай, абый'), L.at('Давай, абый') + 0.5))
    figure(c, 'dinar', dx, 1010, face=-1, pose=dict(pose_walk(dx / 20, 1 if 0 < out < 1 else 0), arm_f=(lerp(160 + 20 * shake_, 90, hand), lerp(-40, 0, hand)), head=-5 + 6 * shake_), t=t, talk=talk(t, (L.s(3), L.D)),
           extra={'no_shoe_front': True, 'hay_hair': t < L.at('вынимая сено') + 1.2}, mouth='smile' if hand > 0.5 else 'line')
    if L.at('вынимая сено') < t < L.at('вынимая сено') + 1.6: hay_burst(c, dx, 760, (t - L.at('вынимая сено')) % 0.8, 0.8, 5)
    figure(c, 'umar', 420, 1020, face=1, pose=dict(curls=0.6, bob=-0.05 * abs(math.sin(t * 5)) * (t > L.s(3) + 1)), t=t, mouth='smile')
    c.restore()

def mosque_yard(c, t, mood='day', tables=1.0, benches=1.0, steam=1.0, fire=1.0, lanterns=0.0, people=None):
    outdoor(c, t, mood, far_mosque=False)
    ground_strip(c, 760, hx('D9C49A'))
    mosque(c, 360, 780, 0.75, light=hx('FFD98A') if mood in ('sunset', 'evening') else None)
    kazan(c, 1750, 880, 0.7, t, steam=steam, fire=fire)
    for i in range(6):
        if lanterns > 0:
            on = clamp01(lanterns * 6 - i)
            lantern(c, 800 + i * 190, 520 + 15 * math.sin(i * 1.3), on, t)
            if i < 5: lineup_rope(c, 800 + i * 190, 480, 990 + i * 190, 480, 18)

def long_tables(c, t, k_tables=1.0, k_benches=1.0, rows=(900, 1020)):
    for r, y in enumerate(rows):
        for q in range(3):
            kk = ease_back(seg(k_tables * 6 - (r * 3 + q), 0, 1))
            if kk <= 0: continue
            x = 800 + q * 380 + (1 - kk) * 400
            table(c, x, y, 360, 110, cloth=(244, 233, 211, 1.0))

def sc28(c, t, L):
    c.save(); cam(c, 1000, 560, 1.0)
    kt = ease(seg(t, L.at('Столы встали') - 2, L.at('скамейки'))) if t > 0 else 0
    kt = max(kt, seg(t, 0.5, L.at('скамейки')))
    mosque_yard(c, t, 'day', steam=ease(seg(t, L.at('казан задымился'), L.at('казан задымился') + 1.5)), fire=ease(seg(t, L.at('казан задымился') - 1, L.at('казан задымился'))))
    # козы привязаны у засова (слева)
    fence(c, -100, 420, 900, 110); gate(c, 420, 900, 0.0, string=False, latch=True)
    for k, n in enumerate(GOAT_ORDER):
        goat(c, n, 120 + k * 70, 1040 + (k % 2) * 20, face=1, t=t + k, scale=0.45, bucket_on=0, head=-20 + 6 * math.sin(t + k))
        lineup_rope(c, 560, 830, 140 + k * 70, 960, 40)
    long_tables(c, t, kt)
    # трое работают: несут скамейку и столы
    ph = t * 0.35
    for k, (who, base) in enumerate((('ramadan', 0.0), ('dinar', 0.33), ('zarina', 0.66))):
        f = (ph + base) % 1
        x = lerp(600, 1700, ease(f * 2)) if f < 0.5 else lerp(1700, 600, ease(f * 2 - 1))
        face = 1 if f < 0.5 else -1
        pose = pose_walk(x / 25, 1); pose['arm_f'] = (80, -20); pose['arm_b'] = (80, -20)
        figure(c, who, x, 1060, face=face, pose=pose, t=t, mouth='smile', extra={'apron': who == 'zarina'})
        hp = hand_pos(who, x, 1060, face, pose)
        if who == 'zarina': plate_echpochmak(c, hp[0], hp[1] - 4, 4, 0.5)
        else: bench(c, hp[0], hp[1] + 30, 200, 30)
    c.restore()

def sc29(c, t, L):
    c.save(); cam(c, 1100, 560, 1.0)
    gulsum_yard(c, t)
    bench(c, 960, 960, 360, 90)
    figure(c, 'gulsum', 1300, 1000, face=-1, pose=dict(lean=6, arm_f=(30 + 40 * ease(seg(t, L.s(1) + 1, L.s(1) + 2)), 30)), t=t)
    k = ease(seg(t, 0.2, L.s(1) + 0.6)); x = lerp(300, 1080, k)
    give = ease(seg(t, L.at('вернула платок') - 0.3, L.at('вернула платок') + 0.6))
    pose = pose_walk(x / 20, 1 if k < 1 else 0); pose.update(arm_f=(lerp(70, 95, give), -10), head=20)
    figure(c, 'zarina', x, 1000, face=1, pose=pose, t=t, talk=talk(t, (L.s(2), L.D)), mouth='frown')
    hp = hand_pos('zarina', x, 1000, 1, pose)
    scarf_item(c, lerp(hp[0] + 20, 1180, give * 0.4), hp[1] - 10, 0.6, flutter=math.sin(t * 2))
    c.restore()

def sc30(c, t, L):
    sw = L.s(3) - 0.3
    if t < sw:
        c.save(); cam(c, 1100, 560, 1.05)
        gulsum_yard(c, t)
        bench(c, 960, 960, 360, 90)
        figure(c, 'gulsum', 1300, 1000, face=-1, pose=dict(lean=6, arm_f=(70, 20), head=-6 + 8 * math.sin(t * 2.5) * (t < L.e(0))), t=t, talk=talk(t, (L.s(0), L.at('козы', 1))), mouth='smile')
        scarf_item(c, 1230, 790, 0.6)
        figure(c, 'zarina', 1080, 1000, face=1, pose=dict(arm_f=(30, 40), head=lerp(20, 5, ease(seg(t, L.s(1), L.s(1) + 1)))), t=t, talk=talk(t, (L.s(1), L.e(2))))
        c.restore()
    else:
        tt = t - sw
        c.save(); cam(c, 960, 560, 1.0)
        interior(c, wall=hx('D2A06B'), floor_y=830)
        window(c, 1550, 380, 260, 240, light=lerp(0, 1, 1) and mix(hx('BFE3F2'), hx('F3B27A'), seg(tt, 0, 6)), inside=True, curtain=hx('F1E4C8'))
        oven(c, 560, 830, 1.0, t)
        ty = table(c, 1150, 900, 520, 130)
        n = int(clamp01(tt / 6) * 15)
        tray(c, 1050, ty - 10, min(5, n), 0.9, hot=1.0, t=t); tray(c, 1250, ty - 10, max(0, min(5, n - 5)), 0.9, hot=1.0, t=t)
        if n > 10: tray(c, 1150, ty - 50, n - 10, 0.9, hot=1.0, t=t)
        ph = math.sin(t * 5)
        figure(c, 'zarina', 860, 990, face=1, pose=dict(arm_f=(70 + 15 * ph, 30), arm_b=(60 - 15 * ph, 30), lean=6), t=t, extra={'apron': True}, mouth='line')
        c.restore()

def sc31(c, t, L):
    c.save(); cam(c, 1000, 560, 1.0)
    mosque_yard(c, t, 'evening')
    long_tables(c, t, 1.0)
    birch(c, 400, 1000, 560, t=t, s=1.1)
    sit = L.at('присел') if 'присел' in L.text else L.s(0) + 3
    k = ease(seg(t, 0, sit))
    x = lerp(1400, 560, k)
    shaky = math.sin(t * 18) * 3
    if t < sit:
        pose = pose_walk(x / 25, 0.8); pose['arm_f'] = (80, -20); pose['arm_b'] = (80, -20); pose['sy'] = 1 - 0.03 * abs(math.sin(t * 5))
        figure(c, 'dinar', x + shaky, 1060, face=-1, pose=pose, t=t, extra={'no_shoe_front': True})
        hp = hand_pos('dinar', x, 1060, -1, pose); bench(c, hp[0], hp[1] + 30, 200, 30)
    else:
        sd = ease(seg(t, sit, sit + 0.8))
        bench(c, 760, 1060, 200, 30)
        figure(c, 'dinar', 560, 1060 + 0, face=1, pose=dict(sy=lerp(1, 0.7, sd), leg_f=lerp(0, 60, sd), leg_b=lerp(0, 50, sd), arm_f=(30, 40), head=lerp(0, 14, sd)), t=t, talk=talk(t, (L.s(1), L.D)), extra={'no_shoe_front': True}, mouth='line')
    figure(c, 'ramadan', 1100, 1060, face=-1, pose=dict(arm_f=(30, 30), head=8), t=t)
    c.restore()

def sc32(c, t, L):
    c.save(); cam(c, 900, 560, 1.05)
    mosque_yard(c, t, 'evening')
    long_tables(c, t, 1.0)
    birch(c, 400, 1000, 560, t=t, s=1.1)
    c.drawPath(ov(400, 1070, 300, 40), P((40, 30, 50, 0.25), raw=True))
    k = ease(seg(t, L.s(0) + 0.5, L.s(1)))
    dx = lerp(560, 430, k)
    rx = lerp(1100, 560, ease(seg(t, 0, L.s(1) - 0.5)))
    figure(c, 'dinar', dx, 1060, face=1, pose=dict(sy=0.7, leg_f=60, leg_b=50, arm_f=(30, 40), head=lerp(14, 4, k)), t=t, extra={'no_shoe_front': True}, mouth='smile' if t > L.e(1) - 1 else 'line')
    pose = dict(arm_f=(lerp(20, 90, ease(seg(t, L.s(1) - 0.5, L.s(1)))), 20), lean=lerp(0, 14, k))
    figure(c, 'ramadan', rx, 1060, face=-1, pose=dict(pose_walk(rx / 30, 1 if t < L.s(1) - 0.5 else 0), **pose), t=t, talk=talk(t, (L.s(2), L.D)), mouth='smile')
    c.restore()

def sc33(c, t, L):
    lt = ease(seg(t, 0.2, L.e(0)))
    pray = (L.at('помолились') - 0.3, L.at('принялись') - 0.2)
    c.save(); cam(c, 1000 + 80 * seg(t, 0, L.D), 560, 1.0)
    mosque_yard(c, t, 'sunset', lanterns=lt, steam=0.6)
    if pray[0] < t < pray[1]:
        # люди стоят рядами спиной к нам, спокойно
        for k, who in enumerate(['neighbor1', 'ramadan', 'dinar', 'imam', 'neighbor1']):
            figure(c, who, 760 + k * 210, 1000, face=1, pose=dict(arm_f=(25, 60), arm_b=(25, 60)), t=t, back=True, scale=0.85)
        for k, who in enumerate(['zarina', 'gulsum', 'neighbor2']):
            figure(c, who, 1900 + k * 160, 1020, face=1, pose=dict(arm_f=(25, 60)), t=t, back=True, scale=0.75)
    else:
        long_tables(c, t, 1.0, rows=(930,))
        seated = [('imam', 760), ('neighbor1', 900), ('ramadan', 1180), ('dinar', 1300), ('gulsum', 1560), ('neighbor2', 1700), ('umar', 1440)]
        for who, x in seated:
            figure(c, who, x, 990, face=1 if x < 1400 else -1, pose=dict(sy=0.82, arm_f=(70, 30)), t=t, scale=0.8, mouth='smile', talk=0.3 * (math.sin(t * 0.7 + x) > 0.6))
        for k in range(3):
            dates_water(c, 820 + k * 380, 800, 0.8)
        if t > L.at('принялись'):
            for k in range(3): plate_echpochmak(c, 900 + k * 380, 805, 4, 0.5, steam=1.0, t=t)
        gz = ease(seg(t, L.at('Зарина успела') - 0.3, L.at('первую тарелку') + 0.6))
        if t > L.at('Зарина успела') - 0.3:
            zx = lerp(2300, 1640, gz)
            pose = pose_walk(zx / 20, 1 if gz < 1 else 0); pose['arm_f'] = (80, -10); pose['arm_b'] = (80, -10)
            figure(c, 'zarina', zx, 1010, face=-1, pose=pose, t=t, mouth='smile')
            hp = hand_pos('zarina', zx, 1010, -1, pose); plate_echpochmak(c, hp[0] - 20, hp[1] - 4, 6, 0.55, steam=1.0, t=t)
        if t > L.at('Старушка'):
            glow(c, 1560, 760, 300, hx('FFD98A'), 0.3 * ease(seg(t, L.at('Старушка'), L.at('Старушка') + 1.5)))
    c.restore()

def sc34(c, t, L):
    g = L.g
    pan = ease(seg(t, L.at('Зарина приделала') - 0.8, L.at('Зарина приделала') + 0.6))
    c.save(); cam(c, lerp(760, 1500, pan), 560, 1.0)
    # слева: коридор (срез дома), справа: калитка
    outdoor(c, t, 'morning')
    ground_strip(c, 760, GROUND, PATH)
    c.save(); c.clipRect(skia.Rect(-300, 0, 1080, 1100))
    interior(c, wall=hx('C9935C'), floor_y=860)
    shelf(c, 300, 340, 260)
    put = ease(seg(t, L.at('положил телефон') - 0.3, L.at('положил телефон') + 1.0))
    reach = ease_back(seg(t, L.at('полку') - 0.5, L.at('полку') + 0.3))
    dp = dict(arm_f=(lerp(30, 175, reach), lerp(30, -5, reach)), lean=-4 * reach)
    figure(c, 'dinar', 420, 1000, face=-1, pose=dp, t=t, talk=talk(t, (L.at('попросил'), L.e(1))), mouth='smile')
    if reach < 0.9:
        hp = hand_pos('dinar', 420, 1000, -1, dp); phone(c, hp[0], hp[1] - 10, 0.9, glow_=False)
    else:
        phone(c, 300, 312, 0.9, ang=90, glow_=False)
    figure(c, 'ramadan', 760, 1000, face=-1, pose=dict(arm_f=(30, 30)), t=t, mouth='smile')
    c.restore()
    fill(c, rr(1060, 0, 1100, 1100, 2), shade(PAL['wood'], 0.6))
    c.save(); c.translate(600, 0)
    fence(c, 600, 1060, 880, 110); fence(c, 1204, 1700, 880, 110)
    lt = L.at('засов'); hk = L.at('крючок'); st = L.at('верёвочку')
    gate(c, 1060, 880, 0.0, string=t > st, latch=t > lt)
    if t > hk: c.drawPath(circ(1190, 790, 8), P(hx('5A5A62'), stroke=4))
    hammer = math.sin(t * 10) * (lt - 1 < t < st + 0.5)
    figure(c, 'zarina', 900, 1000, face=1, pose=dict(arm_f=(100 + 25 * hammer, -10), arm_b=(60, 30)), t=t)
    # Умар и табличка
    sg = ease_back(seg(t, L.at('нарисовал') + 0.3, L.at('повесил') + 0.3))
    if t > L.at('нарисовал'):
        figure(c, 'umar', 1420, 1010, face=-1, pose=dict(arm_f=(150 if sg < 1 else 20, -20), curls=0.5), t=t, mouth='smile')
        bite = ease(seg(t, g - 0.2, g + 0.2))
        sign(c, 1450, lerp(640, 780, sg), 0.7, ang=-4 + damped(t - g, 6, 2, 3) if t > g else -4, bite=bite)
    # Султан изучает табличку
    if t > L.at('хотя') - 0.5:
        k = ease(seg(t, L.at('хотя'), L.at('хотя') + 0.8))
        tilt = 25 * math.sin((t - L.at('хотя')) * 2.5) * (t < g - 0.3)
        goat(c, 'sultan', lerp(1900, 1580, k), 1020, face=-1, t=t, walk=1.0 if k < 1 else 0, scale=0.65, head=-15 + tilt, chew=1 if t > g else 0)
    c.restore()
    c.restore()

def sc35(c, t, L):
    c.save(); cam(c, 960, 560, 1.02)
    kitchen(c, t, 'predawn', win_light=hx('3E4F86'))
    c.save(); c.clipPath(rr(1330, 270, 1630, 570, 4), doAntiAlias=True)
    for k, n in enumerate(['romashka', 'sosulka']):
        goat(c, n, 1600 - k * 90 + 20 * math.sin(t * 0.4), 560, face=1, t=t, scale=0.35, head=10, walk=0.3)
    c.drawLine(1380, 520, 1560, 480, P(hx('E9E1C9'), stroke=2))
    c.restore()
    ty = table(c, 960, 900, 700, 140, cloth=hx('F1E4C8'))
    plate_echpochmak(c, 960, ty - 4, 4, 0.6); dates_water(c, 780, ty - 6, 0.6); dates_water(c, 1150, ty - 6, 0.6)
    din_in = ease(seg(t, 0.2, 1.4))
    zar_in = ease(seg(t, L.s(2), L.s(2) + 1.2))
    figure(c, 'dinar', lerp(-200, 560, din_in), 990, face=1, pose=pose_walk(t * 3, 1) if din_in < 1 else dict(arm_f=(60, 30), sy=0.95), t=t, talk=talk(t, (L.s(3), L.D)), mouth='smile')
    figure(c, 'ramadan', 960, 1010, face=1 if t < L.s(3) else -1, pose=dict(arm_f=(30, 40)), t=t, mouth='smile')
    if t > L.s(2):
        zx = lerp(2100, 1340, zar_in)
        figure(c, 'zarina', zx, 990, face=-1, pose=pose_walk(zx / 20, 1) if zar_in < 1 else dict(arm_f=(30, 30)), t=t, talk=talk(t, (L.at('рассказала'), L.e(2))), mouth='smile')
        figure(c, 'umar', zx + 140, 1000, face=-1, pose=dict(curls=0.6), t=t, mouth='smile')
    c.restore()

def sc36(c, t, L):
    dawn = seg(t, 0, L.D)
    nb = ease(seg(t, L.at('Он открыл') - 0.3, L.at('Он открыл') + 0.8)) * (1 - ease(seg(t, L.at('А потом') + 0.5, L.at('А потом') + 1.5)))
    c.save(); cam(c, 960, 560, 1.02)
    kitchen(c, t, 'dawn', win_light=mix(hx('3E4F86'), hx('F2C9A0'), dawn))
    ty = table(c, 960, 900, 700, 140, cloth=hx('F1E4C8'))
    plate_echpochmak(c, 960, ty - 4, 2, 0.6)
    figure(c, 'dinar', 560, 990, face=1, pose=dict(arm_f=(60, 30), sy=0.95), t=t, mouth='smile')
    figure(c, 'zarina', 1340, 990, face=-1, pose=dict(arm_f=(30, 30)), t=t, mouth='smile')
    figure(c, 'umar', 1480, 1000, face=-1, pose=dict(curls=0.4), t=t, mouth='smile')
    figure(c, 'ramadan', 960, 1010, face=-1, pose=dict(arm_f=(60 + 10 * math.sin(t * 2) * talk(t, (L.s(0), L.e(1))), 40)), t=t,
           talk=talk(t, (L.s(0), L.at('мягко', 1)), (L.at('Пророк'), L.e(1)), (L.at('Добрый совет'), L.D)), mouth='smile')
    if nb > 0.01:
        c.save(); c.translate(960, 420); c.scale(nb, nb)
        wk = ease(seg(t, L.at('рифк') - 0.3, L.at('рифк') + 0.9))
        notebook(c, 0, 0, 1.3, words=[('сабр', 0), ('рифк', 1)], write=wk, underline=0)
        c.restore()
    c.restore()

def sc37(c, t, L):
    c.save(); cam(c, 960, 540, 1.0 + 0.03 * seg(t, 0, L.D))
    outdoor(c, t, 'dawn')
    ground_strip(c, 820, GROUND, PATH)
    house(c, 300, 820, w=420, h=260, t=t, chimney_smoke=1, light=hx('FFD98A'))
    bathhouse(c, 1650, 840, t=t)
    for k, n in enumerate(GOAT_ORDER):
        goat(c, n, (k * 160 + t * 50) % 2400 - 300, 1020, face=1, t=t + k, walk=0.7, scale=0.5, bucket_on=0)
    lineup_rope(c, -300 + t * 50 % 160, 950, 2200, 950, 0)
    a = ease_back(seg(t, 0.2, 1.0))
    c.save(); c.translate(960, 380); c.scale(a, a)
    notebook(c, 0, 0, 1.25, words=[('сабр', 0), ('рифк', 1)])
    c.restore()
    b = ease(seg(t, 1.0, 2.0))
    if b > 0:
        fill(c, rr(760, 640, 1160, 760, 16), (61, 124, 201, b)); text(c, 'Конец', 960, 724, 72, (251, 247, 238, b))
    c.restore()

SCENES = [sc0, sc1, sc2, sc3, sc4, sc5, sc6, sc7, sc8, sc9, sc10, sc11, sc12, sc13, sc14, sc15, sc16, sc17, sc18, sc19, sc20,
          sc21, sc22, sc23, sc24, sc25, sc26, sc27, sc28, sc29, sc30, sc31, sc32, sc33, sc34, sc35, sc36, sc37]
TRANS = {7: 'fade', 8: 'fade', 9: 'push', 10: 'push', 15: 'fade', 16: 'fade', 17: 'fade', 19: 'push', 20: 'push',
         23: 'fade', 24: 'fade', 25: 'fade', 26: 'fade', 29: 'fade', 31: 'fade', 35: 'fade'}

def draw_scene(c, i, t):
    set_tint(None, 0)
    c.save()
    if i < 0: sc_title(c, t, TL['title']['t_end'])
    else: SCENES[i](c, max(0.0, t), LOC[i])
    c.restore(); set_tint(None, 0)

def shutters_overlay(c, p):
    """резные ставни: закрываются (p 0..0.5) и раскрываются (0.5..1)"""
    k = ease(p * 2) if p < 0.5 else ease((1 - p) * 2)
    for sd in (-1, 1):
        w = W / 2 * k
        if w < 1: continue
        x0 = 0 if sd < 0 else W - w
        fill(c, rr(x0, -20, x0 + w, H + 20, 6), PAL['teal'])
        c.drawPath(rr(x0 + 20, 40, x0 + w - 20, H - 40, 10), P(shade(PAL['teal'], 0.9), stroke=6)) if w > 60 else None
        if w > 220:
            cx = x0 + w / 2 if sd < 0 else x0 + w / 2
            c.drawPath(ov(cx, H / 2, min(130, w * 0.2), 170), P(PAL['white'])); tulip(c, cx, H / 2 + 30, 2.0, PAL['red'])
