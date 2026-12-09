# -*- coding: utf-8 -*-
"""Демо-шортс на общей библиотеке: хук, 3 озвученные реплики (рассказчик, Юсуф, Хасан), шаги и шорох, плашка родителям,
стандартная концовка. Запуск:  python3 shorts/common/demo/demo_short.py [--preview] [--dry] [--still 1.5]"""
import os
import sys
import math

sys.path.insert(0, '/home/user/OpenChat')
from shorts.common import pipeline as pl, chars, sets, paper as pp

HERE = os.path.dirname(os.path.abspath(__file__))
ROOM = sets.ROOM


def hook(c):
    """0-2 с: крупно финик падает на ковёр (пружинка), Финик виляет хвостом, камера отъезжает."""
    c.back(ROOM)
    with c.world():
        chars.CAT.draw(c.cv, 860, 1500, 1.0, chars.cat_tail_wag(c.t, facing=-1), c.t)
        with pp.popup(c.cv, 540, 1530, c.t, 0.25, dur=0.5) as pu:
            if pu.visible:
                sets.draw_prop(c.cv, 'date', 540, 1530, 12 * math.sin(c.t * 3), 3.4)
        chars.icon(c.cv, 'sparks', 640, 1400, c.t, t0=0.7, size=1.1)
    c.front(ROOM)


def walk_in(c):
    """Юсуф входит и несёт финик, шаги по ковру совпадают с ногами; говорит - тело кивает по громкости голоса."""
    x0, x1, tw = 140, 430, 0.85
    k = pp.clamp01(c.t / tw)
    x = pp.lerp(x0, x1, pp.ease_in_out(k))
    walking = k < 1.0
    dist = x - x0
    if walking:
        pose = chars.walk(chars.step_phase(dist, 85.0))
    else:
        amp = c.talk('yusuf')
        pose = chars.hold_out('date').with_(bob=3 * amp, head_tilt=2 + 4 * amp)
    c.back(ROOM)
    with c.world():
        chars.HASAN.draw(c.cv, 800, 1470, 0.9, chars.idle(c.t).with_(item_a='beads', arm_a=(30, 52)), c.t)
        chars.YUSUF.draw(c.cv, x, 1500, 1.0, pose, c.t)
    c.front(ROOM)


def share(c):
    """Хасан говорит; у Юсуфа над головой лампочка, Марьям хлопает."""
    amp = c.talk('hasan')
    c.back(ROOM, 'warm', 0.25)
    with c.world():
        chars.YUSUF.draw(c.cv, 270, 1500, 1.0, chars.idle(c.t, facing=1).with_(head_pitch=0.1), c.t)
        chars.MARYAM.draw(c.cv, 500, 1520, 1.0, chars.clap(c.t * 1.6, facing=1) if c.t > 1.0 else chars.idle(c.t), c.t)
        a = chars.HASAN.draw(c.cv, 800, 1470, 0.95, chars.idle(c.t, facing=-1).with_(item_a='beads', arm_a=(30, 52), head_tilt=3 * amp, bob=2 * amp), c.t)
        hx, hy = chars.YUSUF.anchor('head_top', 270, 1500, 1.0, chars.idle(c.t), c.t)
        chars.icon(c.cv, 'bulb', hx, hy - 20, c.t, t0=1.0, size=1.0)
    c.front(ROOM)


BEATS = [
    pl.Beat('hook', hook, window=2.0, lead=0.15, pause=0.15, lines=[pl.Line('narrator', 'Юсуф нашёл финик.')],
            cam=[(0.0, sets.Camera(540, 1480, 1.6)), (1.9, sets.Camera(540, 1000, 1.0))],
            sfx=[(0.25, 'pshik', 0.8), (0.3, 'thump', 0.6)]),
    pl.Beat('walk', walk_in, window=2.2, lead=0.9, pause=0.15, lines=[pl.Line('yusuf', 'Смотри, какой большой!')],
            cam=[(0.0, sets.Camera(450, 1050, 1.0)), (2.2, sets.Camera(560, 1080, 1.12))], trans='slide',
            sfx=lambda b: [(t, 'step_carpet', 0.9) for t in chars.footfalls(140, 430, 0.0, 0.85, 85)] + [(0.1, 'rustle_cloth', 0.6)]),
    pl.Beat('share', share, window=1.8, lead=0.15, pause=0.2, lines=[pl.Line('hasan', 'Поделись с сестрой.')],
            cam=[(0.0, sets.Camera(620, 1060, 1.0)), (2.4, sets.Camera(560, 1130, 1.18))], trans='hole',
            sfx=lambda b: [(0.05, 'rustle_cloth', 0.5), (1.0, 'shimmer', 0.8), (1.1, 'clap', 0.5), (1.3, 'clap', 0.5)]),
]

SHORT = pl.Short('demo', 'Родителям: учим детей делиться с близкими', BEATS, out_dir=HERE, expect_len=None)      # демо короче 30 с - проверка длины отключена

if __name__ == '__main__':
    sys.exit(pl.main(SHORT))
