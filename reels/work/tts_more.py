import tts_gemini as g, sys, os, wave
T=open('script.txt').read(); S=open('narrator_style.txt').read(); v='ru-ru-concierge-1'
for k in range(2,7):
    out=f'tts/full_{v}_{k}.wav'
    if not os.path.exists(out): g.synth(T,v,S,'gemini-3.8-flash-tts',out); print(out,flush=True)
