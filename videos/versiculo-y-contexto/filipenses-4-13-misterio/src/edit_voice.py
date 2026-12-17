import numpy as np, scipy.io.wavfile as wf, json, sys
W=sys.argv[1]
sr,x=wf.read(f"{W}/in/voz.wav"); x=x.astype(np.float64)/32768
h=480; n=len(x)//h; db=20*np.log10(np.sqrt((x[:n*h].reshape(n,h)**2).mean(1))+1e-9)
sil=db<-38; ivs=[]; s=None
for i,v in enumerate(list(sil)+[False]):
    if v and s is None: s=i
    if not v and s is not None:
        if (i-s)*0.01>=0.3: ivs.append((s*0.01,i*0.01))
        s=None
LEAD=0.15; END=66.30; CUT=0.09
ops=[]  # (time_in_orig, delta) ; delta<0 remove, >0 insert
for a,b in ivs:
    mid=(a+b)/2
    if 44.9<a<45.2: ops.append((mid,+0.60))
    else: ops.append((mid,-CUT))
fd=int(0.012*sr); out=[np.zeros(int(LEAD*sr))]; pos=0; tmap=[(0.0,LEAD)]
def fade(seg,i,o):
    seg=seg.copy()
    if i: seg[:fd]*=np.linspace(0,1,fd)
    if o: seg[-fd:]*=np.linspace(1,0,fd)
    return seg
cur=LEAD; first=True
for t,d in ops:
    if d<0:
        s0=int((t+d/2)*sr); s1=int((t-d/2)*sr)
        out.append(fade(x[pos:s0],not first,True)); cur+=(s0-pos)/sr; pos=s1
    else:
        s0=int(t*sr); out.append(fade(x[pos:s0],not first,True)); cur+=(s0-pos)/sr
        out.append(np.zeros(int(d*sr))); cur+=d; pos=s0
    first=False
    tmap.append((pos/sr,cur))
e=int(END*sr); tail=x[pos:e].copy(); tail[:fd]*=np.linspace(0,1,fd); tail[-int(.15*sr):]*=np.linspace(1,0,int(.15*sr))
out.append(tail); y=np.concatenate(out)
wf.write(f"{W}/voz_edit.wav",sr,(y*32767).astype(np.int16))
json.dump(tmap,open(f"{W}/tmap.json","w"))
print("dur",len(y)/sr, "ops",ops)
