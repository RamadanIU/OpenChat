# -*- coding: utf-8 -*-
"""ШОРТС №3 «Забыл «Бисмиллях»» (s03_bismillah). Урок: начинать еду с имени Аллаха.
Комната: низкий круглый стол, Юсуф, Финик, Дедушка Хасан, Марьям. Шутка про забывчивость (шлёпок по лбу, кот повторяет) -
отдельным мини-номером; слова «Бисмиллях» и дуа произносятся серьёзно: руки сложены, голова чуть склонена, никаких комичных движений.
Запуск (из корня репозитория):
    python3 shorts/s03_bismillah/s03_bismillah.py --dry --still 3.0
    python3 shorts/s03_bismillah/s03_bismillah.py --preview --dry
    python3 shorts/s03_bismillah/s03_bismillah.py
"""
import math
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, '/home/user/OpenChat')
from shorts.common import pipeline as pl, chars, sets, paper as pp, tts_service as tts
from shorts.common.chars import CatPose

HERE = os.path.dirname(os.path.abspath(__file__))
ROOM = sets.ROOM
clamp01, lerp = pp.clamp01, pp.lerp
E = pp.ease_in_out


def ramp(t, a, b):
    return clamp01((t - a) / (b - a))


# ====================================================================== реплики (тексты и стили = lines.json / lines2.json, кэш озвучки уже есть)
DUA = 'Бисмилляхи аввалаху ва ахираху.'
ST = dict(
    l01='Running in, eager and excited, a little out of breath.',
    l02='Calm and kindly, a gentle hint, with a small pause after the name.',
    l03="Puzzled and thinking, a little slow, still the same high bright childlike boy's voice.",
    l04="Serious, quiet and respectful, calm and unhurried, but still the same high childlike boy's voice, not deep, not playful.",
    l05='Embarrassed realisation, a little flustered.',
    l06='Calm, kind and clear at a natural steady pace; say the dua clearly and respectfully in plain speech, with only a short pause before the explanation.',
    l07="Serious, quiet and respectful, clear and steady, still the same high childlike boy's voice, not deep, not playful.",
    l08="Quiet, serious and respectful, clear, at a natural pace, not drawn out, still the same small high child's voice.",
)
TXT6 = 'Если забыл в начале, скажи: Бисмилляхи аввалаху ва ахираху — с именем Аллаха в начале и в конце.'
L = dict(
    l01=pl.Line('yusuf', 'Я самый голодный!', ST['l01']),
    l02=pl.Line('hasan', 'Юсуф, а ты ничего не забыл?', ST['l02']),
    l03=pl.Line('yusuf', 'Забыл... что?', ST['l03']),
    l04=pl.Line('yusuf', 'Бисмиллях.', ST['l04']),
    l05=pl.Line('yusuf', 'Я забыл сказать!', ST['l05']),
    l06=pl.Line('hasan', TXT6, ST['l06']),
    l07=pl.Line('chorus', DUA, 'yusuf+maryam'),      # Юсуф и Марьям вместе (общая дорожка, см. prepare_voice)
)

# ---- локальная подготовка озвучки: без новых запросов к TTS (всё из кэша)
VOICE_DIR = os.path.join(HERE, 'work', 'voice')
OVERRIDE = {}


def _wav_cached(char, text, style):
    p = tts.cached_path(char, text, style)
    if not os.path.exists(p):
        raise RuntimeError('нет в кэше озвучки: %s %r' % (char, text[:30]))
    return p


def prepare_voice():
    os.makedirs(VOICE_DIR, exist_ok=True)
    # 1) Дедушка: реплика-дуа в кэше идёт 10.6 с (медленная, по-стариковски) - ролик вылез бы за 40 с. Лёгкое ускорение atempo 1.2 (высота тона сохраняется).
    src = _wav_cached('hasan', TXT6, ST['l06'])
    dst = os.path.join(VOICE_DIR, 'hasan_dua_x12.wav')
    if not os.path.exists(dst):
        subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-i', src, '-filter:a', 'atempo=1.2', '-ar', '24000', '-ac', '1', dst], check=True)
    OVERRIDE[('hasan', TXT6, ST['l06'])] = dst
    # 2) Хор: Юсуф и Марьям произносят дуа ВМЕСТЕ (по таблице «Юсуф и Марьям»): Марьям вступает на 0.14 с позже
    ch = os.path.join(VOICE_DIR, 'chorus_yusuf_maryam.wav')
    if not os.path.exists(ch):
        y = tts.read_wav(_wav_cached('yusuf', DUA, ST['l07']))
        m = tts.read_wav(_wav_cached('maryam', DUA, ST['l08']))
        off = int(0.14 * tts.SR)
        n = max(len(y), off + len(m))
        mix = np.zeros(n, np.float32)
        mix[:len(y)] += 0.80 * y
        mix[off:off + len(m)] += 0.62 * m
        pk = float(np.max(np.abs(mix)))
        if pk > 0.89:
            mix *= 0.89 / pk
        tts.write_wav(ch, mix)
    OVERRIDE[('chorus', DUA, 'yusuf+maryam')] = ch
    orig = tts.say

    def say(character, text, style_extra='', verbose=True):
        p = OVERRIDE.get((character, text.strip(), style_extra.strip()))
        return p if p else orig(character, text, style_extra, verbose)
    tts.say = say


