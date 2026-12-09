import json, re, subprocess, wave, numpy as np
scenes = json.load(open('scenes.json')); G = json.load(open('chunks.json'))
def read(p):
    w = wave.open(p); sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16); return a, sr
def silences(p, d=0.2):
    o = subprocess.run(['ffmpeg','-hide_banner','-i',p,'-af','silencedetect=noise=-38dB:d=%s'%d,'-f','null','-'],capture_output=True,text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', o)]; en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', o)]
    return list(zip(st, en))
def letters(s): return len(re.findall(r'[А-Яа-яЁёA-Za-z0-9]', s))
def split_sents(t):
    parts = re.split(r'(?<=[.!?…»])\s+(?=[—«А-ЯЁ])|\n+', t)
    return [p.strip() for p in parts if p.strip()]
out = {}
for ci, ids in enumerate(G):
    path = 'tts/chunk%d.wav' % ci; a, sr = read(path); T = len(a)/sr
    sil = silences(path); 
    sp0 = sil[0][1] if sil and sil[0][0] < 0.05 else 0.0
    sp1 = sil[-1][0] if sil and sil[-1][1] > T-0.05 else T
    inner = [(s,e) for s,e in sil if s > sp0+0.05 and e < sp1-0.05]
    # предложения с весами: буквы + пауза
    units = []  # (scene, sent, weight_before_end, is_scene_end)
    for k, i in enumerate(ids):
        ss = split_sents(scenes[i]['text'])
        for j, s in enumerate(ss): units.append((i, s, letters(s), j == len(ss)-1))
    L = np.array([u[2] for u in units], float)
    nb = len(units) - 1
    S = np.array([s for s,e in inner]); E = np.array([e for s,e in inner]); durs = E - S; M = len(inner)
    rate = L.sum() / ((sp1 - sp0) - 0.6*nb)
    for it in range(4):
        INF = 1e18
        def segc(k, t0, t1):
            exp = L[k]/rate; sd = 0.12*exp + 0.35
            return ((t1 - t0) - exp)**2 / sd**2
        def bonus(k, j):
            return -(3.0 if units[k][3] else 1.0) * min(durs[j], 1.3) * 2.0
        D = np.full((nb, M), INF); B = np.full((nb, M), -1)
        for j in range(M): D[0][j] = segc(0, sp0, S[j]) + bonus(0, j)
        for k in range(1, nb):
            for j in range(k, M):
                prev = D[k-1][:j]
                cand = prev + np.array([segc(k, E[jj], S[j]) for jj in range(j)])
                jj = int(np.argmin(cand)); D[k][j] = cand[jj] + bonus(k, j); B[k][j] = jj
        tot = D[nb-1] + np.array([segc(nb, E[j], sp1) for j in range(M)])
        j = int(np.argmin(tot)); match = [0]*nb
        for k in range(nb-1, -1, -1): match[k] = j; j = B[k][j]
        st_ = [sp0] + [E[m] for m in match]; en_ = [S[m] for m in match] + [sp1]
        durk = np.array(en_) - np.array(st_)
        rate = L.sum() / durk.sum()
    mids = (S + E) / 2
    ASRB = ([S[m] for m in match], [E[m] for m in match])
    rr = L / np.maximum(durk, .1)
    dev = np.abs(durk - L/rate)
    try:
        asr = {x['id']: x for x in json.load(open('asr/chunk%d.json' % ci))['sents']}
        ids_u = []
        cnt = {}
        for u in units:
            cnt[u[0]] = cnt.get(u[0], -1) + 1; ids_u.append('%d.%d' % (u[0], cnt[u[0]]))
        bt_s = []; bt_e = []; prev_t = sp0
        for k in range(nb):
            a_, b_ = asr.get(ids_u[k]), asr.get(ids_u[k+1])
            if a_ and b_: tgt = (float(a_['end']) + float(b_['start'])) / 2
            else: tgt = (S[match[k]] + E[match[k]]) / 2
            win = 2.0 if units[k][3] else 0.8
            cands = [j for j in range(M) if abs(mids[j] - tgt) < win and S[j] > prev_t + 0.3]
            if cands:
                j = min(cands, key=lambda j: abs(mids[j] - tgt) - 0.3 * min(durs[j], 1.2)); match[k] = j
                bs, be = S[j], E[j]
            else:
                match[k] = -1; bs = be = max(tgt, prev_t + 0.3)
            bt_s.append(bs); bt_e.append(be); prev_t = be
        st_ = [sp0] + bt_e; en_ = bt_s + [sp1]
        durk = np.array(en_) - np.array(st_); dev = np.abs(durk - L/rate)
        print('   min sentence dur %.2f' % durk.min())
        ASRB = (bt_s, bt_e)
    except FileNotFoundError: pass
    print('chunk', ci, 'units', len(units), 'sil', len(inner), 'rate %.1f  mean dev %.2f max %.2f' % (rate, dev.mean(), dev.max())); [print('   !', round(durk[k],1), round(L[k]/rate,1), units[k][1][:50]) for k in range(len(units)) if dev[k] > 1.2]
    # границы сцен
    bt_s, bt_e = ASRB
    cuts = [0.0]
    for k in range(nb):
        if units[k][3]: cuts.append((bt_s[k] + bt_e[k]) / 2)
    cuts.append(T)
    st_abs = [sp0] + list(bt_e); en_abs = list(bt_s) + [sp1]
    for n, i in enumerate(ids):
        c0, c1 = cuts[n], cuts[n+1]
        seg = a[int(c0*sr):int(c1*sr)]
        # обрезка тишины по краям (порог -38 dB)
        thr = 32768*10**(-38/20); fr = int(0.01*sr)
        env = np.array([np.abs(seg[x:x+fr]).max() if len(seg[x:x+fr]) else 0 for x in range(0, len(seg), fr)])
        nz = np.where(env > thr)[0]; f0 = max(0, nz[0]-3)*fr; f1 = min(len(seg), (nz[-1]+4)*fr)
        seg = seg[f0:f1]; off = c0 + f0/sr
        w = wave.open('tts/s%02d.wav' % i, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(seg.tobytes()); w.close()
        sents = [(u[1], st_abs[k]-off, en_abs[k]-off) for k, u in enumerate(units) if u[0] == i]
        out[i] = {'dur': len(seg)/sr, 'sents': [{'text': s, 't0': round(max(0,t0),2), 't1': round(min(len(seg)/sr,t1),2)} for s,t0,t1 in sents]}
json.dump(out, open('align.json','w'), ensure_ascii=False, indent=1)
for i in sorted(out): print(i, '%.1fs'%out[i]['dur'], '%.1f c/s' % (len(scenes[i]['text'])/out[i]['dur']), out[i]['sents'][-1]['text'][-30:])

# --- замены отдельных сцен (переозвучка fixNN.wav) ---
import glob, os
for fp in sorted(glob.glob('tts/fix[0-9][0-9].wav')):
    i = int(fp[-6:-4]); a, sr = read(fp)
    thr = 32768*10**(-38/20); fr = int(0.01*sr)
    env = np.array([np.abs(a[x:x+fr]).max() for x in range(0, len(a)-fr, fr)])
    nz = np.where(env > thr)[0]; f0 = max(0, nz[0]-3)*fr; f1 = min(len(a), (nz[-1]+4)*fr); seg = a[f0:f1]
    w = wave.open('tts/s%02d.wav' % i, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(seg.tobytes()); w.close()
    dur = len(seg)/sr; ss = split_sents(scenes[i]['text']); L = np.array([letters(s) for s in ss], float)
    sil = [((s-f0/sr), (e-f0/sr)) for s, e in silences(fp) if s*sr > f0 + 0.05*sr and e*sr < f1 - 0.05*sr]
    cum = np.cumsum(L)/L.sum()*dur; t0 = [0.0]; t1 = []
    for k in range(len(ss)-1):
        c = min(sil, key=lambda x: abs((x[0]+x[1])/2-cum[k])) if sil else (cum[k], cum[k])
        t1.append(c[0]); t0.append(c[1])
    t1.append(dur)
    out[i] = {'dur': dur, 'sents': [{'text': s, 't0': round(t0[k],2), 't1': round(t1[k],2)} for k, s in enumerate(ss)]}
    print('fix', i, '%.1fs' % dur, [(x['t0'], x['t1']) for x in out[i]['sents']])
json.dump(out, open('align.json','w'), ensure_ascii=False, indent=1)
