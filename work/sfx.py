# Только естественные немузыкальные звуки из шума (без тонов, мелодий и ритма). Однополюсные фильтры: без резонансов.
import sys, json, math, wave, numpy as np
sys.path.insert(0, '.')
import film
SR = 24000; rng = np.random.default_rng(5)
def lp(x, fc):
    a = math.exp(-2 * math.pi * fc / SR); y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s = (1 - a) * x[i] + a * s; y[i] = s
    return y
def hp(x, fc): return x - lp(x, fc)
def env(n, att, dec):
    t = np.arange(n) / SR; e = np.minimum(1, t / max(att, 1e-4)) * np.exp(-np.maximum(0, t - att) / dec); return e
def norm(x): m = np.abs(x).max(); return x / m if m > 0 else x
def thud(dur=0.35):
    n = int(SR * dur); x = lp(lp(rng.standard_normal(n), 180), 220); return norm(x * env(n, 0.004, 0.08))
def plop(dur=0.7):
    return norm(thud(dur) * 1.0 + 0.5 * np.pad(rustle(0.6), (0, int(SR * dur) - int(SR * 0.6))))
def tap(dur=0.08):
    n = int(SR * dur); x = hp(lp(rng.standard_normal(n), 3500), 700); return norm(x * env(n, 0.001, 0.012))
def step(dur=0.12):
    n = int(SR * dur); x = lp(rng.standard_normal(n), 900); return norm(x * env(n, 0.003, 0.03))
def rustle(dur=0.6):
    n = int(SR * dur); x = hp(lp(rng.standard_normal(n), 6000), 1500)
    g = np.repeat(rng.random(n // 240 + 1), 240)[:n]; g = lp(g, 40)
    w = np.sin(np.linspace(0, math.pi, n)); return norm(x * g * w)
def whoosh(dur=0.6):
    n = int(SR * dur); x = rng.standard_normal(n); out = np.empty(n); s = 0.0
    for i in range(n):
        fc = 300 + 2200 * math.sin(math.pi * i / n); a = math.exp(-2 * math.pi * fc / SR); s = (1 - a) * x[i] + a * s; out[i] = s
    return norm(out * np.sin(np.linspace(0, math.pi, n)) ** 2)
GEN = dict(thud=thud, plop=plop, tap=tap, step=step, rustle=rustle, whoosh=whoosh)
TL = film.TL; L = film.LOC
ev = []   # (абсолютное время, тип, громкость)
def A(i, t, kind, g=0.3): ev.append((TL['scenes'][i]['t_start'] + t, kind, g))
# переходы-ставни: тихий шорох створок
for e in [TL['title']] + TL['scenes'][:-1]:
    k = e.get('i', -1)
    if e.get('t_trans0') is not None and (k < 0 or film.TRANS.get(k, 'shutter') == 'shutter') and k >= 0:
        ev.append((e['t_trans0'] + 0.1, 'whoosh', 0.10))
ev.append((0.05, 'whoosh', 0.12))
A(3, L[3].g, 'thud', 0.35); A(3, L[3].g + 0.15, 'rustle', 0.15)
for k in range(10): A(12, 0.6 + k * 0.38 + 0.15, 'tap', 0.12)
A(13, L[13].at('дважды'), 'whoosh', 0.08); A(13, L[13].g, 'rustle', 0.25)
A(14, L[14].at('список'), 'rustle', 0.2); A(14, L[14].g, 'thud', 0.25)
A(17, L[17].at('под кроватью'), 'rustle', 0.15); A(17, L[17].at('в шкафу'), 'whoosh', 0.1); A(17, L[17].at('в чайнике'), 'tap', 0.18); A(17, L[17].g - 0.45, 'whoosh', 0.14)
A(18, L[18].g, 'rustle', 0.22); A(18, L[18].at('Наконец дверь'), 'whoosh', 0.1)
t = L[18].at('Наконец дверь') + 0.7
while t < L[18].D - 0.2: A(18, t, 'step', 0.12); t += 0.33
A(19, L[19].at('потянул') + 0.2, 'tap', 0.15); A(19, L[19].at('калитка открылась'), 'whoosh', 0.1)
t = L[19].s(3)
while t < L[19].D - 0.3: A(19, t, 'tap', 0.08); t += 0.27
A(20, L[20].at('Через минуту'), 'rustle', 0.12); A(20, L[20].at('стянула'), 'whoosh', 0.1)
A(21, L[21].at('потрясла'), 'rustle', 0.15); A(21, L[21].g - 0.5, 'whoosh', 0.12); A(21, L[21].g, 'thud', 0.3)
for q in range(8): A(21, L[21].at('С этой каской') + q * 0.45, 'tap', 0.08)
t = L[22].at('побежал')
while t < L[22].D - 0.2: A(22, t, 'step', 0.13); t += 0.24
A(22, L[22].g, 'whoosh', 0.1)
t = max(0.3, L[23].g - 2.9)
while t < L[23].g - 0.55: A(23, t, 'step', 0.12); t += 0.27
A(23, L[23].g - 0.55, 'tap', 0.2); A(23, L[23].g, 'plop', 0.42)
A(23, L[23].at('приставил') + 0.5, 'thud', 0.15)
for q in range(4): A(23, L[23].at('стал снимать') + (q + 1) * (L[23].at('Оставался') - L[23].at('стал снимать')) / 4, 'tap', 0.1)
A(27, L[27].at('вынимая сено'), 'rustle', 0.18)
lt = L[34].at('засов'); t = lt - 1
while t < L[34].at('верёвочку') + 0.5: A(34, t, 'tap', 0.12); t += 0.63
A(34, L[34].g, 'tap', 0.15)
N = int(TL['total'] * SR) + SR; out = np.zeros(N)
for tt, kind, g in ev:
    s = GEN[kind]() * g; i = int(tt * SR); out[i:i + len(s)] += s[:max(0, N - i)]
w = wave.open('sfx.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(out, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
print('events', len(ev))
