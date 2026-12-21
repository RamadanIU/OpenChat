# -*- coding: utf-8 -*-
"""motionkit.animals: животные. Морда без глаз и носа (ноздрей) — только линия рта
(у птиц — клюв как рот). Все четвероногие на одном скелете, поэтому клипы общие.

    from motionkit.animals import ANIMALS, get_animal, aclip
    camel = get_animal('camel')
    camel.draw(cv, x, ground_y, 420, aclip('walk', t), face=1, t=t)
    hen = get_animal('chicken'); hen.draw(cv, x, gy, 90, bclip('peck', t), face=-1, t=t)

Размер s (px) — длина корпуса ≈ высота в холке ×1. Ориентиры для 1080p рядом с героями:
верблюд 300–340, лошадь 280, осёл 220, корова 270, овца 150, ягнёнок 100, коза 140,
собака 130, кошка 95, курица 70, голубь 50, рыба 60, муравей 26, бабочка 40.
"""
import math
import skia
from .core import (band, S, C, fill, stroke, shape, limb, taper, circle, oval, path_smooth, path_poly, path_oval,
                   path_circle, shade, lerp, clamp01, noise1, ground_shadow, shadow_layer, rot2, smooth)

LWA = 1 / 400.0
TAU = 2 * math.pi


def _v(a, L):
    r = math.radians(a); return (math.sin(r) * L, math.cos(r) * L)


def _add(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k)


Q_BASE = dict(fl=-2.0, flk=4.0, fr=2.0, frk=4.0, bl=18.0, blk=34.0, br=22.0, brk=36.0, neck=40.0, head=10.0,
              tail=35.0, tilt=0.0, air=0.0, dy=0.0, sq=1.0, mouth='line', talk=0.0, ear=0.0, lie=0.0)


def qpose(**kw):
    p = dict(Q_BASE); p.update(kw); return p


