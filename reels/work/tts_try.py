import tts_gemini as g, sys, os, wave
T=open('script.txt').read(); S=open('narrator_style.txt').read()
for v in sys.argv[1:]:
    for k in range(2):
        out=f'tts/full_{v}_{k}.wav'
        if os.path.exists(out): continue
        g.synth(T,v,S,'gemini-3.8-flash-tts',out); w=wave.open(out); print(out, round(w.getnframes()/w.getframerate(),2), flush=True)
