# -*- coding: utf-8 -*-
"""chars.py - шарнирные марионетки-вырезки серии: Юсуф, Марьям, Дедушка Хасан, Кот Финик + Сосед, Друзья, рука Мамы.

У ВСЕХ персонажей и животных лицо гладкое: ни глаз, ни носа, ни рта, ни бровей. Эмоции - поза, жест,
наклон головы, значки над головой (icon_*), цвет фона. Здесь нет и не должно быть функций рисования черт лица
(это проверяет lint_faces.py).

Использование:
    from shorts.common import chars
    yusuf = chars.YUSUF                         # готовый герой (синглтон)
    yusuf.draw(canvas, x, y_ground, scale=1.0, pose=chars.walk(phase), t=t)
    chars.CAT.draw(canvas, x, y_ground, 1.0, chars.cat_sit(t), t)
    chars.icon(canvas, 'sweat', *yusuf.anchor('head_top', x, y_ground, 1.0, pose, t), t, t0=2.0)

Координаты героя: (x, y_ground) = точка касания земли между ног (сидя - поверхность сиденья).
Базовая высота при scale=1 (до макушки): Юсуф ~440 px, Марьям ~370, Дедушка ~700 (с чалмой), Сосед ~555, друзья ~410, Финик (сидя) ~250.
"""
import math
import dataclasses
from dataclasses import dataclass

import numpy as np
import skia

from . import paper as pp
from .paper import T, R, Sc, skm, apply_m, clamp, clamp01, lerp, C, PAL, mix, shade, tint

# ====================================================================== поза
@dataclass
class Pose:
    """Поза человека. Углы в градусах. Руки: (плечо, локоть). Плечо: 0 = рука висит вниз, +90 = в сторону
    горизонтально (от тела), +180 = вверх, отрицательные = к телу/через грудь. Локоть: добавляется к углу плеча
    (+ сгибает предплечье вверх/вперёд). arm_a - ведущая рука (на стороне, куда смотрит герой), arm_b - другая."""
    facing: float = 1.0        # +1 смотрит вправо, -1 влево (дробное = разворот; |f|<0.12 зажимается)
    lean: float = 0.0          # наклон корпуса вперёд (+) / назад (-) вокруг бёдер
    bob: float = 0.0           # подъём тела над землёй, px (+ вверх) - прыжок, шаг
    sy: float = 1.0            # сжатие/растяжение по вертикали (от земли); sx - по горизонтали
    sx: float = 1.0
    head_tilt: float = 0.0     # наклон головы вбок (градусы, + в сторону facing)
    head_pitch: float = 0.0    # -1 голова вверх ... +1 вниз
    head_turn: float = 0.0     # -1..1 лёгкий поворот головы (сдвиг)
    arm_a: tuple = (6.0, 8.0)
    arm_b: tuple = (6.0, 8.0)
    arm_a_z: int = 1           # 1 - рука перед торсом, 0 - за торсом (руки за спиной)
    arm_b_z: int = 1
    leg_a: float = 0.0         # угол ноги (+ вперёд)
    leg_b: float = 0.0
    lift_a: float = 0.0        # подъём стопы, px
    lift_b: float = 0.0
    crouch: float = 0.0        # 0..1 присесть
    sit: float = 0.0           # 0..1 сесть по-турецки
    shoulders: float = 0.0     # 0..1 опустить плечи (сутулость, голова вперёд-вниз)
    item_a: str = None         # предмет в ведущей руке (имя из sets.PROPS) или None
    item_b: str = None
    item_a_rot: float = 0.0
    item_b_rot: float = 0.0
    breath: float = 1.0        # сила дыхания (0 выключает)

    def with_(self, **kw):
        return dataclasses.replace(self, **kw)


def lerp_pose(a, b, k):
    """Плавная смесь двух поз (k 0..1). Числа и кортежи интерполируются; предметы и слои берутся по k>=0.5."""
    out = {}
    for f in dataclasses.fields(Pose):
        va, vb = getattr(a, f.name), getattr(b, f.name)
        if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and f.name not in ('arm_a_z', 'arm_b_z'):
            out[f.name] = va + (vb - va) * k
        elif isinstance(va, tuple):
            out[f.name] = tuple(x + (y - x) * k for x, y in zip(va, vb))
        else:
            out[f.name] = vb if k >= 0.5 else va
    return Pose(**out)


def pose_keys(t, kf, ease=pp.ease_in_out):
    """Анимация по ключам позы: pose_keys(t, [(0.0, A), (0.6, B), (1.4, C)]). До первого/после последнего держит позу."""
    if t <= kf[0][0]:
        return kf[0][1]
    for (t0, a), (t1, b) in zip(kf, kf[1:]):
        if t < t1:
            return lerp_pose(a, b, ease((t - t0) / (t1 - t0)))
    return kf[-1][1]


# ====================================================================== спецификация человека
class HumanSpec:
    def __init__(self, name, **kw):
        self.name = name
        self.__dict__.update(kw)


class _Ops(list):
    pass


class HumanRig:
    """Марионетка: ноги, торс, голова, две руки (плечо+локоть) и предметы. Каждая деталь - запечённая вырезка."""

    def __init__(self, spec):
        self.s = spec
        self.name = spec.name
        self._sp = {}

    # ---- спрайты (ленивая запечка)
    def sprite(self, part):
        k = (self.name, part)
        sp = self._sp.get(k)
        if sp is None or sp.res != pp.bake_res():
            fn, bbox = self.s.parts[part]
            sp = pp.bake(('H', self.name, part), fn, bbox)
            self._sp[k] = sp
        return sp

    # ---- раскладка частей
    def layout(self, x, y, scale, pose, t):
        s, p = self.s, pose
        f = p.facing
        fx = f if abs(f) >= 0.12 else (0.12 if f >= 0 else -0.12)
        br = p.breath * math.sin(2 * math.pi * 0.32 * t)
        M0 = T(x, y) @ Sc(scale * fx * p.sx, scale * p.sy)
        c, st = clamp01(p.crouch), clamp01(p.sit)
        leg_sy = 1 - 0.30 * c - 0.36 * st
        spread = 24 * c
        hip_y = -(s.leg_len * leg_sy * math.cos(math.radians(spread)) + s.foot)
        hip_y = lerp(hip_y, -s.sit_hip, st) - p.bob / max(scale, 1e-3) * 1.0
        shd = clamp01(p.shoulders)
        lean = p.lean + 5.5 * shd + 0.7 * br
        ops = []
        anc = {}
        # --- ноги
        for side, ang, lift in ((1, p.leg_a, p.lift_a), (-1, p.leg_b, p.lift_b)):
            a = ang + side * spread + (-80 * side) * st
            sy_ = leg_sy * max(0.3, 1 - lift / s.leg_len) if st < 0.5 else leg_sy
            M = M0 @ T(side * s.hip_dx, hip_y) @ R(-a) @ Sc(1, sy_)
            ops.append(('leg', M, 'main', side))
        Mt = M0 @ T(0, hip_y) @ R(lean)
        Mtorso = Mt @ Sc(1, 1 + 0.010 * br)
        # --- голова
        hp = p.head_pitch
        neck = s.neck_y + 13 * shd
        Mh = (Mt @ T(0, neck + 9 * hp * (1 if hp > 0 else 0.4)) @ T(7 * hp * (1 if hp > 0 else -0.3) + 9 * p.head_turn, -0.6 * br)
              @ R(p.head_tilt + 9 * hp + 0.6 * br) @ Sc(1, 1 - 0.05 * abs(hp)))
        anc['head'] = apply_m(Mh, 0, -s.head_h * 0.5)
        anc['head_top'] = apply_m(Mh, 0, -s.head_h - 20)
        anc['head_side'] = apply_m(Mh, s.head_w * 0.5, -s.head_h * 0.6)
        anc['chest'] = apply_m(Mt, 0, s.neck_y + 70)
        anc['hip'] = apply_m(Mt, 0, 0)
        anc['feet'] = apply_m(M0, 0, 0)
        # --- руки
        arm_ops_back, arm_ops_front = [], []
        for side, (sh, el), z, item, irot, nm in ((1, p.arm_a, p.arm_a_z, p.item_a, p.item_a_rot, 'a'),
                                                  (-1, p.arm_b, p.arm_b_z, p.item_b, p.item_b_rot, 'b')):
            sdx = s.shoulder_dx * (1 - 0.1 * shd)
            sy0 = s.shoulder_y + 8 * shd
            Ma = Mt @ T(side * sdx, sy0) @ R(-side * sh)
            Mf = Ma @ T(0, s.L1) @ R(-side * el)
            hand = apply_m(Mf, 0, s.L2)
            anc['hand_' + nm] = hand
            lst = arm_ops_back if z == 0 else arm_ops_front
            lst.append(('uarm', Ma, 'main', side))
            lst.append(('farm', Mf, 'main', side))
            if item:
                Mi = Mf @ T(0, s.L2 - 4) @ R(irot * side)
                lst.append(('item:' + item, Mi, 'main', side))
        ops += arm_ops_back
        ops.append(('torso', Mtorso, 'main', 0))
        ops.append(('head', Mh, 'main', 0))
        ops += arm_ops_front
        anc['M0'] = M0
        anc['hip_y'] = hip_y
        anc['sit'] = st
        return ops, anc

    def anchor(self, name, x, y, scale=1.0, pose=None, t=0.0):
        """Точка на экране: 'head', 'head_top' (над макушкой - для значков), 'head_side', 'chest', 'hip',
        'hand_a', 'hand_b', 'feet'."""
        ops, anc = self.layout(x, y, scale, pose or IDLE_POSE, t)
        return anc[name]

    # ---- рисование
    def draw(self, canvas, x, y_ground, scale=1.0, pose=None, t=0.0, floor_shadow=True, shadow=True, alpha=1.0):
        from . import sets
        p = pose or IDLE_POSE
        ops, anc = self.layout(x, y_ground, scale, p, t)
        st = anc['sit']
        canvas.save()
        if st > 0.3:     # сидя подол лежит на полу: обрезаем по линии сиденья
            canvas.clipRect(skia.Rect(-5000, -5000, 5000, y_ground + 4 * scale))
        if floor_shadow:
            _floor_group(canvas, x, y_ground, scale, 0.42 * alpha,
                         [(self.sprite(kind), M) for kind, M, layer, side in ops if not kind.startswith('item')])
        pp.ground_shadow(canvas, x, y_ground + 2, 150 * scale * (1.0 if st < 0.3 else 1.35), 24 * scale, alpha=0.9 * alpha)
        for kind, M, layer, side in ops:
            if kind.startswith('item:'):
                sp = sets.prop_sprite(kind[5:])
                sp.draw_m(canvas, skm(M), alpha=alpha, shadow=1.0 if shadow else 0)
            else:
                spr = self.sprite(kind)
                spr.draw_m(canvas, skm(M), alpha=alpha, shadow=1.0 if shadow else 0)
        canvas.restore()
        return anc


