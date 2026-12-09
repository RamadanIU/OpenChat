# -*- coding: utf-8 -*-
"""Худший случай для замера скорости: двор с пальмой и друзьями у ворот, 5 героев + кот, плашка, tilt-shift, переходы.
Запуск:  python3 shorts/common/demo/heavy_scene.py --bench 40     (печатает с/кадр при Pool(2))"""
import os
import sys
import math

sys.path.insert(0, '/home/user/OpenChat')
from shorts.common import pipeline as pl, chars, sets, paper as pp

HERE = os.path.dirname(os.path.abspath(__file__))


def heavy(c):
    c.back(sets.YARD, friends=True)
    with c.world():
        chars.HASAN.draw(c.cv, 760, 1420, 0.8, chars.idle(c.t).with_(item_a='beads', arm_a=(30, 52)), c.t)
        chars.NEIGHBOR.draw(c.cv, 250, 1480, 0.85, chars.hold_out('bag'), c.t)
        chars.YUSUF.draw(c.cv, 470, 1500, 1.0, chars.walk(c.t * 5), c.t)
        chars.MARYAM.draw(c.cv, 640, 1540, 1.0, chars.clap(c.t), c.t)
        chars.CAT.draw(c.cv, 880, 1560, 1.0, chars.cat_tail_wag(c.t), c.t)
    c.front(sets.YARD)


SHORT = pl.Short('heavy', 'Родителям: замер скорости худшего кадра', [pl.Beat('heavy', heavy, window=4.0, trans='slide'), pl.Beat('heavy2', heavy, window=4.0, trans='hole')],
                 out_dir=os.path.join(HERE, 'work_heavy'), end_card=True, expect_len=None)

if __name__ == '__main__':
    sys.exit(pl.main(SHORT))
