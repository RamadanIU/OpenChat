# -*- coding: utf-8 -*-
"""Звук трейлера: голос + живые шумы (ветер, шаги, шорох, вода, бумага). Без музыки, без тонов, без ритма."""
import json, wave, subprocess, math, re, sys
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly
import sfx, keys
from tl import plane
plane.setkeys(keys.K); SR = 24000; TOT = 24.0; N = int(TOT * SR)
def rd(p):
    with wave.open(p) as w: x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; return x.reshape(-1, w.getnchannels()).mean(1), w.getframerate()
def wr(p, x, sr):
    x = np.atleast_2d(x.T).T; d = (np.clip(x, -1, 1) * 32767).round().astype('<i2')
    with wave.open(p, 'wb') as w: w.setnchannels(x.shape[1]); w.setsampwidth(2); w.setframerate(sr); w.writeframes(d.tobytes())
B = np.zeros((N + SR, 2), np.float32)
def A(name, t, g=1., pan=0., L=None, sd=0):
    """звук в момент t; pan −1 слева … +1 справа"""
    if t < 0: return
    s = np.nan_to_num(sfx.make(name, int(t * 1000) % 9973 + sd, L)) * g; i = int(t * SR); j = min(len(B), i + len(s)); a = (pan * .7 + 1) * math.pi / 4; B[i:j, 0] += s[:j - i] * math.cos(a) * 1.3; B[i:j, 1] += s[:j - i] * math.sin(a) * 1.3
def ST(t0, t1, ev, name, g, pan=0., jit=.035):      # шаги: живые, неровные
    r = np.random.default_rng(int(t0 * 100)); t = t0
    while t < t1: A(name, t + r.uniform(-jit, jit), g * r.uniform(.7, 1.1), pan + r.uniform(-.08, .08)); t += ev