class Quadruped:
    def __init__(self, name, body='#c9a46b', belly=None, legs=None, hoof='#4a3426', accent=None, mouth_col='#3d2418',
                 body_len=.62, body_h=.30, leg_u=.25, leg_l=.27, leg_w=.075, neck_len=.30, neck_w=.11,
                 head_len=.26, head_h=.15, snout=.6, ears='point', tail='rope', hump=0.0, wool=False, horns=None,
                 beard=False, mane=False, paws=False, spots=None, neck_base=None, tail_len=.3, neck_curve=0):
        self.name = name; self.body, self.belly = body, belly or shade(body, 1.12)
        self.legs, self.hoof, self.accent = legs or shade(body, .9), hoof, accent or shade(body, .7)
        self.mouth_col = mouth_col
        self.bl, self.bh, self.lu, self.ll, self.lw = body_len, body_h, leg_u, leg_l, leg_w
        self.nl, self.nw, self.hl, self.hh, self.snout = neck_len, neck_w, head_len, head_h, snout
        self.ears, self.tail, self.hump, self.wool, self.horns = ears, tail, hump, wool, horns
        self.beard, self.mane, self.paws, self.spots, self.tail_len = beard, mane, paws, spots, tail_len
        self.neck_base = neck_base; self.neck_curve = neck_curve

    def variant(self, **kw):
        d = dict(self.__dict__)
        m = {'bl': 'body_len', 'bh': 'body_h', 'lu': 'leg_u', 'll': 'leg_l', 'lw': 'leg_w', 'nl': 'neck_len',
             'nw': 'neck_w', 'hl': 'head_len', 'hh': 'head_h'}
        d = {m.get(k, k): v for k, v in d.items()}
        if 'body' in kw:      # новая масть: ноги и брюхо пересчитываются от неё, если не заданы
            d['legs'] = kw.get('legs', shade(kw['body'], .9)); d['belly'] = kw.get('belly', shade(kw['body'], 1.12))
            if d.get('paws'): d['hoof'] = kw.get('hoof', kw['body'])
        d.update(kw); return Quadruped(**d)

    # ------------------------------------------------------------
    def _legs(self, p, Bc):
        tl = p['tilt']; out = {}
        for nm, top, near in (('fl', (self.bl * .34, self.bh * .1), 1), ('fr', (self.bl * .30, self.bh * .1), 0),
                              ('bl', (-self.bl * .33, self.bh * .05), 1), ('br', (-self.bl * .37, self.bh * .05), 0)):
            ox, oy = rot2(top[0], top[1], tl); j = (Bc[0] + ox, Bc[1] + oy)
            a = p[nm]; k = p[nm + 'k']
            lf = 1 - .55 * p['lie']
            kn = _add(j, _v(a, self.lu * lf)); ft = _add(kn, _v(a - k, self.ll * lf))
            out[nm] = (j, kn, ft, near)
        return out

    def _geom(self, p):
        h0 = self.lu + self.ll
        Bc = (0.0, -(h0 + self.bh * .35) * (1 - .55 * p['lie']))
        L = self._legs(p, Bc)
        maxy = max(v[2][1] + .015 for v in L.values())
        maxy = max(maxy, Bc[1] + self.bh * .5 if p['lie'] > .5 else -9)
        return Bc, L, maxy

    def draw(self, cv, x, y, s, p=None, face=1.0, t=0.0, shadow=True):
        p = qpose(**(p or {}))
        Bc, L, maxy = self._geom(p)
        M = skia.Matrix(); ylow = y - p['air'] * s + p['dy'] * s
        M.preTranslate(x, ylow); M.preScale(face / max(p['sq'], .3) ** .7, p['sq']); M.preTranslate(0, -maxy * s)
        M.preScale(s, s)
        if shadow:
            ground_shadow(cv, x, y, s * .42, s * .06, a=.2 * (1 - min(.7, p['air'] * 2)))
        mp = lambda q: tuple(M.mapXY(*q))
        with shadow_layer(cv, s / 400):
            cv.save(); cv.concat(M)
            tl = p['tilt']
            # дальние ноги
            for nm in ('br', 'fr'): self._leg(cv, L[nm], .78)
            self._tail(cv, Bc, p, t)
            self._body(cv, Bc, p, t)
            for nm in ('bl', 'fl'): self._leg(cv, L[nm], 1.0)
            hc = self._neck_head(cv, Bc, p, t)
            cv.restore()
        return dict(head=mp(hc), back=mp(_add(Bc, (0, -self.bh * .55))), M=M)

    def _leg(self, cv, leg, k):
        j, kn, ft, near = leg; col = shade(self.legs, k); w = self.lw
        if self.wool:
            col = shade('#3b302a', k)
        taper(cv, j, kn, w * 1.3, w * .8, col, lw=LWA)
        taper(cv, kn, ft, w * .8, w * .62, col, lw=LWA)
        if self.paws:
            oval(cv, ft[0] + w * .25, ft[1] - w * .1, w * .55, w * .32, col, lw=LWA)
        else:
            shape(cv, path_poly([(ft[0] - w * .38, ft[1] - w * .35), (ft[0] + w * .4, ft[1] - w * .35),
                                 (ft[0] + w * .48, ft[1] + .012), (ft[0] - w * .42, ft[1] + .012)]), shade(self.hoof, k), lw=LWA)

    def _body(self, cv, Bc, p, t):
        bl, bh = self.bl, self.bh; tl = p['tilt']
        br = math.sin(TAU * t * .3) * .006
        pts = [(-bl * .5, -bh * .05), (-bl * .42, -bh * .45), (-bl * .1, -bh * .5 - br), (bl * .28, -bh * .5),
               (bl * .5, -bh * .25), (bl * .46, bh * .3), (bl * .2, bh * .5 + br), (-bl * .25, bh * .48), (-bl * .48, bh * .25)]
        pts = [(Bc[0] + rot2(a, b, tl)[0], Bc[1] + rot2(a, b, tl)[1]) for a, b in pts]
        path = path_smooth(pts, True, .6)
        if self.wool:
            for i in range(16):
                a = i / 16 * TAU; rx, ry = bl * .5, bh * .52
                cx, cy = Bc[0] + math.cos(a) * rx * .92, Bc[1] + math.sin(a) * ry * .92
                circle(cv, cx, cy, bh * (.22 + .05 * math.sin(i * 2.3)), self.body, lw=LWA)
        shape(cv, path, self.body, lw=LWA)
        cv.save(); cv.clipPath(path, doAntiAlias=True)
        if not self.wool:
            cv.drawPath(path_oval(Bc[0], Bc[1] + bh * .55, bl * .45, bh * .3), fill(self.belly, .8))
        if self.spots:
            for i in range(6):
                sx = Bc[0] + bl * (-.35 + .14 * i); sy = Bc[1] + bh * (-.2 + .3 * ((i * 7) % 3) / 2)
                cv.drawPath(path_smooth([(sx + bh * .1 * math.cos(a), sy + bh * .09 * math.sin(a) * (1 + .3 * math.sin(3 * a + i)))
                                         for a in [k / 7 * TAU for k in range(7)]], True), fill(self.spots))
        cv.restore()
        if self.hump:
            hp = path_smooth([(Bc[0] - bl * .36, Bc[1] - bh * .38), (Bc[0] - bl * .18, Bc[1] - bh * (.45 + self.hump * .85)),
                              (Bc[0], Bc[1] - bh * (.5 + self.hump)), (Bc[0] + bl * .18, Bc[1] - bh * (.45 + self.hump * .8)),
                              (Bc[0] + bl * .32, Bc[1] - bh * .4),
                              (Bc[0], Bc[1] - bh * .2)], True, .7)
            shape(cv, hp, self.body, lw=LWA)
            if not S().outline:
                cv.drawPath(hp, fill(shade(self.body, 1.06), .5))
        if self.wool:
            for i in range(9):
                circle(cv, Bc[0] + bl * (-.36 + .09 * i), Bc[1] - bh * (.42 + .06 * math.sin(i * 1.7)), bh * .17,
                       shade(self.body, 1.03), lw=LWA)

    def _tail(self, cv, Bc, p, t):
        base = (Bc[0] - self.bl * .47, Bc[1] - self.bh * .2)
        a = p['tail'] + 10 * math.sin(TAU * t * .7) * (1 if self.tail != 'curl' else .3)
        L = self.tail_len
        if self.tail == 'cat':
            pts = [base]
            for i in range(1, 7):
                u = i / 6; ang = -(95 + (p['tail'] + 40) * u) + 18 * math.sin(TAU * t * .5 + u * 2.5)
                pts.append(_add(pts[-1], _v(ang, L / 6)))
            limb(cv, pts, self.lw * .55, self.body, lw=LWA)
            return
        if self.tail == 'curl':
            p0 = base; p1 = _add(p0, _v(150, L * .5)); p2 = _add(p1, _v(60, L * .3))
            limb(cv, [p0, p1, p2], self.lw * .6, self.body, lw=LWA); return
        if self.tail == 'short':
            oval(cv, base[0] - .02, base[1], .045, .03, self.body, lw=LWA); return
        tip = _add(base, _v(-a, L))
        mid = _add(base, _v(-a * .8, L * .5))
        limb(cv, [base, mid, tip], self.lw * .35, self.accent if self.mane else self.body, lw=LWA)
        if self.tail in ('tuft', 'rope'):
            oval(cv, tip[0], tip[1] + .02, .03, .055, self.accent, lw=LWA)
        if self.tail == 'fluffy':
            for i in range(4):
                q = _add(base, _v(-a, L * (.3 + .2 * i))); circle(cv, q[0], q[1], .04, self.accent, lw=LWA)

    def _neck_head(self, cv, Bc, p, t):
        tl = p['tilt']
        nb = self.neck_base or (self.bl * .42, -self.bh * .15)
        nbx, nby = rot2(nb[0], nb[1], tl); N0 = (Bc[0] + nbx, Bc[1] + nby)
        na = p['neck'] - tl * 0
        N1 = _add(N0, _v(180 - na, self.nl))
        if self.mane:
            mp = [_add(N0, _v(180 - na - 90, self.nw * .7)), _add(N1, _v(180 - na - 90, self.nw * .6)),
                  _add(N1, _v(180 - na, .03)), N0]
            shape(cv, path_smooth(mp, True, .5), self.accent, lw=LWA)
        if self.wool:
            taper(cv, N0, N1, self.nw * 1.3, self.nw, self.body, lw=LWA)
        elif self.neck_curve:
            # S-образная шея (верблюд): сначала вперёд-вниз, потом вверх
            Nm = _add(N0, _v(180 - na - self.neck_curve, self.nl * .6))
            band(cv, [N0, Nm, N1], self.nw * 1.4, self.nw * .8, self.body, lw=LWA)
        else:
            taper(cv, N0, N1, self.nw * 1.25, self.nw * .85, self.body, lw=LWA)
        hd = p['head'] + na * .0
        cv.save(); cv.translate(*N1); cv.rotate(hd)
        hl, hh = self.hl, self.hh; sn = self.snout
        # уши за головой
        self._ears(cv, hl, hh, p, t, back=True)
        hp = path_smooth([(-hl * .25, -hh * .55), (hl * .25, -hh * .55), (hl * .75, -hh * .45 * sn), (hl * .82, hh * .05),
                          (hl * .72, hh * .45 * sn + hh * .05), (hl * .2, hh * .55), (-hl * .25, hh * .45)], True, .6)
        hcol = '#3b302a' if self.wool else self.body
        shape(cv, hp, hcol, lw=LWA)
        if self.wool:
            for i in range(4): circle(cv, -hl * .15 + hl * .14 * i, -hh * .55, hh * .26, self.body, lw=LWA)
        self._ears(cv, hl, hh, p, t, back=False)
        if self.horns == 'goat':
            limb(cv, [(-hl * .05, -hh * .5), (-hl * .25, -hh * 1.2), (-hl * .45, -hh * 1.35)], hh * .16, '#d8c8a8', lw=LWA)
        elif self.horns == 'ram':
            cv.drawPath(path_circle(-hl * .1, -hh * .25, hh * .42), stroke('#cdb68f', hh * .2))
        elif self.horns == 'cow':
            limb(cv, [(-hl * .02, -hh * .45), (-hl * .12, -hh * .85), (hl * .05, -hh * 1.05)], hh * .14, '#efe6d2', lw=LWA)
        if self.beard:
            shape(cv, path_poly([(hl * .45, hh * .45), (hl * .62, hh * .45), (hl * .52, hh * 1.0)]), shade(self.body, .85), lw=LWA)
        # рот
        mx0, mx1, my = hl * .5, hl * .78, hh * .3 * sn + hh * .08
        op = 0
        if p['talk']: op = p['talk'] * clamp01(.5 + .5 * math.sin(t * 14))
        mc = self.mouth_col
        if p['mouth'] == 'o' or op > .2:
            cv.drawPath(path_oval((mx0 + mx1) / 2 + hl * .08, my + hh * .05, hl * .07, hh * (.06 + .1 * max(op, .5))), fill(mc, raw=True))
        elif p['mouth'] == 'smile':
            pth = skia.Path(); pth.moveTo(mx0, my - hh * .02); pth.quadTo((mx0 + mx1) / 2, my + hh * .12, mx1, my - hh * .05)
            cv.drawPath(pth, stroke(mc, hh * .055, raw=True))
        else:
            pth = skia.Path(); pth.moveTo(mx0, my); pth.quadTo((mx0 + mx1) / 2, my + hh * .04, mx1, my - hh * .02)
            cv.drawPath(pth, stroke(mc, hh * .05, raw=True))
        cv.restore()
        return N1

    def _ears(self, cv, hl, hh, p, t, back):
        e = self.ears; flick = p['ear'] + 6 * max(0, math.sin(TAU * t * .23)) ** 8 * 3
        col = shade('#3b302a', .9) if self.wool else self.body
        inner = shade(col, 1.25)
        if back:
            if e in ('long', 'point', 'cat'):
                ln = {'long': hh * 1.4, 'point': hh * .7, 'cat': hh * .55}[e]
                cv.save(); cv.translate(-hl * .02, -hh * .45); cv.rotate(-20 - flick)
                shape(cv, path_oval(0, -ln * .5, hh * .18, ln * .5) if e != 'cat' else
                      path_poly([(-hh * .2, 0), (hh * .2, 0), (0, -ln)]), shade(col, .85), lw=LWA)
                cv.restore()
            return
        if e in ('long', 'point'):
            ln = hh * 1.4 if e == 'long' else hh * .7
            cv.save(); cv.translate(-hl * .12, -hh * .45); cv.rotate(-5 - flick)
            shape(cv, path_oval(0, -ln * .5, hh * .2, ln * .5), col, lw=LWA)
            cv.drawPath(path_oval(0, -ln * .5, hh * .09, ln * .36), fill(inner, .8)); cv.restore()
        elif e == 'cat':
            cv.save(); cv.translate(-hl * .12, -hh * .45); cv.rotate(8 - flick)
            shape(cv, path_poly([(-hh * .25, hh * .05), (hh * .25, hh * .05), (0, -hh * .6)]), col, lw=LWA)
            cv.drawPath(path_poly([(-hh * .1, 0), (hh * .1, 0), (0, -hh * .35)]), fill(inner, .8)); cv.restore()
        elif e == 'small':
            oval(cv, -hl * .15, -hh * .55, hh * .12, hh * .2, col, lw=LWA)
        elif e == 'floppy':
            cv.save(); cv.translate(-hl * .1, -hh * .25); cv.rotate(50 + flick * .5)
            shape(cv, path_oval(0, hh * .35, hh * .14, hh * .38), shade(col, .9), lw=LWA); cv.restore()
        elif e == 'side':
            cv.save(); cv.translate(-hl * .15, -hh * .35); cv.rotate(-70 - flick * .5)
            shape(cv, path_oval(0, -hh * .3, hh * .13, hh * .3), col, lw=LWA); cv.restore()