def _floor_group(canvas, x, y_ground, scale, alpha, items, reach=360):
    """Тень на полу от всей фигуры одним слоем: перекрывающиеся части не темнеют вдвое."""
    rect = skia.Rect(x - reach * scale, y_ground - 80 * scale, x + reach * scale * 1.6, y_ground + 80 * scale)
    canvas.saveLayerAlpha(rect, int(255 * clamp01(alpha * pp.WORLD.cast_a / 0.30 * 0.9)))
    for sp, M in items:
        sp.draw_floor_m(canvas, skm(M), y_ground)
    canvas.restore()


# ====================================================================== общие детали
def _leg_sprite(color, cuff, foot_fn, length, w_top=18, w_bot=15, hem=None):
    def fn(cv):
        foot_fn(cv)
        path = pp.poly(((-w_top, 0), (w_top, 0), (w_bot, length - 16), (-w_bot, length - 16)), r=(4, 4, 7, 7), seed=3)
        pp.sheet(cv, path, color, seed=11, lift=0, shadow=False)
        if cuff:
            pp.part(cv, pp.rrect(-w_bot - 1, length - 34, 2 * w_bot + 2, 14, 6, seed=5), cuff, seed=5, lift=1.2)
    return fn


def _hand(cv, skin, y, r=13):
    pp.sheet(cv, pp.ellipse(0, y, r, r * 1.12, seed=6), skin, seed=6, lift=0, shadow=False)
    pp.part(cv, pp.ellipse(r * 0.75, y - r * 0.55, r * 0.46, r * 0.62, seed=7, rot=0.5), pp.shade(skin, 0.0), seed=8, lift=1.2)


def _arm_sprites(sleeve, cuff, skin, L1, L2, r1, r2, sleeve2=None):
    def upper(cv):
        pp.sheet(cv, pp.capsule(0, 0, 0, L1, r1, r1 * 0.9, seed=21), sleeve, seed=21, lift=0, shadow=False)
        if sleeve2:
            pp.part(cv, pp.rrect(-r1 + 2, L1 * 0.5, 2 * r1 - 4, 5, 2, seed=22), sleeve2, seed=22, lift=0.5, rim=False)

    def fore(cv):
        _hand(cv, skin, L2 - 2)
        pp.sheet(cv, pp.capsule(0, 0, 0, L2 - 24, r2, r2 * 0.92, seed=23), sleeve, seed=23, lift=0, shadow=False)
        pp.part(cv, pp.rrect(-r2 * 0.95, L2 - 38, r2 * 1.9, 15, 6, seed=24), cuff, seed=24, lift=1.5)

    return upper, fore


# ====================================================================== ЮСУФ
def _yusuf_parts():
    SK, SK2 = 'caramel', 'caramel2'
    KA, KA2, KA3 = 'kamis', mix('kamis', '#5C93BF', 0.55), tint('kamis', 0.45)

    def head(cv):
        for sd in (-1, 1):
            pp.sheet(cv, pp.ellipse(sd * 54, -54, 10, 15, seed=30 + sd), SK2, seed=30, lift=0, shadow=False)
        pp.sheet(cv, pp.blob(0, -57, 55, 60, seed=31, lobes=3, amt=0.02), SK, seed=31, lift=0, shadow=False)
        # белая вязаная тюбетейка
        pts = [(52 * math.cos(a), -80 - 49 * math.sin(a)) for a in np.linspace(math.pi, 0, 30)]
        pts += [(46, -80), (0, -76), (-46, -80)]
        dome = pp.outline(np.array(pts), 0.004, seed=33)
        pp.part(cv, dome, 'white', seed=33, lift=3.0, line_w=2.4)
        # вязка: ряды стежков-«ёлочек», обрезаны куполом
        cv.save()
        cv.clipPath(dome, skia.ClipOp.kIntersect, True)
        for row, yy in enumerate((-118, -106, -94)):
            n = 7 - row
            for i in range(n):
                xx = (i - (n - 1) / 2) * 15 + (7 if row % 2 else 0)
                pp.ink(cv, [(xx - 4.5, yy - 4), (xx, yy + 3), (xx + 4.5, yy - 4)], w=1.9, color=mix('sand2', 'ink', 0.2), a=0.5)
        cv.restore()
        pp.part(cv, pp.rrect(-53, -91, 106, 17, 8, seed=34), mix('white', 'sand', 0.55), seed=34, lift=1.6)
        pp.ink(cv, [(-44, -83), (44, -83)], w=1.6, color=mix('sand2', 'ink', 0.2), a=0.5, dash=(5, 5))

    def torso(cv):
        pts = ((-52, -118), (-30, -130), (30, -130), (52, -118), (72, 66), (-72, 66))
        body = pp.poly(pts, r=(30, 20, 20, 30, 14, 14), seed=40)
        pp.sheet(cv, body, KA, seed=40, lift=0, shadow=False)
        pp.part(cv, pp.rrect(-72, 40, 144, 26, 12, seed=41), KA2, seed=41, lift=1.4, rim=False)     # кайма подола
        pp.part(cv, pp.rrect(-9, -126, 18, 112, 6, seed=42), KA3, seed=42, lift=1.6)                 # планка
        for i, yy in enumerate((-100, -72, -44)):
            pp.part(cv, pp.ellipse(0, yy, 5, 5, seed=43 + i), 'cream', seed=43 + i, lift=1.2, line_w=1.6)
        pp.part(cv, pp.rrect(-30, -135, 60, 17, 8, seed=48), KA3, seed=48, lift=1.6)                  # ворот
        pp.part(cv, pp.rrect(26, -18, 30, 34, 7, seed=49), KA2, seed=49, lift=1.8)                    # карман
        pp.ink(cv, [(28, -8), (54, -8)], w=1.6, color=KA3, a=0.8, dash=(4, 4))

    leg_fn = _leg_sprite('white', mix('white', 'sand', 0.5), lambda cv: _sandal(cv), 150, 18, 15)
    up, fo = _arm_sprites(KA, KA2, SK, 50, 56, 15, 13.5)
    return {
        'head': (head, (-62, -134, 62, 6)),
        'torso': (torso, (-76, -138, 76, 72)),
        'leg': (leg_fn, (-30, -2, 42, 154)),
        'uarm': (up, (-20, -20, 20, 70)),
        'farm': (fo, (-24, -20, 24, 80)),
    }


def _sandal(cv):
    pp.sheet(cv, pp.ellipse(2, 126, 15, 11, seed=50), 'caramel', seed=50, lift=0, shadow=False)
    pp.sheet(cv, pp.rrect(-17, 134, 52, 15, 7, seed=51), 'sandal', seed=51, lift=0, shadow=False)
    pp.part(cv, pp.rrect(-9, 124, 30, 11, 5, seed=52), mix('sandal', 'umber', 0.25), seed=52, lift=1.2, line_w=1.6)


