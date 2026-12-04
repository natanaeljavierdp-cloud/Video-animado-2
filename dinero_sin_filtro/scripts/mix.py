import numpy as np, wave, subprocess, sys
sys.argv=['x']
import render as R
SR=48000; D=R.MAIN
def rd(n):
    with wave.open(n) as w:
        a=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(np.float32)/32768
        return a.reshape(-1,w.getnchannels())
subprocess.run(["ffmpeg","-v","error","-y","-i","voz.mp3","-ar","48000","-ac","2","voz48.wav"])
v=rd("voz48.wav"); n=int(D*SR)
out=np.zeros((n,2),np.float32)
out[:min(n,len(v))]+=v[:n]*(0.95/np.max(np.abs(v)))
m=rd("musica_dinero_sin_filtro.wav")[:n]
t=np.arange(len(m))/SR
env=np.minimum(1,(D-t)/1.2).clip(0,1)[:,None]
# duck under voice (envelope of voice)
ve=np.abs(v[:,0]); k=2400
ve=np.convolve(ve,np.ones(k)/k,'same'); ve=np.r_[ve,np.zeros(max(0,n-len(ve)))][:len(m)]
duck=(1-0.35*np.clip(ve/0.08,0,1))[:,None]
out[:len(m)]+=m*0.16*env*duck
S={k:rd(f"sfx_{k}.wav") for k in ["boom","whoosh","tick","stamp","coin"]}
def add(name,t0,g):
    s=S[name]; i=int(t0*SR)
    if i<0 or i>=n: return
    e=min(n,i+len(s)); out[i:e]+=s[:e-i]*g
for w in R.WIPES: add("whoosh",w-0.3,0.35)
add("boom",29.84,0.75); add("boom",30.54,0.5); add("boom",15.3,0.35); add("boom",20.8,0.3)
add("boom",42.3,0.6); add("stamp",42.3,0.6)
add("tick",8.8,0.4); add("tick",10.7,0.4); add("tick",3.5,0.25)
for x in np.arange(13.72,14.47,0.1): add("tick",x,0.3)
for k in range(1,40):
    tk=R.drop_time(k-0.5+0.5) if False else R.drop_time(k)
    if tk and tk<17.75: add("coin",tk+0.3,0.3)
for x in np.arange(17.75,20.8,0.07): add("tick",x,0.18)
for k in range(int(36.9*2.2),int(43.1*2.2)):
    tc=(k+0.95)/2.2
    if 36.95<tc<43.0: add("coin",tc,0.18)
add("stamp",46.95,0.3); add("tick",49.95,0.4); add("whoosh",48.2,0.15)
pk=np.max(np.abs(out)); print("peak",pk)
out=np.tanh(out*1.0/ max(1,pk*0.9))*0.97 if pk>0.98 else out
with wave.open("mix.wav","wb") as w:
    w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((np.clip(out,-1,1)*32767).astype('<i2').tobytes())
print("ok")
