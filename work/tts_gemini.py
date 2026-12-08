#!/usr/bin/env python3
# Озвучка 5 кусками (лимит на число запросов). Ключ только из окружения, не печатается.
import os, sys, json, time, base64, wave, re, urllib.request, urllib.error
API = 'https://generativelanguage.googleapis.com/v1beta'
KEY = os.environ.get('GOOGLE_API_KEY', '').strip()
MODELS = ['gemini-3.8-flash-tts', 'gemini-3.8-flash-lite-tts', 'gemini-3.1-flash-tts-preview', 'gemini-2.5-flash-preview-tts']

def _call(url, payload=None, timeout=600):
    data = None if payload is None else json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST' if data else 'GET',
        headers={'Content-Type': 'application/json; charset=utf-8', 'x-goog-api-key': KEY})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: return r.status, json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read().decode('utf-8'))
        except Exception: return e.code, {}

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

def synth(text, voice, style='', model=None, out='out.wav', rate=24000, retries=3):
    chain = ([model] + [m for m in MODELS if m != model]) if model else MODELS
    last = None
    for m in chain:
        for k in range(retries):
            if '3.8' in m:
                item = {'type': 'text', 'text': text}
                if style.strip(): item['annotations'] = [{'type': 'speech_metadata', 'style': style.strip()}]
                st, d = _call(API + '/interactions', {'model': m, 'input': [{'type': 'user_input', 'content': [item]}],
                    'response_format': {'type': 'audio', 'mime_type': 'audio/wav', 'sample_rate': rate},
                    'generation_config': {'speech_config': [{'voice': voice}]}})
            else:
                pr = ('Read aloud in this style (%s): %s' % (style.strip(), text)) if style.strip() else ('Read aloud verbatim: ' + text)
                st, d = _call(API + '/models/%s:generateContent' % m, {'contents': [{'parts': [{'text': pr}]}],
                    'generationConfig': {'responseModalities': ['AUDIO'], 'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': voice}}}}})
            if st == 200:
                raw, mime = _audio(d)
                if raw:
                    if 'pcm' in mime.lower() or 'l16' in mime.lower():
                        mm = re.search(r'rate=(\d+)', mime); pcm_to_wav(raw, out, int(mm.group(1)) if mm else rate)
                    else: open(out, 'wb').write(raw)
                    print('model', m, file=sys.stderr); return out
                last = 'нет аудио (%s): %s' % (m, json.dumps(d)[:300]); break
            last = 'HTTP %s %s %s' % (st, m, (d.get('error', {}) or {}).get('message', '')[:200])
            print(last, file=sys.stderr, flush=True)
            if st in (401, 403): raise SystemExit('Ключ отклонён: ' + last)
            if st in (400, 404): break
            time.sleep(15 * (k + 1))
    raise SystemExit('TTS не удался: ' + str(last))

def chunks(scenes, n=5):
    tot = sum(len(s['text']) for s in scenes); groups = [[] for _ in range(n)]; acc = 0
    for s in scenes:
        g = min(n - 1, int((acc + len(s['text']) / 2) / tot * n)); groups[g].append(s['i']); acc += len(s['text'])
    return groups

if __name__ == '__main__':
    if not KEY: raise SystemExit('нет GOOGLE_API_KEY')
    scenes = json.load(open('work/scenes.json')); style = open('work/narrator_style.txt').read()
    voice = open('work/voice.txt').read().strip()
    os.makedirs('work/tts', exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == 'test':
        synth('Жил-был в селе Ак-Чишма добрый и сильный Рамадан. — Динар, пора на сухур! — Минуточку, босс почти побеждён.', voice, style, os.environ.get('TTS_MODEL'), 'work/tts/test.wav'); print('ok test'); sys.exit()
    G = chunks(scenes); json.dump(G, open('work/chunks.json', 'w'))
    for ci, ids in enumerate(G):
        out = 'work/tts/chunk%d.wav' % ci
        if os.path.exists(out): continue
        text = '\n\n'.join(scenes[i]['text'] for i in ids)
        synth(text, voice, style, os.environ.get('TTS_MODEL'), out)
        print('ok chunk', ci, ids, len(text), flush=True)
        time.sleep(5)
