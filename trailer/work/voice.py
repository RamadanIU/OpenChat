# -*- coding: utf-8 -*-
"""Монтаж дубля диктора: паузы подогнаны под трейлер, речь не тронута. -> voice.wav, timeline.json"""
import wave, json, numpy as np
SR = 24000; LEAD = .22; TOTAL = 24.0
SRC = 'tts/try_ru-ru-concierge-1_cozy.wav'
# (середина паузы в дубле, было, стало)
GAPS = [(1.81, .58, .42), (5.86, .36, .28), (7.72, .42, .78), (9.97, .51, .42), (10.93, .74, .52), (15.06, .54, .40), (16.18, .46, .34), (16.98, .28, .22), (18.21, .99, .52), (21.67, .46, .38)]
WORDS = '''Что 0.0 0.2|сегодня 0.2 0.62|посмотрит 0.62 1.18|ваш 1.18 1.32|ребёнок? 1.32 1.84|Пусть 2.32 2.64|это 2.64 2.82|будет 2.82 3.0|мультфильм, 3.0 3.68|где 3.7 3.84|бабушке 3.84 4.34|помогают 4.34 4.88|донести 4.88 5.22|сумки, 5.22 5.82|последним 6.12 6.62|пирожком 6.62 7.18|делятся, 7.18 7.66|а 8.16 8.24|про 8.24 8.36|разбитую 8.36 8.86|чашку 8.86 9.24|честно 9.38 9.6|говорят: 9.6 9.9|«Это 10.42 10.66|я!» 10.66 10.88|У 11.58 11.74|нас 11.74 11.88|много 11.88 12.3|добрых, 12.3 12.92|поучительных 13.1 13.6|мультфильмов 13.6 14.14|для 14.14 14.32|детей 14.32 14.58|мусульман. 14.58 15.08|Без 15.54 15.76|харама, 15.76 16.16|а 16.62 16.7|значит, 16.7 16.98|родителям 17.26 17.72|спокойно. 17.72 18.26|А 19.14 19.26|ещё 19.26 19.44|в 19.44 19.54|нашем 19.54 19.66|Телеграме 19.66 20.3|— 20.3 20.3|полезное 20.4 21.02|для 21.02 21.16|ваших 21.16 21.44|детей. 21.44 21.64|Заходите, 22.14 22.6|мы 22.82 22.9|вас 22.9 23.06|ждём! 23.06 23.32'''
if __name__ == '__main__':
    w = wave.open(SRC); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; assert w.getframerate() == SR
    seg = []; a = 0.; cuts = []                 # (начало куска в дубле, конец, сдвиг)
    for g, L, new in GAPS: m0 = g + min(L, new) / 2; m1 = g + L - min(L, new) / 2; seg.append((a, m0, new - L)); a = m1
    seg.append((a, len(x) / SR, 0)); out = [np.zeros(int(LEAD * SR), np.float32)]; T = LEAD; mp = []
    f = int(.008 * SR); r = np.linspace(0, 1, f, dtype=np.float32)
    for i, (s, e, d) in enumerate(seg):
        q = x[int(s * SR):int(e * SR)].copy()
        if i: q[:f] *= r
        if i < len(seg) - 1: q[-f:] *= r[::-1]
        mp.append((s, e, T - s)); out.append(q); T += len(q) / SR
        if d > 0: n = int(d * SR); out.append(np.zeros(n, np.float32)); T += n / SR
    y = np.concatenate(out); n = int(TOTAL * SR); print('голос до', len(y) / SR); y = np.pad(y, (0, max(0, n - len(y))))[:n]
    with wave.open('voice.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())
    def m(t): k = next((q for q in mp if t <= q[1] + 1e-3), mp[-1]); return round(max(t, k[0]) + k[2], 3)
    W = []
    for q in WORDS.split('|'): s, a, b = q.rsplit(' ', 2); W.append(dict(s=s, a=m(float(a)), b=m(float(b))))
    json.dump(dict(total=TOTAL, words=W), open('timeline.json', 'w'), ensure_ascii=False, indent=1); print(' '.join(f"{q['s']}[{q['a']:.2f}]" for q in W))