# ---------------------------------------------------------------- птицы, рыбы, насекомые
class Bird:
    def __init__(self, name, body='#e8dcc4', wing=None, tail_col=None, beak='#e0a63a', legs='#d9913a', comb=None,
                 body_len=.6, neck=.18, head=.17, leg_len=.32, tail='fan', fly=False):
        self.name, self.body, self.wing, self.tail_col = name, body, wing or shade(body, .88), tail_col or shade(body, .8)
        self.beak, self.legs, self.comb, self.blen, self.neck, self.head = beak, legs, comb, body_len, neck, head
        self.leg_len, self.tail, self.fly = leg_len, tail, fly

    def variant(self, **kw):
        d = dict(self.__dict__); d['body_len'] = d.pop('blen'); d.update(kw); return Bird(**d)

    def draw(self, cv, x, y, s, p=None, face=1.0, t=0.0, shadow=True):
        p = dict(dict(tilt=0, lf=0, lb=0, wing=0, air=0, head=0, tuck=0, mouth='line', talk=0), **(p or {}))
        bl = self.blen; ll = self.leg_len * (1 - p['tuck'])
        if shadow: ground_shadow(cv, x, y, s * .3, s * .05, a=.18 * (1 - min(.8, p['air'] * 1.5)))
        cv.save(); cv.translate(x, y - p['air'] * s); cv.scale(face * s, s)
        with shadow_layer(cv, s / 400):
            hip = (0, -ll - bl * .22)
            for k, a, col in ((.8, p['lb'], shade(self.legs, .8)), (1, p['lf'], self.legs)):
                kn = _add(hip, _v(a, ll * .5)); ft = _add(kn, _v(a * .3 - 10 * (1 - p['tuck']), ll * .5))
                if p['tuck'] < .8:
                    limb(cv, [hip, kn, ft], .025, col, lw=LWA)
                    limb(cv, [(ft[0] - .05, ft[1]), (ft[0] + .07, ft[1])], .018, col, lw=LWA)
            cv.save(); cv.translate(*hip); cv.rotate(p['tilt'])
            if self.tail == 'fan':
                shape(cv, path_poly([(-bl * .35, -bl * .05), (-bl * .75, -bl * .45), (-bl * .8, -bl * .15), (-bl * .62, bl * .08)]),
                      self.tail_col, lw=LWA)
            else:
                shape(cv, path_poly([(-bl * .35, 0), (-bl * .7, -bl * .08), (-bl * .65, bl * .1)]), self.tail_col, lw=LWA)
            body = path_smooth([(-bl * .5, -bl * .05), (-bl * .1, -bl * .32), (bl * .35, -bl * .25), (bl * .48, bl * .05),
                                (bl * .15, bl * .3), (-bl * .3, bl * .2)], True, .65)
            shape(cv, body, self.body, lw=LWA)
            hx, hy = bl * .4, -bl * .38
            cv.save(); cv.translate(hx, hy); cv.rotate(p['head'])
            if self.comb:
                for i in range(3): circle(cv, -self.head * .3 + self.head * .3 * i, -self.head * .95, self.head * .28, self.comb, lw=LWA)
                oval(cv, self.head * .55, self.head * .75, self.head * .16, self.head * .25, self.comb, lw=LWA)
            circle(cv, 0, 0, self.head, self.body, lw=LWA)
            op = .5 + .5 * math.sin(t * 16) if p['talk'] else (1 if p['mouth'] == 'o' else 0)
            hd = self.head
            shape(cv, path_poly([(hd * .8, -hd * .22 - op * hd * .1), (hd * 1.6, -hd * .02), (hd * .8, hd * .05)]), self.beak, lw=LWA)
            shape(cv, path_poly([(hd * .8, hd * .08), (hd * 1.45, hd * .06 + op * hd * .2), (hd * .8, hd * .3 + op * hd * .1)]),
                  shade(self.beak, .85), lw=LWA)
            cv.restore()
            wa = p['wing']
            cv.save(); cv.translate(-bl * .02, -bl * .12); cv.rotate(-wa)
            shape(cv, path_smooth([(bl * .18, -bl * .02), (-bl * .1, -bl * .08), (-bl * .5, bl * .02), (-bl * .1, bl * .14)], True, .6),
                  self.wing, lw=LWA)
            cv.restore()
            cv.restore()
        cv.restore()


