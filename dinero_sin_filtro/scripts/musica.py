# Pista original de tensión cinematográfica (sintetizada, libre de derechos). Salida: WAV estéreo 44.1k.
import numpy as np, wave, sys
sr=44100; D=62.0; n=int(sr*D); t=np.arange(n)/sr
rng=np.random.default_rng(7)
bpm=96; beat=60/bpm; bar=4*beat
def note(m): return 440*2**((m-69)/12)
def env_adsr(L,a,r):
    e=np.ones(L); A=int(a*sr); R=int(r*sr)
    e[:A]=np.linspace(0,1,A); e[-R:]*=np.linspace(1,0,R); return e
def saw_soft(f,tt,nh=10,roll=1.6):
    s=np.zeros_like(tt)
    for k in range(1,nh+1): s+=np.sin(2*np.pi*f*k*tt)/k**roll
    return s
L=np.zeros(n); Rch=np.zeros(n)
# Progresión (Am, F, C, Em) cada 2 compases
prog=[[57,60,64],[53,57,60],[48,55,60],[52,55,59]]
seg=2*bar; i=0; pos=0.0
while pos<D:
    ch=prog[i%4]; a=int(pos*sr); b=min(n,int((pos+seg+1.0)*sr)); tt=t[a:b]-pos
    e=env_adsr(b-a,1.2,1.2)
    for j,m in enumerate(ch):
        for det,pan in ((-0.12,0.2),(0.12,0.8)):
            s=saw_soft(note(m)*2**(det/12),tt)*e*0.05
            L[a:b]+=s*(1-pan); Rch[a:b]+=s*pan
    # sub
    sub=np.sin(2*np.pi*note(ch[0]-24)*tt)*e*0.22
    L[a:b]+=sub; Rch[a:b]+=sub
    pos+=seg; i+=1
# Ostinato de bajo pulsante en corcheas desde 2s
k=0; tp=2.0
while tp<D-1:
    ch=prog[int(tp//seg)%4]; f=note(ch[0]-12)
    a=int(tp*sr); Lp=int(beat/2*sr*0.9); tt=np.arange(Lp)/sr
    s=saw_soft(f,tt,6,2.0)*np.exp(-tt*9)*(0.16 if k%2==0 else 0.10)
    L[a:a+Lp]+=s; Rch[a:a+Lp]+=s; tp+=beat/2; k+=1
# Tic tac de reloj (semicorcheas suaves)
tp=4.0; k=0
while tp<D-1:
    a=int(tp*sr); Lp=int(0.02*sr); nz=rng.standard_normal(Lp)*np.exp(-np.arange(Lp)/sr*300)
    nz=np.diff(np.concatenate([[0],nz]))  # brillante
    g=0.035 if k%4==0 else 0.015
    L[a:a+Lp]+=nz*g*0.7; Rch[a:a+Lp]+=nz*g; tp+=beat/4; k+=1
# Golpes graves al inicio de cada progresión
pos=0.0
while pos<D:
    a=int(pos*sr); Lp=int(1.5*sr); tt=np.arange(Lp)/sr
    hit=np.sin(2*np.pi*(45+60*np.exp(-tt*25))*tt)*np.exp(-tt*3)*0.35
    L[a:a+Lp]+=hit[:n-a]; Rch[a:a+Lp]+=hit[:n-a]; pos+=4*seg
# Fade in/out
fe=np.ones(n); fe[:int(1.5*sr)]=np.linspace(0,1,int(1.5*sr)); fe[-int(3*sr):]=np.linspace(1,0,int(3*sr))
st=np.stack([L*fe,Rch*fe],1); st/=np.abs(st).max()*1.12
w=wave.open(sys.argv[1],"wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
w.writeframes((st*32767).astype(np.int16).tobytes()); w.close()
