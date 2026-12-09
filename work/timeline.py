import json, re, wave, numpy as np
FPS=30; LEAD=0.5; TAIL=0.9; TR=0.8; TITLE=3.2; HOLD=3.5
scenes=json.load(open('scenes.json')); al={int(k):v for k,v in json.load(open('align.json')).items()}
def letters(s): return len(re.findall(r'[А-Яа-яЁёA-Za-z0-9]', s))
def fr(t): return round(t*FPS)/FPS
tl=[]; t=TITLE
title={'t_start':0.0,'t_trans0':fr(TITLE-TR),'t_end':fr(TITLE)}
for s in scenes:
    i=s['i']; d=al[i]['dur']
    v0=t+LEAD; v1=v0+d
    last = i==len(scenes)-1
    end = fr(v1+HOLD) if last else fr(v1+0.55+TR)
    e={'i':i,'t_start':fr(t),'t_voice0':v0,'t_voice1':v1,'t_trans0':None if last else fr(v1+0.55),'t_end':end,
       'sents':[{'text':x['text'],'t0':v0+x['t0'],'t1':v0+x['t1']} for x in al[i]['sents']]}
    if s.get('gag'):
        ph=s['gag']['phrase']; tg=None
        for x in e['sents']:
            k=x['text'].find(ph)
            if k>=0:
                frac=(letters(x['text'][:k])+letters(ph)*0.6)/max(1,letters(x['text'])); tg=x['t0']+frac*(x['t1']-x['t0']); break
        assert tg is not None,(i,ph); e['t_gag']=tg
    tl.append(e); t=end
json.dump({'title':title,'scenes':tl,'total':t,'fps':FPS,'TR':TR},open('timeline.json','w'),ensure_ascii=False,indent=1)
# голосовая дорожка
sr=24000; N=int(round(t*sr)); voice=np.zeros(N,np.float32)
for e in tl:
    w=wave.open('tts/s%02d.wav'%e['i']); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
    k=int(round(e['t_voice0']*sr)); voice[k:k+len(a)]+=a[:N-k]
w=wave.open('voice.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(voice,-1,1)*32767).astype(np.int16).tobytes()); w.close()
print('total %.1fs = %d:%02d, frames %d'%(t,t//60,t%60,round(t*FPS)))
for e in tl:
    if 't_gag' in e: print('gag', e['i'], round(e['t_gag']-e['t_start'],2), 'of', round(e['t_end']-e['t_start'],2))
