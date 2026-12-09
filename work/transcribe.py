import os, sys, json, re, base64, subprocess, urllib.request, urllib.error, time
API='https://generativelanguage.googleapis.com/v1beta'; KEY=os.environ['GOOGLE_API_KEY']
MODELS=['gemini-3.8-flash','gemini-3.5-flash','gemini-2.5-flash']
sys.path.insert(0,'.')
scenes=json.load(open('scenes.json')); G=json.load(open('chunks.json'))
def split_sents(t):
    return [p.strip() for p in re.split(r'(?<=[.!?…»])\s+(?=[—«А-ЯЁ])|\n+', t) if p.strip()]
def call(m, payload):
    req=urllib.request.Request(API+'/models/%s:generateContent'%m, data=json.dumps(payload).encode(), method='POST',
        headers={'Content-Type':'application/json','x-goog-api-key':KEY})
    try:
        with urllib.request.urlopen(req, timeout=600) as r: return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read())
        except Exception: return e.code, {}
os.makedirs('asr', exist_ok=True)
for ci, ids in enumerate(G):
    out='asr/chunk%d.json'%ci
    if os.path.exists(out): continue
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i','tts/chunk%d.wav'%ci,'-c:a','libopus','-b:a','32k','-ac','1','asr/c%d.ogg'%ci],check=True)
    b64=base64.b64encode(open('asr/c%d.ogg'%ci,'rb').read()).decode()
    lines=[]
    for i in ids:
        for j,s in enumerate(split_sents(scenes[i]['text'])): lines.append('%d.%d\t%s'%(i,j,s))
    prompt=('This audio is a Russian narrator reading the reference text below (one sentence per line, with an id before the tab). '
     'For EVERY id, give the time in seconds (decimal, precision 0.1 s) where that sentence STARTS to be spoken and where it ENDS in this audio. '
     'Also report sentences or words that are missing, repeated or clearly misread compared to the reference. '
     'Return JSON only: {"sents":[{"id":"7.0","start":12.3,"end":15.8}], "issues":[{"id":"7.2","problem":"..."}]}\n\nREFERENCE:\n'+'\n'.join(lines))
    payload={'contents':[{'parts':[{'inline_data':{'mime_type':'audio/ogg','data':b64}},{'text':prompt}]}],
             'generationConfig':{'responseMimeType':'application/json','temperature':0}}
    for m in MODELS:
        st,d=call(m,payload)
        if st==200:
            try:
                txt=''.join(p.get('text','') for p in d['candidates'][0]['content']['parts'])
                res=json.loads(txt); res['model']=m; json.dump(res,open(out,'w'),ensure_ascii=False,indent=1)
                print('ok',ci,m,len(res.get('sents',[])),'/',len(lines),'issues:',res.get('issues'),flush=True); break
            except Exception as e: print('parse fail',m,e,file=sys.stderr)
        else: print('HTTP',st,m,(d.get('error') or {}).get('message','')[:200],file=sys.stderr)
        if st in (401,403): sys.exit(1)
    time.sleep(3)