prepare_voice()


# ====================================================================== геометрия (мир = холст 1080x1920)
TX, TY, TS = 600, 1500, 1.2          # столик: центр столешницы y = 1500 - 128*1.2 = 1346
YX, YY = 380, 1478                   # Юсуф сидит слева от столика, лицом вправо
CATX, CATY = 160, 1500               # Финик на соседней подушке слева, лицом вправо
CS = 0.88                            # масштаб Финика
BOWLX = CATX + 82                    # миска Финика на полу перед ним
MX, MY = 650, 1425                   # Марьям сидит за столиком (стол закрывает ноги), лицом влево
HX, HY, HS = 905, 1470, 0.95         # Хасан справа от столика, лицом влево
SPOON_BOWL = (519, 1352, 70)         # ложка в миске (x, y, rot)
F_EAT = 2.2                          # ритм еды, раз/с (Юсуф и кот синхронно)

_CU = {}


def cush(cv, x, y, w, h, c1, c2, seed):
    key = (w, h, c1, c2, seed)
    sp = _CU.get(key)
    if sp is None or sp.res != pp.bake_res():
        sp = pp.bake(('S03', 'cush', key), lambda c_: sets._cushion(c_, 0, 0, w, h, c1, c2, seed), (-w / 2 - 12, -h / 2 - 12, w / 2 + 12, h / 2 + 12))
        _CU[key] = sp
    sp.draw(cv, x, y)


def table_set(cv, spoon=None):
    ROOM.table(cv, TX, TY, TS)
    sets.draw_prop(cv, 'soup', 505, 1368, 0, 0.72)
    sets.draw_prop(cv, 'bread', 612, 1338, 0, 0.62)
    sets.draw_prop(cv, 'cup', 738, 1362, 0, 0.8)
    sets.draw_prop(cv, 'bowl:olive', 668, 1328, 0, 0.5)
    if spoon:
        sets.draw_prop(cv, 'spoon', spoon[0], spoon[1], spoon[2], 1.0)


# ---- позы
def y_seat(**kw):
    return chars.sit_cross(facing=1).with_(arm_b=(14, 50), **kw)


def y_eat(t, u=None, **kw):
    u = (0.5 + 0.5 * math.sin(2 * math.pi * F_EAT * t)) if u is None else u
    ua = E(u)
    return y_seat(arm_a=(lerp(74, 115, ua), lerp(20, 125, ua)), item_a='spoon', item_a_rot=180, head_pitch=0.05 + 0.22 * u, lean=2.5 * (1 - u) + 0.5, **kw)


Y_RAISED = y_seat(arm_a=(150, 30), item_a='spoon', item_a_rot=180, head_pitch=-0.1)
Y_GRAB = y_seat(arm_a=(78, 18))
FOLD = (-42, 148)                    # руки сложены перед грудью (ладони вместе)
Y_FOLDED = chars.hands_folded(facing=1).with_(sit=1.0, head_pitch=0.3, shoulders=0.1, arm_a=FOLD, arm_b=FOLD)
Y_DIP = y_seat(arm_a=(74, 20), item_a='spoon', item_a_rot=180)
Y_SPOON_UP = y_eat(0, u=1.0)
M_FOLD = chars.hands_folded(facing=-1).with_(sit=1.0, arm_a=FOLD, arm_b=FOLD)
H_SEAT = chars.palms_on_table(facing=-1).with_(arm_a=(35, 55), arm_b=(10, 40))
H_FINGER = chars.raise_finger(facing=-1).with_(sit=1.0, arm_a=(100, 78), arm_b=(10, 40))

