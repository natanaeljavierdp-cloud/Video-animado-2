import numpy as np, subprocess, wave
SR=44100; DUR=90.75; N=int(SR*DUR)
rng=np.random.default_rng(3)
def tt(d): return np.arange(int(SR*d))/SR
def env(n,a=0.01,r=None):
    e=np.ones(n); na=max(1,int(a*SR)); e[:na]=np.linspace(0,1,na)
    return e
def mtof(m): return 440*2**((m-69)/12)
# ---- música: pad + marimba arpegiada + bajo, 96 bpm, I-V-vi-IV en Do
bpm=96; beat=60/bpm; bar=4*beat
prog=[[48,55,64,67,72],[43,55,62,67,71],[45,57,64,69,72],[41,53,60,65,69]]
mus=np.zeros(N)
def add(buf,sig,t0):
    i=int(t0*SR); j=min(len(buf),i+len(sig))
    if i<len(buf) and j>i: buf[i:j]+=sig[:j-i]
def marimba(f,d=0.9,amp=0.18):
    x=tt(d); e=np.exp(-x*6)
    s=(np.sin(2*np.pi*f*x)+0.25*np.sin(2*np.pi*f*4*x)*np.exp(-x*20))*e
    s[:200]*=np.linspace(0,1,200); return s*amp
def pad(fs,d,amp=0.05):
    x=tt(d); s=np.zeros_like(x)
    for f in fs:
        for det in (-0.6,0.6): s+=np.sin(2*np.pi*(f+det)*x)+0.2*np.sin(2*np.pi*2*(f+det)*x)
    e=np.minimum(1,np.minimum(x/0.6,(d-x)/0.8)); return s*e*amp/len(fs)
t=0; k=0
while t<DUR:
    ch=prog[k%4]
    add(mus,pad([mtof(m) for m in ch[1:4]],bar+0.8,0.06),t)
    xb=tt(bar); add(mus,0.11*np.sin(2*np.pi*mtof(ch[0]-12+12)*xb)*np.exp(-xb*1.2)*np.minimum(1,xb/0.02),t)
    add(mus,0.07*np.sin(2*np.pi*mtof(ch[0])*tt(beat*2))*np.exp(-tt(beat*2)*2),t+2*beat)
    pat=[1,2,3,4,3,2,4,3]
    for e_,p in enumerate(pat):
        add(mus,marimba(mtof(ch[p]+12),amp=0.07 if e_%2 else 0.1),t+e_*beat/2)
    # shaker suave
    for e_ in range(8):
        n=int(0.05*SR); add(mus,rng.normal(0,1,n)*np.exp(-np.arange(n)/SR*80)*0.012*(1.4 if e_%2 else 0.7),t+e_*beat/2)
    t+=bar; k+=1
