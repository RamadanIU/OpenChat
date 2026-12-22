import cv2, numpy as np, glob, json, subprocess, sys
from motionkit import sfx
F='../Рилс - Кто ворует носки.mp4'
fs=sorted(glob.glob('test/v/*.jpg')); g=[cv2.resize(cv2.imread(f),(135,240),interpolation=cv2.INTER_AREA).astype(np.float32) for f in fs]
L=np.array([x.mean() for x in g]); d=np.array([np.abs(a-b).mean() for a,b in zip(g[1:],g[:-1])])
TL=json.load(open('timeline.json')); cuts=[round(s['t0']*30) for s in TL['shots']]
print('кадров',len(fs),'последний->первый',round(float(np.abs(g[-1]-g[0]).mean()),2),'медиана соседних',round(float(np.median(d)),2))
# вспышки: пара противоположных скачков яркости >10% (25 из 255) за 1 с
j=np.diff(L); big=[(i,round(float(j[i]),1)) for i in range(len(j)) if abs(j[i])>12]; print('скачки яркости >12:',big)
# неподвижность: доля пикселей, изменившихся за 1 с
run=0; mx=0; at=0
for i,x in enumerate(d):
    run=run+1 if x<.35 else 0
    if run>mx: mx=run; at=i
print('самый долгий почти неподвижный отрезок, кадров',mx,'конец на',at/30, 'мин. разница',round(float(d.min()),2))
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',F,'-ac','1','-ar','24000','test/final.wav'],check=True)
r=subprocess.run(['ffmpeg','-hide_banner','-i',F,'-af','loudnorm=I=-16:TP=-1.5:print_format=json','-f','null','-'],capture_output=True,text=True).stderr; q=json.loads(r[r.rindex('{'):r.rindex('}')+1]); print('LUFS',q['input_i'],'пик',q['input_tp']); print('тоны в дорожке шумов',sfx.tonal_check('sfx.wav'))
# надписи: рамка по каждому кадру
import shots as S
from felt import Frame, surf
bx=[]
for f in range(0,len(fs),2):
    sid,t=S.which(f/30.); b=np.zeros((1920,1080,4),np.uint8); X=Frame.__new__(Frame); X.fr=b; X._s=surf(b); X.cv=X._s.getCanvas(); S.SH[sid][1](X,t); a=b[...,3]>140
    if a.any(): ys=np.where(a.any(1))[0]; xs=np.where(a.any(0))[0]; bx.append((xs[0],ys[0],xs[-1],ys[-1],round(f/30,2),sid))
B=np.array([x[:4] for x in bx]); print('надписи: x',B[:,0].min(),'..',B[:,2].max(),' y',B[:,1].min(),'..',B[:,3].max()); print('крайние:',bx[int(B[:,0].argmin())],bx[int(B[:,2].argmax())],bx[int(B[:,3].argmax())])
