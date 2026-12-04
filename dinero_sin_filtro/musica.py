# Música de fondo original (sintetizada, libre de derechos): tensión cinematográfica / documental financiero.
import numpy as np, wave
SR=48000; DUR=60.0; BPM=96; beat=60/BPM
t=np.arange(int(SR*DUR))/SR
rng=np.random.default_rng(7)
def lp(x,a):  # one-pole low-pass
    y=np.empty_like(x); acc=0.0
    for i in range(0,len(x),4096):
        seg=x[i:i+4096]; out=np.empty_like(seg)
        for j,v in enumerate(seg): acc+=a*(v-acc); out[j]=acc
        y[i:i+4096]=out
    return y
def note(f): return 440*2**((f-69)/12)
# progresión Am - F - C - G (4 compases cada uno, 2 beats... ) lenta
chords=[[45,52,57,60,64],[41,48,53,57,60],[48,55,60,64,67],[43,50,55,59,62]]
bar=4*beat*2
pad=np.zeros_like(t)
for k in range(int(DUR/bar)+1):
    c=chords[k%4]; s=int(k*bar*SR); e=min(len(t),int((k+1)*bar*SR)+SR)
    tt=t[s:e]-k*bar
    env=np.minimum(1,tt/1.5)*np.exp(-np.maximum(0,tt-bar)*3)
    for m in c:
        f=note(m)
        for det in (-0.12,0.12):
            pad[s:e]+=env*np.sin(2*np.pi*f*(1+det/100)*tt+rng.uniform(0,6))*0.05
            pad[s:e]+=env*0.3*np.sin(2*np.pi*2*f*(1+det/100)*tt)*0.05
# sub pulse (latido) en cada beat
sub=np.zeros_like(t)
for k in range(int(DUR/beat)):
    s=int(k*beat*SR); n=int(0.5*SR); tt=np.arange(n)/SR
    f=48*np.exp(-tt*6)+38
    amp=0.55 if k%2==0 else 0.3
    seg=amp*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*7)
    sub[s:s+n]+=seg[:len(sub[s:s+n])]
# tic de reloj (hi-hat suave) en corcheas
hat=np.zeros_like(t)
noise=rng.standard_normal(int(0.04*SR)); noise=np.diff(noise,prepend=0)
for k in range(int(DUR/(beat/2))):
    s=int(k*beat/2*SR); n=len(noise); tt=np.arange(n)/SR
    a=0.05 if k%2 else 0.025
    hat[s:s+n]+=(a*noise*np.exp(-tt*120))[:len(hat[s:s+n])]
# arpegio bajo en mono-synth
arp=np.zeros_like(t)
for k in range(int(DUR/(beat/2))):
    c=chords[int(k*beat/2/bar)%4]; m=c[[0,2,1,3][k%4]]+12
    s=int(k*beat/2*SR); n=int(beat/2*SR); tt=np.arange(n)/SR
    w=np.sign(np.sin(2*np.pi*note(m)*tt))*0.5+np.sin(2*np.pi*note(m)*tt)*0.5
    arp[s:s+n]+=(0.035*w*np.exp(-tt*9))[:len(arp[s:s+n])]
arp=lp(arp,0.08)
mix=pad+sub*0.6+hat+arp
fade=np.minimum(1,t/2)*np.minimum(1,(DUR-t)/3)
mix=mix*fade
mix=mix/np.max(np.abs(mix))*0.8
st=np.stack([mix,np.roll(mix,int(0.012*SR))],1)
w=wave.open("musica_dinero_sin_filtro.wav","wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((st*32767).astype(np.int16).tobytes()); w.close()