# ====================================================================== МАРЬЯМ
def _maryam_parts():
    SK = 'caramel'
    D, D2, D3 = 'peach', 'peach2', tint('peach', 0.4)
    SC, SC2 = 'pink', 'pink2'

    def head(cv):
        face = pp.blob(0, -64, 40, 48, seed=60, lobes=3, amt=0.02)
        pp.sheet(cv, face, SK, seed=60, lift=0, shadow=False)
        # платок: капюшон + складки на плечах, лицо видно в овальном окне
        outer = pp.poly(((0, -134), (62, -100), (74, -30), (84, 24), (0, 34), (-84, 24), (-74, -30), (-62, -100)),
                        r=(60, 44, 34, 20, 40, 20, 34, 44), seed=61)
        window = pp.ellipse(0, -64, 40, 48, seed=62)
        ring = skia.Op(outer, window, skia.PathOp.kDifference_PathOp)
        pp.sheet(cv, ring, SC, seed=61, lift=3.2, shadow=False)
        # складки ткани
        for i, (x1, y1, x2, y2) in enumerate(((-60, -40, -70, 14), (60, -40, 70, 14), (-48, -20, -50, 22), (48, -20, 50, 22))):
            pp.ink(cv, pp.smooth_curve([(x1, y1), ((x1 + x2) / 2 + (6 if x1 < 0 else -6), (y1 + y2) / 2), (x2, y2)]), w=2.0,
                   color=shade(SC2, 0.15), a=0.55)
        # нижний слой платка (подвернутый край) спереди
        pp.part(cv, pp.rrect(-52, 6, 104, 22, 11, seed=63), SC2, seed=63, lift=2.0)
        # декоративная кайма-строчка вдоль окна
        pp.ink(cv, pp.ellipse(0, -64, 46, 54, wob=0.002, seed=64), w=1.8, color=tint(SC, 0.5), a=0.8, dash=(5, 6))

    def torso(cv):
        body = pp.poly(((-40, -98), (-18, -108), (18, -108), (40, -98), (78, 100), (-78, 100)), r=(24, 16, 16, 24, 14, 14), seed=70)
        pp.sheet(cv, body, D, seed=70, lift=0, shadow=False)
        pp.part(cv, pp.poly(((-38, -96), (38, -96), (46, -50), (-46, -50)), r=10, seed=71), D3, seed=71, lift=1.5)    # кокетка
        pp.part(cv, pp.rrect(-78, 70, 156, 30, 12, seed=72), D2, seed=72, lift=1.4, rim=False)                        # кайма
        for i in range(8):                               # геометрические ромбики по кайме
            xx = -63 + i * 18
            pp.part(cv, pp.ngon(xx, 85, 7, 4, 0, r=1.5, wob=0.0), 'terra', seed=73 + i, lift=0.8, line_w=1.3)
        pp.ink(cv, [(0, -50), (0, 66)], w=1.6, color=shade(D2, 0.1), a=0.5)
        pp.part(cv, pp.ellipse(0, -50, 7, 7, seed=79), 'cream', seed=79, lift=1.0, line_w=1.5)

    shoe = lambda cv: pp.sheet(cv, pp.rrect(-16, 94, 44, 18, 8, seed=80), mix('terra', 'sandal', 0.5), seed=80, lift=0, shadow=False)
    leg_fn = lambda cv: shoe(cv)
    up, fo = _arm_sprites(tint(D, 0.5), D2, SK, 38, 38, 12.5, 11.5)
    return {
        'head': (head, (-90, -142, 90, 40)),
        'torso': (torso, (-84, -114, 84, 106)),
        'leg': (leg_fn, (-24, 88, 36, 118)),
        'uarm': (up, (-18, -18, 18, 50)),
        'farm': (fo, (-22, -18, 22, 62)),
    }


# ====================================================================== ДЕДУШКА ХАСАН
def _hasan_parts():
    SK = mix('caramel', 'caramel2', 0.6)
    ROBE, ROBE2, VEST, VEST2 = 'beige', mix('beige', 'umber', 0.12), 'vest', mix('vest', 'umber', 0.25)
    WH, WH2 = 'white', mix('white', 'sand', 0.5)

    def head(cv):
        cv.save()
        cv.scale(1.12, 1.12)
        for sd in (-1, 1):
            pp.sheet(cv, pp.ellipse(sd * 64, -70, 11, 18, seed=90 + sd), mix(SK, 'umber', 0.12), seed=90, lift=0, shadow=False)
        pp.sheet(cv, pp.blob(0, -72, 62, 70, seed=91, lobes=3, amt=0.02), SK, seed=91, lift=0, shadow=False)
        # борода: аккуратная, белая, фестончатая; от висков вдоль челюсти, закрывает нижнюю треть лица
        pts = []
        for ph in np.linspace(math.radians(-10), math.radians(190), 64):
            rr = 1 + 0.032 * math.cos(ph * 10)
            pts.append((69 * math.cos(ph) * rr, -72 + 86 * math.sin(ph) * rr))
        for x in np.linspace(-60, 60, 30):
            pts.append((x, -27 - 60 * (abs(x) / 60) ** 2.3))
        beard = pp.outline(np.array(pts), 0.003, seed=92, step=4)
        pp.part(cv, beard, 'white', seed=92, lift=2.6, line_w=2.4)
        for (x1, y1, x2, y2) in ((-42, -50, -36, 2), (-16, -38, -14, 8), (16, -38, 14, 8), (42, -50, 36, 2)):
            pp.ink(cv, pp.smooth_curve([(x1, y1), ((x1 + x2) / 2 + 3, (y1 + y2) / 2), (x2, y2)]), w=1.8, color=mix('sand2', 'ink', 0.25), a=0.45)
        # чалма: объёмная, из витков ткани (лента за лентой), хвост ткани сбоку
        turb = pp.blob(0, -168, 76, 54, seed=93, lobes=3, amt=0.03)
        pp.part(cv, turb, WH, seed=93, lift=3.4, line_w=2.6)
        for k in range(3):
            pts_b = [(-72 + 9 * k, -130 - 10 * k), (-38, -164 - 14 * k), (8, -184 - 10 * k), (52 - 4 * k, -168 - 10 * k), (72 - 8 * k, -134 - 8 * k)]
            pp.part(cv, pp.ribbon(tuple(pts_b), (8, 17, 20, 17, 8), seed=97 + k), WH2 if k % 2 == 0 else WH, seed=97 + k, lift=2.0, line_w=2.0)
        pp.part(cv, pp.blob(-4, -216, 22, 10, seed=94, lobes=3), WH2, seed=94, lift=2.0)           # узел сверху
        pp.part(cv, pp.rrect(-72, -136, 144, 22, 11, seed=95), WH2, seed=95, lift=1.8)             # нижний валик у лба
        pp.part(cv, pp.capsule(60, -136, 88, -62, 13, 10, seed=96), WH, seed=96, lift=2.0)         # хвост чалмы
        pp.ink(cv, [(68, -118), (80, -92)], w=1.8, color=mix('sand2', 'ink', 0.3), a=0.5)
        cv.restore()

    def torso(cv):
        body = pp.poly(((-72, -176), (-40, -190), (40, -190), (72, -176), (108, 268), (-108, 268)), r=(40, 24, 24, 40, 14, 14), seed=100)
        pp.sheet(cv, body, ROBE, seed=100, lift=0, shadow=False)
        for xx in (-60, -22, 30, 66):
            pp.ink(cv, [(xx * 1.0, -20), (xx * 1.18, 262)], w=1.8, color=ROBE2, a=0.5)
        pp.part(cv, pp.rrect(-108, 236, 216, 32, 14, seed=101), ROBE2, seed=101, lift=1.4, rim=False)
        # жилет: две половинки с V-вырезом
        for sd in (-1, 1):
            half = pp.poly(((sd * 18, -184), (sd * 66, -172), (sd * 84, -60), (sd * 92, 80), (sd * 8, 94), (sd * 6, -60)),
                           r=(10, 28, 12, 14, 10, 8), seed=102 + sd)
            pp.part(cv, half, VEST, seed=102, lift=2.6, line_w=2.4)
            pp.ink(cv, [(sd * 12, -170), (sd * 12, 84)], w=1.6, color=VEST2, a=0.0)
            pp.ink(cv, pp.smooth_curve([(sd * 20, -178), (sd * 14, -110), (sd * 10, -20), (sd * 12, 84)]), w=1.8, color=tint(VEST, 0.35), a=0.7, dash=(5, 5))
        for i, yy in enumerate((-96, -50, -4, 40)):
            pp.part(cv, pp.ellipse(-4, yy, 6, 6, seed=105 + i), 'beads', seed=105 + i, lift=1.0, line_w=1.5)
        pp.part(cv, pp.rrect(-50, -196, 100, 20, 9, seed=109), ROBE2, seed=109, lift=1.5)   # ворот

    def leg_fn(cv):
        pp.sheet(cv, pp.rrect(-20, 276, 62, 20, 9, seed=110), 'sandal', seed=110, lift=0, shadow=False)
        pp.sheet(cv, pp.rrect(-14, 262, 40, 16, 7, seed=111), mix('sandal', 'sand', 0.2), seed=111, lift=0, shadow=False)
    up, fo = _arm_sprites(ROBE, ROBE2, SK, 84, 88, 22, 21, sleeve2=None)
    return {
        'head': (head, (-112, -262, 124, 40)),
        'torso': (torso, (-114, -202, 114, 276)),
        'leg': (leg_fn, (-30, 256, 50, 300)),
        'uarm': (up, (-30, -30, 30, 100)),
        'farm': (fo, (-34, -30, 34, 112)),
    }


