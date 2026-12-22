# -*- coding: utf-8 -*-
"""Звук рилса: голос + естественные шумы (отфильтрованный шум, без тонов, без ритма и музыки) -> mix.wav"""
import json, wave, subprocess, re, math, numpy as np
from scipy.signal import butter, sosfilt, resample_poly
from motionkit import sfx
SR = 24000; TL = json.load(open('timeline.json')); TOT = TL['total']; N = round(TOT * SR); S0 = {s['id']: s['t0'] for s in TL['shots']}; P = {p['id']: p['a'] - S0[p['plan']] for p in TL['ph']}
buf = np.zeros(N + 2 * SR, np.float32); sd = [100]
def put(x, t, g): i = int(t * SR); i = max(i, 0); j = min(len(buf), i + len(x)); buf[i:j] += np.nan_to_num(x[:j - i]) * g
def E(sh, name, *ts, g=1.):
    for t in ts: sd[0] += 7; put(sfx.make(name, sd[0]), S0[sh] + t, g)
def band(n, lo, hi, seed): x = np.random.default_rng(seed).standard_normal(n); y = sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x); return (y / np.sqrt(np.mean(y ** 2))).astype(np.float32)
def flutter(n, rate, seed, depth=.8):
    """неровное дрожание (мурчание, храп): интервалы случайные, тона не возникает"""
    r = np.random.default_rng(seed); e = np.zeros(n, np.float32); t = 0.
    while t < n / SR: d = r.uniform(.72, 1.3) / rate; i, j = int(t * SR), min(n, int((t + d) * SR)); e[i:j] = np.clip(np.sin(np.pi * np.arange(j - i) / max(1, int(d * SR))), 0, 1) ** 1.4 * r.uniform(.6, 1); t += d
    return 1 - depth + depth * e
