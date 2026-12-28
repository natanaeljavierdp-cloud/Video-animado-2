import numpy as np,subprocess,sys
from scipy.signal import butter,sosfilt,sosfiltfilt,fftconvolve
from scipy.ndimage import minimum_filter1d,gaussian_filter1d,maximum_filter1d
from common import *
sr=48000;N=int(round(TOTAL*sr)); rng=np.random.default_rng(3)
def dec(f): return np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f,"-ar",str(sr),"-ac","1","-f","f32le","-"],capture_output=True).stdout,np.float32).astype(float)
def save(n,x):
    x=np.atleast_2d(x.T).T; subprocess.run(["ffmpeg","-v","error","-y","-f","f32le","-ar",str(sr),"-ac",str(x.shape[1]),"-i","-","-c:a","pcm_f32le",n],input=x.astype(np.float32).tobytes())
def kw(x):                     # ponderación K (BS.1770)
    import scipy.signal as S
    b=[1.53512485958697,-2.69169618940638,1.19839281085285];a=[1,-1.69065929318241,.73248077421585]
    return S.lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],S.lfilter(b,a,x,axis=0),axis=0)
def lufs(x,mode="I"):
    x=x if x.ndim==2 else x[:,None]; y=kw(x)**2; c=np.vstack([np.zeros(y.shape[1]),np.cumsum(y,0)]); w=int(.4*sr); h=int(.1*sr); i=np.arange(0,len(x)-w,h); p=((c[i+w]-c[i])/w).sum(1); l=-.691+10*np.log10(p+1e-12)
    if mode=="M": return l.max()
    g=p[l>-70]; r=-.691+10*np.log10(g.mean())-10; return -.691+10*np.log10(p[(l>-70)&(l>r)].mean())
# --- voz: solo silencios añadidos entre párrafos y volumen
v=dec("voz.mp3"); parts=[np.zeros(int(LEAD*sr))]; p=0
for c,d in INS:
    k=int(c*sr); w=int(.01*sr); q=k-int(.06*sr)+int(np.argmin(np.convolve(np.abs(v[k-int(.06*sr):k+int(.06*sr)]),np.ones(w)/w,"same")))
    s=v[p:q].copy(); s[-240:]*=np.linspace(1,0,240); 
    if p: s[:240]*=np.linspace(0,1,240)
    parts+= [s,np.zeros(int(d*sr))]; p=q
s=v[p:].copy(); s[:240]*=np.linspace(0,1,240); parts.append(s); v=np.concatenate(parts); v=np.pad(v,(0,max(0,N-len(v))))[:N]
st=lambda x:np.column_stack([x,x])
for _ in range(4):
    v*=10**((-14-lufs(st(v)))/20)
    # volumen automático (solo ganancia) para que los picos no saturen
    pk=maximum_filter1d(np.abs(v),int(.004*sr)); g=np.minimum(1,.80/np.maximum(pk,1e-9)); g=gaussian_filter1d(minimum_filter1d(g,int(.012*sr)),int(.002*sr)); v=v*g
