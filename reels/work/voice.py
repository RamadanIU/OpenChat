# -*- coding: utf-8 -*-
"""Склейка голоса: фразы из одного дубля, плотные паузы, темп чуть бодрее -> voice.wav + timeline.json"""
import json, subprocess, wave, os, numpy as np, vstat
TK = 'tts/full_ru-ru-concierge-1_0.wav'; TEMPO = 1.15; TM = dict(hook=1.08, mama=1.04, pyat=1.08, uzn=1.12, ty1=1.1, ty2=1.1, opyat=1.05, hvat=1.08); GK = .84; SR = 24000
# id, начало, конец в дубле, пауза ПЕРЕД фразой (с), план
P = [('hook', 0.00, 1.56, .05, 'A'), ('count', 2.00, 2.68, .52, 'B1'), ('n1', 3.12, 3.70, .13, 'B1'), ('bos', 3.94, 5.02, .05, 'B1'),
     ('n2', 5.67, 6.20, .20, 'B2'), ('papa', 6.69, 7.88, .07, 'B2'), ('n34', 8.43, 9.20, .24, 'B3'), ('ver', 9.47, 10.40, .08, 'B3'),
     ('n5', 10.70, 11.38, .26, 'B4'), ('ded', 11.67, 12.72, .22, 'B4'), ('ty1', 13.27, 13.72, .34, 'C'), ('ty2', 14.09, 14.70, .12, 'C'),
     ('vech', 14.95, 15.80, .30, 'D'), ('zas', 15.92, 16.60, .06, 'D'), ('hvat', 17.04, 17.52, .26, 'D'), ('murka', 18.00, 18.58, .24, 'E'), ('vor', 19.00, 19.63, .13, 'E'),
     ('shk', 20.13, 20.76, .34, 'F'), ('pyat', 21.31, 22.16, .30, 'F'), ('kazh', 22.33, 23.68, .08, 'F'), ('nev', 24.00, 25.08, .30, 'G'), ('mama', 25.23, 26.20, .16, 'G'),
     ('nesp', 26.44, 28.16, .28, 'G2'), ('uzn', 28.45, 29.46, .08, 'G2'), ('hvost', 30.34, 32.09, .26, 'H'), ('podp', 32.42, 33.10, .16, 'Z'), ('oy', 33.48, 33.74, .22, 'Z'), ('opyat', 34.10, 34.47, .16, 'Z')]
x, sr = vstat.rd(TK); assert sr == SR
out = []; t = 0.; TL = []; ref = None
for i, (k, a, b, gap, pl) in enumerate(P):
    s = x[int(a * sr):int(b * sr)].copy(); f = int(.012 * sr); s[:f] *= np.linspace(0, 1, f); s[-f:] *= np.linspace(1, 0, f)
    with wave.open('p.tmp.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((s * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'p.tmp.wav', '-af', f'rubberband=tempo={TM.get(k, TEMPO)}:formant=preserved:pitchq=quality', '-ar', str(sr), 'q.tmp.wav'], check=True); s, _ = vstat.rd('q.tmp.wav')
    v = s[np.abs(s) > .01]; r = np.sqrt(np.mean(v ** 2)); ref = ref or .115; g = (ref / r) ** .72; s = s * g
    t += gap * GK; TL.append(dict(id=k, a=round(t, 3), b=round(t + len(s) / sr, 3), plan=pl, gain=round(float(g), 2))); out.append((t, s)); t += len(s) / sr
TOT = round((t + .12) * 30) / 30; N = int(TOT * sr); y = np.zeros(N, np.float32)
for t0, s in out: i = int(t0 * sr); e = min(N, i + len(s)); y[i:e] += s[:e - i]
y *= .8 / np.abs(y).max()
with wave.open('voice.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((y * 32767).astype('<i2').tobytes())
# планы: склейка за 0.10 с до первой фразы плана
sh = []; 
for p in TL:
    if not sh or sh[-1]['id'] != p['plan']: sh.append(dict(id=p['plan'], t0=0. if not sh else round((p['a'] - .10) * 30) / 30))
env = [float(np.sqrt(np.mean(y[int(i * sr / 30):int((i + 1) * sr / 30)] ** 2))) for i in range(round(TOT * 30))]
json.dump(dict(total=TOT, ph=TL, shots=sh, env=env), open('timeline.json', 'w'), ensure_ascii=False, indent=0)
[os.remove(f) for f in ('p.tmp.wav', 'q.tmp.wav')]
print('итого', TOT); [print(s) for s in sh]; print([(p['id'], p['a'], p['b'], p['gain']) for p in TL])