# ====================================================================== СОСЕД и ДРУЗЬЯ
def _neighbor_parts():
    SK = mix('caramel', 'caramel2', 0.35)
    SH, SH2 = 'terra', mix('terra', 'umber', 0.22)
    TR = mix('sand', 'sand2', 0.6)
    CAP = mix('olive2', 'umber', 0.2)

    def head(cv):
        for sd in (-1, 1):
            pp.sheet(cv, pp.ellipse(sd * 56, -60, 10, 16, seed=120 + sd), mix(SK, 'umber', 0.12), seed=120, lift=0, shadow=False)
        pp.sheet(cv, pp.blob(0, -62, 56, 62, seed=121, lobes=3, amt=0.02), SK, seed=121, lift=0, shadow=False)
        bp = []
        for ph in np.linspace(math.radians(-6), math.radians(186), 50):
            rr = 1 + 0.03 * math.cos(ph * 9)
            bp.append((57 * math.cos(ph) * rr, -62 + 70 * math.sin(ph) * rr))
        for x in np.linspace(-52, 52, 26):
            bp.append((x, -22 - 40 * (abs(x) / 52) ** 2.2))
        pp.part(cv, pp.outline(np.array(bp), 0.003, seed=122, step=4), mix('umber', 'sandal', 0.45), seed=122, lift=2.2, line_w=2.2)
        pts = [(54 * math.cos(a), -84 - 38 * math.sin(a)) for a in np.linspace(math.pi, 0, 30)] + [(48, -84), (-48, -84)]
        pp.part(cv, pp.outline(np.array(pts), 0.004, seed=123), CAP, seed=123, lift=2.8, line_w=2.4)
        pp.part(cv, pp.rrect(-52, -92, 104, 14, 7, seed=124), mix(CAP, 'sand', 0.5), seed=124, lift=1.4)

    def torso(cv):
        body = pp.poly(((-60, -150), (-32, -160), (32, -160), (60, -150), (80, 56), (-80, 56)), r=(34, 22, 22, 34, 14, 14), seed=130)
        pp.sheet(cv, body, SH, seed=130, lift=0, shadow=False)
        pp.part(cv, pp.rrect(-80, 30, 160, 26, 12, seed=131), SH2, seed=131, lift=1.4, rim=False)
        pp.part(cv, pp.rrect(-10, -156, 20, 120, 6, seed=132), mix(SH, 'cream', 0.4), seed=132, lift=1.5)
        for i, yy in enumerate((-126, -96, -66)):
            pp.part(cv, pp.ellipse(0, yy, 5, 5, seed=133 + i), 'cream', seed=133 + i, lift=1.0, line_w=1.5)
        pp.part(cv, pp.rrect(-30, -165, 60, 17, 8, seed=137), mix(SH, 'cream', 0.4), seed=137, lift=1.5)
        pp.part(cv, pp.rrect(30, -40, 32, 38, 7, seed=138), SH2, seed=138, lift=1.8)

    def shoe(cv):
        pp.sheet(cv, pp.rrect(-18, 218, 56, 22, 10, seed=140), mix('sandal', 'umber', 0.25), seed=140, lift=0, shadow=False)

    def leg(cv):
        shoe(cv)
        path = pp.poly(((-22, 0), (22, 0), (19, 224), (-19, 224)), r=(4, 4, 8, 8), seed=141)
        pp.sheet(cv, path, TR, seed=141, lift=0, shadow=False)
        pp.part(cv, pp.rrect(-19, 196, 38, 14, 6, seed=142), shade(TR, 0.18), seed=142, lift=1.2)

    up, fo = _arm_sprites(SH, SH2, SK, 66, 64, 19, 17)
    return {
        'head': (head, (-70, -134, 70, 6)),
        'torso': (torso, (-86, -172, 86, 62)),
        'leg': (leg, (-30, -2, 46, 244)),
        'uarm': (up, (-26, -26, 26, 78)),
        'farm': (fo, (-30, -26, 30, 90)),
    }


def _boy_parts(shirt, cap, trousers):
    SK = 'caramel'

    def head(cv):
        pp.sheet(cv, pp.blob(0, -57, 53, 58, seed=150, lobes=3, amt=0.02), SK, seed=150, lift=0, shadow=False)
        pts = [(52 * math.cos(a), -82 - 40 * math.sin(a)) for a in np.linspace(math.pi, 0, 26)] + [(46, -82), (-46, -82)]
        pp.part(cv, pp.outline(np.array(pts), 0.004, seed=151), cap, seed=151, lift=2.6, line_w=2.2)

    def torso(cv):
        body = pp.poly(((-48, -110), (-28, -120), (28, -120), (48, -110), (60, 50), (-60, 50)), r=(26, 18, 18, 26, 12, 12), seed=152)
        pp.sheet(cv, body, shirt, seed=152, lift=0, shadow=False)
        pp.part(cv, pp.rrect(-60, 28, 120, 22, 10, seed=153), shade(shirt, 0.18), seed=153, lift=1.2, rim=False)
        pp.part(cv, pp.rrect(-8, -118, 16, 92, 5, seed=154), tint(shirt, 0.4), seed=154, lift=1.2)

    def leg(cv):
        pp.sheet(cv, pp.rrect(-15, 126, 46, 14, 7, seed=155), 'sandal', seed=155, lift=0, shadow=False)
        pp.sheet(cv, pp.poly(((-17, 0), (17, 0), (14, 132), (-14, 132)), r=(4, 4, 7, 7), seed=156), trousers, seed=156, lift=0, shadow=False)

    up, fo = _arm_sprites(shirt, shade(shirt, 0.18), SK, 44, 46, 13, 12)
    return {
        'head': (head, (-60, -128, 60, 6)),
        'torso': (torso, (-68, -134, 68, 56)),
        'leg': (leg, (-26, -2, 40, 144)),
        'uarm': (up, (-18, -18, 18, 60)),
        'farm': (fo, (-22, -18, 22, 72)),
    }


# ====================================================================== персонажи (синглтоны)
def _mk(name, parts_fn, **kw):
    spec = HumanSpec(name, **kw)
    spec.parts = parts_fn()
    return HumanRig(spec)


# hip_h = leg_len + foot; сумма даёт высоту бёдер над землёй
YUSUF = _mk('yusuf', _yusuf_parts, leg_len=148, foot=14, hip_dx=24, neck_y=-124, shoulder_dx=51, shoulder_y=-104,
            L1=50, L2=56, head_h=134, head_w=112, sit_hip=26)
MARYAM = _mk('maryam', _maryam_parts, leg_len=96, foot=18, hip_dx=22, neck_y=-98, shoulder_dx=40, shoulder_y=-80,
             L1=38, L2=44, head_h=140, head_w=150, sit_hip=22)
HASAN = _mk('hasan', _hasan_parts, leg_len=276, foot=16, hip_dx=34, neck_y=-188, shoulder_dx=70, shoulder_y=-164,
            L1=84, L2=94, head_h=200, head_w=150, sit_hip=30)
NEIGHBOR = _mk('neighbor', _neighbor_parts, leg_len=222, foot=22, hip_dx=26, neck_y=-156, shoulder_dx=56, shoulder_y=-136,
               L1=66, L2=72, head_h=134, head_w=118, sit_hip=26)
FRIENDS = [
    _mk('friend0', lambda: _boy_parts('#E0B04F', mix('olive2', 'umber', 0.1), mix('sand', 'sand2', 0.5)), leg_len=130, foot=14, hip_dx=22,
        neck_y=-114, shoulder_dx=44, shoulder_y=-96, L1=44, L2=50, head_h=130, head_w=108, sit_hip=24),
    _mk('friend1', lambda: _boy_parts('#7FB4A6', 'cream', mix('olive', 'sand', 0.3)), leg_len=136, foot=14, hip_dx=22,
        neck_y=-114, shoulder_dx=44, shoulder_y=-96, L1=44, L2=50, head_h=130, head_w=108, sit_hip=24),
    _mk('friend2', lambda: _boy_parts('#C98374', 'sand', mix('olive2', 'umber', 0.2)), leg_len=124, foot=14, hip_dx=22,
        neck_y=-114, shoulder_dx=44, shoulder_y=-96, L1=44, L2=50, head_h=130, head_w=108, sit_hip=24),
]

# ====================================================================== пресеты поз
IDLE_POSE = Pose()


def idle(t=0.0, facing=1, **kw):
    """Стоит и дышит (дыхание добавляется в draw автоматически). Небольшой лёгкий поворот головы."""
    return Pose(facing=facing, head_turn=0.12 * math.sin(t * 0.7), head_tilt=0.8 * math.sin(t * 0.5 + 1), **kw)


def walk(phase, facing=1, speed=1.0, **kw):
    """Ход. phase растёт с ПРОЙДЕННЫМ расстоянием: phase += dx / step_len * pi (см. step_phase)."""
    s = math.sin(phase)
    c = math.cos(phase)
    A = 24 * speed
    return Pose(facing=facing, lean=2.5 * speed, bob=4.5 * abs(c) * speed,
                leg_a=A * s, leg_b=-A * s, lift_a=max(0.0, -c) * 12, lift_b=max(0.0, c) * 12,
                arm_a=(8 - 18 * s * speed, 10), arm_b=(8 + 18 * s * speed, 10),
                head_tilt=1.2 * s, **kw)


def run(phase, facing=1, **kw):
    s, c = math.sin(phase), math.cos(phase)
    return Pose(facing=facing, lean=9, bob=18 * abs(c),
                leg_a=40 * s, leg_b=-40 * s, lift_a=max(0.0, -c) * 40, lift_b=max(0.0, c) * 40,
                arm_a=(30 - 36 * s, 90), arm_b=(30 + 36 * s, 90), head_tilt=2 * s, **kw)


def step_phase(distance, step_len=70.0):
    """Фаза шага по пройденному пути (ноги не скользят): phase = distance / step_len * pi."""
    return distance / step_len * math.pi


def footfalls(x0, x1, t0, t1, step_len=70.0):
    """Моменты (с) касания земли при движении x0->x1 за [t0,t1] с постоянной скоростью - для шагов в sfx."""
    n = int(abs(x1 - x0) / step_len)
    return [t0 + (t1 - t0) * (i + 0.5) / max(1, abs(x1 - x0) / step_len) for i in range(n)]