print("voz LUFS",lufs(st(v)),"pico",np.abs(v).max(),"ganancia min dB",20*np.log10(g.min()))
# --- envolvente de sidechain
act=np.zeros(N)
for a in W: act[int(max(0,a[1]-.10)*sr):int((a[2]+.12)*sr)]=1
act=maximum_filter1d(act,int(.30*sr)); act=gaussian_filter1d(act,int(.05*sr))
# --- música original: suspenso en re menor
t=np.arange(N)/sr; n2f=lambda m:440*2**((m-69)/12)
def lp(x,f,o=2): return sosfilt(butter(o,f,fs=sr,output="sos"),x,axis=0)
def hp(x,f,o=2): return sosfilt(butter(o,f,"high",fs=sr,output="sos"),x,axis=0)
ir=rng.normal(size=(int(2.8*sr),2))*np.exp(-np.arange(int(2.8*sr))/sr*2.4)[:,None]; ir=lp(hp(ir,250),5000); ir/=np.sqrt((ir**2).sum(0))
rev=lambda x:np.column_stack([fftconvolve(x[:,i],ir[:,i])[:len(x)] for i in(0,1)])
m=np.zeros((N,2)); bar=60/76*4; CH=[[38,57,62,65],[34,58,62,65],[43,58,62,67],[33,57,61,64]]
for b in range(int(TOTAL/bar)+1):
    a=int(b*bar*sr); L=int((bar+1.6)*sr); e=min(N,a+L); 
    if a>=N: break
    tt=np.arange(e-a)/sr; env=np.clip(tt/1.4,0,1)*np.clip((bar+1.6-tt)/1.6,0,1); ch=CH[b//1%4] if b*bar<END-1 else CH[0]
    for j,nn in enumerate(ch):
        for det,pan in((-.06,.25),(.05,.75),(0,.5)):
            f=n2f(nn+det); w=sum(np.sin(2*np.pi*f*k*tt+rng.random()*6)/k**1.7 for k in range(1,7))*env*(.5 if j else .8)*(1+.12*np.sin(2*np.pi*.23*tt+j))
            m[a:e,0]+=w*(1-pan)*.1; m[a:e,1]+=w*pan*.1
    for q in range(8):                 # pulso de cuerda grave
        z=a+int(q*bar/8*sr); 
        if z>=min(N,int((END+.1)*sr)): break
        l=min(N-z,int(.32*sr)); u=np.arange(l)/sr; f=n2f(ch[0]+12); w=sum(np.sin(2*np.pi*f*k*u)/k for k in range(1,6))*np.exp(-u*11)*np.clip(u/.006,0,1); m[z:z+l]+=(w*(.24 if q%4==0 else .13))[:,None]
    for q,nn in enumerate([[74,69],[77,74],[74,70],[73,69]][b%4]):   # piano suave
        z=a+int((.5+q*2)*bar/4*sr); 
        if z>=N: break
        l=min(N-z,int(3*sr)); u=np.arange(l)/sr; f=n2f(nn); w=sum(np.sin(2*np.pi*f*k*(1+.0004*k*k)*u)/k**1.6*np.exp(-u*(1.3+.6*k)) for k in range(1,7))*np.clip(u/.004,0,1); m[z:z+l]+=(w*.17)[:,None]*np.array([.8,1.] if q else [1.,.8])
m=lp(m+.55*rev(m),6500); m*=(np.clip(t/.5,0,1)*np.clip((TOTAL-t)/2.6,0,1)**1.3)[:,None]
save("musica_original.wav",m/np.abs(m).max()*.8)
# --- efectos sintetizados
fx=np.zeros((N,2))
def put(x,at,lev=0):
    x=x if x.ndim==2 else st(x); x=x*10**((-32+lev-max(lufs(np.vstack([np.zeros((sr//2,2)),x,np.zeros((sr//2,2))]),"M"),-90))/20); a=int(at*sr)
    if a<0: x=x[-a:]; a=0
    x=x[:N-a]; fx[a:a+len(x)]+=x
def hit(d=1.6):
    u=np.arange(int(d*sr))/sr; f=46+90*np.exp(-u*16); ph=2*np.pi*np.cumsum(f)/sr; x=np.sin(ph)*np.exp(-u*3)+.45*np.sin(2*ph)*np.exp(-u*5)+.25*np.sin(3.02*ph)*np.exp(-u*8); x+=lp(rng.normal(size=len(u)),900)*np.exp(-u*32)*1.2; x=np.tanh(1.8*x); y=st(x); return y+.35*rev(y)
def whoosh(d=.55):
    u=np.linspace(0,1,int(d*sr)); n=rng.normal(size=(len(u),2)); o=np.zeros_like(n)
    for f,c in((500,.25),(1100,.45),(2300,.6),(3800,.72)): o+=sosfilt(butter(2,[f*.7,f*1.4],"band",fs=sr,output="sos"),n,axis=0)*np.exp(-((u-c)/.17)**2)[:,None]
    return o*np.sin(np.pi*u)[:,None]*np.column_stack([1.2-u,.3+u])
def paper(d=.4):
    k=int(d*sr); u=np.linspace(0,1,k); g=np.repeat(rng.random(k//500+1)**3,500)[:k]; return hp(lp(rng.normal(size=k)*gaussian_filter1d(g,60),7500),1100)*np.sin(np.pi*u)**.6
def tick(f=1500,d=.09): u=np.arange(int(d*sr))/sr; return (np.sin(2*np.pi*f*u)+.5*np.sin(2*np.pi*f*2.4*u))*np.exp(-u*60)
def thud(): u=np.arange(int(.4*sr))/sr; return np.sin(2*np.pi*(70+60*np.exp(-u*30))*u)*np.exp(-u*12)+lp(rng.normal(size=len(u)),1800)*np.exp(-u*45)*.6+.25*np.sin(2*np.pi*430*u)*np.exp(-u*22)
def chime(): u=np.arange(int(1.6*sr))/sr; y=st(sum(np.sin(2*np.pi*f*u)*np.exp(-u*k) for f,k in((587,3),(880,3.6),(1174,4.5),(1762,6)))*np.clip(u/.004,0,1)); return y+.4*rev(y)
put(hit(),FZ[0][0]+.0,0); put(hit(),FZ[1][0]+.0,0)
for a in S[1:9]: put(whoosh(),a-.12,-1)
put(whoosh(.8),T("trump")-.35,-3); put(paper(.5),S[2]+.1); put(paper(.45),T("prohíbe")-.05,-2)
for w in(T("consejo"),T("legítima")): put(thud(),w-.1,-2)
put(thud(),T("ataque")+.1,-1)
for i in range(5): put(thud(),W[124][1]-.35+i*.24+.3,-2)
for i in range(16): put(tick(1300+i*25),W[126][1]-.05+1.7*(i/16)**1.5,-7)
put(paper(.25),T("cuba",2)+.02,0); put(tick(900,.15),T("sellos"),-3); put(tick(900,.15),W[149][1],-3); put(paper(.55),W[154][1]-.25,1)
put(paper(.4),S[6]+.15); put(thud(),W[176][1],0); put(chime(),W[176][1]+.03,-4)
put(thud(),S[7]+.4,-2); put(thud(),S[7]+1.05,-2); put(chime(),T("donde")-.05,-2); put(whoosh(.7),END-.3,-2)
# --- niveles: bajo la voz = -16 dB música, -18 dB efectos; en pausas sube
mu=m*10**((-30-lufs(m[:int(END*sr)]))/20)
gm=10**((8*(1-act))/20)[:,None]; ge=10**((-2.6+10.6*(1-act))/20)[:,None]
M=mu*gm; E=fx*ge
sp=act>.98
print("musica bajo voz",round(lufs(M[sp]),1),"voz",round(lufs(st(v)[sp]),1),"| musica en pausas",round(lufs(M[act<.02]),1),"| efectos (momentáneo máx) bajo voz",round(lufs(E[sp],"M"),1))
mix=st(v)+M+E; pk=np.abs(mix).max(); g=min(1,.86/pk); print("mix LUFS",lufs(mix),"pico",pk,"g",g); save("mix.wav",mix*g); save("voz_final.wav",v)
