import numpy as np, wave, subprocess, sys, os, math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from timeline import *
SR=48000; N=int(END*SR)+SR//2
rng=np.random.default_rng(7)
def tt(n): return np.arange(n)/SR
def add(buf,sig,t0,g=1.0):
    i=int(t0*SR)
    if i>=len(buf): return
    j=min(len(buf),i+len(sig)); buf[i:j]+=sig[:j-i]*g
def lp(x,a):  # filtro paso bajo simple 1 polo
    y=np.empty_like(x); s=0.0
    for i in range(len(x)): s+=a*(x[i]-s); y[i]=s
    return y
def lpf(x,fc):
    from numpy.fft import rfft,irfft,rfftfreq
    X=rfft(x); f=rfftfreq(len(x),1/SR); X*=1/(1+(f/fc)**4); return irfft(X,len(x))
def hpf(x,fc):
    from numpy.fft import rfft,irfft,rfftfreq
    X=rfft(x); f=rfftfreq(len(x),1/SR); X*=1/(1+(fc/np.maximum(f,1))**4); return irfft(X,len(x))
def note(f): return 440*2**((f-69)/12)

# ---------------- música ----------------
mus=np.zeros(N)
bpm=108; beat=60/bpm; bar=beat*4
prog=[[48,52,55,60],[43,47,50,55],[45,48,52,57],[41,45,48,53]]  # C G Am F
nb=int(END/bar)+2
for b in range(nb):
    ch=prog[b%4]; t0=b*bar
    # pad
    n=int(bar*SR); x=tt(n)
    env=np.minimum(1,x/0.4)*np.minimum(1,(bar-x)/0.5)
    pad=sum(np.sin(2*np.pi*note(m+12)*x)+0.3*np.sin(2*np.pi*note(m+12)*2.001*x) for m in ch[1:])*env*0.05
    add(mus,pad,t0)
    # bajo
    for k in (0,2):
        n=int(beat*1.8*SR); x=tt(n)
        bs=np.sin(2*np.pi*note(ch[0]-12)*x)*np.exp(-x*3)*0.22
        add(mus,bs,t0+k*beat)
    # arpegio (corcheas)
    seq=[ch[0]+12,ch[1]+12,ch[2]+12,ch[3]+12,ch[2]+12,ch[1]+12,ch[3]+12,ch[2]+24]
    for k in range(8):
        n=int(0.5*SR); x=tt(n); fq=note(seq[k]+12)
        pl=(np.sin(2*np.pi*fq*x)+0.25*np.sin(2*np.pi*fq*3*x)*np.exp(-x*20))*np.exp(-x*7)*0.09
        add(mus,pl,t0+k*beat/2)
    # percusión suave
    for k in range(4):
        if k in (0,2):
            n=int(0.25*SR); x=tt(n); fq=110*np.exp(-x*25)+45
            kick=np.sin(2*np.pi*np.cumsum(fq)/SR)*np.exp(-x*14)*0.35
            add(mus,kick,t0+k*beat)
        else:
            n=int(0.2*SR); x=tt(n)
            sn=hpf(rng.standard_normal(n),1500)*np.exp(-x*22)*0.06
            add(mus,sn,t0+k*beat)
    for k in range(8):
        n=int(0.06*SR); x=tt(n)
        add(mus,hpf(rng.standard_normal(n),6000)*np.exp(-x*60)*(0.05 if k%2 else 0.03),t0+k*beat/2)
mus*=np.minimum(1,tt(N)/1.0)
mus*=np.clip((END-tt(N))/1.2,0,1)

# ---------------- efectos ----------------
fx=np.zeros(N)
def whoosh(dur=0.7,g=0.5,up=True):
    n=int(dur*SR); x=tt(n); s=rng.standard_normal(n)
    env=np.sin(np.pi*x/dur)**2
    # barrido de filtro por bloques
    out=np.zeros(n); blk=1024
    for i in range(0,n,blk):
        u=i/n; fc=(400+3500*u) if up else (3900-3500*u)
        out[i:i+blk]=lpf(s[i:i+blk+0],fc)[:len(out[i:i+blk])] if False else 0
    out=lpf(s,1800)*0.6+hpf(lpf(s,5000),800)*0.4*np.linspace(0,1,n)
    return out*env*g
def click(g=0.8):
    n=int(0.09*SR); x=tt(n)
    a=hpf(rng.standard_normal(n),2500)*np.exp(-x*300)
    b=np.sin(2*np.pi*1800*x)*np.exp(-x*120)*0.5
    c=np.sin(2*np.pi*240*x)*np.exp(-x*60)*0.6
    s=a+b+c; s2=np.zeros(int(0.13*SR)); s2[:n]+=s; s2[int(0.035*SR):int(0.035*SR)+n]+=s*0.6
    return s2*g