def sit_cross(facing=1, **kw):
    return Pose(facing=facing, sit=1.0, arm_a=(18, 40), arm_b=(18, 40), lean=1.0, **kw)


def crouch(k=1.0, facing=1, **kw):
    return Pose(facing=facing, crouch=k, lean=6 * k, arm_a=(30 * k, 30 * k), arm_b=(30 * k, 30 * k), **kw)


def arms_up(facing=1, **kw):
    return Pose(facing=facing, arm_a=(152, 10), arm_b=(152, 10), head_pitch=-0.5, **kw)


def arms_behind_back(facing=1, **kw):
    """Руки за спиной: предплечья заходят за торс (прячет что-то); локти слегка торчат."""
    return Pose(facing=facing, arm_a=(14, -110), arm_b=(14, -110), arm_a_z=0, arm_b_z=0, lean=-1.5, head_tilt=1.5, **kw)


def hand_to_forehead(facing=1, k=1.0, **kw):
    """Шлёпок ладонью по лбу (k=0 рука опущена, 1 - ладонь на лбу)."""
    return Pose(facing=facing, arm_a=(lerp(10, 112, k), lerp(8, 118, k)), arm_b=(6, 8), head_pitch=0.35 * k,
                head_tilt=-4 * k, lean=-2 * k, **kw)


def point(dirn=1.0, facing=1, up=0.0, **kw):
    """Показывает пальцем. dirn: 1 вперёд по facing, -1 назад; up: поднять руку выше (градусы)."""
    sh = 86 + up
    return Pose(facing=facing, arm_a=(sh if dirn >= 0 else -sh * 0.5, 0), arm_b=(6, 8), item_a='finger', lean=2, **kw)


def hold_out(item=None, facing=1, **kw):
    """Протягивает предмет вперёд на ладони."""
    return Pose(facing=facing, arm_a=(78, 8), arm_b=(18, 30), item_a=item, lean=2, **kw)


def clap(phase=0.0, facing=1, **kw):
    """Хлопает в ладоши; phase 0..1 за цикл."""
    k = 0.5 + 0.5 * math.cos(phase * 2 * math.pi)
    return Pose(facing=facing, arm_a=(lerp(-8, 44, k), lerp(98, 48, k)), arm_b=(lerp(-8, 44, k), lerp(98, 48, k)),
                head_pitch=-0.2, bob=2 * (1 - k), **kw)


def wave(phase=0.0, facing=1, **kw):
    """Машет рукой (поднята вверх, предплечье качается)."""
    return Pose(facing=facing, arm_a=(150, 28 * math.sin(phase * 2 * math.pi)), arm_b=(6, 8), head_tilt=3, **kw)


def shrug(facing=1, **kw):
    return Pose(facing=facing, arm_a=(52, 70), arm_b=(52, 70), head_tilt=5, sy=0.99, **kw)


def cross_arms(facing=1, **kw):
    return Pose(facing=facing, arm_a=(-34, 150), arm_b=(-34, 150), lean=-3, head_tilt=-2, **kw)


def head_down(facing=1, **kw):
    return Pose(facing=facing, head_pitch=1.0, lean=3, **kw)


def hands_folded(facing=1, **kw):
    """Руки сложены перед собой (молитвенно-спокойно, у пояса)."""
    return Pose(facing=facing, arm_a=(-14, 118), arm_b=(-14, 118), head_pitch=0.15, **kw)


def hands_on_head(facing=1, **kw):
    return Pose(facing=facing, arm_a=(128, 100), arm_b=(128, 100), head_pitch=0.1, **kw)


def shoulders_drop(facing=1, **kw):
    return Pose(facing=facing, shoulders=1.0, head_pitch=0.7, arm_a=(2, 6), arm_b=(2, 6), **kw)


def jump(k=0.5, facing=1, **kw):
    """Прыжок: k 0..1 по фазе (0 присед, 0.3 взлёт, 0.5 пик, 1 приземление) - возвращает позу с сквош-стретчем."""
    h = math.sin(clamp01(k) * math.pi)
    sq = 1.0 + 0.12 * h - 0.15 * (1 - clamp01(k * 4)) * (1 if k < 0.25 else 0)
    return Pose(facing=facing, bob=130 * h, sy=sq, sx=1 / math.sqrt(max(0.5, sq)), arm_a=(150 * h + 8, 10), arm_b=(150 * h + 8, 10),
                leg_a=-14 * h, leg_b=18 * h, lift_a=26 * h, lift_b=20 * h, head_pitch=-0.4 * h, **kw)


def scared_hop(k=0.5, facing=1, **kw):
    """Испуганный подскок: короткий, плечи вверх, руки прижаты, откидывается назад."""
    h = math.sin(clamp01(k) * math.pi)
    return Pose(facing=facing, bob=46 * h, lean=-8 * h, sy=1 + 0.05 * h, arm_a=(40 * h, 120 * h), arm_b=(40 * h, 120 * h),
                head_pitch=-0.5 * h, lift_a=10 * h, lift_b=10 * h, **kw)


def fists(facing=1, **kw):
    """Кулаки сжаты, руки вдоль тела чуть напряжены (злится)."""
    return Pose(facing=facing, arm_a=(14, 6), arm_b=(14, 6), lean=2, head_pitch=0.2, sy=1.0, **kw)


def hand_on_chest(facing=1, **kw):
    """Рука на сердце (клянётся / обещает)."""
    return Pose(facing=facing, arm_a=(-22, 128), arm_b=(6, 8), head_pitch=0.15, **kw)


def spread_arms(facing=1, **kw):
    """Разводит руки в стороны (объясняет)."""
    return Pose(facing=facing, arm_a=(62, 24), arm_b=(62, 24), head_tilt=2, **kw)


def raise_finger(facing=1, **kw):
    """Поднятый указательный палец (наставление)."""
    return Pose(facing=facing, arm_a=(104, 74), arm_b=(6, 8), item_a='finger_up', head_tilt=2, **kw)


def chin_in_hands(facing=1, **kw):
    """Сидит, подперев голову руками."""
    return Pose(facing=facing, sit=1.0, arm_a=(-10, 138), arm_b=(-10, 138), head_pitch=0.3, lean=4, **kw)


def hand_on_shoulder(facing=1, **kw):
    """Кладёт руку на плечо (стоит чуть впереди и ниже протянутой руки)."""
    return Pose(facing=facing, arm_a=(66, 24), arm_b=(6, 8), lean=3, head_tilt=3, **kw)


def palms_on_table(facing=1, **kw):
    """Сидит, ладони лежат на столе перед собой, ждёт."""
    return Pose(facing=facing, sit=1.0, arm_a=(36, 30), arm_b=(36, 30), **kw)


def turn(f_from, f_to, k):
    """Разворот: facing, проходящий через 0 быстро и с сжатием (избегает 'ребра' картона)."""
    return f_from + (f_to - f_from) * pp.ease_in_out_cubic(k)


# ====================================================================== КОТ ФИНИК
# Морда гладкая: НИ глаз, НИ носа, НИ рта. Только уши и усы (усы - линии по бокам морды).
@dataclass
class CatPose:
    """Поза кота. pitch 0 = сидит столбиком, 1 = на четырёх лапах (тело горизонтально). Эмоции: хвост и уши."""
    facing: float = 1.0
    pitch: float = 0.0
    bob: float = 0.0           # подъём над землёй, px
    sy: float = 1.0
    sx: float = 1.0
    roll: float = 0.0          # поворот тела целиком (градусы, + вперёд-вниз)
    head_tilt: float = 0.0     # наклон головы набок
    head_pitch: float = 0.0    # -1 вверх .. +1 вниз к полу
    head_turn: float = 0.0     # -1..1 сдвиг головы
    ears: float = 0.0          # -1 торчком, 0 обычно, +1 прижаты
    ear_twitch: float = 0.0    # доп. подёргивание одного уха
    tail_ang: float = -105.0   # направление корня хвоста от вертикали (0 вверх, -90 влево/назад, +90 вперёд)
    tail_curl: float = 32.0    # изгиб на сегмент (+ закручивает вверх/вперёд)
    tail_wag: float = 5.0      # амплитуда виляния
    tail_freq: float = 0.8
    tail_puff: float = 0.0     # 0..1 пушистый хвост (трубой)
    fur: float = 0.0           # 0..1 шерсть дыбом (колючий контур)
    fa: float = 0.0            # передняя ближняя лапа (+ вперёд)
    fb: float = 0.0
    ha: float = 0.0
    hb: float = 0.0
    lift_fa: float = 0.0
    lift_fb: float = 0.0
    lift_ha: float = 0.0
    lift_hb: float = 0.0
    paw: float = 0.0           # 0..1 тянет переднюю лапу вперёд-вверх
    lie: float = 0.0           # 0..1 лежит
    body_sx: float = 1.0       # толщина тела
    breath: float = 1.0

    def with_(self, **kw):
        return dataclasses.replace(self, **kw)


def lerp_cat(a, b, k):
    out = {}
    for f in dataclasses.fields(CatPose):
        va, vb = getattr(a, f.name), getattr(b, f.name)
        out[f.name] = va + (vb - va) * k
    return CatPose(**out)


def cat_keys(t, kf, ease=pp.ease_in_out):
    if t <= kf[0][0]:
        return kf[0][1]
    for (t0, a), (t1, b) in zip(kf, kf[1:]):
        if t < t1:
            return lerp_cat(a, b, ease((t - t0) / (t1 - t0)))
    return kf[-1][1]