_ghx, _ghy = chars.YUSUF.anchor('hand_a', YX, YY, 1.0, Y_GRAB, 0.0)
SPOON_TABLE = (_ghx, _ghy, 84)           # ложка лежит там, где рука её хватает


def c_eat(t):
    return chars.cat_eat(t, facing=1, speed=F_EAT)


C_FROZEN = chars.cat_paw_reach(1.0, facing=1).with_(tail_wag=1.5, ears=0.15, paw=0.6, pitch=0.25, head_pitch=0.25)
C_HEAD_PAW = CatPose(facing=1, pitch=0.2, paw=1.6, head_pitch=0.9, head_tilt=-6, ears=0.4, tail_wag=2)     # лапа на голове


def c_straight(t):
    return chars.cat_sit(t, facing=1).with_(tail_wag=3, ears=-0.15, sy=1.03)


def c_slouch(t):
    return chars.cat_sit(t, facing=1).with_(head_tilt=9 + 2 * math.sin(t * 0.6), ears=0.35, tail_ang=-112, tail_wag=2)


# ---- общая сцена: слои от дальних к ближним (Марьям за столом -> стол -> Хасан -> миска и кот -> Юсуф)
def stage(c, yp, cp, mp=M_FOLD, hp=None, hxy=(HX, HY), spoon=None, yxy=(YX, YY, 1.0), mood=None, amt=0.0, cat_look=None):
    t = c.t
    c.back(ROOM, mood, amt)
    out = {}
    with c.world():
        cv = c.cv
        cush(cv, CATX, CATY + 20, 200, 52, 'sky2', 'sand', 11)
        cush(cv, YX, YY + 22, 250, 54, 'olive', 'sand', 21)
        cush(cv, HX, HY + 22, 290, 56, 'terra', 'sand', 31)
        cush(cv, MX, MY + 22, 230, 52, 'olive', 'sand', 41)
        chars.MARYAM.draw(cv, MX, MY, 1.0, mp, t)
        table_set(cv, spoon)
        if hp is not None:
            chars.HASAN.draw(cv, hxy[0], hxy[1], HS, hp, t)
        sets.draw_prop(cv, 'catbowl', BOWLX, CATY + 20, 0, 0.8)
        out['cat'] = chars.CAT.draw(cv, CATX, CATY, CS, cp, t)
        out['y'] = chars.YUSUF.draw(cv, yxy[0], yxy[1], yxy[2], yp, t)
        out['m'] = chars.MARYAM.anchor('head_top', MX, MY, 1.0, mp, t)
        if hp is not None:
            out['h'] = chars.HASAN.anchor('head_top', hxy[0], hxy[1], HS, hp, t)
    c.front(ROOM)
    return out


def icon(c, kind, anchor, t0, t1=None, size=1.0, dy=-10):
    def fn(cv):
        pass
    with c.world():
        chars.icon(c.cv, kind, anchor[0], anchor[1] + dy, c.t, t0=t0, t1=t1, size=size)


def cam(*kf):
    out = []
    for k in kf:
        sh = k[4] if len(k) > 4 else 0.0
        out.append((k[0], sets.Camera(k[1], k[2], k[3], 0.0, sh)))
    return out


# ====================================================================== БИТ 1: хук (0-2 с) - Юсуф со всех ног подбегает к столу и хватает ложку, наезд камеры
def hook_xy(t):
    k = clamp01(t / 1.35)
    x = lerp(-70, YX, 1 - (1 - k) ** 1.6)
    y = lerp(1568, YY, E(ramp(t, 0.5, 1.4)))
    return x, y, lerp(1.1, 1.0, E(k))


def hook_phase(t):
    return chars.step_phase(hook_xy(t)[0] + 70, 100.0)


def hook_arm_run(t):
    return chars.run(hook_phase(t), facing=1).arm_a


def hook_pose(t):
    ph = hook_phase(t)
    rp = chars.run(ph, facing=1)
    p = chars.lerp_pose(rp, y_seat(), E(ramp(t, 1.15, 1.6)))
    if t >= 1.15:
        a0 = hook_arm_run(1.15)
        if t < 1.62:
            k = E(ramp(t, 1.15, 1.62))
            arm = (lerp(a0[0], 78, k), lerp(a0[1], 18, k))
        elif t < 1.72:
            arm = (78, 18)
        else:
            k = E(ramp(t, 1.72, 1.98))
            arm = (lerp(78, 150, k), lerp(18, 30, k))
        p = p.with_(arm_a=arm, head_pitch=lerp(0.1, -0.1, ramp(t, 1.7, 2.0)))
    if t >= 1.68:
        p = p.with_(item_a='spoon', item_a_rot=180)
    return p


