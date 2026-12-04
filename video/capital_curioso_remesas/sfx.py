import numpy as np, json, wave, sys
sys.argv=['x','none']
import importlib.util
spec=importlib.util.spec_from_file_location('R','render.py'); R=importlib.util.module_from_spec(spec)
import io, contextlib
with contextlib.redirect_stderr(io.StringIO()): spec.loader.exec_module(R)
K=R.K; SC=R.SCENES
SR=44100; N=int(SR*(R.DUR+0.5)); out=np.zeros(N)
rng=np.random.default_rng(1)
def env(n,a=0.005,d=0.3):
    t=np.arange(n)/SR; return np.minimum(1,t/a)*np.exp(-t/d)
def add(sig,t,g=1.0):
    i=int(t*SR); j=min(N,i+len(sig)); out[i:j]+=sig[:j-i]*g
def lp(x,a):
    y=np.zeros_like(x); s=0
    for i in range(len(x)): s+=a*(x[i]-s); y[i]=s
    return y
def whoosh(d=0.5):
    n=int(SR*d); t=np.arange(n)/SR; x=rng.standard_normal(n)
    # sweep: moving one-pole lowpass cutoff
    a=0.02+0.25*np.sin(np.pi*t/d)**2
    y=np.zeros(n); s=0
    for i in range(n): s+=a[i]*(x[i]-s); y[i]=s
    return y*np.sin(np.pi*t/d)**1.5*1.6
def bell(f=1318.5,d=1.2):
    n=int(SR*d); t=np.arange(n)/SR
    s=sum(a*np.sin(2*np.pi*f*m*t)*np.exp(-t/(d*dd)) for m,a,dd in [(1,1,.5),(2.76,.4,.25),(5.4,.2,.12),(0.5,.3,.6)])
    return s*np.minimum(1,t/0.002)*0.35
def jingle():
    s=np.zeros(int(SR*1.6))
    for k,(f,dt) in enumerate([(1568,0),(1760,.12),(2093,.24),(1760,.36),(2637,.5)]):
        b=bell(f,0.9); i=int(dt*SR); s[i:i+len(b)]+=b[:len(s)-i]
    # sleigh bell shimmer
    n=int(SR*0.8); sh=rng.standard_normal(n); sh=sh-lp(sh,0.6); s[:n]+=sh*env(n,0.01,0.25)*0.12
    return s*0.8
def tick():
    n=int(SR*0.03); t=np.arange(n)/SR
    return np.sin(2*np.pi*2400*t)*np.exp(-t/0.006)*0.5
def pop():
    n=int(SR*0.12); t=np.arange(n)/SR
    f=900-600*t/0.12
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/0.03)*0.6
def stamp_s(g=1.0):
    n=int(SR*0.35); t=np.arange(n)/SR
    thump=np.sin(2*np.pi*np.cumsum(110-60*t/0.35)/SR)*np.exp(-t/0.07)
    x=rng.standard_normal(n); crack=lp(x,0.3)*np.exp(-t/0.02)
    return (thump*0.9+crack*0.8)*g
def cash():
    s=np.zeros(int(SR*1.0))
    n=int(SR*0.18); x=rng.standard_normal(n); r=(x-lp(x,0.5))*env(n,0.002,0.05)*0.4
    for k in range(3): s[int(k*0.05*SR):int(k*0.05*SR)+n]+=r
    b=bell(2637,0.8); b[:26460]+=bell(3520,0.6)*0.6; s[int(0.17*SR):int(0.17*SR)+len(b)]+=b[:len(s)-int(0.17*SR)]
    return s
def ding():
    return bell(1760,0.9)*0.9+np.concatenate([np.zeros(int(SR*.09)),bell(2637,0.9)*0.7])[:len(bell(1760,0.9))]
def err():
    n=int(SR*0.18); t=np.arange(n)/SR
    return np.sign(np.sin(2*np.pi*180*t))*np.exp(-t/0.06)*0.18
add(jingle(),0.1,0.8)
add(whoosh(0.6),0.45,0.5)
for b in SC[1:-1]: add(whoosh(0.5),b-0.3,0.6)
add(pop(),0.3,0.6); add(pop(),1.5,0.6)
for i in range(10): add(tick(),K['millones']+i*0.12+1.3,0.25)
add(stamp_s(1.0),K['cuidado']+0.12,0.9)
add(pop(),K['regla']-0.15,0.7); add(pop(),K['costar']-0.1,0.6)
add(whoosh(0.3),K['y2026']+0.1,0.3)
for i in range(12): add(tick(),SC[1]+0.15+i*0.13,0.35)
add(stamp_s(0.9),K['uno']-0.05,0.8)
add(pop(),K['envios']-0.15,0.6); add(pop(),K['solo']-0.1,0.6)
for kk in ['efectivo1','giro','cheque']:
    add(pop(),K[kk]-0.12,0.6); add(err(),K[kk]+0.25,0.7)
add(cash(),K['m300']-0.1,0.7)
for i in range(10): add(tick(),K['m300']-0.1+i*0.06,0.3)
for i in range(8): add(tick(),K['pagas3']+i*0.06,0.35)
add(err(),K['imp3'],0.6)
add(pop(),K['banco1']-0.15,0.6); add(pop(),K['tarjeta1']-0.15,0.6)
add(ding(),K['cero']-0.05,0.6)
add(jingle(),K['familia2']-0.1,0.55)
add(pop(),SC[3]+0.05,0.6)
add(whoosh(0.4),K['dividir'],0.4)
for i in range(4): add(stamp_s(0.6),K['nosalva']+i*0.22,0.55)
add(pop(),K['mexico']-0.15,0.6); add(pop(),K['efectivo2']-0.15,0.5); add(pop(),K['tarjeta2']-0.15,0.6)
add(cash(),K['cargarlo'],0.6)
add(whoosh(0.6),K['enviarlo'],0.45)
add(pop(),K['transf']-0.1,0.5); add(ding(),K['sin']-0.05,0.6)
add(whoosh(0.4),K['compara']-0.3,0.3)
add(pop(),K['tipo']-0.1,0.6); add(pop(),K['comision']-0.1,0.6)
add(stamp_s(0.8),K['ahi']-0.1,0.6)
for kk in ['ef3','banco3','app']: add(pop(),K[kk]-0.1,0.7)
add(pop(),K['teleo']-0.1,0.7); add(jingle(),K['teleo'],0.5)
out=out/max(1,np.abs(out).max()/0.9)
d=(np.clip(out,-1,1)*32767).astype(np.int16)
w=wave.open('sfx.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes()); w.close()
print('ok')
