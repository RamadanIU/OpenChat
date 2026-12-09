# -*- coding: utf-8 -*-
"""check_audio_no_music.py - проверка, что в дорожке НЕТ музыки: устойчивых тонов, аккордов, гудения.

Запуск:   python3 shorts/common/check_audio_no_music.py video.mp4|track.wav [--verbose]     (код возврата 0 = чисто, 1 = найден тон)
Из кода:  from shorts.common import check_audio_no_music as cam;  res = cam.analyze(path);  res['ok']

Как работает: STFT (окно 85 мс), для каждого кадра берутся узкие спектральные пики (на >=18 дБ выше медианы соседних
бинов и не слабее -38 дБ от максимума кадра). Пик, который держится на одной частоте (+-1 бин ~ +-12 Гц) непрерывно
>= 0.8 с, - устойчивый тон (нота, гудение, синус, «звон»): это FAIL. Речь так не держится (высота голоса плывёт),
шум тоже (у шума нет узких стабильных пиков). Короткие тоны (мяу 0.3-0.6 с) разрешены. Дополнительно считаются
последовательность коротких нот (>= 60% любого 4-секундного окна занято тональными событиями >= 0.4 с) = мелодия = FAIL.
"""
import os
import subprocess
import sys

import numpy as np

SR = 24000
NFFT = 2048
HOP = 512
MIN_RUN_S = 0.8          # устойчивый тон
MELODY_EVENT_S = 0.4
MELODY_COUNT = 6
PEAK_DB = 18.0
FLOOR_DB = 38.0


def load_audio(path):
    """mono float32 24 кГц из любого файла (через ffmpeg)."""
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vn', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                       capture_output=True)
    if p.returncode != 0 or not p.stdout:
        raise RuntimeError('не удалось прочитать аудио из %s: %s' % (path, p.stderr.decode('utf-8', 'ignore')[:200]))
    return np.frombuffer(p.stdout, np.float32)


def _runs(mask_col, min_len):
    """Длинные подряд идущие True: [(start, length)]."""
    out, n, i = [], len(mask_col), 0
    while i < n:
        if mask_col[i]:
            j = i
            while j < n and mask_col[j]:
                j += 1
            if j - i >= min_len:
                out.append((i, j - i))
            i = j
        else:
            i += 1
    return out


def analyze(path_or_array, verbose=False):
    x = load_audio(path_or_array) if isinstance(path_or_array, str) else np.asarray(path_or_array, np.float32)
    res = {'ok': True, 'duration': len(x) / SR, 'sustained_tones': [], 'tonal_events': 0, 'melody_like': False, 'reasons': []}
    if len(x) < NFFT * 2:
        return res
    win = np.hanning(NFFT).astype(np.float32)
    nfr = 1 + (len(x) - NFFT) // HOP
    idx = np.arange(NFFT)[None, :] + HOP * np.arange(nfr)[:, None]
    S = np.abs(np.fft.rfft(x[idx] * win, axis=1)) + 1e-9
    db = 20 * np.log10(S)
    f = np.fft.rfftfreq(NFFT, 1.0 / SR)
    k0, k1 = int(80 / (SR / NFFT)), int(6000 / (SR / NFFT))
    rms = np.sqrt(np.mean(x[idx] ** 2, axis=1))
    active = 20 * np.log10(rms + 1e-9) > -55
    peak = np.zeros_like(db, dtype=bool)
    # медиана соседей (+-14 бинов без +-2 вокруг) через скользящее окно
    from numpy.lib.stride_tricks import sliding_window_view
    pad = 14
    dbp = np.pad(db, ((0, 0), (pad, pad)), mode='edge')
    win_v = sliding_window_view(dbp, 2 * pad + 1, axis=1)          # (nfr, nbins, 29)
    mask = np.ones(2 * pad + 1, bool)
    mask[pad - 2:pad + 3] = False
    med = np.median(win_v[:, :, mask], axis=2)
    fmax = db[:, k0:k1].max(axis=1, keepdims=True)
    loc = (db[:, 1:-1] >= db[:, :-2]) & (db[:, 1:-1] >= db[:, 2:])
    loc = np.pad(loc, ((0, 0), (1, 1)))
    peak = loc & (db - med >= PEAK_DB) & (db >= fmax - FLOOR_DB) & active[:, None]
    peak[:, :k0] = False
    peak[:, k1:] = False
    Q = peak.copy()
    Q[:, 1:] |= peak[:, :-1]
    Q[:, :-1] |= peak[:, 1:]
    min_run = int(MIN_RUN_S * SR / HOP)
    ev_len = int(MELODY_EVENT_S * SR / HOP)
    sustained, events = [], []
    for k in range(k0, k1):
        for s, ln in _runs(Q[:, k], ev_len):
            # событие считается, если пики реально есть (а не только соседи)
            if peak[s:s + ln, max(0, k - 1):k + 2].any(axis=1).mean() < 0.85:
                continue
            fr = f[k]
            events.append((s * HOP / SR, ln * HOP / SR, fr))
            if ln >= min_run:
                sustained.append({'t': round(s * HOP / SR, 2), 'dur': round(ln * HOP / SR, 2), 'hz': round(float(fr), 1)})
    # слить соседние бины одного тона
    merged = []
    for e in sorted(sustained, key=lambda d: (d['t'], d['hz'])):
        if merged and abs(merged[-1]['t'] - e['t']) < 0.3 and abs(merged[-1]['hz'] - e['hz']) < 40:
            merged[-1]['dur'] = max(merged[-1]['dur'], e['dur'])
            continue
        merged.append(e)
    res['sustained_tones'] = merged
    # покрытие кадров тональными событиями (ноты/мелодия: окно 4 с, >= 60% кадров занято нотами >= 0.4 с)
    cov = np.zeros(nfr, bool)
    for t, d, fr in events:
        cov[int(t * SR / HOP):int((t + d) * SR / HOP) + 1] = True
    wlen = int(4.0 * SR / HOP)
    best = 0.0
    for st in range(0, max(1, nfr - wlen + 1), max(1, int(1.0 * SR / HOP))):
        best = max(best, float(cov[st:st + wlen].mean()))
    res['tonal_events'] = len({int(t / 0.5) for t, d, fr in events})
    res['max_tonal_coverage'] = round(best, 2)
    if merged:
        res['ok'] = False
        res['reasons'].append('устойчивый тон >= %.1f с: %s' % (MIN_RUN_S, merged[:4]))
    if best >= 0.6 and res['tonal_events'] >= 4:
        res['melody_like'] = True
        res['ok'] = False
        res['reasons'].append('тональные события занимают %d%% окна 4 с (похоже на мелодию)' % int(best * 100))
    if verbose:
        print('events', len(events), 'by_time', len(by_time))
    return res


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 2
    verbose = '--verbose' in argv
    ok_all = True
    for p in [a for a in argv if not a.startswith('--')]:
        r = analyze(p, verbose)
        print('%s: %s  (%.1f с; тональных событий: %d)' % (os.path.basename(p), 'ЧИСТО, музыки нет' if r['ok'] else 'НАЙДЕН ТОН/МЕЛОДИЯ', r['duration'], r['tonal_events']))
        for why in r['reasons']:
            print('   -', why)
        ok_all &= r['ok']
    return 0 if ok_all else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
