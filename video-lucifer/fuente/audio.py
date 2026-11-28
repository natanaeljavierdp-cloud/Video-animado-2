import numpy as np, subprocess, wave
SR=44100; TOT=87.9667+4.5; N=int(TOT*SR)+SR//10
rng=np.random.default_rng(7)
voice=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','/root/.claude/uploads/cc260979-9e3a-5b3d-a422-3364797fa1ba/e01eaed3-content_11.mp3','-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout,dtype=np.float32).astype(np.float64)
t=np.arange(N)/SR
def midi(m): return 440*2**((m-69)/12)
# --- music: soft pad progression D - A - Bm - G (4 s each chord), + gentle bell arpeggio
chords=[[50,57,62,66,69],[45,57,61,64,69],[47,54,62,66,71],[43,55,62,67,71]]
music=np.zeros(N)
CH=4.0
for k in range(int(TOT/CH)+2):
    ch=chords[k%4]; s0=k*CH; a=int(s0*SR); b=min(N,int((s0+CH+1.5)*SR))
    if a>=N: break
    tt=np.arange(b-a)/SR; env=np.minimum(1,tt/1.2)*np.minimum(1,np.maximum(0,(CH+1.5-tt)/1.5))
    for j,m in enumerate(ch):
        f=midi(m); ph=rng.uniform(0,6.28)
        w=np.sin(2*np.pi*f*tt+ph)+0.35*np.sin(2*np.pi*2*f*tt+ph)*0.5+0.15*np.sin(2*np.pi*f*1.003*tt)
        music[a:b]+=w*env*(0.10 if j==0 else 0.06)
    # arpeggio bells (eighths at 0.5s)
    for n in range(8):
        m=ch[1+(n%4)]+12; st=int((s0+n*0.5)*SR); L=int(1.6*SR)
        if st+L>N: continue
        tt2=np.arange(L)/SR; e=np.exp(-tt2*3.2)*np.minimum(1,tt2/0.01)
        f=midi(m); music[st:st+L]+=0.035*e*(np.sin(2*np.pi*f*tt2)+0.3*np.sin(2*np.pi*2.01*f*tt2))
# soften: simple one-pole lowpass
def lp(x,fc):
    a=np.exp(-2*np.pi*fc/SR); y=np.empty_like(x); acc=0.0
    import scipy.signal as ss
    return ss.lfilter([1-a],[1,-a],x)
music=lp(music,2500)
music/=np.max(np.abs(music))
# ducking envelope from voice
vpad=np.zeros(N); vpad[:len(voice)]=voice
win=int(0.05*SR); env=np.sqrt(np.convolve(vpad**2,np.ones(win)/win,'same'))
import scipy.signal as ss
env=ss.lfilter([1-np.exp(-1/(0.25*SR))],[1,-np.exp(-1/(0.25*SR))],env)
duck=np.where(env>0.02,1.0,0.0); duck=ss.lfilter([1-np.exp(-1/(0.3*SR))],[1,-np.exp(-1/(0.3*SR))],duck)
mg=10**(-25/20)*(1-0.35*duck)  # ~-25 dB, ducks further under voice
fade=np.minimum(1,t/1.5)*np.clip((TOT-t)/3.0,0,1)
music*=mg*fade
# --- sfx
sfx=np.zeros(N)
def add(x,at,g):
    s=int(at*SR); e=min(N,s+len(x)); sfx[s:e]+=g*x[:e-s]
def page():
    L=int(0.35*SR); tt=np.arange(L)/SR; n=rng.standard_normal(L)
    n=ss.lfilter(*ss.butter(2,[1500/(SR/2),7000/(SR/2)],'band'),n)
    e=np.sin(np.pi*np.minimum(1,tt/0.3))**2*np.exp(-tt*4); return n*e
def whoosh(d=0.6):
    L=int(d*SR); tt=np.arange(L)/SR; n=rng.standard_normal(L); out=np.zeros(L)
    # sweep via chunks
    for i in range(0,L,512):
        fc=300+2500*(i/L); seg=n[i:i+1024]
    b,a=ss.butter(2,[400/(SR/2),3000/(SR/2)],'band'); out=ss.lfilter(b,a,n)
    e=np.sin(np.pi*tt/d)**2; return out*e
def shimmer(d=1.6):
    L=int(d*SR); tt=np.arange(L)/SR; x=np.zeros(L)
    for k,f in enumerate([1760,2217,2637,3520,4186]):
        st=k*0.06; e=np.where(tt>st,np.exp(-(tt-st)*3)*np.minimum(1,(tt-st)/0.01),0)
        x+=np.sin(2*np.pi*f*tt)*e
    return x/5
def pop():
    L=int(0.12*SR); tt=np.arange(L)/SR; f=700*np.exp(-tt*12)+300
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*35)
for f0 in [5.45,6.15,6.85,7.55,8.3,9.1]: add(page(),f0+0.05,0.35)
for s in [4.85,10.55,16.3,22.5,27.6,39.75,55.05,68.4,77.4,84.05]: add(whoosh(),s-0.15,0.10)
add(shimmer(),24.4,0.22); add(shimmer(),14.3,0.10); add(shimmer(),64.6,0.12); add(shimmer(),72.85,0.12); add(shimmer(),85.0,0.10)
for s in [0.05,51.44,62.95,74.9]: add(pop(),s,0.15)
add(page(),47.9,0.25); add(page(),40.1,0.3)  # scroll / writing
mix=vpad+music+sfx
pk=np.max(np.abs(mix)); 
if pk>0.97: mix*=0.97/pk
print('peak',pk,'music rms dB',20*np.log10(np.sqrt(np.mean(music**2))+1e-9),'voice rms dB',20*np.log10(np.sqrt(np.mean(voice**2))))
st=np.repeat((mix*32767).astype(np.int16)[:,None],2,axis=1)
w=wave.open('mix.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes(st.tobytes());w.close()