def pop(g=0.4,f0=600):
    n=int(0.14*SR); x=tt(n); fq=f0*(1+2.5*np.exp(-x*60))
    return np.sin(2*np.pi*np.cumsum(fq)/SR)*np.exp(-x*30)*g
def ding(g=0.25):
    n=int(0.6*SR); x=tt(n)
    return (np.sin(2*np.pi*1568*x)+0.5*np.sin(2*np.pi*2349*x))*np.exp(-x*7)*g
def tick(g=0.15):
    n=int(0.03*SR); x=tt(n); return hpf(rng.standard_normal(n),3000)*np.exp(-x*250)*g
def sweep(f0,f1,dur,g):
    n=int(dur*SR); x=tt(n); fq=f0*(f1/f0)**(x/dur)
    return np.sin(2*np.pi*np.cumsum(fq)/SR)*np.sin(np.pi*x/dur)*g

# apagón del barrio (clics en cadena) y re-encendido final
for hi in range(8): add(fx,tick(0.18),HOUSE_OFF0+HOUSE_DT*hi)
for hi in range(8): add(fx,tick(0.14),HOUSE_ON0+HOUSE_ON_DT*hi)
# transiciones suaves
for s in SHOTS[:-1]: add(fx,whoosh(0.55,0.12),s[2]-0.3)
# inversor cae y baterías aparecen
add(fx,pop(0.45,300),INVERTER_DROP+0.27); add(fx,pop(0.2,300),INVERTER_DROP+0.55)
for tb in BAT_POP: add(fx,pop(0.35,700),tb+0.05)
# se desarma (whoosh fuerte)
add(fx,whoosh(1.1,0.75),T_EXPLODE-0.15)
for i in range(1,len(EXPLODE_ORDER)): add(fx,whoosh(0.35,0.12),explode_start(i))
# apagón / vuelve la luz
add(fx,sweep(320,70,0.9,0.35),T_POLE_OFF)
add(fx,sweep(90,420,0.8,0.3),T_POLE_ON-0.1)
# clic del relé
add(fx,click(0.9),T_CLICK1+0.12); add(fx,click(0.9),T_CLICK2+0.05)
# zumbido de transistores
a,b=TRANSISTOR_ON; n=int((b-a)*SR); x=tt(n)
hum=(np.sin(2*np.pi*120*x)+0.4*np.sin(2*np.pi*240*x)+0.2*np.sin(2*np.pi*360*x))*(0.7+0.3*np.sin(2*np.pi*8*x))
hum*=np.minimum(1,x/0.4)*np.minimum(1,(b-a-x)/0.4)*0.07
add(fx,hum,a)
# checks y aparatos
for tci in (31.6,52.9): add(fx,ding(0.22),tci)
for i,ti in enumerate(ITEMS_T):
    add(fx,pop(0.35,500),ti+0.12)
    if i<4: add(fx,ding(0.16),ti+0.4)
add(fx,sweep(600,150,1.4,0.2),63.25)
# conteo de voltaje / carga
add(fx,sweep(300,900,1.2,0.08),50.55); add(fx,sweep(250,700,2.4,0.06),20.8); add(fx,sweep(250,700,1.6,0.06),67.95)
# rearmado con pops
for nm in REARM_ORDER: add(fx,pop(0.45,650 if nm!='cover' else 420),rearm_land(nm))
# cronómetro
for k in range(5): add(fx,tick(0.12),29.45+k*0.18)

# ---------------- voz ----------------
U="/root/.claude/uploads/56cebff2-480d-5971-bccd-424e59a70663/"
vf=[f for f in os.listdir(U) if f.endswith(".mp3")][0]
raw=subprocess.run(["ffmpeg","-v","error","-i",U+vf,"-f","f32le","-ac","1","-ar",str(SR),"-"],capture_output=True).stdout
voice=np.frombuffer(raw,np.float32).astype(np.float64)
vbuf=np.zeros(N); vbuf[:min(N,len(voice))]=voice[:N]
vbuf/= (np.max(np.abs(vbuf))+1e-9); vbuf*=0.85
# ducking de la música bajo la voz
env=np.abs(vbuf); k=int(0.25*SR); env=np.convolve(env,np.ones(k)/k,'same'); env=env/ (env.max()+1e-9)
duck=1-0.45*np.clip(env*4,0,1)
mix=vbuf + mus*0.16*duck + fx*0.55
mix/= max(1.0,np.max(np.abs(mix))/0.97)
st=np.stack([mix,mix],1)
with wave.open(sys.argv[1],"wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st*32767).astype(np.int16).tobytes())
print("audio ok",N/SR)
