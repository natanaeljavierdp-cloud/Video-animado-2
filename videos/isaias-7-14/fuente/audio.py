import numpy as np, subprocess, wave
SR=44100; VOICE_LEN=57.0776; TOTAL=VOICE_LEN+4.5
n=int(TOTAL*SR)+SR//10
rng=np.random.default_rng(3)
def midi(m): return 440*2**((m-69)/12)
# ---------------- music ----------------
mus=np.zeros((n,2))
def add(sig,t0,pan=0.0):
    i=int(t0*SR); s=sig[:max(0,n-i)]
    mus[i:i+len(s),0]+=s*(1-pan)*0.5*2**0.5*0.71; mus[i:i+len(s),1]+=s*(1+pan)*0.5*2**0.5*0.71
def piano(m,dur=2.6,vel=1.0):
    t=np.arange(int(dur*SR))/SR;f=midi(m)
    s=sum(a*np.sin(2*np.pi*f*k*(1+0.0004*k*k)*t)*np.exp(-t*(1.6+k*0.9)) for k,a in [(1,1),(2,.45),(3,.2),(4,.08)])
    att=np.minimum(1,t/0.006);return s*att*vel
def bell(m,dur=3.0,vel=1.0):
    t=np.arange(int(dur*SR))/SR;f=midi(m)
    s=np.sin(2*np.pi*f*t)*np.exp(-t*1.6)+.35*np.sin(2*np.pi*f*4.07*t)*np.exp(-t*4)+.2*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*3)
    return s*np.minimum(1,t/0.003)*vel
def pad(ms,dur):
    t=np.arange(int(dur*SR))/SR;s=0
    for m in ms:
        for d in (-0.12,0.0,0.11):
            f=midi(m)*2**(d/12);vib=1+0.002*np.sin(2*np.pi*5*t+m)
            s=s+np.sin(2*np.pi*f*vib*t)+.3*np.sin(4*np.pi*f*vib*t)+.12*np.sin(6*np.pi*f*vib*t)
    env=np.minimum(1,t/1.6)*np.minimum(1,(dur-t)/1.6);return s*env/len(ms)/3
bpm=72;beat=60/bpm;bar=4*beat
# D minor mysterious: Dm, Bb, Gm, A(sus->A)
prog=[([50,57,62,65],[62,65,69,74]),([46,53,58,62],[62,65,70,74]),([43,50,55,58],[62,67,70,74]),([45,52,57,61],[61,64,69,73])]
t=0.0;i=0
while t<TOTAL+bar:
    low,arp=prog[i%4]
    add(pad([m+12 for m in low[1:]],bar*1.15)*0.33,t,0)
    add(piano(low[0]-12,4.0,.55),t,-.1)
    pat=[0,1,2,3,2,1,2,3]
    for k,pi in enumerate(pat):
        add(piano(arp[pi],2.2,.32 if k%2 else .4),t+k*beat/2,0.25*np.sin(k))
    if i%2==1: add(bell(arp[3]+12,3.0,.22),t+beat*2.5,.4)
    if i%4==3: add(bell(arp[2]+12,3.0,.18),t+beat*3.5,-.4)
    t+=bar;i+=1
# reverb
def reverb(x,sec=2.4,mix=.3):
    L=int(sec*SR);tt=np.arange(L)/SR
    out=np.zeros_like(x)
    for c in range(2):
        ir=rng.standard_normal(L)*np.exp(-tt*3.2);ir/=np.sqrt((ir**2).sum())
        N=1<<int(np.ceil(np.log2(len(x)+L)))
        y=np.fft.irfft(np.fft.rfft(x[:,c],N)*np.fft.rfft(ir,N),N)[:len(x)]
        out[:,c]=x[:,c]*(1-mix)+y*mix*3
    return out
mus=reverb(mus)
mus/=np.abs(mus).max()
# fade in & fade out over closing
tt=np.arange(n)/SR
env=np.minimum(1,tt/1.5)*np.clip((TOTAL-tt)/4.0,0,1)
mus*=env[:,None]
# ---------------- sfx ----------------
sfx=np.zeros((n,2))
def lp(x,a):
    y=np.empty_like(x);acc=0.0
    for i in range(len(x)):
        acc+=a[i]*(x[i]-acc);y[i]=acc
    return y
def whoosh(t0,dur=.65,vol=.5):
    L=int(dur*SR);x=rng.standard_normal(L);u=np.linspace(0,1,L)
    a=0.02+0.25*np.sin(np.pi*u)**2
    y=lp(lp(x,a),a);env=np.sin(np.pi*u)**2
    y=y*env;y/=np.abs(y).max();i=int(t0*SR)
    pan=np.linspace(-.6,.6,L)
    sfx[i:i+L,0]+=y*vol*(1-pan)/2*1.4;sfx[i:i+L,1]+=y*vol*(1+pan)/2*1.4
def page(t0,vol=.45):
    L=int(.45*SR);x=rng.standard_normal(L);u=np.arange(L)/SR
    env=np.zeros(L)
    for c in [0.0,.05,.11,.2,.28]: env+=np.exp(-np.maximum(0,u-c)*45)*(u>=c)*rng.uniform(.4,1)
    y=x-lp(x,np.full(L,.15));y=y*env;y/=np.abs(y).max();i=int(t0*SR)
    sfx[i:i+L,0]+=y*vol;sfx[i:i+L,1]+=y*vol*.85
def unroll(t0,dur=1.4,vol=.35):
    L=int(dur*SR);x=rng.standard_normal(L);u=np.linspace(0,1,L)
    crack=np.zeros(L);idx=rng.integers(0,L-400,90)
    for j in idx: crack[j:j+300]+=np.exp(-np.arange(300)/40)*rng.uniform(.3,1)
    y=lp(x,np.full(L,.08))*0.6+ (x-lp(x,np.full(L,.3)))*crack*0.5
    y*=np.sin(np.pi*u)**.7;y/=np.abs(y).max();i=int(t0*SR)
    sfx[i:i+L,0]+=y*vol*.8;sfx[i:i+L,1]+=y*vol
for T in [8.22,21.45,44.82]: whoosh(T-.15,.7,.45);page(T+.05,.4)
for T in [13.55,33.28,51.88]: whoosh(T-.2,.7,.4)
whoosh(40.0,.6,.25);whoosh(27.55,.45,.22);page(29.2,.38);unroll(13.75,1.4,.35)
whoosh(56.9,.7,.3)
# ---------------- voice ----------------
raw=subprocess.run(['ffmpeg','-v','error','-i','/root/.claude/uploads/835364c0-4017-51c6-96e1-d2547feae84d/4d22817c-content_16.mp3','-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout
v=np.frombuffer(raw,dtype=np.float32).astype(np.float64)
voice=np.zeros(n);voice[:len(v)]=v
# ducking envelope from voice
fr=int(.05*SR);e=np.sqrt(np.convolve(voice**2,np.ones(fr)/fr,'same'));
duck=1-0.35*np.clip(e/ (e.max()*.25),0,1)
mix=voice[:,None]*1.0+mus*0.075*duck[:,None]+sfx*0.22
pk=np.abs(mix).max();mix=mix/pk*0.93 if pk>0.93 else mix
out=(np.clip(mix,-1,1)*32767).astype('<i2')
with wave.open('mix.wav','wb') as w:
    w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes(out.tobytes())
print('ok',n/SR, 'voice peak',np.abs(v).max())