def _cat_parts():
    G, G2, GL = 'ginger', 'ginger2', 'ginger_l'
    PINK = mix('ginger_l', 'pink', 0.55)

    def body(fluff):
        def fn(cv):
            path = (pp.scallop(0, -72, 60, 74, n=24, depth=0.12, seed=201, sharp=1.0) if fluff
                    else pp.scallop(0, -72, 60, 74, n=18, depth=0.04, seed=201))
            pp.sheet(cv, path, G, seed=201, lift=0, shadow=False)
            pp.part(cv, pp.blob(8, -58, 34, 50, seed=202, lobes=3), GL, seed=202, lift=1.8)
            for i, (x, y, rr) in enumerate(((-48, -108, -0.5), (-54, -84, -0.3), (-54, -58, 0.0), (-46, -34, 0.3))):
                pp.part(cv, pp.capsule(x, y, x + 24, y + rr * 18 + 2, 5.5, 4.5, seed=210 + i), G2, seed=210 + i, lift=1.0, rim=False)
            for sd in (-1, 1):   # бёдра-«окорочка»
                pp.part(cv, pp.blob(sd * 38, -24, 22, 20, seed=215 + sd), shade(G, 0.06), seed=215, lift=1.6)
        return fn

    def head(fluff):
        def fn(cv):
            path = (pp.scallop(0, -44, 56, 46, n=14, depth=0.10, seed=220, sharp=1.0) if fluff
                    else pp.scallop(0, -44, 55, 46, n=12, depth=0.05, seed=220))
            pp.sheet(cv, path, G, seed=220, lift=0, shadow=False)
            for i, dx in enumerate((-12, 0, 12)):    # полоски на лбу (вертикальные)
                pp.part(cv, pp.capsule(dx, -78, dx * 0.7, -62 - (4 if i == 1 else 0), 4.2, 3.4, seed=225 + i), G2, seed=225 + i, lift=0.8, rim=False)
            # усы - тонкие линии по бокам морды (3 + 3)
            for sd in (-1, 1):
                for i, (yy, ey) in enumerate(((-36, -46), (-28, -28), (-20, -12))):
                    pp.ink(cv, pp.smooth_curve([(sd * 38, yy), (sd * 62, (yy + ey) / 2 - 1), (sd * 88, ey)]), w=2.2, color=mix('ink', 'ginger2', 0.15), a=0.8)
        return fn

    def ear(cv):
        tri = pp.poly(((-22, 0), (0, -50), (22, 0)), r=(5, 8, 5), seed=230)
        pp.sheet(cv, tri, G, seed=230, lift=0, shadow=False)
        pp.part(cv, pp.poly(((-12, -3), (0, -34), (12, -3)), r=(3, 5, 3), seed=231), PINK, seed=231, lift=1.0, line_w=1.6)

    def tail(k, w0, w1, last=False):
        def fn(cv):
            pp.sheet(cv, pp.capsule(0, 0, 0, -38, w0, w1, seed=240 + k), G2 if (k % 2 == 1 or last) else G, seed=240 + k, lift=0, shadow=False)
            if not last:
                pp.part(cv, pp.rrect(-w1 - 1, -38 + 6, 2 * w1 + 2, 9, 4, seed=245 + k), G2 if k % 2 == 0 else G, seed=245 + k, lift=0.6, rim=False)
        return fn

    def leg(cv):
        pp.sheet(cv, pp.capsule(0, 0, 0, 52, 12, 10, seed=250), G, seed=250, lift=0, shadow=False)
        pp.part(cv, pp.ellipse(3, 60, 15, 10, seed=251), GL, seed=251, lift=1.4)
        pp.part(cv, pp.rrect(-9, 22, 18, 7, 3, seed=252), G2, seed=252, lift=0.5, rim=False)

    parts = {
        'body': (body(False), (-70, -154, 70, 6)),
        'bodyF': (body(True), (-76, -160, 76, 8)),
        'head': (head(False), (-96, -100, 96, 4)),
        'headF': (head(True), (-102, -104, 102, 6)),
        'ear': (ear, (-26, -54, 26, 4)),
        'leg': (leg, (-18, -4, 22, 74)),
    }
    for i, (a, b) in enumerate(((15, 13), (14, 12), (13, 11), (11, 9))):
        parts['tail%d' % i] = (tail(i, a, b, last=(i == 3)), (-20, -56, 20, 20))
        parts['tailP%d' % i] = (tail(i, a * 1.5, b * 1.55, last=(i == 3)), (-28, -60, 28, 24))
    return parts


class CatRig:
    def __init__(self):
        self.name = 'finik'
        self.parts = _cat_parts()
        self._sp = {}

    def sprite(self, part):
        sp = self._sp.get(part)
        if sp is None or sp.res != pp.bake_res():
            fn, bbox = self.parts[part]
            sp = pp.bake(('CAT', part), fn, bbox)
            self._sp[part] = sp
        return sp

    def layout(self, x, y, scale, p, t):
        f = p.facing
        fx = f if abs(f) >= 0.12 else (0.12 if f >= 0 else -0.12)
        k = clamp01(p.pitch)
        lie = clamp01(p.lie)
        br = p.breath * math.sin(2 * math.pi * 0.4 * t)
        M0 = T(x, y) @ Sc(scale * fx * p.sx, scale * p.sy)
        hip_h = lerp(2, 84, k) * (1 - 0.62 * lie) + p.bob / max(scale, 1e-3)
        px = -64 * k
        body_rot = 86 * k + p.roll + (4 * lie)
        thick = p.body_sx * (1 - 0.30 * k) * (1 + 0.012 * br)
        Mb = M0 @ T(px, -hip_h) @ R(body_rot) @ Sc(thick, 1 - 0.06 * lie)
        fluff = p.fur > 0.45
        ops = []
        anc = {}
        # --- голова
        hp = p.head_pitch
        neck = Mb @ T(4, -138)
        Mh = (neck @ R(-body_rot * 0.9 + p.head_tilt + 14 * hp + 10 * k - 8 * lie) @ Sc(1 / max(0.6, thick), 1) @ T(8 * k + 9 * hp + 6 * p.head_turn, 3 * k + 7 * hp + 6 * lie)
              @ Sc(1, 1 - 0.04 * abs(hp)))
        # --- уши (за головой)
        ear_back = clamp(p.ears, -1, 1)
        eang = 14 + 58 * max(0, ear_back) - 10 * max(0, -ear_back)
        ears = []
        for side, tw in ((-1, 0.0), (1, p.ear_twitch)):
            Me = Mh @ T(side * (30 - 6 * max(0, ear_back)), -66 + 8 * max(0, ear_back)) @ R(side * eang + tw * 16 * math.sin(t * 22))
            ears.append(('ear', Me))
        # --- хвост (цепочка)
        puff = p.tail_puff > 0.45
        tpre = 'tailP' if puff else 'tail'
        Mt0 = Mb @ T(-26, -14)
        # хвост в корневых координатах: ориентация задана углом от вертикали вне поворота тела
        base_ang = p.tail_ang * (1.0)
        rootpos = apply_m(Mt0, 0, 0)
        Mtail = T(rootpos[0], rootpos[1]) @ Sc(1, 1)
        tail_ops = []
        # хвост рисуем в системе M0 (без вращения тела): переводим корень обратно в локальные координаты M0
        inv = np.linalg.inv(M0)
        lx, ly = (inv @ np.array([rootpos[0], rootpos[1], 1.0]))[:2]
        Mc = M0 @ T(lx, ly) @ R(base_ang * 1.0 + 180 * 0)
        # угол: 0 = вверх, + по часовой; спрайт торчит вверх (0,-L)
        for i in range(4):
            wag = p.tail_wag * (0.4 + 0.25 * i) * math.sin(2 * math.pi * p.tail_freq * t - 0.9 * i)
            Mc = Mc @ R(p.tail_curl * (0.5 if i else 0.0) + wag)
            tail_ops.append((tpre + str(i), Mc))
            Mc = Mc @ T(0, -34)
        # --- ноги
        legs = []
        for nm, (bx, by_sit, by_walk), ang, lft, hind in (
                ('fb', (-14, -64, -112), p.fb, p.lift_fb, False), ('hb', (-26, -26, -26), p.hb, p.lift_hb, True),
                ('ha', (26, -26, -26), p.ha, p.lift_ha, True), ('fa', (14, -64, -112), p.fa, p.lift_fa, False)):
            by = lerp(by_sit, by_walk, k)
            sx_, sy_ = apply_m(Mb, bx, by)
            gx, gy = apply_m(inv, sx_, sy_)       # в локальных координатах M0 (земля y=0)
            height = max(8.0, -gy - p.bob / max(scale, 1e-3) * 0.0)
            ln = (height + 4) / 62.0
            tuck = 1.0
            if hind:
                tuck = 0.45 + 0.55 * k
            air = clamp01((p.bob - 6) / 24.0)
            ln = lerp(ln, min(ln, 1.12), air)    # в прыжке лапы не тянутся до земли
            ln = ln * tuck * (1 - 0.82 * lie)
            if nm == 'fa' and p.paw > 0:
                ang = ang + 74 * p.paw
                ln = ln * (1 + 0.10 * p.paw)
                gy = gy - 22 * p.paw
            ln = max(0.12, ln - lft / 62.0)
            Ml = M0 @ T(gx, gy) @ R(-ang) @ Sc(1, ln)
            legs.append((nm, Ml))
        legd = dict(legs)
        anc['head'] = apply_m(Mh, 0, -44)
        anc['head_top'] = apply_m(Mh, 0, -112)
        anc['feet'] = apply_m(M0, 0, 0)
        anc['body'] = apply_m(Mb, 0, -72)
        anc['tail_tip'] = apply_m(Mc, 0, 0)
        anc['paw'] = apply_m(legd['fa'], 8, 56)
        order = ([(n, m, 'tail') for n, m in tail_ops] + [('leg', legd['fb'], 'b'), ('leg', legd['hb'], 'b')]
                 + [('body' + ('F' if fluff else ''), Mb, 'body')] + [('leg', legd['ha'], 'a'), ('leg', legd['fa'], 'a')]
                 + [('ear', m, 'ear') for _, m in ears] + [('head' + ('F' if fluff else ''), Mh, 'head')])
        return order, anc

    def anchor(self, name, x, y, scale=1.0, pose=None, t=0.0):
        order, anc = self.layout(x, y, scale, pose or CatPose(), t)
        return anc[name]

    def draw(self, canvas, x, y_ground, scale=1.0, pose=None, t=0.0, floor_shadow=True, shadow=True, alpha=1.0):
        p = pose or CatPose()
        order, anc = self.layout(x, y_ground, scale, p, t)
        if floor_shadow:
            _floor_group(canvas, x, y_ground, scale, 0.40 * alpha, [(self.sprite(kind), M) for kind, M, grp in order])
        pp.ground_shadow(canvas, x + 6 * scale, y_ground + 2, 140 * scale * (1 + 0.45 * clamp01(p.pitch)), 22 * scale, alpha=0.9 * alpha)
        for kind, M, grp in order:
            self.sprite(kind).draw_m(canvas, skm(M), alpha=alpha, shadow=1.0 if shadow else 0)
        return anc