def hook_contacts():
    out, prev, t = [], 0, 0.0
    while t < 1.5:
        cur = int((hook_phase(t) - math.pi / 2) // math.pi)
        if t > 0 and cur != prev:
            out.append(round(t, 3))
        prev = cur
        t += 1 / 120.0
    return [x for x in out if x < 1.35]


def b_hook(c):
    t = c.t
    x, y, s = hook_xy(t)
    yp = hook_pose(t)
    look = lerp(-0.9, 0.9, E(ramp(t, 0.3, 0.9)))
    cp = chars.lerp_cat(chars.cat_look(look, t, facing=1, ears=-0.3 + 0.8 * math.sin(math.pi * ramp(t, 0.45, 0.9))), c_eat(t), E(ramp(t, 1.55, 1.95)))
    bump = math.sin(math.pi * ramp(t, 0.35, 1.0))
    mp = M_FOLD.with_(head_turn=0.5 * bump, head_tilt=-3 * bump)
    stage(c, yp, cp, mp, spoon=None if t >= 1.68 else SPOON_TABLE, yxy=(x, y, s))


HOOK_CAM = [(0.0, 540, 1330, 1.0), (1.25, 450, 1350, 1.35), (1.45, 400, 1345, 1.45, 4.0), (1.7, 350, 1335, 1.6, 0.0), (2.3, 330, 1330, 1.7)]


def hook_sfx(b):
    ev = [(t, 'step_carpet', 1.1) for t in hook_contacts()]
    ev += [(0.12, 'whoosh', 0.8), (1.35, 'rustle_cloth', 0.7), (1.5, 'thump', 0.5), (1.68, 'spoon', 0.9)]
    return ev


# ====================================================================== БИТ 2: едят быстро и синхронно; Хасан входит и садится, ладони на стол
H_X0, H_X1, H_T0, H_T1 = 1280, HX, 1.55, 2.85


def hasan_x(t):
    return lerp(H_X0, H_X1, E(ramp(t, H_T0, H_T1)))


def hasan_pose_b2(t):
    x = hasan_x(t)
    if t < H_T1 + 0.05:
        ph = chars.step_phase(H_X0 - x, 80.0)
        k = clamp01(abs((hasan_x(t + 0.03) - hasan_x(t - 0.03)) / 0.06) / 40.0)
        wp = chars.lerp_pose(chars.idle(t, facing=-1), chars.walk(ph, facing=-1), k).with_(item_a='beads', arm_a=(30, 52))
        return wp
    return None


def b_eat(c):
    t = c.t
    yp = chars.lerp_pose(Y_RAISED, y_eat(t), E(ramp(t, 0.0, 0.3)))
    hp = None
    hxy = (hasan_x(t), HY)
    if t >= H_T0:
        ks = E(ramp(t, 2.9, 3.45))
        wp = hasan_pose_b2(min(t, H_T1))
        if t < 2.9:
            hp = wp
        else:
            hp = chars.lerp_pose(wp.with_(item_a=None), H_SEAT, ks)
            hp = hp.with_(sit=ks)
            hxy = (HX, HY)
    stage(c, yp, c_eat(t), M_FOLD, hp, hxy, spoon=None)


def eat_sfx(b):
    ev = [(0.0, 'chew', 1.4), (1.2, 'chew', 1.4), (2.4, 'chew', 1.3), (0.25, 'munch', 0.9), (1.5, 'munch', 0.9), (2.7, 'munch', 0.9)]
    ev += [(0.1 + 0.9 * i, 'spoon', 0.9) for i in range(4)]
    ev += [(t + H_T0, 'step_carpet', 0.8) for t in chars.footfalls(H_X0, H_X1, 0.0, H_T1 - H_T0, 80.0)]
    ev += [(2.95, 'rustle_cloth', 0.6), (3.3, 'thump', 0.4)]
    return ev


# ====================================================================== БИТ 3: Дедушка ждёт и спрашивает, Юсуф ничего не замечает
def b_ask(c):
    t = c.t
    amp = c.talk('hasan')
    hp = H_SEAT.with_(bob=2 * amp, head_tilt=3 * amp - 1.5)
    stage(c, y_eat(t + 1.1), c_eat(t + 1.1), M_FOLD.with_(head_tilt=-2 * E(ramp(t, 0.2, 1.0)), head_turn=-0.3), hp)


# ====================================================================== БИТ 4: ЗАМИРАНИЕ: ложка у рта, ?, лапа кота над миской
def b_freeze(c):
    t = c.t
    amp = c.talk('yusuf')
    tf = 0.32
    u = lerp((0.5 + 0.5 * math.sin(2 * math.pi * F_EAT * (t + 0.7))), 1.0, E(ramp(t, tf - 0.1, tf + 0.04)))
    sq = 0.04 * pp.damped(max(0.0, t - tf), 1.0, 3.0, 5.0) if t > tf else 0.0
    yp = y_eat(0, u=u).with_(head_tilt=7 * E(ramp(t, 0.7, 1.5)) + 1.5 * amp, sy=1 - sq)
    if t > tf:
        yp = yp.with_(lean=0.5)
    cp = chars.lerp_cat(c_eat(t + 0.7), C_FROZEN, E(ramp(t, tf - 0.06, tf + 0.08)))
    hp = H_SEAT.with_(head_tilt=-1.5)
    out = stage(c, yp, cp, M_FOLD.with_(head_tilt=-2, head_turn=-0.3), hp)
    icon(c, 'question', out['y']['head_top'], t0=tf + 0.2, size=1.25, dy=-6)


# ====================================================================== БИТ 5: «Бисмиллях.» СЕРЬЁЗНО (руки сложены) -> «Я забыл сказать!» + шлёпок по лбу, кот повторяет
SLAP_OFF = 0.72


def b_realize(c):
    t = c.t
    L0, L1 = c.beat.line_t[0], c.beat.line_t[1]
    ts = L1 + SLAP_OFF
    amp = c.talk('yusuf')
    # --- Юсуф
    if t < 0.62:
        yp = chars.lerp_pose(Y_SPOON_UP, Y_DIP, E(ramp(t, 0.0, 0.34)))
        yp = chars.lerp_pose(yp, Y_FOLDED, E(ramp(t, 0.30, 0.62)))
    else:
        yp = Y_FOLDED.with_(bob=1.0 * amp)
    if 0.4 > t:
        yp = yp.with_(item_a='spoon', item_a_rot=180)
    else:
        yp = yp.with_(item_a=None)
    pre = chars.hand_to_forehead(1, k=0.62).with_(sit=1.0, arm_b=(14, 50), head_pitch=0.0, lean=-3, shoulders=0.0)
    slap = chars.hand_to_forehead(1, k=1.0).with_(sit=1.0, arm_b=(14, 50), head_pitch=0.38)
    if t > ts - 0.6:
        if t < ts - 0.12:
            yp = chars.lerp_pose(Y_FOLDED, pre, E(ramp(t, ts - 0.6, ts - 0.12)))           # подготовка: руки расходятся, голова поднимается
        elif t < ts:
            yp = pre.with_(lean=-5 * ramp(t, ts - 0.12, ts), sy=1.012)                       # замирание перед шлепком
        else:
            k = pp.ease_out(ramp(t, ts, ts + 0.07))
            yp = chars.lerp_pose(pre, slap, k)
            r = ramp(t, ts + 0.1, ts + 0.9)
            yp = yp.with_(shoulders=0.55 * E(r), head_tilt=-4 * E(r), sy=1 - 0.04 * max(0.0, pp.damped(t - ts, 1.0, 3.0, 6.0)))
    # --- Финик: лапа с миски -> ровно сидит -> лапа на голову (повтор за Юсуфом, чуть позже)
    cp = chars.lerp_cat(C_FROZEN, c_straight(t), E(ramp(t, 0.1, 0.6)))
    if t > ts + 0.1:
        k = E(ramp(t, ts + 0.1, ts + 0.3))
        cp = chars.lerp_cat(c_straight(t), C_HEAD_PAW, k)
    mp = M_FOLD.with_(head_tilt=4 * E(ramp(t, ts, ts + 0.5)) - 1)
    hp = H_SEAT.with_(head_tilt=1.5)
    spoon = SPOON_BOWL if t >= 0.4 else None
    mood_a = 0.3 * E(ramp(t, 0.4, 1.4))
    out = stage(c, yp, cp, mp, hp, spoon=spoon, mood='calm', amt=mood_a)
    if t > ts:
        icon(c, 'exclaim', out['y']['head_top'], t0=ts + 0.04, t1=ts + 0.95, size=1.15, dy=-4)


def realize_sfx(b):
    ts = b.line_t[1] + SLAP_OFF
    return [(0.18, 'rustle_cloth', 0.5), (0.42, 'clink', 0.5), (ts, 'forehead_slap', 1.8), (ts + 0.2, 'meow_short', 1.0)]


# ====================================================================== БИТ 6: Дедушка мягко поднимает палец, объясняет; все слушают
def b_teach(c):
    t = c.t
    amp = c.talk('hasan')
    kf = E(ramp(t, 0.05, 0.75)) * (1 - E(ramp(t, c.dur - 0.9, c.dur - 0.25)))
    hp = chars.lerp_pose(H_SEAT, H_FINGER, kf).with_(bob=1.6 * amp, head_tilt=-1 + 2.5 * amp)
    nod = 0.05 * math.sin(t * 1.3)
    yp = Y_FOLDED.with_(head_pitch=0.25 + nod, item_a=None)
    mp = M_FOLD.with_(head_tilt=3 + math.sin(t * 0.8), head_turn=-0.3)
    stage(c, yp, c_slouch(t), mp, hp, spoon=SPOON_BOWL, mood='calm', amt=0.34)


def teach_sfx(b):
    return [(0.12, 'rustle_cloth', 0.3)]


# ====================================================================== БИТ 7: Юсуф и Марьям повторяют дуа, сложив руки; Финик садится ровно
def b_repeat(c):
    t = c.t
    amp = c.talk('chorus')
    yp = Y_FOLDED.with_(bob=1.2 * amp, head_pitch=0.2 + 0.05 * amp, item_a=None)
    mp = M_FOLD.with_(bob=1.0 * amp, head_pitch=0.12, head_turn=-0.2)
    cp = chars.lerp_cat(c_slouch(t), c_straight(t), E(ramp(t, 0.1, 0.8)))
    hp = H_SEAT.with_(head_tilt=-1.0 + math.sin(t * 0.9), arm_a=(12, 45))      # руки Дедушки на коленях: из кадра не торчит рука на столе
    stage(c, yp, cp, mp, hp, spoon=SPOON_BOWL, mood='warm', amt=0.26)


# ====================================================================== сборка
BEATS = [
    pl.Beat('hook', b_hook, window=2.0, lead=0.1, pause=0.12, lines=[L['l01']], cam=cam(*HOOK_CAM), sfx=hook_sfx),
    pl.Beat('eat', b_eat, window=3.7, lead=0.0, pause=0.0, lines=[],
            cam=cam((0.0, 330, 1330, 1.7), (1.3, 245, 1345, 1.55), (2.3, 300, 1330, 1.5), (3.7, 560, 1300, 1.1)), sfx=eat_sfx),
    pl.Beat('ask', b_ask, window=3.0, lead=0.45, pause=0.3, lines=[L['l02']],
            cam=cam((0.0, 560, 1295, 1.1), (4.6, 690, 1250, 1.38)), sfx=[(0.1, 'chew', 0.7), (1.0, 'spoon', 0.5), (2.0, 'spoon', 0.5)]),
    pl.Beat('freeze', b_freeze, window=3.0, lead=0.6, pause=0.3, lines=[L['l03']], trans='hole', trans_dur=0.45,
            cam=cam((0.0, 250, 1330, 1.75), (4.0, 262, 1320, 1.9))),
    pl.Beat('realize', b_realize, window=3.5, lead=0.5, pause=0.7, lines=[L['l04'], L['l05']],
            cam=cam((0.0, 262, 1320, 1.9), (4.4, 275, 1300, 2.05)), sfx=realize_sfx),
    pl.Beat('teach', b_teach, window=3.0, lead=0.3, pause=0.4, lines=[L['l06']], trans='slide',
            cam=cam((0.0, 850, 1230, 1.5), (3.0, 840, 1225, 1.6), (4.2, 520, 1290, 1.2), (7.0, 470, 1300, 1.38), (9.8, 560, 1290, 1.15)), sfx=teach_sfx),
    pl.Beat('repeat', b_repeat, window=3.0, lead=0.3, pause=0.6, lines=[L['l07']], trans='fade', trans_dur=0.45,
            cam=cam((0.0, 400, 1300, 1.3), (6.0, 420, 1290, 1.5))),
]

SHORT = pl.Short('s03_bismillah', 'Ваш ребёнок говорит „Бисмиллях“ перед едой?', BEATS, out_dir=os.path.join(HERE, 'out'))

if __name__ == '__main__':
    sys.exit(pl.main(SHORT))
