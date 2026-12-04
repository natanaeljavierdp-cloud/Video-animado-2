import numpy as np, wave
SR=48000
def save(name,x):
    x=np.clip(x,-1,1); st=np.stack([x,x],1) if x.ndim==1 else x
    with wave.open(name,'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype('<i2').tobytes())
def lp(x,a):  # one-pole lowpass
    from scipy.signal import lfilter
    return lfilter([a],[1,-(1-a)],x)
rng=np.random.default_rng(7)
# ---------- MUSIC (64 s, 90 bpm) ----------
D=64.0; n=int(D*SR); t=np.arange(n)/SR
bpm=90; beat=60/bpm
def saw(f,t): return 2*((t*f)%1)-1
chords=[[57,60,64],[53,57,60],[48,52,55],[55,59,62]]  # Am F C G (midi)
mf=lambda m:440*2**((m-69)/12)
L=np.zeros(n); R=np.zeros(n)
bar=beat*4
# pad
for i in range(int(D/bar)+1):
    ch=chords[i%4]; s0=int(i*bar*SR); s1=min(n,int((i+1)*bar*SR)+SR//2)
    if s0>=n: break
    tt=np.arange(s1-s0)/SR
    env=np.minimum(1,tt/1.2)*np.minimum(1,np.maximum(0,(s1-s0)/SR-tt)/0.6)
    for m in ch:
        f=mf(m-12)
        sig=saw(f*1.003,tt)+saw(f*0.997,tt+0.3)
        L[s0:s1]+=0.05*env*sig; R[s0:s1]+=0.05*env*saw(f*1.006,tt+0.1)
L=lp(L,0.035); R=lp(R,0.035)
# drone
dr=0.18*np.sin(2*np.pi*55*t)+0.08*np.sin(2*np.pi*82.4*t)
dr*=0.7+0.3*np.sin(2*np.pi*t/8)
# heartbeat sub pulse each beat
pulse=np.zeros(n)
for k in range(int(D/beat)):
    s=int(k*beat*SR); m=int(0.35*SR); tt=np.arange(m)/SR
    if s+m>n: break
    f=60*np.exp(-tt*6)+38
    pulse[s:s+m]+=(0.45 if k%2==0 else 0.25)*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*9)
# ticking clock hats (8ths)
hat=np.zeros(n); hp=lambda x:x-lp(x,0.3)
for k in range(int(D/(beat/2))):
    s=int(k*beat/2*SR); m=int(0.05*SR)
    if s+m>n: break
    hat[s:s+m]+=(0.09 if k%2 else 0.05)*hp(rng.standard_normal(m))*np.exp(-np.arange(m)/SR*90)
# arpeggio pluck (sparse, 16ths in second half of each bar)
arp=np.zeros(n)
for i in range(int(D/bar)):
    ch=chords[i%4]
    for j in range(8):
        s=int((i*bar+bar/2+j*beat/4)*SR); m=int(0.25*SR)
        if s+m>n: break
        f=mf(ch[j%3]+12); tt=np.arange(m)/SR
        arp[s:s+m]+=0.05*np.sin(2*np.pi*f*tt)*np.exp(-tt*14)
arp=np.convolve(arp,np.r_[1,np.zeros(int(beat*0.75*SR)-1),0.35],mode='full')[:n]
fade=np.minimum(1,t/2.5)*np.minimum(1,(D-t)/3)
ML=(L+dr+pulse+hat+arp*0.9)*fade; MR=(R+dr+pulse+hat*0.8+arp*0.6)*fade
mx=np.max(np.abs(np.r_[ML,MR])); ML/=mx*1.12; MR/=mx*1.12
save('musica_dinero_sin_filtro.wav',np.stack([ML,MR],1))
# ---------- SFX ----------
def env_exp(m,k): return np.exp(-np.arange(m)/SR*k)
m=int(1.4*SR); tt=np.arange(m)/SR
f=70*np.exp(-tt*3)+30
boom=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*2.8)+0.35*lp(rng.standard_normal(m),0.02)*np.exp(-tt*6)
save('sfx_boom.wav',0.95*boom/np.max(np.abs(boom)))
m=int(0.7*SR); tt=np.arange(m)/SR
nz=rng.standard_normal(m); w=np.sin(np.pi*tt/0.7)**2
from scipy.signal import butter,lfilter
out=np.zeros(m)
for k in range(0,m,480):
    fc=300+3500*(k/m); b,a=butter(2,[fc/(SR/2)*0.6,min(0.99,fc/(SR/2)*1.6)],'band')
    out[k:k+480]=lfilter(b,a,nz[max(0,k-2000):k+480])[-len(nz[k:k+480]):]
save('sfx_whoosh.wav',0.8*out*w/np.max(np.abs(out*w)))
m=int(0.06*SR); tt=np.arange(m)/SR
tick=np.sin(2*np.pi*2400*tt)*env_exp(m,80)+0.4*hp(rng.standard_normal(m))*env_exp(m,150)
save('sfx_tick.wav',0.7*tick/np.max(np.abs(tick)))
m=int(0.5*SR); tt=np.arange(m)/SR
st=0.9*lp(rng.standard_normal(m),0.15)*env_exp(m,25)+0.8*np.sin(2*np.pi*np.cumsum(120*np.exp(-tt*8)+50)/SR)*env_exp(m,10)
save('sfx_stamp.wav',0.95*st/np.max(np.abs(st)))
m=int(0.25*SR); tt=np.arange(m)/SR
coin=(np.sin(2*np.pi*1800*tt)+0.6*np.sin(2*np.pi*2700*tt))*env_exp(m,18)
save('sfx_coin.wav',0.5*coin/np.max(np.abs(coin)))
print("ok")
