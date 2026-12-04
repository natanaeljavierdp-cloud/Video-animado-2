# Efectos sutiles sintetizados: golpe grave, whoosh, tic de contador, sello, pop, check.
import numpy as np, wave, sys
sr=48000; D=51.8; n=int(sr*D); out=np.zeros(n); rng=np.random.default_rng(1)
def add(t0,x,g):
    a=int(t0*sr); b=min(n,a+len(x)); out[a:b]+=x[:b-a]*g
def tt(d): return np.arange(int(d*sr))/sr
def boom():
    t=tt(1.6); return np.sin(2*np.pi*(38+70*np.exp(-t*18))*t)*np.exp(-t*2.6)+rng.standard_normal(len(t))*np.exp(-t*30)*0.3
def lp(x,k):  # paso bajo simple (media móvil)
    return np.convolve(x,np.ones(k)/k,mode="same")
def whoosh():
    t=tt(0.6); nz=rng.standard_normal(len(t)); env=np.sin(np.pi*t/0.6)**2
    return lp(nz,6)*env*0.8
def tick():
    t=tt(0.03); return np.sin(2*np.pi*2400*t)*np.exp(-t*260)
def stamp_s():
    t=tt(0.5); thud=np.sin(2*np.pi*(70+90*np.exp(-t*40))*t)*np.exp(-t*10)
    crunch=lp(rng.standard_normal(len(t)),3)*np.exp(-t*25)*0.6
    return thud+crunch
def pop():
    t=tt(0.12); return np.sin(2*np.pi*(500+700*np.exp(-t*50))*t)*np.exp(-t*40)
def chk():
    t=tt(0.25); return (np.sin(2*np.pi*880*t)+0.6*np.sin(2*np.pi*1320*t))*np.exp(-t*14)
for t0 in (5.55,13.90,22.10,33.55,46.20): add(t0-0.3,whoosh(),0.35)
for t0 in (8.30,28.20,40.10): add(t0-0.05,whoosh(),0.25)
for t0 in (7.32,13.18,30.34,39.16): add(t0,boom(),0.55); add(t0,stamp_s(),0.35)
v=0
for i in range(10): add(3.45+i*0.075,tick(),0.18)
for t0 in (0.2,2.0,9.36,10.08,10.68,12.2,19.0,19.86,20.44,21.12,23.28,25.68,28.82,35.6,40.3,46.3): add(t0,pop(),0.12)
for t0 in (42.12,43.64,45.74): add(t0,chk(),0.18)
out/=max(1,np.abs(out).max()/0.9)
w=wave.open(sys.argv[1],"wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
w.writeframes((out*32767).astype(np.int16).tobytes()); w.close()
