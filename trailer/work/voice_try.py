# -*- coding: utf-8 -*-
"""Пробы голоса: python3 voice_try.py"""
import tts_gemini as g, sys, os, wave, numpy as np
TEXT = ('Что сегодня посмотрит ваш ребёнок? Пусть это будет мультфильм, где бабушке помогают донести сумки, последним пирожком делятся, '
        'а про разбитую чашку честно говорят: «Это я!» У нас много добрых, поучительных мультфильмов для детей мусульман. '
        'Без харама, и родителям спокойно. А ещё больше полезного для детей — в нашем Телеграме. Заходите, мы вас ждём!')
ST = {
'warm': "Warm, lively male narrator of a children's cartoon channel trailer, in Russian. Confident, smiling, friendly, storybook warmth with real energy. Brisk trailer pace, clear diction, no dragging. The first line is an intriguing, direct question to parents. The quoted words are said by a small brave boy: light, honest and quick, after a tiny pause. The line about parents is calm, reassuring, sincere. The last line is a wide, open-hearted invitation. Short pauses at commas, a clean breath at periods. Spoken prose only: never sing, hum or chant.",
'trailer': "Lively, warm Russian male voice-over for a children's cartoon channel trailer. A big smile in the voice, sparkling eyes, storybook charm, generous energy that keeps building. Pace: brisk and flowing, about 2.6 words per second, very short pauses. Expressive intonation with a wide pitch range, never flat. Opening question is bright and intriguing. The quoted words are blurted out by a small brave boy, light and quick. The line for parents is warm and reassuring. The final line is a wide-open, joyful welcome. Natural speech only, never singing or chanting.",
'cozy': "Kind father telling something delightful to other parents, in Russian. Soft low warm timbre with a smile, playful sparkle, natural conversational rhythm, moderately fast. The quoted words are a small honest boy. Final line is a heartfelt welcome. Spoken prose only, never sing-song."}
if __name__ == '__main__':
    for v, s, *n in [('ru-ru-concierge-1', 'trailer'), ('ru-ru-concierge-1', 'cozy'), ('ru-ru-concierge-1', 'trailer', 2), ('ru-ru-concierge-1', 'trailer', 3), ('puck', 'trailer'), ('algieba', 'trailer')]:
        o = f'tts/v2_{v}_{s}{n[0] if n else 1}.wav'
        if not os.path.exists(o):
            try: g.synth(TEXT, v, ST[s], 'gemini-3.8-flash-tts', o)
            except SystemExit as e: print(v, e); continue
        w = wave.open(o); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float) / 32768; sr = w.getframerate()
        e = np.sqrt(np.convolve(x**2, np.ones(int(.02 * sr)) / int(.02 * sr), 'same'))[::int(.01 * sr)]; on = e > .012; idx = np.where(on)[0]; a, b = idx[0] / 100, idx[-1] / 100
        gaps = []; k = idx[0]
        for i in idx[1:]:
            if i - k > 16: gaps.append((float(round(k / 100, 2)), float(round((i - k) / 100, 2))))
            k = i
        print(o, 'dur %.2f speech %.2f-%.2f peak %.2f' % (len(x) / sr, a, b, abs(x).max()), gaps)
