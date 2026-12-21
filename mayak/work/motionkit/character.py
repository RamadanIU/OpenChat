# -*- coding: utf-8 -*-
"""motionkit.character: скелетный герой без глаз и носа (лицо — только рот).

Один скелет на всех людей: ребёнок, взрослый, старик отличаются пропорциями (build),
одеждой и головным убором. Поэтому ЛЮБАЯ анимация из motionkit.anim подходит
ЛЮБОМУ герою.

Система координат позы (вид сбоку/в три четверти, герой смотрит вправо, face=+1):
  углы конечностей отсчитываются ОТ ВЕРТИКАЛИ ВНИЗ, плюс = вперёд (куда смотрит герой);
  0 = висит вниз, 90 = вперёд горизонтально, 180 = вверх, -40 = назад.
  sf/ef – плечо/локоть передней руки, sb/eb – задней;
  hf/kf – бедро/колено передней ноги, hb/kb – задней (колено + = голень уходит назад);
  lean – наклон корпуса (+ вперёд), neck – наклон головы (+ кивок вниз),
  rot – поворот всего тела вокруг таза (+ падение вперёд, -90 лёжа на спине, 90 ничком),
  air – подъём над землёй (доли роста), dx/dy – смещение (доли роста),
  sq – сжатие/растяжение (1 норма, 0.8 сплющен, 1.15 вытянут),
  seat/sw – высота сиденья (доли роста) и вес посадки 0..1 (стул, скамья, край),
  ff/fb – наклон стоп (+ носок вверх, - на цыпочках),
  look – поворот головы 0 анфас .. 1 профиль, back – спиной к зрителю,
  mouth – 'line','smile','grin','o','frown','open','wavy','smirk','flat'; talk 0..1 – «говорит».
"""
import math
import skia
from .core import (S, C, fill, stroke, shape, limb, taper, circle, oval, path_smooth, path_poly,
                   path_circle, path_oval, shade, mix, rgb, lerp, clamp, clamp01, noise1, ground_shadow,
                   shadow_layer, rot2)

LW = 1 / 400.0   # масштаб обводки в локальных единицах (рост = 1)

BUILDS = {
    #          голова шея  корпус плечо пред. бедро голень стопа  ш.руки ш.ноги ш.тела кисть таз
    'adult':   dict(head=.095, neck=.035, torso=.29, uarm=.165, farm=.15, thigh=.22, shin=.205, foot=.085,
                    arm_w=.052, leg_w=.062, body_w=.115, hand=.031, pelvis=.06, posture=0),
    'elder':   dict(head=.098, neck=.03, torso=.28, uarm=.16, farm=.145, thigh=.215, shin=.2, foot=.085,
                    arm_w=.05, leg_w=.058, body_w=.118, hand=.03, pelvis=.06, posture=7),
    'teen':    dict(head=.105, neck=.03, torso=.27, uarm=.155, farm=.14, thigh=.205, shin=.195, foot=.08,
                    arm_w=.05, leg_w=.06, body_w=.105, hand=.031, pelvis=.055, posture=0),
    'child':   dict(head=.13, neck=.022, torso=.235, uarm=.13, farm=.12, thigh=.175, shin=.165, foot=.08,
                    arm_w=.058, leg_w=.068, body_w=.118, hand=.038, pelvis=.06, posture=0),
    'toddler': dict(head=.155, neck=.015, torso=.22, uarm=.115, farm=.105, thigh=.15, shin=.14, foot=.08,
                    arm_w=.064, leg_w=.078, body_w=.135, hand=.042, pelvis=.065, posture=0),
}

BASE_POSE = dict(lean=0.0, neck=0.0, sf=9.0, ef=12.0, sb=-7.0, eb=10.0, hf=3.0, kf=3.0, hb=-3.0, kb=3.0,
                 ff=0.0, fb=0.0, dx=0.0, dy=0.0, rot=0.0, sq=1.0, air=0.0, seat=0.25, sw=0.0,
                 look=0.45, back=False, mouth='line', talk=0.0, hc=0.0, wind=0.0,
                 rf=None, rfw=1.0, rb=None, rbw=1.0)


def pose(**kw):
    p = dict(BASE_POSE); p.update(kw); return p


def _v(a_deg, L):            # вектор длины L под углом от вертикали вниз (+ вперёд)
    r = math.radians(a_deg); return (math.sin(r) * L, math.cos(r) * L)