# ---- voz
v=subprocess.run(['ffmpeg','-v','error','-i','/root/.claude/uploads/e0c413d8-a8d8-5899-ab14-f34d10bc5b02/d341c757-content_25.mp3','-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout
voice=np.frombuffer(v,np.float32).astype(np.float64)
vo=np.zeros(N); vo[:min(N,len(voice))]=voice[:N]
pk=np.max(np.abs(vo)); vo*=0.89/pk
# ducking de la música
win=int(0.25*SR); e=np.sqrt(np.convolve(vo**2,np.ones(win)/win,'same'))
act=np.clip(e/0.05,0,1)
sm=np.convolve(act,np.ones(int(0.3*SR))/int(0.3*SR),'same')
gain=10**((-5*sm)/20)
time=np.arange(N)/SR
gain*=np.where((time>51.2)&(time<62.4),10**(-5/20),1.0)
gain*=np.clip((90.45-time)/1.2,0,1)   # termina antes del cierre
gain*=np.clip(time/0.8,0,1)
mus=mus/np.max(np.abs(mus))*0.16*gain
# ---- efectos
def pop(f0=500,f1=1100,d=0.09,amp=0.22):
    x=tt(d); f=np.linspace(f0,f1,len(x)); ph=2*np.pi*np.cumsum(f)/SR
    return np.sin(ph)*np.exp(-x*45)*amp
def click(amp=0.18):
    n=int(0.012*SR); x=np.arange(n)/SR
    return (np.sin(2*np.pi*2500*x)+0.5*rng.normal(0,1,n))*np.exp(-x*500)*amp
def thud(amp=0.5):
    x=tt(0.45); f=np.linspace(120,45,len(x)); ph=2*np.pi*np.cumsum(f)/SR
    return (np.sin(ph)*np.exp(-x*9)+0.25*rng.normal(0,1,len(x))*np.exp(-x*40))*amp
def ding(amp=0.2):
    x=tt(1.6); return (np.sin(2*np.pi*1318.5*x)+0.4*np.sin(2*np.pi*2637*x)*np.exp(-x*3)+0.2*np.sin(2*np.pi*3955*x)*np.exp(-x*6))*np.exp(-x*2.6)*amp*np.minimum(1,x/0.003)
def bubbles(d=0.9,amp=0.12):
    out=np.zeros(int(d*SR))
    for _ in range(int(d*9)):
        f=rng.uniform(500,1100); dd=rng.uniform(0.04,0.08); x=tt(dd)
        s=np.sin(2*np.pi*np.cumsum(np.linspace(f,f*1.8,len(x)))/SR)*np.sin(np.pi*x/dd)*amp*rng.uniform(0.5,1)
        add(out,s,rng.uniform(0,d-dd))
    return out
def alert(amp=0.12):
    x=tt(0.5); return (np.sin(2*np.pi*660*x)*(x<0.22)+np.sin(2*np.pi*520*x)*(x>=0.25))*np.exp(-((x%0.25))*8)*amp
fx=np.zeros(N)
E=[(0.25+0.3,thud,0.28),(0.65+0.3,thud,0.22),(1.3,pop,None),(2.4,click,None),(3.4,pop,None),(3.85,pop,None),
   (5.5,bubbles,None),(9.6,pop,None),(10.6,click,None),(16.3,None,None),(17.45,pop,None),
   (20.06,pop,None),(20.3,pop,None),(21.6,click,None),(22.96,pop,None),(24.42,pop,None),(24.7,pop,None),(28.2,pop,None),(30.48,pop,None),
   (31.4,bubbles,None),(31.86,pop,None),(33.78,bubbles,None),(33.78,pop,None),(37.12,pop,None),
   (39.1,pop,None),(40.8,pop,None),(41.38,ding,0.09),(42.8,bubbles,None),(46.36,pop,None),(47.6,click,None),
   (51.2,alert,None),(53.82,pop,None),(61.16,click,None),
   (63.84,click,None),(65.3,click,None),(66.48,click,None),(67.9,pop,None),(69.38,pop,None),
   (72.6,pop,None),(73.6,click,None),(74.9,thud,0.55),(75.0,ding,0.2),(76.58,pop,None),
   (80.32,pop,None),(80.57,pop,None),(80.85,pop,None),(81.13,pop,None),(81.41,pop,None),
   (84.9,bubbles,None),(85.0,pop,None),(85.7,ding,0.08)]
for t0,fn,amp in E:
    if fn is None: continue
    s=fn(amp=amp) if amp is not None else fn()
    add(fx,s,t0)
# contador: tics
for i in range(14):
    add(fx,click(0.08),16.3+i*(1.15/14))
# 6 fichas
for i in range(6): add(fx,pop(700+i*80,1300+i*80,amp=0.12),15.12+i*0.11)
# gérmenes encogiendo
for i in range(5): add(fx,pop(900,400,0.08,0.08),37.6+i*0.18)
mix=vo+mus+fx
pk=np.max(np.abs(mix))
if pk>0.97: mix*=0.97/pk
st=np.stack([mix,mix],1)
with wave.open('mix.wav','wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st*32767).astype(np.int16).tobytes())
print('ok',pk)
