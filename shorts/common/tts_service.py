# -*- coding: utf-8 -*-
"""tts_service.py - ОБЩАЯ очередь озвучки Gemini TTS для всех шортсов (8 агентов работают одновременно).

    from shorts.common import tts_service as tts
    wav = tts.say('yusuf', 'Бабушка, смотри, какой финик!')           # -> путь к WAV 24 кГц mono (из кэша или новый)
    wav = tts.say('hasan', 'Сядь, Юсуф.', style_extra='slower, softer')

CLI:
    python3 shorts/common/tts_service.py batch lines.json [--out DIR] [--onevoice]   # озвучить пачку, лог без ключа
    python3 shorts/common/tts_service.py say yusuf "Текст"                            # одна реплика
    python3 shorts/common/tts_service.py status                                       # состояние лимитов/кэша
    python3 shorts/common/tts_service.py cast                                         # кто чем говорит

lines.json: [{"id": "b01", "char": "yusuf", "text": "...", "style": "(необязательно)"}, ...]
Результат: DIR/<id>.wav (по умолчанию shorts/common/.cache/tts_out) + DIR/manifest.json с длительностями.

Ключи: ТОЛЬКО из окружения GOOGLE_API_KEY (+ GOOGLE_API_KEY_BACKUP) либо из файла, путь которого в GOOGLE_ENV_FILE
(строки `export NAME=value`). Ключ уходит только в заголовок x-goog-api-key, нигде не печатается и не пишется.
Лимит: не более 3 запросов в минуту на пару (модель, ключ), с запасом (окно 64 с). Очередь общая для всех процессов:
файловая блокировка + временные метки в .cache/tts/_rate.json. 429 -> разбираем «retry in Ns», уходим на следующую
пару; 401/403 -> пара блокируется, пробуем запасной ключ; повторы ограничены.

РЕЗЕРВ при исчерпании дневной квоты: `batch --onevoice` озвучивает ВСЕ реплики ОДНОГО голоса одним запросом
(реплики через длинные паузы) и режет результат по тишине (silencedetect-подобный поиск пауз). Запросов на
шорт - столько, сколько голосов (3-5), а не 12-20. Тембр чуть менее управляем, зато хватает квоты.
"""
import base64
import contextlib
import fcntl
import hashlib
import json
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, '.cache', 'tts')
OUT_DEFAULT = os.path.join(HERE, '.cache', 'tts_out')
API = 'https://generativelanguage.googleapis.com/v1beta'
SR = 24000
MODELS = ['gemini-3.8-flash-tts', 'gemini-3.8-flash-lite-tts', 'gemini-3.1-flash-tts-preview', 'gemini-2.5-flash-preview-tts']
RATE_PER_MIN = 3
RATE_WINDOW = 64.0          # секунд: 3 запроса на 64 с (запас к «в минуту»)
PREFER_WAIT = 35.0          # ждать слот лучшей модели до N с, прежде чем уйти на запасную
MAX_ATTEMPTS = 8            # всего попыток на реплику
TARGET_RMS_DB = -20.0       # нормализация громкости речи (RMS по активным участкам)
EDGE_KEEP = 0.100           # оставить тишины по краям, с (80-120 мс)

NO_SING = 'Spoken prose only: never sing, hum or chant; no musical intonation.'

