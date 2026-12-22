#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, json, time, base64, wave, re, urllib.request, urllib.error
API = 'https://generativelanguage.googleapis.com/v1beta'
KEY = os.environ.get('GOOGLE_API_KEY', '').strip()
MODELS = ['gemini-3.8-flash-tts', 'gemini-3.8-flash-lite-tts', 'gemini-3.1-flash-tts-preview', 'gemini-2.5-flash-preview-tts', 'gemini-2.5-pro-preview-tts']

def _call(url, payload=None, timeout=180):
    data = None if payload is None else json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST' if data else 'GET',
        headers={'Content-Type': 'application/json; charset=utf-8', 'x-goog-api-key': KEY})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: return r.status, json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read().decode('utf-8'))
        except Exception: return e.code, {}

def list_voices():
    st, d = _call(API + '/voices?page_size=1000'); return d.get('voices', []) if st == 200 else []

def pick_male_voice(voices, prefer=('warm', 'deep', 'calm', 'smooth', 'gentle', 'storytell', 'narrat', 'soft', 'friendly')):
    males = [v for v in voices if str(v.get('gender', '')).lower() == 'male']
    if not males: return None
    def score(v):
        hay = ' '.join(str(v.get(k, '')) for k in ('description', 'persona', 'accent')).lower()
        s = sum(2 for w in prefer if w in hay) + (3 if str(v.get('language_code', '')).lower().startswith('ru') else 0) + (1 if v.get('type') == 'prebuilt' else 0)
        return -s
    b = sorted(males, key=score)[0]; return b.get('display_name') or b.get('id')

def pcm_to_wav(pcm, path, rate=24000):
    with wave.open(path, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)

def _audio(d):
    for st in reversed(d.get('steps') or d.get('outputs') or []):
        if st.get('type') == 'audio' and st.get('data'): return base64.b64decode(st['data']), st.get('mime_type', 'audio/wav')
        for c in reversed(st.get('content', []) or []):
            if c.get('type') == 'audio' and c.get('data'): return base64.b64decode(c['data']), c.get('mime_type', 'audio/wav')
    try:
        for p in d['candidates'][0]['content']['parts']:
            if p.get('inlineData', {}).get('data'): return base64.b64decode(p['inlineData']['data']), p['inlineData'].get('mimeType', 'audio/L16;rate=24000')
    except Exception: pass
    return None, None

def synth(text, voice, style='', model=None, out='out.wav', rate=24000, retries=4):
    chain = ([model] + [m for m in MODELS if m != model]) if model else MODELS
    last = None
    for m in chain:
        for k in range(retries):
            if '3.8' in m:   # Interactions API: интонация идёт в speech_metadata.style
                item = {'type': 'text', 'text': text}
                if style.strip(): item['annotations'] = [{'type': 'speech_metadata', 'style': style.strip()}]
                st, d = _call(API + '/interactions', {'model': m, 'input': [{'type': 'user_input', 'content': [item]}],
                    'response_format': {'type': 'audio', 'mime_type': 'audio/wav', 'sample_rate': rate},
                    'generation_config': {'speech_config': [{'voice': voice}]}})
            else:            # generateContent для 3.1 / 2.5: стиль уходит в промпт
                pr = ('Read aloud in this style (%s): %s' % (style.strip(), text)) if style.strip() else ('Read aloud verbatim: ' + text)
                st, d = _call(API + '/models/%s:generateContent' % m, {'contents': [{'parts': [{'text': pr}]}],
                    'generationConfig': {'responseModalities': ['AUDIO'], 'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': voice}}}}})
            if st == 200:
                raw, mime = _audio(d)
                if raw:
                    if 'pcm' in mime.lower() or 'l16' in mime.lower():
                        mm = re.search(r'rate=(\d+)', mime); pcm_to_wav(raw, out, int(mm.group(1)) if mm else rate)
                    else: open(out, 'wb').write(raw)
                    return out
                last = 'нет аудио (%s)' % m; break
            last = 'HTTP %s %s' % (st, (d.get('error', {}) or {}).get('message', '')[:160])
            if st in (401, 403): raise SystemExit('Ключ отклонён: ' + last)
            if st == 400: break          # эта модель не подходит, берём следующую
            time.sleep(2 * (k + 1))      # 429 / 5xx: пауза и повтор
    raise SystemExit('TTS не удался: ' + str(last))

if __name__ == '__main__':
    if not KEY: raise SystemExit('нет GOOGLE_API_KEY')
    scenes = json.load(open('work/scenes.json')); style = open('work/narrator_style.txt').read()
    voice = open('work/voice.txt').read().strip() if os.path.exists('work/voice.txt') else pick_male_voice(list_voices()) or 'Algieba'
    open('work/voice.txt', 'w').write(voice)
    os.makedirs('work/tts', exist_ok=True)
    for p in scenes:
        out = 'work/tts/s%02d.wav' % p['i']
        if os.path.exists(out): continue         # докачка после сбоя
        synth(p['text'], voice, style + ('\n' + p['style'] if p.get('style') else ''), os.environ.get('TTS_MODEL') or None, out)
        print('ok', p['i'], flush=True)