class Fish:
    def __init__(self, name='fish', body='#e8913a', fin=None, belly=None):
        self.name, self.body, self.fin, self.belly = name, body, fin or shade(body, .8), belly or shade(body, 1.25)

    def draw(self, cv, x, y, s, p=None, face=1.0, t=0.0, shadow=False):
        p = p or {}; sw = math.sin(TAU * t * 2.2)
        cv.save(); cv.translate(x, y); cv.scale(face * s, s); cv.rotate(p.get('tilt', 0))
        tx = -.45; ta = 18 * sw
        cv.save(); cv.translate(tx, 0); cv.rotate(ta)
        shape(cv, path_poly([(0, 0), (-.28, -.22), (-.22, 0), (-.28, .22)]), self.fin, lw=LWA); cv.restore()
        shape(cv, path_poly([(-.1, -.22), (.12, -.38), (.2, -.2)]), self.fin, lw=LWA)
        body = path_smooth([(-.5, 0), (-.1, -.25), (.35, -.18), (.5, 0), (.35, .18), (-.1, .22)], True, .6)
        shape(cv, body, self.body, lw=LWA)
        cv.save(); cv.clipPath(body, doAntiAlias=True); cv.drawPath(path_oval(0, .2, .45, .12), fill(self.belly, .8)); cv.restore()
        op = .5 + .5 * math.sin(t * 6)
        cv.drawLine(.38, .05, .48, .02 + .03 * op, stroke('#4a2a1a', .025, raw=True))
        cv.restore()