def snore(sh, t, d, g, seed): n = int(d * SR); u = np.arange(n) / n; put(band(n, 140, 900, seed) * flutter(n, 27, seed, .75) * np.sin(np.pi * u) ** 1.3 * .22, S0[sh] + t, g)
def purr(t0, t1, g, seed): n = int((t1 - t0) * SR); u = np.arange(n) / SR; br = .62 + .38 * np.sin(u * 2 * math.pi * .55); put(band(n, 90, 520, seed) * flutter(n, 23, seed, .85) * br * np.minimum(1, np.minimum(u / .35, (n / SR - u) / .35)) * .16, t0, g)
def stretch(sh, t, d, g, seed): n = int(d * SR); u = np.arange(n) / n; put(band(n, 700, 3800, seed) * flutter(n, 34, seed, .6) * (.15 + u ** 1.6) * np.minimum(1, (1 - u) / .03) * .14, S0[sh] + t, g)
# A — прыжок за носком
E('A', 'whoosh', .0, g=.9); E('A', 'whoosh', .16, g=.45); E('A', 'thump', .43, g=.85); E('A', 'pat', .45, g=.6); E('A', 'rustle', .05, .50, .95, g=.55); E('A', 'rustle', 1.18, 1.46, g=.5)
# B1 — на одной ноге
s = P['n1'] - .06; E('B1', 'whoosh', .0, g=.35); E('B1', 'whoosh', s, g=.7); [E('B1', 'step', s + .30 + .4 * k, g=(.5, .42, .5, .38)[k]) for k in range(4) if s + .3 + .4 * k < 2.3]; E('B1', 'rustle', s + .1, g=.4)
# B2 — ботинок и варежка
v = P['papa'] + .44; k = 0; t = .10
while t < v + .24: E('B2', 'step' if k % 2 == 0 else 'pat', t, g=.5 if k % 2 == 0 else .62); E('B2', 'rustle', t, g=.12 if k % 2 == 0 else .4); t += .3226; k += 1
E('B2', 'whoosh', v - .08, g=.6); E('B2', 'whoosh', v + .38, g=.4); E('B2', 'step_soft', v + .5, g=.5)
# B3 — с верёвки
a3, a4 = P['n34'] + .06, P['n34'] + .40
for a in (a3, a4): E('B3', 'pat', a + .09, g=.8); E('B3', 'whoosh', a + .06, g=.95); E('B3', 'knock', a + .13, g=.3)
E('B3', 'whoosh', a4 + .2, g=.3); E('B3', 'step', a4 + .62, g=.5); E('B3', 'rustle', .3, a4 + .3, g=.4)
# B4 — дедушка
sn = P['ded'] + .62; snore('B4', .0, .62, .9, 5); stretch('B4', .12, sn - .12, 1., 6); E('B4', 'pat', sn, g=1.); E('B4', 'whoosh', sn - .02, g=.9); E('B4', 'thump', sn + .12, g=.35); snore('B4', sn + .28, .40, .7, 9)
# C — спор
E('C', 'whoosh', P['ty1'] - .10, P['ty2'] - .10, g=.55); E('C', 'rustle', P['ty1'], P['ty2'], g=.35)
# D — засада
E('D', 'rustle', .05, .55, P['zas'] + .30, P['zas'] + .66, g=.45); E('D', 'slide', P['zas'] + .28, P['zas'] + .62, g=.3); h = P['hvat']; E('D', 'whoosh', h - .14, g=1.); E('D', 'rustle', h - .1, h + .1, g=1.); E('D', 'thump', h + .32, g=.5)
# E — попалась
E('E', 'pat', .02, g=.45); E('E', 'whoosh', P['vor'] - .06, g=.5); E('E', 'rustle', .10, g=.4)
# F — шкаф
p0 = P['pyat']; E('F', 'door', .04, g=.4); E('F', 'scrape', .12, .42, g=.35); [E('F', 'plop', p0 - .03 + d, g=g_) for d, g_ in zip((.0, .17, .31, .47, .62), (.6, .5, .62, .5, .6))]; E('F', 'rustle', p0 + .1, p0 + .5, P['kazh'] + .5, g=.35)
# G — мурчание
E('G', 'rustle', .02, .7, g=.4); purr(S0['G'] + .25, S0['G2'] + 1.9, 1., 12); m = P['mama']; E('G', 'rustle', m + .1, m + .55, g=.25)
E('G2', 'rustle', .45, 1.05, 1.25, g=.4); E('G2', 'plop', P['uzn'] + .06, g=.55); E('G2', 'rustle', P['uzn'] + .02, g=.4)
# H — улики
E('H', 'pat', .12, .30, .50, g=.75); E('H', 'rustle', .02, .2, .4, g=.3); E('H', 'scrape', .30, .52, g=.22)
# Z — снова носок
z = TOT - S0['Z']; E('Z', 'rustle', .1, .6, g=.4); t = z - 1.05
while t < z - .42: E('Z', 'step', t, g=.42); t += .192
E('Z', 'step', z - .42, g=.5); E('Z', 'rustle', z - .34, g=.5); E('Z', 'whoosh', z - .20, g=.8)
ev = buf[:N] + np.pad(buf[N:N + SR], (0, N - SR)) * 1.0      # хвосты звуков перетекают в начало: ролик зациклен
# ровный воздух комнаты; на дворе чуть ветра, ночью тише. Начало и конец одинаковы
amb = band(N, 90, 700, 40) * .010 + band(N, 700, 4200, 41) * .0028; T = np.arange(N) / SR; w = np.clip((T - S0['B3']) / .1, 0, 1) * np.clip((S0['B4'] - T) / .1, 0, 1); amb += band(N, 180, 1100, 42) * .020 * w * (.6 + .4 * np.sin(T * 3.1)); x = int(.25 * SR); f = np.linspace(0, 1, x); amb[-x:] = amb[-x:] * (1 - f) + np.roll(amb, x)[:x] * f * 0 + amb[-x:] * f
fx = ev * .30 + amb
def wsave(p, x, sr): x = np.clip(x, -1, 1); w = wave.open(p, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x * 32767).astype('<i2').tobytes()); w.close()
wsave('sfx.wav', fx, SR); wsave('ev.wav', ev * .5, SR)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'voice.wav', '-af', 'highpass=f=70,acompressor=threshold=-22dB:ratio=2.4:attack=6:release=110:makeup=1.6,equalizer=f=3200:t=q:w=1:g=1.5', '-ar', str(SR), 'voice2.wav'], check=True)
r = wave.open('voice2.wav'); v = np.frombuffer(r.readframes(r.getnframes()), '<i2').astype(np.float32) / 32768; v = np.pad(v, (0, max(0, N - len(v))))[:N]; vr = np.sqrt(np.mean(v[np.abs(v) > .02] ** 2))
e = np.convolve(np.abs(v[::240]), np.ones(24) / 24, 'same'); duck = 1 - .30 * np.clip(np.interp(np.arange(N) / 240, np.arange(len(e)), e) / .03, 0, 1); mx = v * (.14 / vr) + fx * duck; print('голос', vr, 'шумы rms', np.sqrt(np.mean(fx ** 2)), 'пик событий', np.abs(ev * .3).max())
wsave('premix.wav', resample_poly(mx, 2, 1) * .8, 48000)
def lufs(p): r = subprocess.run(['ffmpeg', '-hide_banner', '-i', p, '-af', 'loudnorm=I=-16:TP=-1.5:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr; return json.loads(r[r.rindex('{'):r.rindex('}') + 1])
G = -15.5 - float(lufs('premix.wav')['input_i'])
for _ in range(3): # постоянное усиление + лимитер, без «качания»
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'premix.wav', '-af', f'volume={G:.2f}dB,aresample=192000,alimiter=limit=0.80:attack=3:release=50:level=false,aresample=48000', '-ar', '48000', '-ac', '2', 'mix.wav'], check=True); j = lufs('mix.wav'); G += -15.5 - float(j['input_i'])
print('итог LUFS', j['input_i'], 'пик', j['input_tp'], 'LRA', j['input_lra']); print('тоны:', sfx.tonal_check('sfx.wav'), sfx.tonal_check('ev.wav'))
