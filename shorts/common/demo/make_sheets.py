# -*- coding: utf-8 -*-
"""Рисует листы-образцы: cast_sheet.png, poses_sheet.png, sets_sheet.png (запуск: python3 shorts/common/demo/make_sheets.py)."""
import os
import sys
import math

sys.path.insert(0, '/home/user/OpenChat')
import numpy as np
import skia
import PIL.Image as I

from shorts.common import paper as pp, chars, sets
from shorts.common.chars import *

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920


def canvas(w, h, color='cream'):
    surf, cv, arr = pp.make_surface(w, h)
    cv.clear(skia.Color(*pp.C(color)))
    return cv, arr


def save(arr, name, size=None, tilt=False):
    out = pp.finish_still(arr, tilt=tilt, vignette=True)
    im = I.fromarray(np.ascontiguousarray(out[..., :3]))
    if size:
        im = im.resize(size, I.LANCZOS)
    im.save(os.path.join(HERE, name))
    print('saved', name, im.size)


def label(cv, txt, x, y, size=26):
    pp.draw_text(cv, txt, x, y, size, 'ink')


# ---------------------------------------------------------------- cast
def cast_sheet():
    cv, arr = canvas(2000, 1400)
    cast = [('Юсуф, 7 лет', chars.YUSUF, idle(0.3), 1.0), ('Марьям, 5 лет', chars.MARYAM, idle(0.3), 1.0),
            ('Дедушка Хасан', chars.HASAN, idle(0.3), 0.78),
            ('Сосед', chars.NEIGHBOR, hold_out('bag'), 0.78)]
    xs = [190, 480, 790, 1100]
    for (name, rig, pose, sc), x in zip(cast, xs):
        rig.draw(cv, x, 840, sc, pose, 0.3)
        label(cv, name, x, 900)
    # Хасан с чётками
    chars.HASAN.draw(cv, 1420, 840, 0.78, idle(0.3).with_(item_a='beads', arm_a=(36, 56)), 0.3)
    label(cv, 'Хасан с чётками', 1420, 900)
    for i, fr in enumerate(chars.FRIENDS):
        fr.draw(cv, 1720 + i * 95, 840, 0.55, idle(0.3 + i), 0.3)
    label(cv, 'Друзья', 1815, 900)
    # кот
    chars.CAT.draw(cv, 300, 1300, 1.1, cat_sit(0.3), 0.3)
    chars.CAT.draw(cv, 800, 1300, 1.1, cat_walk(0.5), 0.3)
    chars.CAT.draw(cv, 1250, 1300, 1.1, cat_arch(1.0, t=0.3), 0.3)
    chars.CAT.draw(cv, 1680, 1300, 1.1, cat_lie(0.3), 0.3)
    label(cv, 'Кот Финик: сидит, идёт, выгнулся (испуг), лежит', 1000, 1370)
    # рука мамы - в рукаве
    chars.mom_hand(cv, 1830, 150, -4, 0.62, 'open', 0.3)
    label(cv, 'Мама: только рука в рукаве', 1640, 225)
    label(cv, 'Лица гладкие: нет глаз, носа, рта, бровей', 1000, 90, 30)
    save(arr, 'cast_sheet.png')


# ---------------------------------------------------------------- poses
POSES = [
    ('idle', lambda: idle(0.0)), ('walk', lambda: walk(0.8)), ('run', lambda: run(0.9)), ('sit_cross', lambda: sit_cross()),
    ('crouch', lambda: crouch(1.0)), ('arms_up', lambda: arms_up()), ('arms_behind_back', lambda: arms_behind_back()),
    ('hand_to_forehead', lambda: hand_to_forehead()), ('point', lambda: point()), ('hold_out', lambda: hold_out('date')),
    ('clap', lambda: clap(0.0)), ('wave', lambda: wave(0.2)), ('shrug', lambda: shrug()), ('cross_arms', lambda: cross_arms()),
    ('head_down', lambda: head_down()), ('hands_folded', lambda: hands_folded()), ('hands_on_head', lambda: hands_on_head()),
    ('shoulders_drop', lambda: shoulders_drop()), ('jump', lambda: jump(0.5)), ('scared_hop', lambda: scared_hop(0.5)),
    ('fists', lambda: fists()), ('hand_on_chest', lambda: hand_on_chest()), ('spread_arms', lambda: spread_arms()),
    ('raise_finger', lambda: raise_finger()), ('chin_in_hands', lambda: chin_in_hands()),
    ('hand_on_shoulder', lambda: hand_on_shoulder()), ('palms_on_table', lambda: palms_on_table()), ('hand_on_chest(M)', None),
]