class Insect:
    """kind='ant' | 'butterfly' | 'bee'. Простой, без глаз."""
    def __init__(self, name='ant', kind='ant', body='#3b2a22', wing='#f2b84b'):
        self.name, self.kind, self.body, self.wing = name, kind, body, wing

    def draw(self, cv, x, y, s, p=None, face=1.0, t=0.0, shadow=True):
        p = p or {}; cv.save(); cv.translate(x, y); cv.scale(face * s, s)
        if self.kind == 'ant':
            ph = TAU * t * 3 * p.get('walk', 1)
            for i, bx in enumerate((-.2, 0, .2)):
                for k in (1, -1):
                    a = 20 * math.sin(ph + i * 2 + (0 if k > 0 else math.pi)) + (i - 1) * 25
                    kn = (bx + .12 * math.sin(math.radians(a)), -.18); ft = (bx + .25 * math.sin(math.radians(a)), 0)
                    limb(cv, [(bx, -.25), kn, ft], .035, shade(self.body, .8 if k < 0 else 1), lw=LWA)
            oval(cv, -.32, -.3, .2, .14, self.body, lw=LWA); oval(cv, 0, -.3, .11, .08, self.body, lw=LWA)
            circle(cv, .24, -.36, .12, self.body, lw=LWA)
            limb(cv, [(.28, -.46), (.38, -.62), (.48, -.6)], .025, self.body, lw=LWA)
        else:
            fl = abs(math.sin(TAU * t * (3 if self.kind == 'butterfly' else 9)))
            for k, sc in ((.8, .55 + .45 * fl), (1, .55 + .45 * fl)):
                cv.save(); cv.scale(1, sc)
                shape(cv, path_smooth([(0, -.05), (-.25, -.55), (.35, -.6), (.1, -.05)], True, .7), shade(self.wing, k), a=.9, lw=LWA)
                if self.kind == 'butterfly':
                    shape(cv, path_smooth([(0, 0), (-.25, .3), (.15, .35), (.08, 0)], True, .7), shade(self.wing, k * .9), lw=LWA)
                cv.restore()
            col = self.body if self.kind == 'butterfly' else '#e8b630'
            oval(cv, 0, 0, .3, .08 if self.kind == 'butterfly' else .14, col, lw=LWA)
            if self.kind == 'bee':
                for bx in (-.1, .05): cv.drawLine(bx, -.13, bx, .13, stroke('#2b2018', .05))
        cv.restore()


