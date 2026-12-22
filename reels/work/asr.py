import sys, json
from faster_whisper import WhisperModel
m=WhisperModel(sys.argv[1],device='cpu',compute_type='int8',cpu_threads=2)
import wave,numpy as np
from scipy.signal import resample_poly
def rd(f):
    w=wave.open(f); x=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(np.float32)/32768; return resample_poly(x,2,3).astype(np.float32) if w.getframerate()==24000 else resample_poly(x,1,3).astype(np.float32)
for f in sys.argv[2:]:
    seg,_=m.transcribe(rd(f),language='ru',word_timestamps=True,beam_size=5,condition_on_previous_text=False,vad_filter=False)
    ws=[(round(w.start,2),round(w.end,2),w.word.strip(),round(w.probability,2)) for s in seg for w in s.words]
    json.dump(ws,open(f[:-4]+'.asr.json','w'),ensure_ascii=False); print(f, ' '.join(w[2] for w in ws)); print('   ', ' '.join(f'{w[0]}' for w in ws))
