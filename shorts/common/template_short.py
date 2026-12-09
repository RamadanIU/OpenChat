# -*- coding: utf-8 -*-
"""ШАБЛОН шортса. Скопируйте в shorts/<имя>/<имя>.py и замените биты на свои (таблица сценария: секунды, кадр, голос, звуки).
Запуск (из корня репозитория):
    python3 shorts/<имя>/<имя>.py --dry --still 3.0      # быстрый кадр без трат квоты TTS
    python3 shorts/<имя>/<имя>.py --preview --dry        # черновик 540x960 без голоса
    python3 shorts/<имя>/<имя>.py --preview              # черновик с настоящим голосом
    python3 shorts/<имя>/<имя>.py                        # финал 1080x1920 + verify + контрольный лист
Ключ для озвучки: export GOOGLE_ENV_FILE=/путь/к/google.env (значение ключа нигде не печатается).
"""
import math
import os
import sys

sys.path.insert(0, '/home/user/OpenChat')
from shorts.common import pipeline as pl, chars, sets, paper as pp

HERE = os.path.dirname(os.path.abspath(__file__))
ROOM, YARD = sets.ROOM, sets.YARD


# ---- биты: функция рисует ОДИН кадр по времени c.t (с от начала бита). Всё - функция времени, состояния между кадрами нет.
def b_hook(c):
    c.back(ROOM)                                                   # фон набора (слои с параллаксом)
    with c.world():                                                # плоскость героев, камера применена
        chars.YUSUF.draw(c.cv, 540, 1500, 1.0, chars.idle(c.t), c.t)
        chars.CAT.draw(c.cv, 860, 1520, 1.0, chars.cat_tail_wag(c.t, facing=-1), c.t)
        with pp.popup(c.cv, 300, 1500, c.t, 0.3) as pu:             # pop-up на шарнире с пружинкой
            if pu.visible:
                sets.draw_prop(c.cv, 'plate:5', 300, 1500, 0, 2.0)
    c.front(ROOM)                                                  # крупный размытый передний план (нижний край)


def b_dialog(c):
    amp = c.talk('hasan')                                          # громкость голоса 0..1: говорит ТЕЛО (кивок), лица нет
    c.back(ROOM, 'calm', 0.35)                                     # фон-эмоция: 'anger' красный, 'calm' голубой, 'heavy' тёмный, 'warm'
    with c.world():
        chars.YUSUF.draw(c.cv, 330, 1500, 1.0, chars.idle(c.t, facing=1).with_(head_pitch=0.1), c.t)
        chars.HASAN.draw(c.cv, 780, 1470, 0.95, chars.idle(c.t, facing=-1).with_(item_a='beads', arm_a=(30, 52), bob=2 * amp, head_tilt=3 * amp), c.t)
        hx, hy = chars.YUSUF.anchor('head_top', 330, 1500, 1.0, chars.idle(c.t), c.t)
        chars.icon(c.cv, 'bulb', hx, hy - 20, c.t, t0=1.2)         # значок над головой вместо мимики
    c.front(ROOM)


BEATS = [
    # window - минимальная длина бита; реальная = max(window, lead + голос + pause). Хук - в первые 2 с (движение+звук).
    pl.Beat('hook', b_hook, window=2.0, lines=[pl.Line('narrator', 'Юсуф нашёл финик.')],
            cam=[(0.0, sets.Camera(540, 1480, 1.6)), (1.9, sets.Camera(540, 1000, 1.0))],       # камера: наезд/отъезд
            sfx=[(0.25, 'pshik', 0.8), (0.3, 'thump', 0.6)]),
    pl.Beat('dialog', b_dialog, window=3.0, lead=0.3, pause=0.4, trans='slide',               # trans: cut|slide|up|fade|hole
            lines=[pl.Line('hasan', 'Поделись с сестрой.'), pl.Line('yusuf', 'Хорошо, дедушка!')],
            cam=[(0.0, sets.Camera(620, 1060, 1.0)), (3.0, sets.Camera(560, 1130, 1.18))],
            sfx=lambda b: [(0.1, 'rustle_cloth', 0.5), (b.line_end[0] + 0.15, 'shimmer', 0.8)]),   # звуки относительно начала бита
]

# Стандартная концовка (4 с) добавляется автоматически. Плашка родителям - 1-2 строки, до ~60 знаков.
SHORT = pl.Short('template', 'Родителям: учим детей делиться', BEATS, out_dir=os.path.join(HERE, 'out'))

if __name__ == '__main__':
    sys.exit(pl.main(SHORT))