# ---------------------------------------------------------------- виды
ANIMALS = {
    'camel': Quadruped('camel', body='#d2a46a', legs='#c49660', hoof='#7a5a3c', body_len=.62, body_h=.28, leg_u=.33,
                       leg_l=.36, leg_w=.07, neck_len=.36, neck_w=.1, head_len=.25, head_h=.13, snout=.7, ears='small',
                       tail='tuft', hump=.5, neck_base=(.42, -.08), neck_curve=-42),
    'horse': Quadruped('horse', body='#8b5a3c', hoof='#2e2420', accent='#3a2a22', body_len=.64, body_h=.32, leg_u=.27,
                       leg_l=.3, leg_w=.085, neck_len=.3, neck_w=.13, head_len=.3, head_h=.14, snout=.7, ears='point', tail='rope',
                       mane=True, tail_len=.38),
    'donkey': Quadruped('donkey', body='#9a9089', belly='#d8d2cb', hoof='#3a3330', accent='#4a4440', body_len=.58, body_h=.3,
                        leg_u=.22, leg_l=.24, neck_len=.24, neck_w=.13, head_len=.3, head_h=.16, snout=.7, ears='long',
                        tail='rope', mane=True),
    'cow': Quadruped('cow', body='#f1ece2', belly='#f6f2ea', spots='#4a3c34', hoof='#3a302a', body_len=.66, body_h=.36,
                     leg_u=.2, leg_l=.22, leg_w=.085, neck_len=.18, neck_w=.17, head_len=.28, head_h=.18, snout=.85,
                     ears='side', tail='rope', horns='cow', tail_len=.36),
    'sheep': Quadruped('sheep', body='#f4efe6', hoof='#2e2622', body_len=.6, body_h=.38, leg_u=.16, leg_l=.17, leg_w=.06,
                       neck_len=.14, neck_w=.14, head_len=.26, head_h=.17, snout=.7, ears='floppy', tail='short', wool=True),
    'lamb': Quadruped('lamb', body='#fbf7f0', hoof='#2e2622', body_len=.55, body_h=.36, leg_u=.2, leg_l=.21, leg_w=.06,
                      neck_len=.14, neck_w=.14, head_len=.28, head_h=.2, snout=.6, ears='floppy', tail='short', wool=True),
    'goat': Quadruped('goat', body='#b8865a', belly='#e6cfae', hoof='#3a2a20', body_len=.58, body_h=.3, leg_u=.2, leg_l=.22,
                      leg_w=.06, neck_len=.2, neck_w=.11, head_len=.26, head_h=.14, snout=.65, ears='floppy', tail='curl',
                      horns='goat', beard=True, tail_len=.15),
    'dog': Quadruped('dog', body='#c79a62', belly='#ead2ad', hoof='#c79a62', body_len=.6, body_h=.3, leg_u=.2, leg_l=.21,
                     leg_w=.07, neck_len=.18, neck_w=.14, head_len=.28, head_h=.18, snout=.6, ears='floppy', tail='curl',
                     paws=True, tail_len=.3),
    'cat': Quadruped('cat', body='#e39a4f', belly='#f3d2a8', hoof='#e39a4f', body_len=.58, body_h=.28, leg_u=.18, leg_l=.19,
                     leg_w=.065, neck_len=.12, neck_w=.15, head_len=.24, head_h=.22, snout=.35, ears='cat', tail='cat',
                     paws=True, tail_len=.5),
}
ANIMALS['kitten'] = ANIMALS['cat'].variant(name='kitten', body='#9b9a9e', belly='#e6e3df', hoof='#9b9a9e', head_len=.28, head_h=.26)
ANIMALS['foal'] = ANIMALS['horse'].variant(name='foal', body='#b07a4f', leg_u=.32, leg_l=.34, head_len=.32, head_h=.16)
ANIMALS['calf_camel'] = ANIMALS['camel'].variant(name='calf_camel', body='#e2bf8a', legs='#d5b07c', head_len=.28, head_h=.15, hump=.45)

