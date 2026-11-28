# Synthesizes royalty-free background music + subtle SFX (all generated here, no samples).
import numpy as np, subprocess, sys
from scipy.signal import butter, sosfilt
SR=44100; DUR=1986/30+4.5; N=int(DUR*SR); t=np.arange(N)/SR
rng=np.random.default_rng(3)
def note(f): return 440*2**((f-69)/12)
def lp(x,fc,o=2): return sosfilt(butter(o,fc,'low',fs=SR,output='sos'),x)
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x)
def hp(x,fc,o=2): return sosfilt(butter(o,fc,'high',fs=SR,output='sos'),x)
L=np.zeros(N); R=np.zeros(N)
# ---- music: warm pad D-Bm-G-A + soft arpeggio
chords=[[50,62,66,69,74],[47,59,62,66,71],[43,55,62,67,71],[45,57,61,64,69]]
CH=4.0
for ci in range(int(DUR/CH)+1):
    s=int(ci*CH*SR); e=min(N,int((ci*CH+CH+1.2)*SR))
    if s>=N: break
    tt=np.arange(e-s)/SR
    env=np.minimum(1,tt/1.2)*np.clip((CH+1.2-tt)/1.2,0,1)
    for k,m in enumerate(chords[ci%4]):
        f=note(m); a=.06 if k==0 else .035
        det=1+.0015*(k-2)
        w=np.sin(2*np.pi*f*tt)+.25*np.sin(2*np.pi*2*f*tt)+.08*np.sin(2*np.pi*3*f*tt)
        w2=np.sin(2*np.pi*f*det*tt+1)
        L[s:e]+=a*env*w; R[s:e]+=a*env*(.7*w+.3*w2)
    # arpeggio (bell-like plucks), 8th notes at 76 bpm-ish feel
    arp=[chords[ci%4][i] + 12 for i in (1,2,3,4,3,2,1,2)]
    for j,m in enumerate(arp):
        ps=int((ci*CH+j*.5)*SR); pe=min(N,ps+int(1.6*SR))
        if ps>=N: break
        tp=np.arange(pe-ps)/SR; f=note(m)
        pl=(np.sin(2*np.pi*f*tp)+.3*np.sin(2*np.pi*2*f*tp))*np.exp(-tp*3.2)*.022
        pan=.5+.3*np.sin(j)
        L[ps:pe]+=pl*(1-pan)*2*.6; R[ps:pe]+=pl*pan*2*.6
# simple reverb: a few delays
def verb(x):
    y=x.copy()
    for d,g in [(.031,.35),(.047,.3),(.073,.25),(.113,.2),(.167,.15),(.241,.1)]:
        n=int(d*SR); y[n:]+=g*x[:-n]
    return y
L=verb(L); R=verb(R[::-1])[::-1]*0+verb(R)
mfade=np.minimum(1,t/2.5)*np.clip((DUR-t)/2.5,0,1)
# duck music under the voice
v=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',sys.argv[1],'-ar',str(SR),'-ac','1','-f','f32le','-'],capture_output=True).stdout,dtype=np.float32)
vv=np.zeros(N); vv[:min(N,len(v))]=np.abs(v[:N])
envv=lp(vv,3); envv=envv/envv.max()
duck=1-.45*np.clip(envv*4,0,1)
gm=mfade*duck*0.55
L*=gm; R*=gm
# ---- SFX
def add(sig,at,gain,pan=.5):
    s=int(at*SR); e=min(N,s+len(sig)); L[s:e]+=sig[:e-s]*gain*(1-pan)*2*.7; R[s:e]+=sig[:e-s]*gain*pan*2*.7
def whoosh(d=.7):
    n=int(d*SR); x=rng.standard_normal(n); tt=np.arange(n)/n
    out=np.zeros(n); seg=n//24
    for i in range(24):
        fc=300+2500*np.sin(np.pi*i/24)
        ch=bp(x[max(0,i*seg-2000):(i+1)*seg],fc*.6,fc*1.4)[-seg:]
        out[i*seg:(i+1)*seg]=ch
    return out*np.sin(np.pi*tt)**2
def page():
    n=int(.45*SR); out=np.zeros(n)
    for k in range(7):
        s=int(rng.uniform(0,.32)*SR); m=int(rng.uniform(.015,.05)*SR)
        b=hp(rng.standard_normal(m),1800)*np.hanning(m)*rng.uniform(.4,1)
        out[s:s+m]+=b[:n-s-0] if s+m<=n else b[:n-s]
    sw=hp(rng.standard_normal(n),900)*np.sin(np.pi*np.arange(n)/n)**3*.4
    return out+sw
for at in [9.75,22.2,37.5,47.65,51.4,54.85,60.75]: add(whoosh(),at,.16,.5)
for at in [10.15,12.45,27.85,43.25,58.2]: add(page(),at,.11,.55)
add(page(),55.9,.09,.45); add(page(),56.25,.08,.5)
# crickets 22.4-37.6
for c,(f0,pan) in enumerate([(4300,.3),(4750,.7)]):
    at=22.6+c*.37
    while at<37.2:
        for k in range(3):
            n=int(.028*SR); tt=np.arange(n)/SR
            ch=np.sin(2*np.pi*f0*tt)*np.sin(np.pi*tt/.028)*(.6+.4*np.sin(2*np.pi*55*tt))
            add(ch,at+k*.045,.012*min(1,(at-22.4)/1.5)*min(1,(37.6-at)/1.0),pan)
        at+=rng.uniform(.7,1.1)
# wind 37.6-47.8
s=int(37.6*SR); e=int(47.9*SR); n=e-s; tt=np.arange(n)/SR
w=bp(rng.standard_normal(n),250,900)*(.6+.4*np.sin(2*np.pi*.23*tt)+.2*np.sin(2*np.pi*.61*tt))
w*=np.minimum(1,tt/1.2)*np.clip((n/SR-tt)/1.2,0,1)
w2=bp(rng.standard_normal(n),300,1100)*(.6+.4*np.sin(2*np.pi*.19*tt+2))
w2*=np.minimum(1,tt/1.2)*np.clip((n/SR-tt)/1.2,0,1)
L[s:e]+=w*.05; R[s:e]+=w2*.05
out=np.stack([L,R],1)
print('peak',np.abs(out).max(),'rms dB',20*np.log10(np.sqrt((out**2).mean())))
out=out/max(1,np.abs(out).max()/0.9)
out.astype(np.float32).tofile(sys.argv[2])
