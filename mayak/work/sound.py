# -*- coding: utf-8 -*-
"""Звук фильма: голос + море, ветер и звуки действия (только отфильтрованный шум, без тонов и музыки)."""
import json, wave, subprocess, math, re
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly
from motionkit import sfx
SR = 24000; TL = json.load(open('timeline.json')); TOT = TL['total']; N = int(TOT * SR); S = {s['id']: s for s in TL['sc']}
rng = np.random.default_rng(5)
# ---------- события (время — местное для сцены)
tr = sfx.Track(TOT)
def E(sc, name, *ts, g=1., L=None):
    for t in ts: tr.add(name, max(0, S[sc]['t0'] + t), g, length=L)
def W(sc, a, b, every, name='step', g=.35): tr.steps(S[sc]['t0'] + a, S[sc]['t0'] + b, every, name, g)
G = 'sand_step'      # шаги по траве
E('cape_gold', 'whoosh', 22.2, g=.35); E('cape_gold', 'rustle', 21.9, 22.4, g=.9)
W('home', .1, 6.8, .54, G, .3); E('home', 'thump', 7.55, g=.45); E('home', 'rustle', 1.5, 3.4, 5.6, g=.35); E('home', 'pat', 11.4, 14.4, g=.7); E('home', 'rustle', 11.55, 14.55, g=.8); W('home', 11.6, 12.6, .17, 'step_soft', .25); W('home', 14.6, 15.6, .17, 'step_soft', .25)
W('pier_trust', .1, 5.0, .55, 'step', .34); W('pier_trust', .3, 5.4, .5, 'step_soft', .25); E('pier_trust', 'thump', 6.2, g=.55); E('pier_trust', 'plop', 6.35, 6.9, g=.45); E('pier_trust', 'splash', 6.3, g=.25)
E('pier_promise', 'step', 2.3, 5.2, 6.0, 6.5, 7.0, 7.45, g=.4); E('pier_promise', 'whoosh', 7.2, 8.0, g=.6); W('pier_promise', 7.6, 8.6, .16, 'step_soft', .3); E('pier_promise', 'slide', 8.75, g=.7); E('pier_promise', 'rustle', 8.7, g=1.); E('pier_promise', 'scrape', 9.9, g=.6); E('pier_promise', 'splash', 18.3, g=.4); E('pier_promise', 'pour', 18.5, g=.35, L=2.6)
E('later', 'whoosh', 1.9, g=.4); E('later', 'rustle', 3.35, g=1.); E('later', 'thump', 3.4, g=.35); E('later', 'wind', 5.6, g=.7, L=3.2); E('later', 'knock', 9.45, 10.0, 10.55, 11.1, g=.35); E('later', 'thump', 13.55, g=.4); E('later', 'knock', 13.75, 13.9, 14.02, g=.4)
W('lamp_dusk', 4.2, 7.8, .42, 'step', .16); W('lamp_dusk', 8.2, 9.9, .62, 'step', .36); W('lamp_dusk', 13.9, 16.4, .58, 'step', .36)
E('want', 'scrape', 9.5, g=.5); W('want', 10.5, 12.3, .25, 'step', .42); E('want', 'whoosh', 10.55, g=.6); E('want', 'thump', 11.55, g=.3)
W('valley', -.4, 3.6, .31, G, .36); W('valley', -.2, 4.1, .16, 'step_soft', .16)
W('gag_basket', .2, 3.6, .8, G, .22); E('gag_basket', 'whoosh', 4.35, 5.3, g=.8); E('gag_basket', 'thump', 4.55, 5.5, g=.7); E('gag_basket', 'rustle', 4.55, 5.52, 5.9, 15.4, g=1.)
W('gag_bucket', 3.1, 4.75, .285, G, .42); E('gag_bucket', 'whoosh', 4.8, 5.7, g=.8); E('gag_bucket', 'knock', 6.15, 6.27, g=1.); E('gag_bucket', 'thump', 6.2, g=.95); W('gag_bucket', 16.0, 18.5, .43, G, .32); E('gag_bucket', 'crunch', 18.55, 20.2, g=1.); E('gag_bucket', 'rustle', 18.55, 18.8, 20.2, 20.45, g=1.4); W('gag_bucket', 20.7, 22.4, .43, G, .32); E('gag_bucket', 'knock', 22.45, g=.9); E('gag_bucket', 'thump', 22.95, g=.9)
E('gag_goat', 'rustle', 3.9, 4.5, 5.1, 5.7, 6.3, 6.9, g=1.); E('gag_goat', 'crunch', 4.2, 5.4, 6.6, g=.45); E('gag_goat', 'thump', 7.15, g=.35); W('gag_goat', 12.4, 15.6, .36, G, .34); E('gag_goat', 'crunch', *[17.25 + .24 * i for i in range(9)], g=.8); E('gag_goat', 'rustle', 17.3, 18.2, g=.7); E('gag_goat', 'whoosh', 19.45, g=.9); E('gag_goat', 'rustle', 19.5, 19.7, 20.0, g=1.5); E('gag_goat', 'thump', 22.35, g=1.); E('gag_goat', 'rustle', 22.4, g=1.)
E('jar', 'rustle', .3, g=.8); E('jar', 'scrape', 4.3, 4.8, g=.45); E('jar', 'rustle', 18.8, g=.7)
W('dark', 0, 1.3, .42, G, .3); E('dark', 'rustle', 7.45, g=.9); E('dark', 'wind', 8.6, g=.9, L=6.5)
E('boat_lost', 'wind', .4, g=.8, L=7.); E('boat_lost', 'wind', 7.5, g=1., L=7.); E('boat_lost', 'splash', 3.2, 6.8, 10.4, 13.1, g=.3); E('boat_lost', 'scrape', 5., 11.8, g=.25)
E('run', 'whoosh', .4, 1.7, g=.5); W('run', 1.7, 3.95, .265, G, .5); W('run', 3.95, 5.3, .265, 'knock', .38); W('run', 5.3, 5.95, .265, G, .5); W('run', 6.0, 7.6, .227, 'step', .5); W('run', 7.65, 8.3, .26, 'step', .5)
W('barrel', -.2, 2.3, .25, 'step', .5); W('barrel', 2.35, 3.5, .29, 'step', .5); W('barrel', 2.9, 4.5, .17, 'step_soft', .22)
E('release', 'scrape', 12.1, 12.45, g=.6); E('release', 'wind', 13.0, g=.8, L=7.5); E('release', 'rustle', 13.4, 14.2, g=.5)
E('ignite', 'pour', -.1, g=1.1, L=2.2); W('ignite', 2.45, 3.8, .227, 'step', .5); W('ignite', 3.85, 4.5, .26, 'step', .45); E('ignite', 'pour', 4.5, g=.9, L=1.3); E('ignite', 'whoosh', 8.05, g=.5); E('ignite', 'whoosh', 11.8, 12.1, g=1.); E('ignite', 'wind', 11.6, g=.7, L=4.); E('ignite', 'wind', 14.0, g=.8, L=8.)
E('boat_saved', 'whoosh', .7, g=.6); E('boat_saved', 'splash', 3.6, 5.2, 6.8, g=.4); E('boat_saved', 'pour', 4.2, g=.45, L=5.5); E('boat_saved', 'rustle', 4.0, 5.0, g=.9)
E('truth', 'thump', .2, g=.4); E('truth', 'step', .7, 1.55, g=.5); W('truth', 1.75, 2.95, .58, 'step', .4); W('truth', 17.0, 18.1, .3, 'step_soft', .22); E('truth', 'rustle', 21.75, g=.4)
E('hug', 'step', 2.75, 3.3, g=.42); E('hug', 'thump', 4.1, g=.3); E('hug', 'rustle', 4.2, 4.6, 12.5, g=.8); E('hug', 'pat', 7.0, 7.45, g=.35)
E('after', 'pour', .1, g=1., L=2.9); W('after', 5.3, 7.7, .36, G, .34); E('after', 'knock', 8.3, g=.8); E('after', 'thump', 8.32, g=.45)
E('moral', 'rustle', 12.6, g=.4); E('moral', 'wind', 15.0, g=.6, L=8.); E('moral', 'wind', 23.5, g=.6, L=9.)
ev = np.nan_to_num(tr.buf[:N]); ev = ev[:N] if len(ev) >= N else np.pad(ev, (0, N - len(ev)))
# ---------- фон: прибой, ветер, трава (стерео)
def nz(lo, hi, seed):
    x = np.random.default_rng(seed).standard_normal(N).astype(np.float32); b = np.cumsum(x) * 0; sos = butter(2, [lo, hi], 'band', fs=SR, output='sos'); y = sosfilt(sos, x); return (y / np.sqrt(np.mean(y ** 2))).astype(np.float32)
