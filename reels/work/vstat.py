import sys, wave, numpy as np
def rd(f): w=wave.open(f); return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(np.float32)/32768, w.getframerate()
def segs(x,sr,thr=-42,mn=.16):
    h=int(.01*sr); n=len(x)//h; e=np.array([np.sqrt(np.mean(x[i*h:(i+2)*h]**2)+1e-12) for i in range(n)]); ref=np.percentile(e,95); v=20*np.log10(e/ref)>-34; o=[]; i=0
    while i<n:
        if v[i]:
            j=i
            while j<n and (v[j] or v[j:j+int(mn/.01)].any()): j+=1
            o.append((i*.01,j*.01)); i=j
        else: i+=1
    return o
def f0(x,sr):
    w=int(.04*sr); h=int(.01*sr); r=[]
    for i in range(0,len(x)-w,h):
        s=x[i:i+w]; 
        if np.sqrt(np.mean(s**2))<.02: continue
        s=s-s.mean(); a=np.correlate(s,s,'full')[w-1:]; lo,hi=int(sr/400),int(sr/70); k=lo+np.argmax(a[lo:hi]); 
        if a[k]/a[0]>.45: r.append(sr/k)
    return np.array(r)
if __name__=='__main__':
    for f in sys.argv[1:]:
        x,sr=rd(f); S=segs(x,sr); p=f0(x,sr); st=12*np.log2(p/np.median(p)); print(f.split('/')[-1],'всего %.1f речь %.1f фраз %d'%(len(x)/sr,sum(b-a for a,b in S),len(S)),'f0 мед %.0f разброс %.1f пт'%(np.median(p),np.percentile(st,90)-np.percentile(st,10)), 'пик %.2f'%abs(x).max())
