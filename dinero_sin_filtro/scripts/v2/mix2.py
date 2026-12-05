import numpy as np, wave, subprocess, sys
import render2 as X, render as R
SR=48000; D=R.MAIN
def rd(n):
    with wave.open(n) as w:
        a=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(np.float32)/32768
        return a.reshape(-1,w.getnchannels())
subprocess.run(["ffmpeg","-v","error","-y","-i","voz.mp3","-ar","48000","-ac","2","voz48.wav"])
v=rd("voz48.wav"); n=int(D*SR)
out=np.zeros((n,2),np.float32)
out[:min(n,len(v))]+=v[:n]*(0.95/np.max(np.abs(v)))
m=rd("musica_dinero_sin_filtro.wav")[:n]; t=np.arange(len(m))/SR
env=np.minimum(1,(D-t)/1.2).clip(0,1)[:,None]
ve=np.abs(v[:,0]); k=2400; ve=np.convolve(ve,np.ones(k)/k,'same'); ve=np.r_[ve,np.zeros(max(0,n-len(ve)))][:len(m)]
out[:len(m)]+=m*0.16*env*(1-0.35*np.clip(ve/0.08,0,1))[:,None]
S={k:rd(f"sfx_{k}.wav") for k in ["boom","whoosh","tick","stamp","coin"]}
def add(name,t0,g):
    if t0 is None: return
    s=S[name]; i=int(t0*SR)
    if i<0 or i>=n: return
    e=min(n,i+len(s)); out[i:e]+=s[:e-i]*g
for w in R.WIPES: add("whoosh",w-0.3,0.35)
# S1 counter ticks
prev=0
for x in np.arange(2.3,7.08,1/48):
    c=X.counter_s1(x)
    if c!=prev: add("tick",x,0.2 if c>3 else 0.35); prev=c
for s,du,dr in X.TR1[:3]: add("whoosh",s,0.12)
add("boom",7.08,0.75); add("boom",9.32,0.5); add("stamp",9.6,0.55)
add("tick",13.7,0.25)
add("tick",X.unwarp(8.8,X.A4),0.4); add("tick",21.08,0.4)
for x in np.arange(23.8,24.55,0.1): add("tick",x,0.3)
add("boom",25.14,0.35)
for k in range(1,40):
    tk=R.drop_time(k)
    if tk and tk<17.75: add("coin",X.unwarp(tk+0.3,X.A6),0.3)
for x in np.arange(X.unwarp(17.75,X.A6),29.8,0.07): add("tick",x,0.18)
add("boom",29.8,0.3); add("boom",31.82,0.4)
for s,du,dr in X.TR7: add("tick",s+du,0.12)
for k in range(int(36.9*2.2),int(43.1*2.2)):
    tc=X.unwarp((k+0.95)/2.2,X.A8)
    if 37.95<tc<43.7: add("coin",tc,0.18)
add("boom",43.08,0.6); add("stamp",43.08,0.6)
add("stamp",47.2,0.3); add("tick",50.4,0.4); add("whoosh",48.7,0.15)
pk=np.max(np.abs(out)); print("peak",pk)
if pk>0.98: out=np.tanh(out/(pk*0.9))*0.97
with wave.open("mix.wav","wb") as w:
    w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((np.clip(out,-1,1)*32767).astype('<i2').tobytes())
print("ok")