# ------------------------------------------------------------------ КАСТ (единственное место, где заданы голоса)
CAST = {
    'narrator': dict(voice='Algieba', desc='Рассказчик: тёплый мужской, спокойный, неспешный',
                     style='A warm, calm male storyteller telling a gentle story to children at a brisk, lively storytelling pace (not slow, no drawn-out words), clear diction, '
                           'soft smile in the voice on funny moments, questions rise softly, exclamations are bright but never shouted. ' + NO_SING),
    'yusuf': dict(voice='Puck', desc='Юсуф, 7 лет: звонкий, живой мальчишка',
                  style='A lively seven-year-old boy, high bright childlike voice, quick and curious, natural playful intonation, '
                        'sincere and a little cheeky, speaks fast-ish with clear words. ' + NO_SING),
    'maryam': dict(voice='Achernar', desc='Марьям, 5 лет: тонкий детский голосок',
                   style='A sweet five-year-old girl, very small, high soft childlike voice, shy and cheerful, short breathy phrases, '
                         'gentle and clear. ' + NO_SING),
    'hasan': dict(voice='Charon', desc='Дедушка Хасан: низкий, добрый, неторопливый',
                  style='A kind elderly grandfather, low warm slightly raspy voice, wise and gentle, loving, unhurried but not drawn-out, never stern, '
                        'a faint smile in the voice. ' + NO_SING),
    'neighbor': dict(voice='Orus', desc='Сосед: взрослый мужчина, деловой, добродушный',
                     style='A friendly adult neighbour, a middle-aged man, firm but good-natured, slightly hurried, everyday conversational tone. ' + NO_SING),
    'friend1': dict(voice='Fenrir', desc='Друг 1 (за кадром): задорный мальчишка',
                    style='An excited ten-year-old boy shouting from behind a gate, energetic, playful, a bit far away. ' + NO_SING),
    'friend2': dict(voice='Zephyr', desc='Друг 2 (за кадром): другой мальчишка',
                    style='A cheerful eight-year-old boy calling from behind a gate, bright and impatient, a bit far away. ' + NO_SING),
    'friend3': dict(voice='Umbriel', desc='Друг 3 (за кадром): спокойный мальчишка',
                    style='A laid-back nine-year-old boy calling from behind a gate, relaxed and friendly, a bit far away. ' + NO_SING),
    'mom': dict(voice='Sulafat', desc='Мама (только голос, в кадре лишь рука в рукаве)',
                style='A warm caring mother calling from another room, soft and affectionate, clear and gentle. ' + NO_SING),
}

_KEY_ENV = ('GOOGLE_API_KEY', 'GOOGLE_API_KEY_BACKUP')


# ------------------------------------------------------------------ ключи (значения нигде не выводятся)
def _load_env_file():
    p = os.environ.get('GOOGLE_ENV_FILE')
    if not p or not os.path.exists(p):
        return
    for line in open(p, encoding='utf-8'):
        m = re.match(r'\s*(?:export\s+)?([A-Z0-9_]+)=(.*)$', line.strip())
        if m and m.group(1) in _KEY_ENV and not os.environ.get(m.group(1)):
            os.environ[m.group(1)] = m.group(2).strip().strip('"\'')


def _keys():
    _load_env_file()
    return [os.environ[k].strip() for k in _KEY_ENV if os.environ.get(k, '').strip()]


def log(msg):
    sys.stderr.write('[tts %s] %s\n' % (time.strftime('%H:%M:%S'), msg))
    sys.stderr.flush()


# ------------------------------------------------------------------ общая очередь
@contextlib.contextmanager
def _locked():
    os.makedirs(CACHE, exist_ok=True)
    fd = os.open(os.path.join(CACHE, '_lock'), os.O_CREAT | os.O_RDWR, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def _state_path():
    return os.path.join(CACHE, '_rate.json')


def _load_state():
    try:
        return json.load(open(_state_path()))
    except Exception:
        return {'pairs': {}, 'model_block': {}}


def _save_state(st):
    tmp = _state_path() + '.%d.tmp' % os.getpid()
    json.dump(st, open(tmp, 'w'))
    os.replace(tmp, _state_path())


def _pair_id(model, ki):
    return '%s|k%d' % (model, ki)


def _reserve(nkeys, exclude=()):
    """Под общей блокировкой выбрать пару (модель, ключ) со свободным слотом и записать метку времени.
    Возвращает (model, key_index, wait): wait > 0 - слотов нет, надо подождать столько секунд и повторить."""
    now = time.time()
    with _locked():
        st = _load_state()
        best_wait = 1e9
        first_model_wait = None
        for mi, m in enumerate(MODELS):
            if st['model_block'].get(m, 0) > now:
                continue
            waits = []
            for ki in range(nkeys):
                pid = _pair_id(m, ki)
                if pid in exclude:
                    continue
                ps = st['pairs'].setdefault(pid, {'ts': [], 'blocked': 0})
                ps['ts'] = [t for t in ps['ts'] if now - t < RATE_WINDOW]
                w = max(ps['blocked'] - now, 0.0)
                if len(ps['ts']) >= RATE_PER_MIN:
                    w = max(w, ps['ts'][0] + RATE_WINDOW - now)
                waits.append((w, ki))
            if not waits:
                continue
            w, ki = min(waits)
            if mi == 0:
                first_model_wait = w
            if w <= 0:
                st['pairs'][_pair_id(m, ki)]['ts'].append(now)
                _save_state(st)
                return m, ki, 0.0
            # лучшая модель скоро освободится - лучше подождать, чем смешивать тембры разных моделей
            if mi == 0 and w <= PREFER_WAIT:
                _save_state(st)
                return None, None, w
            best_wait = min(best_wait, w)
        _save_state(st)
        return None, None, (best_wait if best_wait < 1e9 else 30.0)


def _block(model, ki, seconds, whole_model=False):
    with _locked():
        st = _load_state()
        if whole_model:
            st['model_block'][model] = time.time() + seconds
        else:
            ps = st['pairs'].setdefault(_pair_id(model, ki), {'ts': [], 'blocked': 0})
            ps['blocked'] = time.time() + seconds
        _save_state(st)


# ------------------------------------------------------------------ HTTP
def _call(url, key, payload, timeout=150):
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST',
                                 headers={'Content-Type': 'application/json; charset=utf-8', 'x-goog-api-key': key})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode('utf-8'))
        except Exception:
            return e.code, {}
    except Exception as e:           # сеть/таймаут
        return 0, {'error': {'message': type(e).__name__}}