def poses_sheet():
    cols, cw, rh = 7, 300, 480
    rows = (len(POSES) + cols - 1) // cols
    cv, arr = canvas(cols * cw, rows * rh + 100)
    for i, (n, fn) in enumerate(POSES):
        r, c = divmod(i, cols)
        x = c * cw + cw // 2
        y = 120 + r * rh + rh - 80
        if fn is None:
            chars.CAT.draw(cv, x, y, 0.9, cat_paw_reach(1.0), 0.3)
            n = 'cat paw_reach'
        else:
            rig = chars.MARYAM if i % 7 == 3 else chars.YUSUF
            rig.draw(cv, x, y, 0.7 if rig is chars.YUSUF else 0.8, fn(), 0.5)
        label(cv, n, x, y + 42, 22)
    save(arr, 'poses_sheet.png')


# ---------------------------------------------------------------- sets
def frame(setobj, mood, amount, cast, fg=True, cam=None, t=1.0):
    cv, arr = canvas(W, H)
    cam = cam or sets.Camera()
    if setobj is sets.YARD:
        setobj.draw_back(cv, t, cam, mood, amount, friends=True)
    else:
        setobj.draw_back(cv, t, cam, mood, amount)
    cv.save()
    cam.apply(cv, 1.0)
    for rig, x, y, sc, pose in cast:
        rig.draw(cv, x, y, sc, pose, t)
    cv.restore()
    if fg:
        setobj.draw_fg(cv, t, cam)
    out = pp.finish_still(arr, tilt=True, vignette=True)
    return I.fromarray(np.ascontiguousarray(out[..., :3]))


def sets_sheet():
    room_cast = [(chars.HASAN, 760, 1480, 0.9, idle(0.2).with_(item_a='beads', arm_a=(30, 50))), (chars.YUSUF, 300, 1500, 1.0, idle(0.4)),
                 (chars.MARYAM, 520, 1520, 1.0, idle(0.1))]
    yard_cast = [(chars.YUSUF, 300, 1480, 1.0, idle(0.4)), (chars.MARYAM, 520, 1500, 1.0, idle(0.1))]
    tiles = [('Комната', frame(sets.ROOM, None, 0, room_cast)), ('Комната: злость (красный)', frame(sets.ROOM, 'anger', 0.6, room_cast)),
             ('Комната: покой (голубой)', frame(sets.ROOM, 'calm', 0.6, room_cast)), ('Комната: тяжесть (тёмный)', frame(sets.ROOM, 'heavy', 0.6, room_cast)),
             ('Двор', frame(sets.YARD, None, 0, yard_cast)), ('Двор: тёплый вечер', frame(sets.YARD, 'warm', 0.5, yard_cast))]
    # реквизит
    cv, arr = canvas(W, H)
    names = [n for n in sets.prop_names() if n not in ('finger', 'finger_up')]
    cols = 4
    for i, n in enumerate(names):
        r, c = divmod(i, cols)
        x, y = 140 + c * 265, 140 + r * 250
        base = n if n not in ('plate', 'cube', 'bowl') else n
        try:
            sets.draw_prop(cv, base if n != 'cube' else 'cube:terra', x, y + 70, 0, 1.3)
        except Exception as e:
            print('prop', n, e)
        pp.draw_text(cv, n, x, y + 128, 24, 'ink')
    props_img = I.fromarray(np.ascontiguousarray(pp.finish_still(arr, tilt=False)[..., :3]))
    tiles.append(('Реквизит', props_img))
    tw, th = 540, 960
    sheet = I.new('RGB', (tw * 4, th * 2 + 80), (246, 234, 211))
    from PIL import ImageDraw, ImageFont
    d = ImageDraw.Draw(sheet)
    try:
        fnt = ImageFont.truetype(os.path.join(os.path.dirname(HERE), 'fonts', 'Comfortaa-Bold.ttf'), 28)
    except Exception:
        fnt = None
    for i, (n, im) in enumerate(tiles):
        r, c = divmod(i, 4)
        sheet.paste(im.resize((tw, th), I.LANCZOS), (c * tw, r * (th + 40) + 40))
        d.text((c * tw + 14, r * (th + 40) + 6), n, fill=(74, 46, 30), font=fnt)
    sheet.save(os.path.join(HERE, 'sets_sheet.png'))
    print('saved sets_sheet.png', sheet.size)


if __name__ == '__main__':
    which = sys.argv[1:] or ['cast', 'poses', 'sets']
    if 'cast' in which:
        cast_sheet()
    if 'poses' in which:
        poses_sheet()
    if 'sets' in which:
        sets_sheet()
