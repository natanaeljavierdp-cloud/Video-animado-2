import numpy as np, wave, subprocess
SR=48000
def save(name,x):
    x=np.clip(x,-1,1); st=np.stack([x,x],1) if x.ndim==1 else x
    with wave.open(name,"wb") as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((st*32767).astype(np.int16).tobytes())
def lp(x,a):  # one-pole lowpass, a in (0,1)
    from scipy.signal import lfilter
    return lfilter([a],[1,a-1],x)
rng=np.random.default_rng(3)
# ---- MUSIC 72 s: dark financial-doc tension
D=72; t=np.arange(int(SR*D))/SR
mus=np.zeros((len(t),2))
def saw(f,t): return 2*((t*f)%1)-1
chords=[(73.42,[146.83,174.61,220.0]),(58.27,[116.54,174.61,233.08]),(65.41,[130.81,155.56,196.0]),(55.0,[110.0,164.81,207.65])]  # Dm Bb Cm A
bar=60/92*4
for i,ti in enumerate(np.arange(0,D,bar)):
    root,notes=chords[i%4]
    s=int(ti*SR); e=min(len(t),int((ti+bar+0.6)*SR)); tt=t[s:e]-ti
    env=np.minimum(1,tt/0.8)*np.minimum(1,np.maximum(0,(bar+0.6-tt)/0.6))
    pad=sum(saw(n*(1+d),tt) for n in notes for d in (-0.003,0.003))/8
    pad=lp(pad,0.03)*env*0.35
    sub=np.sin(2*np.pi*root*tt)*env*0.35
    mus[s:e,0]+=pad+sub; mus[s:e,1]+=lp(np.roll(pad,300),1)+sub
# heartbeat pulse every beat (92 bpm)
beat=60/92
for b in np.arange(0,D,beat):
    s=int(b*SR); n=int(0.35*SR); tt=np.arange(n)/SR
    k=np.sin(2*np.pi*(55-20*tt)*tt)*np.exp(-tt*9)*0.5
    e=min(len(t),s+n); mus[s:e]+= k[:e-s,None]
    # hat on offbeat
    s2=int((b+beat/2)*SR); n2=int(0.05*SR)
    h=rng.standard_normal(n2); h=h-lp(h,0.3); h*=np.exp(-np.arange(n2)/SR*80)*0.06
    e2=min(len(t),s2+n2); mus[s2:e2]+=h[:e2-s2,None]
# slow evolving high texture
tex=lp(rng.standard_normal(len(t)),0.02); tex=tex-lp(tex,0.002)
mus+=(tex*0.25*(0.5+0.5*np.sin(2*np.pi*t/16)))[:,None]
fade=np.minimum(1,t/2)*np.minimum(1,(D-t)/3); mus*=fade[:,None]
mus/=np.abs(mus).max()*1.1
save("musica.wav",mus)
# ---- SFX
def boom():
    n=int(1.6*SR); tt=np.arange(n)/SR
    f=30+60*np.exp(-tt*6); ph=2*np.pi*np.cumsum(f)/SR
    x=np.sin(ph)*np.exp(-tt*2.5)
    nz=lp(rng.standard_normal(n),0.08)*np.exp(-tt*25)*0.8
    return np.tanh((x+nz)*1.6)*0.9
def whoosh():
    n=int(0.7*SR); tt=np.arange(n)/SR
    x=rng.standard_normal(n); env=np.sin(np.pi*tt/0.7)**3
    a=0.02+0.25*env; y=np.zeros(n); z=0
    for i in range(n): z+= a[i]*(x[i]-z); y[i]=z
    return y*env*1.4
def tick():
    n=int(0.03*SR); tt=np.arange(n)/SR
    return (np.sin(2*np.pi*2400*tt)*np.exp(-tt*300)+0.4*rng.standard_normal(n)*np.exp(-tt*600))*0.35
def stamp():
    n=int(0.5*SR); tt=np.arange(n)/SR
    th=np.sin(2*np.pi*(120-60*tt)*tt)*np.exp(-tt*18)
    cr=lp(rng.standard_normal(n),0.4)*np.exp(-tt*40)
    return np.tanh((th+cr*0.7)*2)*0.7
for nm,f in [("boom",boom),("whoosh",whoosh),("tick",tick),("stamp",stamp)]:
    save(f"sfx_{nm}.wav",f())