def _add(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k)


class Character:
    """Герой. Все цвета — '#hex' или (r,g,b).

    build: 'adult' | 'elder' | 'teen' | 'child' | 'toddler'
    robe_len: длина верхней одежды по ноге: 0.3 рубашка, 0.6 туника, 1.1 до колена,
              1.85 до щиколотки (тоб, абая). head: 'hair','kufi','ghutra','turban','hijab','none'
    beard: None|'short'|'full'|'long'.  belly: 0..1 полнота.  flare: расширение рукава/подола.
    """
    def __init__(self, name='hero', build='adult', skin='#c98f63', top='#e9e2d0', robe_len=1.85, pants='#d9d2c0',
                 shoes='#6b4a33', head='kufi', head_col='#ffffff', head_col2=None, hair='#2e2119', beard=None,
                 beard_col=None, vest=None, sash=None, trim=None, belly=0.0, flare=0.25, sleeve=None,
                 mouth_col='#5a2e22', pattern=None):
        self.name, self.build = name, build
        self.b = dict(BUILDS[build])
        self.skin, self.top, self.robe_len, self.pants, self.shoes = skin, top, robe_len, pants, shoes
        self.head, self.head_col, self.head_col2, self.hair = head, head_col, head_col2, hair
        self.beard, self.beard_col = beard, beard_col or hair
        self.vest, self.sash, self.trim, self.belly, self.flare = vest, sash, trim, belly, flare
        self.sleeve = sleeve or top
        self.mouth_col, self.pattern = mouth_col, pattern

    def variant(self, **kw):
        """Новый герой на основе этого: boy.variant(name='Умар', top='#3d7ea6')"""
        d = dict(self.__dict__); d.pop('b'); d.update(kw)
        return Character(**d)

    # ------------------------------------------------------------ скелет
    def seat_height(self):
        """Высота сиденья (доли роста), при которой стопы стоят на полу."""
        b = self.b; return b['shin'] + 0.03

    def skeleton(self, p, targets=None):
        b = self.b; L = p['lean'] + b['posture']
        r = math.radians(L); up = (math.sin(r), -math.cos(r)); n = (math.cos(r), math.sin(r))
        P = (0.0, 0.0)
        N = _add(P, up, b['torso'])                       # основание шеи
        Sh = _add(N, up, -0.035)                          # плечи
        HL = L + p['neck']
        Hc = _add(N, _v(180 - HL, 1), b['neck'] + b['head'] * .92)  # центр головы (вверх вдоль шеи)
        J = dict(P=P, N=N, S=Sh, Hc=Hc, up=up, n=n, L=L, HL=HL)
        for side, sa, ea, off in (('f', p['sf'], p['ef'], .012), ('b', p['sb'], p['eb'], -.018)):
            s0 = _add(Sh, n, off)
            tgt = p.get('r' + side) if targets is None else targets.get(side, p.get('r' + side))
            wgt = p.get('r' + side + 'w', 1.0)
            if tgt is not None and wgt > 0:
                T = self._target(tgt, J, p, side)
                isa, iea = ik2(s0, T, b['uarm'], b['farm'])
                sa, ea = lerp(sa, isa, wgt), lerp(ea, iea, wgt)
            e = _add(s0, _v(sa, b['uarm'])); h = _add(e, _v(sa + ea, b['farm']))
            J['sh' + side], J['el' + side], J['ha' + side] = s0, e, h
        for side, ha, ka, ft, off in (('f', p['hf'], p['kf'], p['ff'], .014), ('b', p['hb'], p['kb'], p['fb'], -.014)):
            hp = (off, 0.0); k = _add(hp, _v(ha, b['thigh'])); sa = ha - ka
            a = _add(k, _v(sa, b['shin']))
            fr = math.radians(sa + ft); fdir = (math.cos(fr), -math.sin(fr))
            J['hp' + side], J['kn' + side], J['an' + side] = hp, k, a
            J['heel' + side] = _add(a, fdir, -b['foot'] * .25)
            J['toe' + side] = _add(a, fdir, b['foot'] * .8)
            J['sa' + side] = sa
        return J

    def _target(self, tgt, J, p, side):
        """Цель для руки: имя точки на теле или (x, y) в локальных координатах."""
        if isinstance(tgt, tuple) and len(tgt) == 3 and not isinstance(tgt[0], (int, float)):
            a = self._target(tgt[0], J, p, side); c = self._target(tgt[1], J, p, side); k = tgt[2]
            return (lerp(a[0], c[0], k), lerp(a[1], c[1], k))
        if not isinstance(tgt, str): return tgt
        b = self.b; R = b['head']; lk = p['look']; hand = b['hand']
        named_head = {'mouth': (R * (.08 + .55 * lk) + hand * .9, R * .5), 'chin': (R * (.25 + .4 * lk) + hand, R * .9),
                      'brow': (R * (.3 + .45 * lk) + hand * .6, -R * .38), 'face': (R * (.3 + .4 * lk) + hand * .8, R * .25),
                      'ear': (-R * .05, R * .05), 'forehead': (R * .05, -R * .72), 'top': (0, -R * 1.15), 'cheek': (R * (.15 + .5 * lk) + hand, R * .35)}
        if tgt in named_head:
            x, y = named_head[tgt]; rx, ry = rot2(x, y, J['HL']); return (J['Hc'][0] + rx, J['Hc'][1] + ry)
        up, n, bw = J['up'], J['n'], b['body_w']
        body = {'chest': _add(_add(J['S'], up, -.06), n, bw * 1.15), 'belly': _add(_add(J['P'], up, .09), n, bw * (1.25 + self.belly * .5)),
                'hip': _add(_add(J['P'], up, .03), n, bw * .6), 'back': _add(_add(J['P'], up, .06), n, -bw * 1.2)}
        return body[tgt]

    def _ground(self, J, p):
        b = self.b; rot = p['rot']; pts = []
        fr = .028
        for s in 'fb':
            pts += [(J['heel' + s], fr), (J['toe' + s], fr), (J['kn' + s], b['leg_w'] / 2)]
            if p['hc'] > 0: pts.append((J['ha' + s], b['hand']))
        pts += [(J['P'], b['pelvis']), (J['Hc'], b['head']), (J['S'], b['body_w'] * .8),
                (J['N'], b['body_w'] * .7)]
        maxy = -1e9
        for (x, y), r in pts:
            xr, yr = rot2(x, y, rot)
            maxy = max(maxy, yr + r)
        return maxy

    def matrix(self, x, y, h, p, face=1.0):
        J = self.skeleton(p); maxy = self._ground(J, p)
        b = self.b
        auto_py = y - maxy * h - p['air'] * h
        seat_py = y - (p['seat'] + b['pelvis']) * h
        py = lerp(auto_py, seat_py, clamp01(p['sw'])) + p['dy'] * h
        ylow = py + maxy * h
        sq = p['sq']; sx = 1.0 / max(sq, .3) ** .8
        M = skia.Matrix()
        M.preTranslate(x + p['dx'] * h, ylow)
        M.preScale(face * sx, sq)
        M.preTranslate(0, -maxy * h)
        M.preScale(h, h)
        M.preRotate(p['rot'])
        return M, J, ylow

    # ------------------------------------------------------------ рисование
    def draw(self, cv, x, y, h, p=None, face=1.0, t=0.0, held=None, shadow=True, reach=None):
        """Нарисовать героя. y — линия земли, h — рост в px.
        held(cv, hand_x, hand_y) — рисует предмет в руке (между телом и передней рукой).
        reach={'f': (wx, wy), 'b': (wx, wy)} — дотянуться рукой до точки на экране (дверная ручка,
        рука другого героя, предмет на столе): углы руки считаются сами (IK).
        Возвращает словарь мировых координат суставов: hand_f, hand_b, head, mouth, top,
        pelvis, foot_f, foot_b, shoulder."""
        p = pose(**(p or {}))
        M, J, ylow = self.matrix(x, y, h, p, face)
        if reach:
            inv = skia.Matrix(); M.invert(inv)
            loc = {k: tuple(inv.mapXY(*v)) for k, v in reach.items()}
            J = self.skeleton(p, loc)
        b = self.b
        mp = lambda q: tuple(M.mapXY(q[0], q[1]))
        out = dict(hand_f=mp(J['haf']), hand_b=mp(J['hab']), head=mp(J['Hc']), pelvis=mp(J['P']),
                   foot_f=mp(J['anf']), foot_b=mp(J['anb']), shoulder=mp(J['S']), neck=mp(J['N']),
                   top=mp(_add(J['Hc'], _v(180 - J['HL'], 1), b['head'])), M=M, J=J)
        mx, my = self._mouth_pos(J, p)
        out['mouth'] = mp((mx, my))
        if shadow:
            lift = max(0.0, (y - ylow) / h)
            ground_shadow(cv, x + p['dx'] * h, y, h * .2 * (1 - min(.6, lift)), h * .035 * (1 - min(.6, lift)),
                          a=.22 * (1 - min(.7, lift * 1.5)))
        with shadow_layer(cv, h / 400):
            cv.save(); cv.concat(M)
            self._arm(cv, J, 'b', .8)
            self._leg(cv, J, 'b', .82)
            self._leg(cv, J, 'f', 1.0)
            self._torso(cv, J, p, t)
            self._head(cv, J, p, t)
            if held is not None:
                cv.restore(); held(cv, *out['hand_f']); cv.save(); cv.concat(M)
            self._arm(cv, J, 'f', 1.0)
            cv.restore()
        return out

    def _arm(self, cv, J, s, k):
        b = self.b; sc = shade(self.sleeve, k); sk = shade(self.skin, k)
        w = b['arm_w']; fl = 1 + self.flare * (1.0 if self.robe_len > 1 else .3)
        sh, el, ha = J['sh' + s], J['el' + s], J['ha' + s]
        wx, wy = lerp(el[0], ha[0], .74), lerp(el[1], ha[1], .74)
        if s == 'f' and S().outline <= 0:      # мягкий контур, чтобы рука не сливалась с одеждой
            limb(cv, [sh, el, (wx, wy)], w + .014, shade(self.sleeve, .72), a=.55, outline=False)
        cx, cy = lerp(el[0], ha[0], .35), lerp(el[1], ha[1], .35)
        if S().outline > 0:
            ow = S().outline * LW
            limb(cv, [sh, el, (wx, wy)], w + 2 * ow, S().ink, outline=False)
            taper(cv, (cx, cy), (wx, wy), w * .98, w * fl, sc, lw=LW)
        limb(cv, [sh, el, (wx, wy)], w, sc, outline=False)
        taper(cv, (cx, cy), (wx, wy), w * .98, w * fl, sc, lw=LW, outline=False)
        circle(cv, ha[0], ha[1], b['hand'], sk, lw=LW)

    def _leg(self, cv, J, s, k):
        b = self.b; pc = shade(self.pants, k); sh = shade(self.shoes, k); w = b['leg_w']
        limb(cv, [J['hp' + s], J['kn' + s], J['an' + s]], w * .92, pc, lw=LW)
        hx, hy = J['heel' + s]; tx, ty = J['toe' + s]
        taper(cv, (hx, hy), (tx, ty), .052, .046, sh, lw=LW)

    def _leg_point(self, J, s, u):
        if u <= 1: a, c = J['hp' + s], J['kn' + s]; return (lerp(a[0], c[0], u), lerp(a[1], c[1], u))
        a, c = J['kn' + s], J['an' + s]; u = min(u - 1, 1.0); return (lerp(a[0], c[0], u), lerp(a[1], c[1], u))

    def _torso(self, cv, J, p, t):
        b = self.b; up, n = J['up'], J['n']; P, Sh, N = J['P'], J['S'], J['N']
        bw = b['body_w']; bl = self.belly
        SF = _add(Sh, n, bw * .78); SB = _add(Sh, n, -bw * .78)
        mid = ((P[0] + Sh[0]) / 2, (P[1] + Sh[1]) / 2)
        CF = _add(mid, n, bw * (.98 + bl * .45)); CB = _add(mid, n, -bw * .92)
        WF = _add(P, n, bw * (1.0 + bl * .55)); WB = _add(P, n, -bw * .95)
        rl = self.robe_len
        hf = self._leg_point(J, 'f', rl); hb = self._leg_point(J, 'b', rl)
        if rl < .45:   # рубашка: подол у таза
            hf = _add(WF, up, -rl * b['thigh'] * .8); hb = _add(WB, up, -rl * b['thigh'] * .8)
        m = (bw * .5 + self.flare * .05 * rl) if rl >= .45 else bw * .12
        Fp, Bp = (hf, hb) if hf[0] >= hb[0] else (hb, hf)
        HF = (Fp[0] + m, Fp[1] + .01); HB = (Bp[0] - m, Bp[1] + .01)
        mw = bw * (1.3 + .6 * self.flare)      # подол не растягивается бесконечно: при беге видны ноги
        standing = min(J['knf'][1], J['knb'][1]) > J['P'][1] + b['thigh'] * .55
        if rl > 1.02 and standing:
            cxh = J['P'][0]
            if HF[0] > cxh + mw: HF = (cxh + mw, min(HF[1], J['P'][1] + b['thigh'] * 1.1 + b['shin'] * .55))
            if HB[0] < cxh - mw: HB = (cxh - mw, min(HB[1], J['P'][1] + b['thigh'] * 1.1 + b['shin'] * .55))
        if HF[0] - HB[0] < bw * 2.0:
            c = (HF[0] + HB[0]) / 2; HF = (c + bw, HF[1]); HB = (c - bw, HB[1])
        sway = .006 * math.sin(t * 2.3) + p['wind'] * .03
        HM = ((HF[0] + HB[0]) / 2 + sway, max(HF[1], HB[1]) + .012)
        pts = [SB, _add(N, up, .012), SF, CF, WF]
        if rl > 1.02:
            kf = max(J['knf'], J['knb'], key=lambda q: q[0]); kb = min(J['knf'], J['knb'], key=lambda q: q[0])
            kfx, kbx = kf[0] + m * .6, kb[0] - m * .6
            if standing: kfx = min(kfx, HF[0] + bw * .25); kbx = max(kbx, HB[0] - bw * .25)
            pts.append((kfx, min(kf[1], HF[1] - .02)))
            pts += [HF, HM, HB, (kbx, min(kb[1], HB[1] - .02))]
        else:
            pts += [HF, HM, HB]
        pts += [WB, CB]
        path = path_smooth(pts, True, .55)
        shape(cv, path, self.top, lw=LW)
        if self.pattern == 'stripes':
            cv.save(); cv.clipPath(path, doAntiAlias=True)
            for i in range(-6, 14):
                q0 = _add(P, up, i * .045); cv.drawLine(q0[0] - .4, q0[1], q0[0] + .4, q0[1],
                                                       stroke(shade(self.top, .9), .014))
            cv.restore()
        if self.vest:
            vf = [SF, CF, WF, _add(_add(WF, up, -.02), n, -bw * .55), _add(Sh, n, bw * .28)]
            vb = [SB, _add(Sh, n, -bw * .2), _add(_add(WB, up, -.02), n, bw * .25), WB, CB]
            shape(cv, path_smooth(vb, True, .3), shade(self.vest, .85), lw=LW)
            shape(cv, path_smooth(vf, True, .3), self.vest, lw=LW)
        if self.sash:
            a = _add(_add(P, up, .035), n, -bw * .97); c = _add(_add(P, up, .035), n, bw * (1.02 + bl * .55))
            limb(cv, [a, c], .034, self.sash, lw=LW)
        if self.trim:
            cv.save(); cv.clipPath(path, doAntiAlias=True)
            hp = skia.Path(); hp.moveTo(HB[0] - .05, HB[1] - .02); hp.quadTo(HM[0], HM[1] + .01, HF[0] + .05, HF[1] - .02)
            cv.drawPath(hp, stroke(self.trim, .028)); cv.restore()
            q0 = _add(N, n, .02); q1 = _add(q0, up, -.07)
            cv.drawLine(q0[0], q0[1], q1[0], q1[1], stroke(self.trim, .012))

    def _mouth_pos(self, J, p):
        R = self.b['head']; lk = p['look']
        lx, ly = R * (.08 + .55 * lk), R * .47
        rx, ry = rot2(lx, ly, J['HL'])
        return J['Hc'][0] + rx, J['Hc'][1] + ry

    def _head(self, cv, J, p, t):
        b = self.b; R = b['head']; Hc = J['Hc']; N = J['N']
        limb(cv, [N, _add(Hc, J['up'], -R * .5)], .048 if self.build != 'child' else .055, shade(self.skin, .9), lw=LW)
        cv.save(); cv.translate(*Hc); cv.rotate(J['HL'])
        lk = clamp01(p['look']); back = p['back']; hd = self.head
        sk = self.skin; hc = self.head_col; hc2 = self.head_col2 or shade(hc, .8)
        if hd in ('hijab', 'ghutra'):
            drape_back = [(-R * .95, -R * .1), (-R * 1.18, R * .9), (-R * 1.25, R * 1.75), (-R * .2, R * 1.95)]
            if hd == 'hijab':
                pts = [(-R * .3, -R * 1.12), (-R * 1.05, -R * .35)] + drape_back + \
                      [(R * .75, R * 1.75), (R * 1.0, R * .95), (R * .98, -R * .3), (R * .45, -R * 1.08)]
            else:
                pts = [(-R * .3, -R * 1.12), (-R * 1.05, -R * .35)] + drape_back + \
                      [(-R * .05, R * 1.3), (R * .1, R * .4), (R * .98, -R * .3), (R * .45, -R * 1.08)]
            shape(cv, path_smooth(pts, True, .6), hc, lw=LW)
            if not back:
                fx, fy = R * (.1 + .3 * lk), R * .1
                frx, fry = R * (.6 - .1 * lk), R * (.7 if hd == 'hijab' else .78)
                if hd == 'ghutra':
                    fy += R * .04
                cv.drawPath(path_oval(fx, fy, frx * 1.12, fry * 1.08), fill(shade(hc, .86)))
                circle_path = path_oval(fx, fy, frx, fry)
                shape(cv, circle_path, sk, lw=LW)
                if hd == 'ghutra' and self.beard:
                    self._beard(cv, R, lk, fx, fy, frx, fry)
                self._mouth(cv, R, lk, p, t)
            if hd == 'ghutra':
                ag = self.head_col2 or '#2a2321'
                for dy in (-.62, -.47):
                    cv.drawPath(_ellipse_arc(R * .02, R * dy, R * 1.02, R * .2), stroke(ag, R * .085))
            if hd == 'hijab':
                cv.drawPath(_ellipse_arc(R * (.1 + .3 * lk), R * .1, R * (.62 - .1 * lk), R * .74, 200, 140),
                            stroke(hc2, R * .07))
        else:
            if hd == 'hair' or hd == 'kufi' or hd == 'none' or hd == 'turban':
                hp = path_circle(0, 0, R)
                shape(cv, hp, sk, lw=LW)
                # волосы: макушка + затылок (затылок растёт с поворотом в профиль)
                if hd in ('hair', 'kufi', 'turban'):
                    xb = R * (-1.2 + 1.15 * lk) if not back else R * 1.5
                    cv.save(); cv.clipPath(hp, doAntiAlias=True)
                    reg = skia.Path(); reg.moveTo(-R * 1.5, -R * 1.5); reg.lineTo(R * 1.5, -R * 1.5)
                    reg.lineTo(R * 1.5, -R * .38); reg.quadTo(R * .2, -R * .6, xb + R * .3, -R * .2)
                    reg.quadTo(xb, R * .3, xb - R * .05, R * 1.5); reg.lineTo(-R * 1.5, R * 1.5); reg.close()
                    cv.drawPath(reg, fill(self.hair)); cv.restore()
                    if S().outline > 0: cv.drawPath(hp, stroke(S().ink, S().outline * LW))
            if hd == 'kufi':
                cap = skia.Path(); cap.addCircle(0, 0, R * 1.05)
                clip = skia.Path(); clip.addRect(skia.Rect(-R * 2, -R * 2, R * 2, -R * .3))
                cap = skia.Op(cap, clip, skia.PathOp.kIntersect_PathOp)
                shape(cv, cap, hc, lw=LW)
                cv.drawLine(-R * .97, -R * .33, R * .97, -R * .33, stroke(hc2, R * .1, cap='butt'))
            if hd == 'turban':
                for i, (yy, rx, ry) in enumerate(((-.52, 1.16, .5), (-.75, 1.0, .42), (-.95, .72, .3))):
                    shape(cv, path_oval(-R * .05, R * yy, R * rx, R * ry), shade(hc, 1 - .05 * i), lw=LW)
                cv.drawPath(_ellipse_arc(-R * .05, -R * .6, R * .95, R * .35, 200, 120), stroke(hc2, R * .05))
            if not back:
                if self.beard:
                    self._beard(cv, R, lk, 0, 0, R, R)
                self._mouth(cv, R, lk, p, t)
        cv.restore()

    def _beard(self, cv, R, lk, fx, fy, frx, fry):
        ext = {'short': 0.0, 'full': .18, 'long': .6}.get(self.beard, 0)
        mx = R * (.08 + .55 * lk)
        x0 = -R * (.75 - .55 * lk)
        pts = [(x0, -R * .05), (x0 + R * .12, R * .55), (mx - R * .25, R * (.98 + ext)), (mx + R * .25, R * (.9 + ext * .8)),
               (mx + R * .42, R * .45), (mx + R * .3, R * .3), (mx, R * .66), (mx - R * .3, R * .35), (x0 + R * .25, R * .05)]
        cv.save(); cv.clipPath(path_oval(fx, fy, frx * 1.01, fry * (1.6 + ext)), doAntiAlias=True)
        shape(cv, path_smooth(pts, True, .55), self.beard_col, lw=LW)
        cv.restore()
        oval(cv, mx, R * .47, R * .2, R * .1, shade(self.skin, .95), lw=LW, outline=False)

    def _mouth(self, cv, R, lk, p, t):
        mx, my = R * (.08 + .55 * lk), R * .47
        w = R * .3 * (1 - .4 * lk); col = self.mouth_col; m = p['mouth']
        talk = p['talk']
        if talk > 0:
            op = talk * clamp01(.5 + .5 * noise1(t * 9, 7) + .25 * math.sin(t * 17))
            if op > .12: m = 'open'
        th = R * .075
        if m == 'smile':
            pth = skia.Path(); pth.addArc(skia.Rect(mx - w, my - w * .9, mx + w, my + w * .45), 25, 130)
            cv.drawPath(pth, stroke(col, th, raw=True))
        elif m == 'grin':
            pth = skia.Path(); pth.moveTo(mx - w, my - w * .1); pth.quadTo(mx, my - w * .25, mx + w, my - w * .1)
            pth.quadTo(mx, my + w * 1.2, mx - w, my - w * .1); cv.drawPath(pth, fill(col, raw=True))
        elif m == 'o':
            cv.drawPath(path_oval(mx, my + w * .1, w * .38, w * .48), fill(col, raw=True))
        elif m == 'open':
            op = .25 + .75 * (talk * clamp01(.5 + .5 * noise1(t * 9, 7) + .25 * math.sin(t * 17)) if talk else .7)
            cv.drawPath(path_oval(mx, my + w * .12, w * .55, w * (.15 + .4 * op)), fill(col, raw=True))
        elif m == 'frown':
            pth = skia.Path(); pth.addArc(skia.Rect(mx - w * .8, my, mx + w * .8, my + w * 1.0), 205, 130)
            cv.drawPath(pth, stroke(col, th, raw=True))
        elif m == 'wavy':
            pth = skia.Path(); pth.moveTo(mx - w * .8, my)
            pth.cubicTo(mx - w * .4, my - w * .3, mx - w * .1, my + w * .3, mx + w * .2, my)
            pth.quadTo(mx + w * .5, my - w * .25, mx + w * .8, my); cv.drawPath(pth, stroke(col, th * .9, raw=True))
        elif m == 'smirk':
            pth = skia.Path(); pth.moveTo(mx - w * .6, my + w * .05); pth.quadTo(mx + w * .3, my + w * .2, mx + w * .8, my - w * .2)
            cv.drawPath(pth, stroke(col, th, raw=True))
        else:   # line / flat
            cv.drawLine(mx - w * .6, my, mx + w * .6, my, stroke(col, th, raw=True))


def ik2(S0, T, l1, l2):
    """Двухзвенная IK: углы (плечо, локоть) в соглашении позы, локоть сгибается «вперёд»."""
    dx, dy = T[0] - S0[0], T[1] - S0[1]; d = math.hypot(dx, dy)
    d = clamp(d, abs(l1 - l2) + 1e-4, l1 + l2 - 1e-4)
    base = math.degrees(math.atan2(dx, dy))
    a = math.degrees(math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)))
    be = math.degrees(math.acos(clamp((l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2), -1, 1)))
    return base - a, 180 - be


def _ellipse_arc(cx, cy, rx, ry, start=185, sweep=170):
    p = skia.Path(); p.addArc(skia.Rect(cx - rx, cy - ry, cx + rx, cy + ry), start, sweep); return p