CAT = CatRig()


def cat_sit(t=0.0, facing=1, **kw):
    """Сидит столбиком, хвост лениво качается, голова чуть наклоняется."""
    return CatPose(facing=facing, head_tilt=2 * math.sin(t * 0.6), tail_wag=7, tail_freq=0.55, ear_twitch=0.0, **kw)


def cat_walk(phase, facing=1, **kw):
    """Ход на четырёх лапах: диагональные пары (передняя ближняя + задняя дальняя). phase - по пройденному пути."""
    s, c = math.sin(phase), math.cos(phase)
    return CatPose(facing=facing, pitch=1.0, bob=2.5 * abs(c), fa=26 * s, hb=26 * s, fb=-26 * s, ha=-26 * s,
                   lift_fa=max(0, -c) * 8, lift_hb=max(0, -c) * 8, lift_fb=max(0, c) * 8, lift_ha=max(0, c) * 8,
                   tail_ang=-62, tail_curl=16, tail_wag=4, tail_freq=0.9, head_pitch=0.05, **kw)


def cat_tail_wag(t=0.0, facing=1, freq=2.4, amp=26, **kw):
    """Сидит и активно виляет хвостом (радость/интерес)."""
    return CatPose(facing=facing, tail_wag=amp, tail_freq=freq, head_tilt=3 * math.sin(t * 1.3), tail_curl=26, **kw)


def cat_ears_back(facing=1, **kw):
    """Уши прижаты (обида, испуг, возмущение), хвост опущен, голова вжата."""
    return CatPose(facing=facing, ears=1.0, head_pitch=0.35, tail_wag=2, tail_ang=-112, tail_curl=10, sy=0.98, **kw)


def cat_paw_reach(k=1.0, facing=1, **kw):
    """Тянется лапой вперёд-вверх (трогает финик)."""
    return CatPose(facing=facing, pitch=0.35 * k, paw=k, head_pitch=0.25 * k, tail_wag=8, tail_freq=1.4, **kw)


def cat_jump(k=0.5, facing=1, **kw):
    """Прыжок с вытянутым телом; k 0..1 (взлёт-пик-посадка)."""
    h = math.sin(clamp01(k) * math.pi)
    return CatPose(facing=facing, pitch=0.8 * h + 0.1, bob=120 * h, sy=1 + 0.08 * h, sx=1 - 0.05 * h, fa=-40 * h, fb=-50 * h, ha=36 * h, hb=44 * h,
                   ears=-0.3 * h, tail_ang=-80, tail_wag=6, **kw)


def cat_arch(k=1.0, facing=1, t=0.0, **kw):
    """Выгнул спину, шерсть дыбом, хвост трубой - испуг/возмущение."""
    return CatPose(facing=facing, pitch=0.62 * k, fur=k, tail_puff=k, tail_ang=-12, tail_curl=-14, tail_wag=1.5, ears=0.9 * k,
                   head_pitch=0.6 * k, body_sx=1 + 0.18 * k, roll=-4 * k, sy=1 + 0.06 * k, **kw)


def cat_lie(t=0.0, facing=1, **kw):
    """Лежит калачиком, хвост подвёрнут."""
    return CatPose(facing=facing, pitch=0.93, lie=1.0, tail_ang=-98, tail_curl=40, tail_wag=2, head_pitch=0.3, **kw)


def cat_rub(t=0.0, facing=1, **kw):
    """Трётся о ноги: идёт на месте, тело покачивается, голова прижата, хвост крючком вверх."""
    sw = math.sin(t * 5.0)
    return CatPose(facing=facing, pitch=1.0, roll=5 * sw, head_tilt=12 * sw, head_pitch=0.25, tail_ang=-8, tail_curl=-18, tail_wag=8, tail_freq=1.2,
                   fa=10 * sw, hb=10 * sw, fb=-10 * sw, ha=-10 * sw, **kw)


def cat_look(dirn=1.0, t=0.0, facing=1, **kw):
    """Сидит и смотрит (поворачивает голову) - dirn -1..1."""
    return CatPose(facing=facing, head_turn=dirn, head_tilt=8 * dirn, tail_wag=6, tail_freq=0.6, **kw)


def cat_eat(t=0.0, facing=1, speed=3.0, **kw):
    """Ест из миски: голова ныряет вниз-вперёд ритмично, хвост подрагивает."""
    d = 0.55 + 0.45 * math.sin(t * speed * 2 * math.pi)
    return CatPose(facing=facing, pitch=0.28, head_pitch=0.6 + 0.4 * d, tail_wag=4, tail_freq=1.0, **kw)


def cat_paw_on_head(facing=1, k=1.0, **kw):
    """Тоже «хлопает» себя лапой по голове (повтор за Юсуфом)."""
    return CatPose(facing=facing, pitch=0.12, paw=k * 1.25, head_pitch=0.3 * k, head_tilt=-4 * k, ears=0.4 * k, **kw)


# ====================================================================== РУКА МАМЫ
# Мама в кадре - только рука в длинном рукаве (закрытая одежда): входит с края кадра, берёт, режет, гладит.
_MOM_SPR = {}


def _mom_hand_sprite(kind):
    SK = mix('caramel', 'caramel2', 0.45)
    SL, SL2 = mix('olive', 'olive2', 0.4), mix('olive2', 'umber', 0.12)

    def fn(cv):
        # рукав: длинный, с манжетой и складками; уходит влево от кисти (кисть смотрит вправо)
        pp.sheet(cv, pp.poly(((-520, -40), (-70, -34), (-58, 34), (-520, 46)), r=(10, 18, 18, 10), seed=300), SL, seed=300, lift=0, shadow=False)
        for i, (x, dy) in enumerate(((-420, 5), (-300, -3), (-190, 6), (-110, -2))):
            pp.ink(cv, pp.smooth_curve([(x, -34 + dy), (x + 14, 2), (x - 4, 38 - dy)]), w=2.0, color=SL2, a=0.5)
        pp.part(cv, pp.rrect(-84, -42, 40, 90, 12, seed=301), mix('cream', 'sand', 0.3), seed=301, lift=1.8, line_w=2.4)
        # кисть
        pp.sheet(cv, pp.ellipse(-30, 2, 24, 22, seed=302), SK, seed=302, lift=0, shadow=False)
        if kind == 'fist':
            pp.part(cv, pp.blob(18, 2, 46, 34, seed=303, lobes=3, amt=0.05), SK, seed=303, lift=2.2, line_w=2.4)
            pp.part(cv, pp.capsule(0, -26, 52, -34, 12, 10, seed=304), SK, seed=304, lift=1.6, line_w=2.0)
            for i in range(3):
                pp.ink(cv, [(34 + i * 4, -16 + i * 14), (58 + i * 3, -10 + i * 14)], w=1.8, color=pp.shade(SK, 0.3), a=0.6)
        else:
            pp.part(cv, pp.blob(14, 2, 42, 30, seed=305, lobes=3, amt=0.04), SK, seed=305, lift=2.2, line_w=2.4)
            spread = {'open': (-16, -6, 4, 14), 'point': (-4, 6, 16, 24)}.get(kind, (-16, -6, 4, 14))
            for i, ang in enumerate(spread):
                L = 78 if (kind == 'point' and i == 0) else 62 - 4 * abs(i - 1.5)
                a = math.radians(ang * (0.4 if (kind == 'point' and i == 0) else 1.0) if kind != 'point' else (-2 if i == 0 else 22 + i * 6))
                y0 = -18 + i * 12
                x1, y1 = 40 + L * math.cos(a), y0 + L * math.sin(a)
                pp.part(cv, pp.capsule(40, y0, x1, y1, 10, 8.5, seed=306 + i), SK, seed=306 + i, lift=1.4, line_w=2.0)
            pp.part(cv, pp.capsule(8, -26, 58, -52, 12, 9.5, seed=311), SK, seed=311, lift=1.6, line_w=2.0)
    return pp.bake(('MOMHAND', kind), fn, (-526, -62, 140, 62))