def _extract_audio(d, rate=SR):
    def mk(b64, mime):
        raw = base64.b64decode(b64)
        mime = (mime or 'audio/wav').lower()
        if 'l16' in mime or 'pcm' in mime:
            m = re.search(r'rate=(\d+)', mime)
            return np.frombuffer(raw, '<i2').astype(np.float32) / 32768.0, int(m.group(1)) if m else rate
        import io
        with wave.open(io.BytesIO(raw), 'rb') as w:
            n, sr, ch, sw = w.getnframes(), w.getframerate(), w.getnchannels(), w.getsampwidth()
            fr = w.readframes(n)
        x = np.frombuffer(fr, '<i2').astype(np.float32) / 32768.0 if sw == 2 else None
        if x is None:
            raise ValueError('WAV не 16 бит')
        return (x.reshape(-1, ch).mean(1) if ch > 1 else x), sr

    for st in reversed(d.get('steps') or d.get('outputs') or []):
        if st.get('type') == 'audio' and st.get('data'):
            return mk(st['data'], st.get('mime_type'))
        for c in reversed(st.get('content', []) or []):
            if c.get('type') == 'audio' and c.get('data'):
                return mk(c['data'], c.get('mime_type'))
    try:
        for p in d['candidates'][0]['content']['parts']:
            if p.get('inlineData', {}).get('data'):
                return mk(p['inlineData']['data'], p['inlineData'].get('mimeType', 'audio/L16;rate=24000'))
    except Exception:
        pass
    return None


def _request(model, key, voice, text, style):
    if '3.8' in model:       # Interactions API: интонация - в annotations.speech_metadata.style
        item = {'type': 'text', 'text': text}
        if style.strip():
            item['annotations'] = [{'type': 'speech_metadata', 'style': style.strip()}]
        return _call(API + '/interactions', key, {
            'model': model, 'input': [{'type': 'user_input', 'content': [item]}],
            'response_format': {'type': 'audio', 'mime_type': 'audio/wav', 'sample_rate': SR},
            'generation_config': {'speech_config': [{'voice': voice}]}})
    pr = ('Read aloud in this style (%s): %s' % (style.strip(), text)) if style.strip() else ('Read aloud verbatim: ' + text)
    return _call(API + '/models/%s:generateContent' % model, key, {
        'contents': [{'parts': [{'text': pr}]}],
        'generationConfig': {'responseModalities': ['AUDIO'],
                             'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': voice}}}}})


def _retry_seconds(d, default=25.0):
    msg = json.dumps(d, ensure_ascii=False)
    m = re.search(r'retry in ([\d.]+)\s*s', msg, re.I) or re.search(r'"retryDelay":\s*"([\d.]+)s"', msg)
    if m:
        return float(m.group(1)) + 1.0
    return default


def _daily(d):
    msg = json.dumps(d, ensure_ascii=False).lower()
    return 'perday' in msg or 'per day' in msg or 'daily' in msg


# ------------------------------------------------------------------ обработка звука
def _frames_db(x, win=0.01):
    k = int(SR * win)
    n = len(x) // k
    if n == 0:
        return np.array([-120.0])
    r = np.sqrt(np.mean(x[:n * k].reshape(n, k) ** 2, axis=1))
    return 20 * np.log10(r + 1e-9)