def fly(t, g=.5): A('whoosh', t - .25, g, np.clip((plane.pos(t)[0] / plane.pos(t)[2] * plane.FPX) / 960, -1, 1))
# --- 1 тушь: мальчик бежит за самолётиком
ST(.05, 1.22, .222, 'sand_step', .50, .15); A('rustle', .0, .7, .3); fly(.35, .9); fly(1.05, .6); A('whoosh', 1.18, .9, .1); A('rustle', 1.28, .7, .2); fly(1.85, .8)
# --- акварель заливает
fly(2.25, 1.); A('pour', 2.05, .75, .1, .85); A('splash', 2.08, .32, .1); fly(2.6, .6)
# --- 2 акварель: бабушка, внук, сестрёнка
ST(2.75, 3.75, .44, 'step', .30, .05); ST(2.75, 3.72, .215, 'step_soft', .42, -.45); A('rustle', 3.80, 1.0, -.15); A('thump', 3.86, .16, -.15); ST(3.45, 4.2, .19, 'step_soft', .40, .55); A('rustle', 4.22, .9, .3); A('pat', 4.52, .55, .35); A('rustle', 4.60, .5, .35); ST(4.1, 5.55, .47, 'step', .26, 0.); fly(4.75, .4)
for i in range(4): A('drip_soft', 4.05 + .11 * i + .03 * (i % 2), .30, -.6 + .2 * i)
# --- лист отгибается
A('rustle', 5.58, 1.3, .5); A('scrape', 5.62, .75, .2); fly(5.85, 1.1); A('rustle', 5.86, 1.1, -.3)
# --- 3 пластилин: пирожок и утка
A('crunch', 6.24, .55, -.2); A('crunch', 6.33, .40, -.15)
for i, t in enumerate((6.62, 6.70, 6.80, 6.87, 6.98, 7.05, 7.15)): A('pat', t + .10, .42, -.35 + i * .11)
A('plop', 7.00, .95, .05); A('rustle', 7.08, .8, .05); A('whoosh', 7.12, .3, 0); A('plop', 7.60, 1.1, .05); A('pat', 7.63, .4, .05); A('rustle', 7.86, .9, .05); A('rustle', 8.0, .8, .05); A('thump', 8.08, .25, .05)
# --- самолётик разрезает картинку
A('scrape', 8.02, 1.0, -.3); fly(8.24, 1.1); A('rustle', 8.26, 1.2, .2); A('slide', 8.30, .8, 0)
# --- 4 бумага: «Это я!»
A('rustle', 8.58, .7, -.5); A('knock', 8.62, .22, -.5); A('rustle', 9.42, .6, -.5); ST(9.68, 10.15, .16, 'step_soft', .50, -.3); A('rustle', 9.8, .4, -.2); A('whoosh', 10.32, .55, -.4); A('pat', 10.55, .5, -.4); A('rustle', 10.95, .9, 0); A('whoosh', 10.86, .4, .5); A('thump', 11.08, .42, .5); A('knock', 11.12, .55, .55); A('knock', 11.21, .28, .58)
# --- пяльцы
fly(11.45, .9); A('slide', 11.18, .85, .2); A('rustle', 11.25, .9, .1); A('knock', 11.74, .3, 0)
# --- 5 вышивка: полили — выросло дерево
A('pour', 11.60, .55, .1, 1.05); A('crunch', 11.75, .55, .6); A('crunch', 12.34, .45, .6); A('rustle', 12.35, 1.0, .3); A('rustle', 12.75, 1.1, .4); A('rustle', 13.15, 1.0, .3); A('rustle', 13.6, .7, .5)
for t, p in ((12.98, .1), (13.17, .5), (13.31, .2), (13.52, .4), (13.63, .0), (13.80, .55), (13.95, .3)): A('pat', t, .40, p)
fly(13.4, .4); ST(13.0, 14.8, .45, 'sand_step', .16, .25, .06); fly(14.6, .5)
# --- вышивка распускается
fly(15.2, 1.1); A('scrape', 14.96, .9, .5); A('rustle', 15.02, 1.4, .3); A('scrape', 15.22, .7, -.2); A('rustle', 15.30, 1.3, -.3)
# --- 6 мел: дома тепло
for t, p, g in ((15.36, -.2, .55), (15.62, .2, .5), (15.80, .3, .45), (16.0, .1, .5)): A('scrape', t, g, p)
A('pat', 16.32, .5, -.4); A('pat', 16.47, .35, -.4); A('pat', 16.70, .4, -.4); A('rustle', 16.35, .5, -.4); A('scrape', 16.95, .35, 0); A('scrape', 17.25, .3, .2); A('pat', 17.10, .3, -.4); A('rustle', 16.9, .4, .3)
# --- ветер сдувает мел
A('wind', 17.72, 1.5, 0, 1.5); fly(18.2, 1.2); A('rustle', 17.95, .8, -.4); A('rustle', 18.2, .8, .3)
# --- 7 рассвет: все выбегают, самолётик раскрывается в приглашение
for i, p in enumerate((-.8, -.5, -.2, .15, .5, .75)): t = 18.56 + .11 * i + (.02 if i % 2 else 0); A('rustle', t, .55, p); A('pat', t + .16, .45, p)
fly(18.8, .7); fly(19.05, .8); A('rustle', 19.14, 1.5, 0); A('whoosh', 19.18, .7, 0); A('rustle', 19.42, 1.4, 0); A('pat', 19.68, .7, 0); A('thump', 19.68, .18, 0)
for i, t in enumerate((20.0, 20.45, 20.95, 21.55, 22.2, 22.65, 23.05, 23.5)): A('sand_step', t, .17, (-.6, .5, -.2, .7, 0, -.5, .3, -.1)[i]); A('rustle', t + .1, .28, (.4, -.5, .6, -.2, .5, .1, -.6, .4)[i])
A('whoosh', 21.12, .5, 0); A('pat', 21.36, .8, 0); A('rustle', 21.38, .5, 0); A('wind', 22.2, .55, .2, 1.8)
ev = np.nan_to_num(B[:N])
# --- фон каждого мира
def nz(lo, hi, seed): x = np.random.default_rng(seed).standard_normal(N).astype(np.float32); y = sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x); return (y / np.sqrt(np.mean(y ** 2))).astype(np.float32)
def sr_(sec, seed): k = int(TOT / sec) + 4; v = np.random.default_rng(seed).uniform(.45, 1, k); x = np.arange(N) / SR / sec; i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f); return (v[i] * (1 - f) + v[i + 1] * f).astype(np.float32)
def env(P): T = np.arange(int(TOT * 50) + 1) / 50; k = np.zeros(len(T), np.float32); [k.__setitem__(T >= a, g) for a, g in P]; w = np.hanning(21); w /= w.sum(); return np.interp(np.arange(N) / SR, T, np.convolve(np.pad(k, 10, 'edge'), w, 'same')[10:-10]).astype(np.float32)
air = env([(0, 1.), (2.2, .75), (5.8, .7), (8.2, .22), (11.4, .65), (15.1, .35), (17.8, 1.1), (19.2, .95), (23.2, .8)]); leaf = env([(0, .8), (2.2, .55), (5.8, .4), (8.2, 0), (11.4, .5), (15.1, 0), (17.9, .7), (23.2, .6)]); bed = np.stack([.010 * nz(110, 900, 3 + c) * air * sr_(1.3, 7 + c) + .0042 * nz(2200, 7500, 9 + c) * leaf * sr_(.6, 11 + c) for c in (0, 1)], 1)
fx = ev * .36 + bed
# --- голос
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'voice.wav', '-af', 'highpass=f=70,equalizer=f=220:t=q:w=1:g=-1.2,equalizer=f=3400:t=q:w=1:g=1.6,acompressor=threshold=-20dB:ratio=2:attack=8:release=140:makeup=1.6', '-ar', '48000', '-ac', '1', 'voice_eq.wav'], check=True)
v, _ = rd('voice_eq.wav'); M = int(TOT * 48000); v = np.pad(v, (0, max(0, M - len(v))))[:M]
# шумы чуть отступают под словами
e = np.sqrt(np.convolve(v ** 2, np.ones(4800) / 4800, 'same')); duck = 1 - .42 * np.clip(e / .05, 0, 1); duck = np.convolve(duck, np.ones(7200) / 7200, 'same')
fx48 = np.stack([resample_poly(fx[:, c], 2, 1)[:M] for c in (0, 1)], 1); fx48 = np.nan_to_num(fx48) * duck[:, None]; wr('sfx_only.wav', fx48 / max(1e-6, np.abs(fx48).max()) * .6, 48000)
f = np.ones(M); a = int(.03 * 48000); f[:a] = np.linspace(0, 1, a); b = int(.45 * 48000); f[-b:] = np.cos(np.linspace(0, 1, b) * math.pi / 2) ** 1.2
mix = (v[:, None] + fx48) * f[:, None]; wr('mix_raw.wav', mix / max(1., np.abs(mix).max() * 1.02), 48000)
def lufs(p): o = subprocess.run(['ffmpeg', '-hide_banner', '-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', o)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', o)[-1])
g = 0.; i0, p0 = lufs('mix_raw.wav'); g = -16.4 - i0
for _ in range(3):                         # постоянное усиление + прозрачный лимитер
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'mix_raw.wav', '-af', f'volume={g:.2f}dB,aresample=192000,alimiter=limit=0.80:attack=4:release=60:level=disabled,aresample=48000', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s16le', 'mix.wav'], check=True); i1, p1 = lufs('mix.wav')
    if abs(i1 + 16.4) < .15: break
    g += -16.4 - i1
rv = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
sp = e > .02; print('голос дБ', round(rv(v[sp]), 1), ' шумы под голосом', round(rv(fx48[sp]), 1), ' шумы в паузах', round(rv(fx48[~sp]), 1)); print('LUFS', i1, 'пик', p1, 'усиление', round(g, 2)); print('тоны в шумах:', sfx.tonal_check('sfx_only.wav'))
