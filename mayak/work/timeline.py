# -*- coding: utf-8 -*-
"""Тайминг: подрезка тишины, фразы по реальным паузам (динамическое программирование) -> timeline.json, voice.wav"""
import json, wave, re, numpy as np
SR = 24000; LEAD, TAIL = .55, 1.0; TITLE = 7.0; FPS = 30
EXTRA = {0: (.8, 1.4), 7: (1.6, 5.0), 10: (.5, 1.8), 12: (.8, 1.4), 13: (.8, 1.6), 16: (.8, 4.0), 17: (.5, 4.2), 18: (.8, 2.8), 20: (1.0, 2.2), 22: (.8, 6.5)}
sc = json.load(open('work/scenes.json'))
def load(i):
    w = wave.open('work/tts_fast/s%02d.wav' % i); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
    if w.getnchannels() > 1: x = x.reshape(-1, w.getnchannels()).mean(1)
    assert sr == SR, sr; return x
def env(x, hop=240): n = len(x) // hop; return np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1))
def split(t):
    p = re.split(r'(?<=[.!?…])\s+', t); o = []
    for q in p:
        if o and len(re.sub(r'\W', '', o[-1])) < 3: o[-1] += ' ' + q
        else: o.append(q)
    return o
T = 0.0; T = TITLE; out = []; tot = []
buf = [np.zeros(int(TITLE * SR), np.float32)]
for s in sc:
    x = load(s['i']); e = env(x); th = max(.006, e.max() * .035); on = np.where(e > th)[0]; a, b = max(0, on[0] - 6), min(len(e), on[-1] + 14); x = x[a * 240:b * 240]; e = env(x)
    ld, tl = EXTRA.get(s['i'], (LEAD, TAIL)); dur = len(x) / SR
    # паузы
    q = e < th; sil = []; i = 0
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]: j += 1
            if j - i >= 9 and i > 5 and j < len(q) - 5: sil.append((i / 100, j / 100))
            i = j
        else: i += 1
    ph = split(s['text']); wgt = np.array([len(re.sub(r'\W', '', p)) + 3 for p in ph], float); cum = np.cumsum(wgt) / wgt.sum()
    speech = dur; exp = cum[:-1] * dur; n, m = len(ph) - 1, len(sil)
    cuts = []
    if n and m >= n:
        sp = dur - sum(q2 - q1 for q1, q2 in sil); el = wgt / wgt.sum() * sp            # ожидаемая чистая речь каждой фразы
        A = [0.] + [z[1] for z in sil]; Z = [z[0] for z in sil] + [dur]
        pre = np.concatenate([[0], np.cumsum([z2 - z1 for z1, z2 in zip(A, Z)])])   # речь до паузы j
        INF = 1e9; D = np.full((n + 2, m + 2), INF); D[0, 0] = 0; Bk = {}
        for i in range(1, n + 2):
            rng_ = [m + 1] if i == n + 1 else range(i, m + 1)
            for j in rng_:
                for k in range(i - 1, j):
                    if D[i - 1, k] >= INF: continue
                    seg = pre[j] - pre[k]; c = D[i - 1, k] + (seg - el[i - 1]) ** 2 / (el[i - 1] * .35 + .12) - (1.5 * min(sil[j - 1][1] - sil[j - 1][0], .9) if j <= m else 0)
                    if c < D[i, j]: D[i, j] = c; Bk[i, j] = k
        i, j = n + 1, m + 1
        while i > 1: j = Bk[i, j]; cuts.append(sil[j - 1]); i -= 1
        cuts = cuts[::-1]
    elif n: cuts = [(c, c) for c in exp]
    st = [0.] + [c[1] for c in cuts]; en = [c[0] for c in cuts] + [dur]
    D_ = round((ld + dur + tl) * FPS) / FPS
    out.append(dict(i=s['i'], id=s['id'], t0=round(T, 4), dur=D_, v0=ld, v1=round(ld + dur, 3), ph=[dict(a=round(ld + p, 2), b=round(ld + r, 2), s=q) for p, r, q in zip(st, en, ph)]))
    g = np.zeros(int(round(D_ * SR)), np.float32); k = int(ld * SR); x = x.copy(); f = int(.02 * SR); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f); g[k:k + len(x)] = x; buf.append(g); T += D_
END = 5.0; buf.append(np.zeros(int(END * SR), np.float32))
json.dump(dict(title=TITLE, end=END, total=T + END, sc=out), open('work/timeline.json', 'w'), ensure_ascii=False, indent=1)
v = np.concatenate(buf); w = wave.open('work/voice.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(v, -1, 1) * 32767).astype('<i2').tobytes()); w.close()
print('total', T + END, len(v) / SR)
for s in out: print(s['i'], s['id'], s['dur'], '|', ' '.join('%.1f-%.1f[%s]' % (p['a'], p['b'], p['s'][:14]) for p in s['ph']))
