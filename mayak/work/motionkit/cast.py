# -*- coding: utf-8 -*-
"""motionkit.cast: готовые герои. Все на одном скелете, лицо — только рот.

Использование:
    from motionkit.cast import CAST, get
    boy = get('boy')                          # готовый мальчик
    umar = get('boy').variant(name='Умар', top='#3f7d9c', head_col='#f2e8d0')   # свой вариант
    boy.draw(cv, x, ground_y, 360, pose_dict, face=1, t=t)

Рост на экране (px при 1080p) для единого масштаба: взрослый 430–480, подросток 380,
ребёнок 300–340, малыш 220–250. Старик чуть ниже взрослого.
"""
from .character import Character

SKINS = {'light': '#e8bf98', 'wheat': '#d9a57a', 'tan': '#c98f63', 'brown': '#a8704a', 'deep': '#7d4f33'}

CAST = {
    # --- дети
    'boy':        Character('boy', 'child', skin=SKINS['tan'], top='#f3ead8', robe_len=1.75, pants='#efe6d2',
                            shoes='#7a5236', head='kufi', head_col='#ffffff', head_col2='#d9c7a1', hair='#2c1f17',
                            sash=None, flare=.2),
    'boy2':       Character('boy2', 'child', skin=SKINS['wheat'], top='#4f8fb3', robe_len=.38, pants='#3b4a63',
                            shoes='#3a2c25', head='hair', hair='#3a2618', vest='#e7b75a'),
    'girl':       Character('girl', 'child', skin=SKINS['wheat'], top='#c4566a', robe_len=1.9, pants='#c4566a',
                            shoes='#6e3b35', head='hijab', head_col='#f2d27c', head_col2='#d8b25a', flare=.35),
    'girl2':      Character('girl2', 'child', skin=SKINS['brown'], top='#5d9c86', robe_len=1.9, pants='#5d9c86',
                            shoes='#4b3a2e', head='hijab', head_col='#f5efe2', head_col2='#d5cbb5', flare=.35),
    'teen_boy':   Character('teen_boy', 'teen', skin=SKINS['tan'], top='#e8e1cf', robe_len=1.85, pants='#ddd4c0',
                            shoes='#5f4330', head='kufi', head_col='#2f4a6b', head_col2='#c9a24f', hair='#241812'),
    'toddler':    Character('toddler', 'toddler', skin=SKINS['light'], top='#f0c35b', robe_len=.5, pants='#7aa6c9',
                            shoes='#c0563f', head='hair', hair='#4a3022'),
    # --- взрослые
    'father':     Character('father', 'adult', skin=SKINS['tan'], top='#f4efe3', robe_len=1.88, pants='#ece6d6',
                            shoes='#5b3f2b', head='ghutra', head_col='#ffffff', head_col2='#2b2321', hair='#241812',
                            beard='full', beard_col='#2b1e16'),
    'mother':     Character('mother', 'adult', skin=SKINS['wheat'], top='#3e5c76', robe_len=1.92, pants='#3e5c76',
                            shoes='#3b2a22', head='hijab', head_col='#2f4a62', head_col2='#24394d', flare=.4),
    'grandpa':    Character('grandpa', 'elder', skin=SKINS['brown'], top='#ded5c1', robe_len=1.9, pants='#d1c7b0',
                            shoes='#4f3a2b', head='turban', head_col='#f7f3ea', head_col2='#d8cfbd', hair='#d9d6d0',
                            beard='long', beard_col='#f1efea', vest='#7b5b44'),
    'grandma':    Character('grandma', 'elder', skin=SKINS['tan'], top='#6d5a7b', robe_len=1.92, pants='#6d5a7b',
                            shoes='#3b2f2a', head='hijab', head_col='#efe9df', head_col2='#cfc6b6', flare=.4, belly=.3),
    'teacher':    Character('teacher', 'adult', skin=SKINS['wheat'], top='#e9e4d6', robe_len=1.88, pants='#ddd6c4',
                            shoes='#4b3526', head='turban', head_col='#ffffff', head_col2='#cfc8b8', hair='#3a2a20',
                            beard='full', beard_col='#3a2a20', vest='#3e6b5a'),
    'merchant':   Character('merchant', 'adult', skin=SKINS['brown'], top='#b8733f', robe_len=1.88, pants='#e0d4bc',
                            shoes='#4a3324', head='kufi', head_col='#f0e3c4', head_col2='#8c4f2a', hair='#1f1611',
                            beard='short', beard_col='#1f1611', sash='#e2b54d', belly=.7),
    'neighbor':   Character('neighbor', 'adult', skin=SKINS['deep'], top='#7c9a5b', robe_len=1.88, pants='#e6dfcf',
                            shoes='#3e2c20', head='kufi', head_col='#f4f1ea', head_col2='#7c9a5b', hair='#16100c',
                            beard='short', beard_col='#16100c'),
    'aunt':       Character('aunt', 'adult', skin=SKINS['light'], top='#a14e4e', robe_len=1.92, pants='#a14e4e',
                            shoes='#3b2a22', head='hijab', head_col='#e9c46a', head_col2='#cfa648', flare=.4),
    'farmer':     Character('farmer', 'adult', skin=SKINS['brown'], top='#9a8a63', robe_len=1.1, pants='#5d5040',
                            shoes='#3a2b1f', head='turban', head_col='#d9cba8', head_col2='#b8a77f', hair='#20160f',
                            beard='short', beard_col='#20160f', sash='#6b4a2f'),
    'guard':      Character('guard', 'adult', skin=SKINS['tan'], top='#38506a', robe_len=1.1, pants='#2b3b4f',
                            shoes='#1f1914', head='ghutra', head_col='#c74a3e', head_col2='#1d1a19', hair='#1b130e',
                            beard='short', beard_col='#1b130e', sash='#d9b45a'),
}


def get(name):
    """Копия героя из каста (чтобы правки не портили оригинал)."""
    return CAST[name].variant()


ROLES = {
    'boy': 'мальчик 6–9 лет, тоб и куфия; главный герой по умолчанию',
    'boy2': 'мальчик в рубашке, жилетке и штанах (друг, брат, сосед)',
    'girl': 'девочка 6–9 лет, длинное платье и хиджаб',
    'girl2': 'вторая девочка (сестра, подруга)',
    'teen_boy': 'старший брат / ученик 13–15 лет',
    'toddler': 'малыш 2–3 года (младший брат)',
    'father': 'отец: белый тоб, гутра с икалем, борода',
    'mother': 'мать: абая и хиджаб',
    'grandpa': 'дедушка: чалма, длинная белая борода, жилет',
    'grandma': 'бабушка: светлый хиджаб, фиолетовое платье',
    'teacher': 'учитель/устаз: чалма, борода, зелёный жилет (не пророк и не сподвижник!)',
    'merchant': 'торговец на рынке: полный, кушак',
    'neighbor': 'сосед',
    'aunt': 'тётя / соседка',
    'farmer': 'крестьянин/пастух: туника до колена, чалма',
    'guard': 'стражник / путник: красная гутра, туника, кушак',
}