def trim_silence(x, keep=EDGE_KEEP, thr_db=-46.0):
    """Срезать тишину по краям, оставив keep секунд (80-120 мс) с каждой стороны."""
    db = _frames_db(x)
    loud = np.where(db > thr_db)[0]
    if len(loud) == 0:
        return x
    k = int(SR * 0.01)
    a = max(0, loud[0] * k - int(keep * SR))
    b = min(len(x), (loud[-1] + 1) * k + int(keep * SR))
    return x[a:b]


def normalize_loudness(x, target_db=TARGET_RMS_DB, peak_db=-1.5):
    """Только нормализация громкости: RMS речи (по активным кадрам) -> target_db, пик не выше peak_db. Без сжатия и ресэмплинга."""
    k = int(SR * 0.02)
    n = len(x) // k
    if n == 0:
        return x
    fr = x[:n * k].reshape(n, k)
    r = np.sqrt(np.mean(fr ** 2, axis=1))
    act = r > 10 ** (-45 / 20)
    if not act.any():
        return x
    rms = np.sqrt(np.mean(fr[act] ** 2))
    g = 10 ** (target_db / 20) / (rms + 1e-9)
    pk = np.max(np.abs(x)) * g
    lim = 10 ** (peak_db / 20)
    if pk > lim:
        g *= lim / pk
    return (x * g).astype(np.float32)