def mom_hand(canvas, x, y, rot=0.0, scale=1.0, kind='open', t=0.0, sway=True, item=None, flip=False, alpha=1.0):
    """Рука Мамы: (x, y) - запястье; rot - поворот в градусах (0 - кисть смотрит вправо, рукав уходит влево за край);
    kind 'open' | 'fist' | 'point'; item - реквизит в кисти (имя из sets.PROPS); sway - лёгкое покачивание."""
    sp = _mom_hand_sprite(kind)
    r = rot + (2.2 * math.sin(t * 2.1) if sway else 0.0)
    canvas.save()
    canvas.translate(x, y)
    canvas.rotate(r)
    canvas.scale(scale * (-1 if flip else 1), scale)
    sp.draw(canvas, 0, 0, 0, 1, 1, alpha=alpha, shadow=1.0)
    if item:
        from . import sets
        sets.draw_prop(canvas, item, 60, 6, 0, 1.0, alpha=alpha)
    canvas.restore()


# ====================================================================== значки над головой
_ICONS = {}


def _glyph_path(ch, size, bold=True):
    f = pp.font(size, bold)
    gid = f.unicharToGlyph(ord(ch))
    pth = f.getPath(gid)
    b = pth.getBounds()
    pth.offset(-(b.left() + b.right()) / 2, -(b.top() + b.bottom()) / 2)
    return pth


def _icon_sprite(kind):
    def mk():
        if kind == 'question':
            def fn(cv):
                g = _glyph_path('?', 120)
                pp.sheet(cv, pp.xform(g, sx=1.0, sy=1.0), 'cream', seed=1, lift=0, shadow=False, line_w=3.4)
                pp.sheet(cv, pp.xform(g, sx=0.62, sy=0.78, dx=0, dy=0), 'terra', seed=2, lift=0, shadow=False, edge=False, rim=False)
            return fn, (-60, -80, 60, 80)
        if kind == 'exclaim':
            def fn(cv):
                g = _glyph_path('!', 120)
                pp.sheet(cv, pp.xform(g), 'cream', seed=1, lift=0, shadow=False, line_w=3.4)
                pp.sheet(cv, pp.xform(g, sx=0.62, sy=0.8), 'terra', seed=2, lift=0, shadow=False, edge=False, rim=False)
            return fn, (-40, -80, 40, 80)
        if kind == 'drop':
            def fn(cv):
                pts = [(0, -26)] + [(15 * math.sin(a), 8 + 15 * -math.cos(a) * 0.0 + 14 * (1 - math.cos(a)) * 0.0) for a in []]
                path = skia.Path()
                path.moveTo(0, -30)
                path.cubicTo(8, -14, 18, -2, 18, 8)
                path.cubicTo(18, 20, 10, 27, 0, 27)
                path.cubicTo(-10, 27, -18, 20, -18, 8)
                path.cubicTo(-18, -2, -8, -14, 0, -30)
                path.close()
                pp.sheet(cv, path, 'sky', seed=3, lift=0, shadow=False, line_w=2.6)
                pp.part(cv, pp.ellipse(-6, 8, 4, 7, seed=4, wob=0.0), tint('sky', 0.7), seed=4, lift=0.0, edge=False, rim=False)
            return fn, (-26, -40, 26, 36)
        if kind == 'star':
            def fn(cv):
                pts = []
                for i in range(8):
                    a = -math.pi / 2 + i * math.pi / 4
                    r = 30 if i % 2 == 0 else 8
                    pts.append((r * math.cos(a), r * math.sin(a)))
                pp.sheet(cv, pp.poly(tuple(pts), r=(2, 7, 2, 7, 2, 7, 2, 7), seed=5), 'glow', seed=5, lift=0, shadow=False, line_w=2.4)
            return fn, (-36, -36, 36, 36)
        if kind == 'bulb':
            def fn(cv):
                for i in range(7):                      # лучики - короткие бумажные полоски (без звука и мигания)
                    a = math.radians(-160 + i * 20) if False else math.radians(-170 + i * 28.3)
                    x1, y1, x2, y2 = 52 * math.cos(a), -6 + 52 * math.sin(a), 74 * math.cos(a), -6 + 74 * math.sin(a)
                    pp.sheet(cv, pp.capsule(x1, y1, x2, y2, 4.5, 3.5, seed=6 + i), 'glow', seed=6 + i, lift=0, shadow=False, line_w=1.8)
                pp.sheet(cv, pp.rrect(-14, 34, 28, 22, 6, seed=20), 'sand2', seed=20, lift=0, shadow=False, line_w=2.2)
                pp.sheet(cv, pp.blob(0, -6, 36, 38, seed=21, lobes=3, amt=0.02), 'glow', seed=21, lift=0, shadow=False, line_w=2.6)
                pp.part(cv, pp.ellipse(-12, -14, 9, 13, seed=22, wob=0.0, rot=0.4), tint('glow', 0.7), seed=22, lift=0, edge=False, rim=False)
                pp.ink(cv, pp.smooth_curve([(-8, 14), (-3, 4), (3, 4), (8, 14)]), w=2.4, color=mix('ink', 'terra', 0.3), a=0.75)
            return fn, (-84, -60, 84, 62)
        if kind == 'steam':
            def fn(cv):
                pp.sheet(cv, pp.cloud(0, 0, 80, 54, seed=3), 'cream', seed=3, lift=0, shadow=False, line_w=2.6)
            return fn, (-48, -34, 48, 34)
        raise KeyError(kind)
    fn, bbox = mk()
    return pp.bake(('ICON', kind), fn, bbox)


def icon_sprite(kind):
    sp = _ICONS.get(kind)
    if sp is None or sp.res != pp.bake_res():
        sp = _icon_sprite(kind)
        _ICONS[kind] = sp
    return sp


def icon(canvas, kind, x, y, t, t0=0.0, t1=None, size=1.0, side=1):
    """Анимированный значок над головой в точке (x,y) (обычно anchor('head_top')).
    kind: 'sweat' капля пота, 'question' ?, 'exclaim' !, 'bulb' лампочка, 'sparks' искры, 'steam' пар.
    t0 - когда появился (pop с пружинкой), t1 - когда исчезает (мягко, по необязательному параметру)."""
    if t < t0 or (t1 is not None and t > t1 + 0.35):
        return
    k = t - t0
    pop = pp.spring(k / 0.42 * 1.4, freq=1.0, zeta=0.36)
    fade = 1.0 if t1 is None else 1.0 - pp.ease_in_out((t - t1) / 0.35)
    fade = clamp01(fade)
    if kind == 'sweat':
        sp = icon_sprite('drop')
        # две капли: вылетают от виска и стекают с лёгким покачиванием, цикл ~1.4 с
        for j, (ph, dx) in enumerate(((0.0, 66 * side), (0.55, 94 * side))):
            u = ((k - ph) % 1.4) / 1.4
            if k < ph:
                continue
            yy = y + 6 + 54 * u * u + 8 * u
            a = min(1.0, u * 6) * (1 - max(0.0, (u - 0.7) / 0.3))
            sp.draw(canvas, x + dx + 6 * math.sin(u * 5), yy, 0, size * 0.8 * pop, size * 0.8 * pop, alpha=a * fade, shadow=0.6)
        return
    if kind in ('question', 'exclaim'):
        sp = icon_sprite(kind)
        wob = 6 * math.sin(k * 5.0) if kind == 'question' else 4 * math.sin(k * 26) * math.exp(-k * 1.5)
        bob = -6 * math.sin(k * 3.2)
        sp.draw(canvas, x, y - 30 + bob, wob, size * pop, size * pop, alpha=fade)
        return
    if kind == 'bulb':
        sp = icon_sprite('bulb')
        sp.draw(canvas, x, y - 38, 0, size * pop, size * pop, alpha=fade)
        return
    if kind == 'sparks':
        sp = icon_sprite('star')
        for j in range(5):
            ang = math.radians(-160 + j * 35)
            rad = 82 + 14 * math.sin(k * 3 + j)
            tw = 0.6 + 0.4 * math.sin(k * 5 + j * 1.7)
            sp.draw(canvas, x + rad * math.cos(ang), y - 36 + rad * 0.62 * math.sin(ang) * 1.0, 20 * math.sin(k * 2 + j), size * pop * tw * (0.7 if j % 2 else 1.0),
                    size * pop * tw * (0.7 if j % 2 else 1.0), alpha=fade, shadow=0.5)
        return
    if kind == 'steam':
        sp = icon_sprite('steam')
        for sd in (-1, 1):
            for j in range(3):
                u = ((k * 0.9 + j / 3.0 + (0.17 if sd > 0 else 0)) % 1.0)
                yy = y + 10 - 78 * u
                xx = x + sd * (58 + 8 * math.sin(u * 6 + j)) + sd * 14 * u
                a = math.sin(u * math.pi) * 0.95 * min(1.0, pop)
                sp.draw(canvas, xx, yy, 0, size * (0.5 + 0.7 * u) * pop, size * (0.5 + 0.7 * u) * pop, alpha=a * fade, shadow=0.0)
        return
    raise KeyError(kind)