def smooth_rand(sec, seed, lo=0., hi=1.):
    k = int(TOT / sec) + 4; v = np.random.default_rng(seed).uniform(lo, hi, k); x = np.arange(N) / SR / sec; i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f); return (v[i] * (1 - f) + v[i + 1] * f).astype(np.float32)
def swell(seed):       # волны накатывают неравномерно, каждые 6–10 с
    r = np.random.default_rng(seed); o = np.zeros(N, np.float32); t = -4.
    while t < TOT:
        d = r.uniform(6, 10); a, b = max(0, int(t * SR)), min(N, int((t + d + 3) * SR)); q = (np.arange(a, b) / SR - t) / (d + 3); o[a:b] += (np.sin(np.pi * np.clip(q, 0, 1) ** .62) ** 2.2 * r.uniform(.6, 1)).astype(np.float32); t += d
    return o
def env(d):            # громкость слоя по сценам, плавно
    k = np.zeros(int(TOT * 50) + 1, np.float32); T = np.arange(len(k)) / 50; k[:] = d.get('title', 0)
    for s in TL['sc']:
        v = d.get(s['id'], d.get('*', 0)); 
        if not isinstance(v, (list, tuple)): v = [(0, v)]
        for a, g in v: k[T >= s['t0'] + a - .4] = g
    w = np.hanning(46); w /= w.sum(); k = np.convolve(np.pad(k, 23, 'edge'), w, 'same')[23:-23]; return np.interp(np.arange(N) / SR, T, k).astype(np.float32)