def write_wav(path, x):
    tmp = path + '.%d.tmp' % os.getpid()
    with wave.open(tmp, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    os.replace(tmp, path)


def read_wav(path):
    with wave.open(path, 'rb') as w:
        x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768.0
    return x


def duration(path):
    with wave.open(path, 'rb') as w:
        return w.getnframes() / float(w.getframerate())


def _finish(x, sr):
    if sr != SR:
        raise RuntimeError('модель вернула %d Гц вместо %d; ресэмплинг по правилам не делаем - повторите запрос' % (sr, SR))
    return normalize_loudness(trim_silence(x))


# ------------------------------------------------------------------ публичный API
def cache_key(character, text, style_extra=''):
    c = CAST[character]
    return hashlib.sha1(('\x1f'.join([text.strip(), c['voice'], c['style'], style_extra.strip(), 'v2'])).encode('utf-8')).hexdigest()[:20]


def cached_path(character, text, style_extra=''):
    return os.path.join(CACHE, '%s_%s.wav' % (character, cache_key(character, text, style_extra)))


def say(character, text, style_extra='', verbose=True):
    """Озвучить реплику персонажа, вернуть путь к WAV (24 кГц mono 16 бит; громкость нормализована, края подрезаны до ~100 мс)."""
    if character not in CAST:
        raise KeyError('нет персонажа %r; есть: %s' % (character, ', '.join(CAST)))
    text = text.strip()
    path = cached_path(character, text, style_extra)
    if os.path.exists(path):
        return path
    os.makedirs(CACHE, exist_ok=True)
    keys = _keys()
    if not keys:
        raise RuntimeError('нет ключа: задайте GOOGLE_API_KEY (или GOOGLE_ENV_FILE=путь к файлу с export GOOGLE_API_KEY=...)')
    c = CAST[character]
    style = c['style'] + ((' ' + style_extra.strip()) if style_extra.strip() else '')
    tried_bad = set()
    attempts = 0
    t_start = time.time()
    while attempts < MAX_ATTEMPTS:
        if os.path.exists(path):         # другой процесс мог озвучить ту же реплику
            return path
        model, ki, wait = _reserve(len(keys), exclude=tried_bad)
        if model is None:
            if verbose and wait > 2:
                log('очередь: жду слот %.0f с (%s: %s)' % (wait, character, text[:30]))
            time.sleep(min(wait, 20.0) + 0.2)
            if time.time() - t_start > 900:
                raise RuntimeError('TTS: слот не освободился за 15 минут (квота?). Используйте `batch --onevoice` или подождите.')
            continue
        attempts += 1
        st, d = _request(model, keys[ki], c['voice'], text, style)
        pid = _pair_id(model, ki)
        if st == 200:
            got = _extract_audio(d)
            if got is None:
                if verbose:
                    log('%s: в ответе нет аудио, повтор' % pid)
                time.sleep(1.5)
                continue
            x, sr = got
            x = _finish(x, sr)
            write_wav(path, x)
            json.dump({'character': character, 'text': text, 'model': model, 'voice': c['voice'], 'dur': round(len(x) / SR, 3)},
                      open(path[:-4] + '.json', 'w'), ensure_ascii=False)
            if verbose:
                log('ok %s (%s %s, k%d) %.2f c  «%s»' % (character, c['voice'], model, ki, len(x) / SR, text[:40]))
            return path
        err = (d.get('error') or {}).get('message', '') if isinstance(d, dict) else ''
        if st == 429:
            secs = _retry_seconds(d)
            if _daily(d) or secs > 300:
                secs = max(secs, 3600.0)
                _block(model, ki, secs)
                log('429 (дневная квота?) %s -> блок %.0f мин' % (pid, secs / 60))
            else:
                _block(model, ki, secs)
                log('429 %s -> пауза %.0f с, иду на следующую пару' % (pid, secs))
            continue
        if st in (401, 403):
            _block(model, ki, 3600.0)
            tried_bad.add(pid)
            log('%d %s: ключ k%d не принят/нет доступа -> пробую другую пару' % (st, pid, ki))
            continue
        if st == 400:
            _block(model, ki, 600.0, whole_model=True)
            log('400 %s: модель не подходит (%s) -> следующая' % (model, err[:80]))
            continue
        log('HTTP %s %s: %s -> повтор' % (st, pid, err[:80]))
        time.sleep(2.0 * attempts)
    raise RuntimeError('TTS не удался после %d попыток: %s «%s»' % (MAX_ATTEMPTS, character, text[:40]))


# ------------------------------------------------------------------ резервный режим: один голос - один запрос
def find_gaps(x, n_cut, min_gap=0.45, thr_db=-42.0):
    """Найти n_cut самых длинных пауз (центры), идущих в порядке времени. Порог тишины понижаем/повышаем, пока не наберётся n_cut."""
    k = int(SR * 0.01)
    for thr in (thr_db, thr_db + 4, thr_db + 8, thr_db - 6, thr_db + 12):
        db = _frames_db(x)
        sil = db < thr
        gaps, i = [], 0
        while i < len(sil):
            if sil[i]:
                j = i
                while j < len(sil) and sil[j]:
                    j += 1
                if (j - i) * 0.01 >= min_gap and i > 0 and j < len(sil):
                    gaps.append(((j - i) * 0.01, (i + j) / 2 * k))
                i = j
            else:
                i += 1
        if len(gaps) >= n_cut:
            top = sorted(sorted(gaps, reverse=True)[:n_cut], key=lambda g: g[1])
            return [int(g[1]) for g in top]
    return None


def say_onevoice(character, lines, style_extra='', pause_s=2.2):
    """Озвучить несколько реплик ОДНОГО персонажа ОДНИМ запросом и нарезать по паузам.
    lines: список текстов. Результат кладётся в обычный кэш (say() потом найдёт каждую реплику). Возвращает список путей."""
    paths = [cached_path(character, t, style_extra) for t in lines]
    todo = [i for i, p in enumerate(paths) if not os.path.exists(p)]
    if not todo:
        return paths
    texts = [lines[i].strip() for i in todo]
    # длинные паузы: абзацы + многоточия + инструкция про паузы
    body = '\n\n'.join(t + ' ...' for t in texts)
    extra = ('Read each paragraph as a separate line, and after every paragraph leave a clear silence of about %.0f seconds '
             'before the next one. ' % pause_s) + style_extra
    key = hashlib.sha1(('||'.join(texts) + character + extra).encode('utf-8')).hexdigest()[:16]
    raw_path = os.path.join(CACHE, '_onevoice_%s_%s.wav' % (character, key))
    if not os.path.exists(raw_path):
        keys = _keys()
        if not keys:
            raise RuntimeError('нет ключа GOOGLE_API_KEY')
        c = CAST[character]
        style = c['style'] + ' ' + extra
        attempts, tried = 0, set()
        while attempts < MAX_ATTEMPTS and not os.path.exists(raw_path):
            model, ki, wait = _reserve(len(keys), exclude=tried)
            if model is None:
                time.sleep(min(wait, 20.0) + 0.2)
                continue
            attempts += 1
            st, d = _request(model, keys[ki], c['voice'], body, style)
            if st == 200:
                got = _extract_audio(d)
                if got and got[1] == SR:
                    write_wav(raw_path, got[0])
                    log('onevoice ok %s: %d реплик одним запросом (%s)' % (character, len(texts), model))
                    break
                continue
            if st == 429:
                _block(model, ki, max(_retry_seconds(d), 3600.0 if _daily(d) else 0))
            elif st in (401, 403):
                _block(model, ki, 3600.0)
                tried.add(_pair_id(model, ki))
            elif st == 400:
                _block(model, ki, 600.0, whole_model=True)
            else:
                time.sleep(2.0 * attempts)
        if not os.path.exists(raw_path):
            raise RuntimeError('onevoice: не удалось получить аудио для %s' % character)
    x = read_wav(raw_path)
    cuts = find_gaps(x, len(texts) - 1) if len(texts) > 1 else []
    if cuts is None:
        # запасной вариант: делим пропорционально числу букв и притягиваем к ближайшим паузам
        tot = sum(len(t) for t in texts)
        est, acc = [], 0
        for t in texts[:-1]:
            acc += len(t)
            est.append(int(acc / tot * len(x)))
        cuts = est
        log('onevoice: пауз найдено меньше нужного - резка по пропорции (проверьте на слух)')
    edges = [0] + list(cuts) + [len(x)]
    for n, i in enumerate(todo):
        seg = _finish(x[edges[n]:edges[n + 1]], SR)
        write_wav(paths[i], seg)
        json.dump({'character': character, 'text': lines[i], 'model': 'onevoice', 'voice': CAST[character]['voice'], 'dur': round(len(seg) / SR, 3)},
                  open(paths[i][:-4] + '.json', 'w'), ensure_ascii=False)
    return paths


# ------------------------------------------------------------------ CLI
def batch(lines_path, out_dir=OUT_DEFAULT, onevoice=False):
    items = json.load(open(lines_path, encoding='utf-8'))
    if isinstance(items, dict):
        items = [dict(id=k, **v) for k, v in items.items()]
    os.makedirs(out_dir, exist_ok=True)
    manifest = {}
    n = len(items)
    if onevoice:
        by = {}
        for it in items:
            by.setdefault(it['char'], []).append(it)
        for ch, its in by.items():
            say_onevoice(ch, [i['text'] for i in its], its[0].get('style', ''))
    for k, it in enumerate(items):
        t0 = time.time()
        p = say(it['char'], it['text'], it.get('style', ''), verbose=False)
        dst = os.path.join(out_dir, '%s.wav' % it['id'])
        shutil.copyfile(p, dst)
        manifest[it['id']] = {'char': it['char'], 'wav': dst, 'dur': round(duration(dst), 3), 'text': it['text']}
        log('[%d/%d] %s %s %.2f c (%s)' % (k + 1, n, it['id'], it['char'], manifest[it['id']]['dur'], 'кэш' if time.time() - t0 < 0.5 else 'новая'))
    json.dump(manifest, open(os.path.join(out_dir, 'manifest.json'), 'w'), ensure_ascii=False, indent=1)
    log('готово: %d реплик -> %s' % (n, out_dir))
    return manifest


def status():
    st = _load_state()
    now = time.time()
    print('ключей в окружении: %d; модели: %s' % (len(_keys()), ', '.join(MODELS)))
    for pid, ps in sorted(st['pairs'].items()):
        recent = [t for t in ps['ts'] if now - t < RATE_WINDOW]
        print('  %-40s запросов за окно: %d/%d, блок ещё %.0f с' % (pid, len(recent), RATE_PER_MIN, max(0, ps.get('blocked', 0) - now)))
    for m, t in st['model_block'].items():
        if t > now:
            print('  модель %s заблокирована ещё на %.0f с' % (m, t - now))
    n = len([f for f in os.listdir(CACHE) if f.endswith('.wav') and not f.startswith('_')]) if os.path.isdir(CACHE) else 0
    print('в кэше реплик: %d (%s)' % (n, CACHE))


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    cmd = argv[0]
    if cmd == 'batch' and len(argv) >= 2:
        out = OUT_DEFAULT
        if '--out' in argv:
            out = argv[argv.index('--out') + 1]
        batch(argv[1], out, onevoice='--onevoice' in argv)
        return 0
    if cmd == 'say' and len(argv) >= 3:
        print(say(argv[1], argv[2], argv[3] if len(argv) > 3 else ''))
        return 0
    if cmd == 'status':
        status()
        return 0
    if cmd == 'cast':
        for k, v in CAST.items():
            print('%-9s %-10s %s' % (k, v['voice'], v['desc']))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
