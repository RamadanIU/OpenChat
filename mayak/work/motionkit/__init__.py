# -*- coding: utf-8 -*-
"""motionkit — библиотека motion-графики для исламских детских мультфильмов (skia-python).

Персонажи без глаз и носа (только рот), общий скелет и универсальные анимации, животные,
фоны (улицы, дома, рынок, интерьеры, природа), предметы, эффекты, камера, переходы,
субтитры, немузыкальные звуки действия и рендер в MP4. Подробно: REFERENCE.md рядом со SKILL.md.

    import sys; sys.path.insert(0, 'work')          # папка, куда скопирован motionkit
    from motionkit import *                          # core-функции + модули ниже
"""
from .core import *                       # noqa
from . import core, character, cast, anim, animals, props, scenes, fx, text, camera, render, sfx   # noqa
from .cast import CAST, get as get_char   # noqa
from .animals import get_animal, aclip, bclip, ANIMALS, BIRDS, FISH, INSECTS   # noqa
from .props import prop, PROPS            # noqa
from .scenes import Scene, SCENES         # noqa
from .camera import Camera, transition    # noqa