sea = dict(title=.8, cape_gold=.9, home=.38, pier_trust=.75, pier_promise=.75, later=.4, lamp_dusk=[(0, .7), (8.6, .2)], want=.2, dark=.65, boat_lost=1.15, run=[(0, .7), (2.0, .4), (6.0, .08), (7.7, .2)], barrel=.07, release=[(0, .4), (15, .9)], ignite=[(0, .06), (3.9, .2), (13.5, .95)], boat_saved=1.0, truth=.7, hug=.65, after=[(0, .2), (5.6, .38)], moral=.75, jar=.1, gag_basket=.1)
wnd = dict(title=.4, cape_gold=.45, home=.25, later=.3, valley=.45, gag_basket=.38, gag_bucket=.38, gag_goat=.38, jar=.38, dark=.5, boat_lost=.7, run=[(0, .5), (6., .1)], release=.35, ignite=[(0, .05), (13.5, .5)], boat_saved=.45, truth=.2, hug=.2, moral=.35, pier_trust=.2, pier_promise=.2)
ks, kw = env(sea), env(wnd); out = []
for c in (0, 1):
    w1, w2 = swell(21), swell(33 + c); low = nz(60, 380, 3 + c); mid = nz(350, 2600, 5 + c); hi = nz(2200, 8000, 7 + c)
    s = low * (.30 + .5 * w1) + mid * (.10 + .42 * w1 ** 1.4 + .16 * w2) + hi * (.02 + .16 * w1 ** 2.4); w = nz(150, 900, 13 + c) * smooth_rand(1.7, 15 + c, .1, 1) ** 1.5 * .5 + nz(2500, 7000, 17 + c) * smooth_rand(.9, 19 + c, 0, 1) ** 3 * .16
    out.append(s * ks * .042 + w * kw * .040)
fade = np.minimum(1, np.arange(N) / SR / 1.5) * np.clip((TOT - .2 - np.arange(N) / SR) / 2.2, 0, 1); amb = np.stack(out, 1) * fade[:, None].astype(np.float32); fx = amb + (ev * .34)[:, None]
def wsave(p, x, sr):
    x = np.clip(x, -1, 1); 
    with wave.open(p, 'wb') as w: w.setnchannels(x.shape[1] if x.ndim > 1 else 1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x * 32767).astype('<i2').tobytes())
wsave('sfx.wav', fx, SR); wsave('ev.wav', ev * .5, SR)
with wave.open('voice.wav') as w: assert w.getframerate() == SR and w.getnchannels() == 1; v = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
v = np.pad(v, (0, max(0, N - len(v))))[:N]; vr = np.sqrt(np.mean(v[np.abs(v) > .02] ** 2)); print('голос rms', vr, 'шум rms', np.sqrt(np.mean(fx ** 2)), 'пик событий', np.abs(ev * .34).max())
# голос главный: под речью фон чуть приглушается
e = np.convolve(np.abs(v[::240]), np.ones(40) / 40, 'same'); duck = 1 - .35 * np.clip(np.interp(np.arange(N) / 240, np.arange(len(e)), e) / .03, 0, 1); m = v[:, None] * (.13 / vr) + fx * duck[:, None]
wsave('premix.wav', resample_poly(m, 2, 1, axis=0) * .8, 48000)
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', 'premix.wav', '-af', 'loudnorm=I=-17:TP=-1.5:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr; j = json.loads(re.search(r'\{[^{}]*\}\s*$', r[:r.rindex('}') + 1]).group(0)); g = -17 - float(j['input_i']); print('громкость', j['input_i'], 'пик', j['input_tp'], 'усиление', g)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'premix.wav', '-af', f'volume={g:.2f}dB,alimiter=limit=0.84:attack=3:release=60:level=false', '-ar', '48000', 'mix.wav'], check=True)
print('тоны:', sfx.tonal_check('sfx.wav'), sfx.tonal_check('ev.wav'))