BIRDS = {
    'chicken': Bird('chicken', body='#f4ede0', comb='#d6463c'),
    'rooster': Bird('rooster', body='#c8643a', wing='#8c3c24', tail_col='#2f4f3a', comb='#d6463c'),
    'chick': Bird('chick', body='#f6d04d', beak='#e88a2a', leg_len=.25, head=.24, body_len=.45, tail='short'),
    'pigeon': Bird('pigeon', body='#a9adb8', wing='#8a8f9c', tail_col='#6f7482', beak='#c9a28a', legs='#c96a5a', tail='short'),
    'sparrow': Bird('sparrow', body='#b88a5e', wing='#7d5a3c', tail_col='#6b4b33', beak='#5a4a3a', legs='#8a6a4a', tail='short'),
    'duck': Bird('duck', body='#f5f1e8', beak='#f0a23a', legs='#f0a23a', tail='short', head=.19),
    'hoopoe': Bird('hoopoe', body='#d9955a', wing='#3a2e28', tail_col='#2a2420', beak='#3a2e28', legs='#5a4a3a',
                   comb='#e0874a', tail='short'),
}
FISH = {'fish': Fish(), 'fish_blue': Fish('fish_blue', '#4f9fc4'), 'fish_green': Fish('fish_green', '#6fae6a')}
INSECTS = {'ant': Insect('ant'), 'butterfly': Insect('butterfly', 'butterfly', '#3b2a22', '#f2b84b'),
           'bee': Insect('bee', 'bee', '#e8b630', '#e9f1f7')}


def get_animal(name):
    for d in (ANIMALS, BIRDS, FISH, INSECTS):
        if name in d: return d[name]
    raise KeyError(name)


# ---------------------------------------------------------------- клипы четвероногих
def _cycle(t, cad, phases, amp_f=22, amp_b=22, kf=30, kb=30):
    out = {}
    for nm, ph in phases.items():
        a = TAU * (t * cad + ph); s, c = math.sin(a), math.cos(a)
        if nm[0] == 'f':
            out[nm] = Q_BASE[nm] + amp_f * s; out[nm + 'k'] = Q_BASE[nm + 'k'] + kf * max(0, c) ** 1.3
        else:
            out[nm] = Q_BASE[nm] + amp_b * s; out[nm + 'k'] = Q_BASE[nm + 'k'] + kb * max(0, c) ** 1.3
    return out


def a_idle(t, **kw):
    b = math.sin(TAU * t * .3)
    p = qpose(neck=40 + 3 * noise1(t * .4, 1), head=10 + 4 * noise1(t * .3, 2), sq=1 + .006 * b, tail=35 + 8 * noise1(t * .5, 3))
    p.update(kw); return p


def a_walk(t, cad=.8, gait='walk', **kw):
    """gait: walk (четырёхтакт), pace (иноходь, как у верблюда), trot (рысь)."""
    ph = {'walk': dict(bl=0, fl=.25, br=.5, fr=.75), 'pace': dict(fl=0, bl=0, fr=.5, br=.5),
          'trot': dict(fl=0, br=0, fr=.5, bl=.5)}[gait]
    p = qpose(**_cycle(t, cad, ph, 20, 18, 32, 30))
    p.update(neck=42 + 3 * math.sin(TAU * t * cad * 2), head=8 + 3 * math.sin(TAU * t * cad * 2 + 1),
             tilt=1.5 * math.sin(TAU * t * cad * 2))
    p.update(kw); return p


def a_run(t, cad=1.6, **kw):
    """Галоп/бег."""
    ph = dict(fl=0, fr=.1, bl=.5, br=.6)
    p = qpose(**_cycle(t, cad, ph, 38, 34, 70, 50))
    p.update(tilt=6 * math.sin(TAU * t * cad), air=.05 * max(0, math.sin(TAU * t * cad + .5)), neck=55, head=5,
             tail=70, sq=1 + .03 * math.cos(TAU * t * cad * 2))
    p.update(kw); return p


def a_graze(t, **kw):
    c = math.sin(TAU * t * 1.5)
    p = qpose(neck=150, head=40, fl=8, fr=12, mouth='o' if c > .6 else 'line', tail=30 + 8 * math.sin(TAU * t * .6),
              tilt=3, flk=4, frk=4)
    p.update(kw); return p


