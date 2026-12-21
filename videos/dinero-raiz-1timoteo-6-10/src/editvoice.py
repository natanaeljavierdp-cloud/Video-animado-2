import subprocess,numpy as np,re,json,sys
SR=44100
raw=subprocess.run(["ffmpeg","-v","error","-i","voz.mp3","-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True).stdout
x=np.frombuffer(raw,np.float32).copy()
log=subprocess.run(["ffmpeg","-hide_banner","-i","voz.mp3","-af","silencedetect=n=-38dB:d=0.12","-f","null","-"],capture_output=True,text=True).stderr
st=[float(v) for v in re.findall(r"silence_start: ([\d.]+)",log)]
en=[float(v) for v in re.findall(r"silence_end: ([\d.]+)",log)]
sil=[(a,b) for a,b in zip(st,en) if a>0.05 and b<len(x)/SR-0.05]
TARGET=65.35
SPECIAL=21.0  # pause before second "El amor al dinero" (~20.9-21.3)
def plan(k):
    cuts=[]
    for a,b in sil:
        d=b-a
        if a<SPECIAL<b+0.1 and a>20.5:
            keep=1.0
        else:
            keep=min(d,max(0.13,k*d))
        cuts.append((a,b,keep))
    tot=len(x)/SR - 0.0 - sum(b-a-keep for a,b,keep in cuts)
    return cuts,tot
lo,hi=0.0,1.0
for _ in range(40):
    k=(lo+hi)/2; _,t=plan(k)
    if t>TARGET: hi=k
    else: lo=k
cuts,tot=plan(lo); print("k",lo,"len",tot, "nsil",len(sil))
fade=int(0.012*SR)
out=[];pos=0
for a,b,keep in cuts:
    ia,ib=int(a*SR),int(b*SR)
    out.append(x[pos:ia])
    d=ib-ia; kk=int(keep*SR)
    if kk>=d:
        out.append(x[ia:ib]); out.append(np.zeros(kk-d,np.float32))
    else:
        h=kk//2
        seg1=x[ia:ia+h].copy(); seg2=x[ib-(kk-h):ib].copy()
        if len(seg1)>fade: seg1[-fade:]*=np.linspace(1,0,fade)
        if len(seg2)>fade: seg2[:fade]*=np.linspace(0,1,fade)
        out.append(seg1); out.append(seg2)
    pos=ib
out.append(x[pos:])
y=np.concatenate(out)
# phrase-level gain leveling (volume only)
log2=None
import math
env=np.abs(y)
w=int(0.05*SR); n=len(y)//w
rms=np.sqrt((y[:n*w].reshape(n,w)**2).mean(1)+1e-12)
db=20*np.log10(rms)
voiced=db>-35
# segment phrases by gaps
phr=[];s=None
for i,v in enumerate(voiced):
    if v and s is None: s=i
    if not v and s is not None:
        phr.append((s,i)); s=None
if s is not None: phr.append((s,n))
# merge phrases closer than 0.25s
m=[]
for p in phr:
    if m and p[0]-m[-1][1]<5: m[-1]=(m[-1][0],p[1])
    else: m.append(p)
levels=[20*np.log10(np.sqrt((y[a*w:b*w]**2).mean())+1e-12) for a,b in m]
ref=np.median(levels)
g=np.ones(len(y),np.float32)
for (a,b),L in zip(m,levels):
    gd=np.clip(ref-L,-4,4)
    g[a*w:b*w]=10**(gd/20)
# smooth gain
k_=int(0.08*SR); ker=np.ones(k_)/k_
g=np.convolve(g,ker,mode="same").astype(np.float32)
y=y*g
print("phrase levels dev:",np.round(np.array(levels)-ref,1))
y=np.concatenate([y,np.zeros(int(0.15*SR),np.float32)])
y.astype(np.float32).tofile("voz_ed.f32")
subprocess.run(["ffmpeg","-y","-v","error","-f","f32le","-ar",str(SR),"-ac","1","-i","voz_ed.f32","-c:a","pcm_s16le","voz_ed.wav"])
print("final",len(y)/SR)
