# -*- coding: utf-8 -*-
"""ШОРТС №6 «Опять суп?»: благодарность людям и Аллаху. Запуск (из корня репозитория):
    python3 shorts/s06_soup_again/s06_soup_again.py --dry --still 1.0
    python3 shorts/s06_soup_again/s06_soup_again.py --preview --dry
    python3 shorts/s06_soup_again/s06_soup_again.py            # финал (озвучка из общего кэша)
"""
import math
import os
import sys

sys.path.insert(0, '/home/user/OpenChat')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shorts.common import pipeline as pl, chars, sets, paper as pp
from shorts.common.paper import clamp01, lerp, ease_in_out as eio
import s06_soup_again_props as pr

ROOM = sets.ROOM

# ---------------------------------------------------------------- раскладка стола
TX, TY, TS = 565, 1540, 1.3            # стол: центр, пол, масштаб
TOP_Y = TY - 128 * TS                  # центр столешницы
YU_X, YU_Y, YU_S = 215, 1540, 1.3      # Юсуф сидит на полу у стола (смотрит вправо)
HA_X, HA_Y, HA_S = 915, 1530, 1.12     # место дедушки (сидит справа, смотрит влево)
CAT_X, CAT_Y, CAT_S = 700, 1635, 1.15  # Финик на переднем плане справа, его миска правее
CB_X = CAT_X + 175
PILLOW = (95, 1538)
BOWL_S = 1.5
SOUP_STYLE = 'whining and grumpy, spoiled and disappointed, a short bratty complaint'


def put_bowl(cv, x, rot=0.0, sq=1.0, lift=0.0):
    cv.save()
    cv.translate(x, TOP_Y + 10 - lift)
    cv.scale(1 + (1 - sq) * 0.6, sq)
    sets.draw_prop(cv, 'soup', 0, 0, rot, BOWL_S)
    cv.restore()


def draw_steam(c, x, y, t0=0.0, t1=None, size=1.0):
    chars.icon(c.cv, 'steam', x, y, c.t, t0=t0, t1=t1, size=size)


def cat_bowl(cv):
    sets.draw_prop(cv, 'catbowl', CB_X, CAT_Y + 4, 0, 1.3)


# ================================================================= БИТ 1: хук
BOWL_LAND = 562                        # куда мама ставит миску (центр)


def b_hook(c):
    t = c.t
    amp = c.talk('yusuf')
    c.back(ROOM)
    land_t = 0.40
    # мамина рука с миской въезжает справа на уровне стола и ставит её; потом уходит вправо за кадр
    k = clamp01(t / land_t)
    sc_h = 1.25
    wrist_dx = 60 * sc_h * BOWL_S / 1.0          # смещение запястья от центра миски
    hx = BOWL_LAND + wrist_dx * 0.55 + 520 * (1 - pp.ease_out(k)) + 620 * pp.ease_in(clamp01((t - 0.60) / 0.45))
    hy = TOP_Y - 18 - 36 * (1 - pp.ease_out(k)) * 0 - (1 - pp.ease_out(clamp01(t / land_t))) * 70
    push = clamp01((t - 0.80) / 0.40)
    bowl_x = BOWL_LAND + 70 * pp.ease_out(push)
    reach = pp.keys(t, [(0.0, 0.0), (0.55, 0.0), (0.82, 1.0), (1.3, 1.0), (1.75, 0.2)])
    ypose = chars.sit_cross().with_(arm_a=(lerp(18, 86, reach), lerp(40, 2, reach)), item_a='finger' if reach > 0.12 else None,
                                    lean=lerp(1.0, 10, reach) - 6 * eio(clamp01((t - 1.3) / 0.5)),
                                    head_tilt=3 * amp - 2 * reach, head_pitch=0.15 + 0.2 * amp, bob=2 * amp)
    with c.world():
        pr.draw_pillows(c.cv, *PILLOW, 1.4)
        ROOM.table(c.cv, TX, TY, TS)
        if t >= land_t:
            sq = 1 - 0.10 * pp.damped(t - land_t, 1.0, 9.0, 7.0)
            chars.mom_hand(c.cv, hx, hy, rot=2, scale=sc_h, kind='open', t=t, flip=True)
            put_bowl(c.cv, bowl_x, -3.0 * math.sin(clamp01((t - 0.82) / 0.5) * math.pi), sq)
            draw_steam(c, bowl_x, TOP_Y - 80, t0=land_t + 0.1, size=1.1)
        else:
            chars.mom_hand(c.cv, hx, hy, rot=2, scale=sc_h, kind='open', t=t, flip=True)
            sets.draw_prop(c.cv, 'soup', hx - wrist_dx * 0.55 * 1.0 - 0, hy + 10, 0, BOWL_S)
        chars.YUSUF.draw(c.cv, YU_X, YU_Y, YU_S, ypose, t)
    c.front(ROOM)


def b_wide_test(c):
    c.back(ROOM)
    with c.world():
        pr.draw_pillows(c.cv, *PILLOW, 1.4)
        ROOM.table(c.cv, TX, TY, TS)
        put_bowl(c.cv, 640)
        chars.YUSUF.draw(c.cv, YU_X, YU_Y, YU_S, chars.sit_cross().with_(lean=-8), c.t)
        chars.HASAN.draw(c.cv, HA_X, HA_Y, HA_S, chars.sit_cross(facing=-1).with_(item_a='beads'), c.t)
        chars.CAT.draw(c.cv, CAT_X, CAT_Y, CAT_S, chars.cat_sit(c.t, facing=1), c.t)
        cat_bowl(c.cv)
    c.front(ROOM)


BEATS = [
    pl.Beat('hook', b_hook, window=2.0, lead=0.5, pause=0.2, lines=[pl.Line('yusuf', 'Опять суп?!', SOUP_STYLE)],
            cam=[(0.0, sets.Camera(440, 1350, 2.05)), (2.0, sets.Camera(450, 1340, 1.9))],
            sfx=[(0.40, 'dish', 0.9)]),
    pl.Beat('wide', b_wide_test, window=2.0, lines=[pl.Line('yusuf', 'Хочу пиццу!')], cam=[(0.0, sets.Camera(540, 1330, 1.2))]),
]

SHORT = pl.Short('s06_soup_again', 'Если ребёнок капризничает за столом — покажите ему это', BEATS, out_dir=os.path.join(HERE, 'out'))

if __name__ == '__main__':
    sys.exit(pl.main(SHORT))