def a_lie(t, **kw):
    """Лежит, жуёт (верблюд, корова, овца, собака)."""
    c = math.sin(TAU * t * 1.3)
    p = qpose(lie=1, fl=80, flk=165, fr=82, frk=168, bl=75, blk=160, br=78, brk=162, neck=45, head=10, tail=80,
              mouth='o' if c > .7 else 'line', sq=1 + .006 * math.sin(TAU * t * .3))
    p.update(kw); return p


def a_sleep(t, **kw):
    p = a_lie(t); p.update(neck=95, head=45, mouth='line', sq=1 + .012 * math.sin(TAU * t * .22)); p.update(kw); return p


def a_sit(t, **kw):
    """Сидит на задних (кошка, собака)."""
    p = qpose(tilt=-32, bl=95, blk=165, br=97, brk=168, fl=30, flk=0, fr=34, frk=0, neck=25, head=-5, tail=10,
              sq=1 + .006 * math.sin(TAU * t * .3))
    p.update(kw); return p


def a_startle(t, **kw):
    """Испуг/прыжок на месте (0.8 с)."""
    u = clamp01(t / .8); j = math.sin(math.pi * clamp01(u * 1.6))
    p = qpose(air=.15 * j, fl=-20 * j, fr=-15 * j, bl=40 * j + 18, br=45 * j + 22, flk=30 * j, frk=30 * j,
              neck=25, head=-10, tail=80 * j + 35, sq=1 + .1 * j, mouth='o')
    p.update(kw); return p


def a_stubborn(t, **kw):
    """Упирается (упрямый осёл): передние ноги вперёд, тело назад, мотает головой."""
    sh = math.sin(TAU * t * 1.4)
    p = qpose(tilt=-6, fl=-28, flk=0, fr=-24, frk=0, bl=10, blk=40, br=14, brk=40, neck=35 + 8 * sh, head=-5 + 10 * sh,
              mouth='frown' if False else 'line', tail=50)
    p.update(kw); return p


def a_talk(t, **kw):
    p = a_idle(t); p.update(talk=1.0, head=5 + 6 * noise1(t * 1.5, 4)); p.update(kw); return p


def a_drink(t, **kw):
    p = a_graze(t); p.update(neck=155, head=55, mouth='o' if math.sin(TAU * t * 2) > 0 else 'line'); p.update(kw); return p


AN_CLIPS = {'idle': (a_idle, None, 'стоит, дышит, хвост покачивается'),
            'walk': (a_walk, None, 'шаг; gait="pace" для верблюда, "trot" рысь'),
            'run': (a_run, None, 'бег/галоп'),
            'graze': (a_graze, None, 'щиплет траву'), 'drink': (a_drink, None, 'пьёт воду'),
            'lie': (a_lie, None, 'лежит и жуёт'), 'sleep': (a_sleep, None, 'спит лёжа'),
            'sit': (a_sit, None, 'сидит на задних лапах (кошка, собака)'),
            'startle': (a_startle, .8, 'испуганно подпрыгнул'),
            'stubborn': (a_stubborn, None, 'упирается, мотает головой'),
            'talk': (a_talk, None, 'говорит (для сказочных говорящих животных)')}


def aclip(name, t, **kw):
    return AN_CLIPS[name][0](t, **kw)


# ---------------------------------------------------------------- клипы птиц
def b_idle(t, **kw):
    p = dict(head=6 * noise1(t * .8, 2), tilt=2 * noise1(t * .5, 3)); p.update(kw); return p


def b_walk(t, cad=2.0, **kw):
    s = math.sin(TAU * t * cad)
    p = dict(lf=25 * s, lb=-25 * s, head=8 * math.sin(TAU * t * cad * 2), tilt=3 * math.sin(TAU * t * cad * 2)); p.update(kw); return p


def b_peck(t, **kw):
    k = max(0, math.sin(TAU * t * 1.4)) ** 3
    p = dict(tilt=35 * k, head=40 * k, lf=5, lb=-5); p.update(kw); return p


def b_flap(t, **kw):
    w = math.sin(TAU * t * 4)
    p = dict(wing=40 + 40 * w, air=.03 * max(0, w), head=-5); p.update(kw); return p


def b_fly(t, **kw):
    w = math.sin(TAU * t * 3.2)
    p = dict(wing=55 * w + 20, tuck=1, tilt=-6 + 4 * w, air=.03 * w, head=-4); p.update(kw); return p


def b_hop(t, **kw):
    u = abs(math.sin(math.pi * t * 2.5))
    p = dict(air=.15 * u, lf=-20 * u, lb=-20 * u, wing=20 * u); p.update(kw); return p


B_CLIPS = {'idle': (b_idle, None, 'стоит'), 'walk': (b_walk, None, 'идёт'), 'peck': (b_peck, None, 'клюёт зерно'),
           'flap': (b_flap, None, 'хлопает крыльями на месте'), 'fly': (b_fly, None, 'летит (двигай x,y сам)'),
           'hop': (b_hop, None, 'скачет (воробей)')}


def bclip(name, t, **kw):
    return B_CLIPS[name][0](t, **kw)
