import numpy as np, wave, subprocess
SR=48000
def load(fn):
    raw=subprocess.run(["ffmpeg","-v","error","-i",fn,"-f","f32le","-ac","2","-ar",str(SR),"-"],capture_output=True).stdout
    return np.frombuffer(raw,np.float32).reshape(-1,2).copy()
voz=load("voz.mp3"); mus=load("musica.wav")
N=int(70.19*SR)+SR//10
out=np.zeros((N,2),np.float32)
out[:len(voz)]+=voz[:N]
out+=mus[:N]*0.13
S={k:load(f"sfx_{k}.wav") for k in ["boom","whoosh","tick","stamp"]}
def add(k,t,g):
    s=int(t*SR); x=S[k]*g; e=min(N,s+len(x)); out[s:e]+=x[:e-s]
for t in [3.12,10.48,15.72,27.5,54.58,61.8,64.36]: add("boom",t,0.55)
for t in [3.12,27.5,54.58]: add("stamp",t,0.45)
for t in [5.94,12.2,20.64,28.06,37.04,45.58,57.88,65.38,3.96,25.6,51.0]: add("whoosh",t-0.18,0.35)
for a,b in [(4.05,4.85),(25.9,27.4),(59.99,60.55),(60.8,61.35),(61.4,61.95)]:
    for t in np.arange(a,b,0.07): add("tick",t,0.35)
for t in [2.0,29.1,48.5,51.1,26.76]: add("tick",t,0.5)
pk=np.abs(out).max(); out*=0.95/pk if pk>0.95 else 1
with wave.open("mix.wav","wb") as w:
    w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((np.clip(out,-1,1)*32767).astype(np.int16).tobytes())
print(pk)
