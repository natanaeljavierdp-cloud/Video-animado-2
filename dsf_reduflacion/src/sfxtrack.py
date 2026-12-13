import numpy as np, wave
SR=48000; DUR=51.25
def load(n):
    w=wave.open(f"sfx/{n}.wav"); x=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,2).astype(np.float32)/32767; return x
G={"thump":-11.2,"whoosh":-14.2,"stamp":-11.2,"tick":-20,"pop":-16}
S={k:load(k)*10**(g/20) for k,g in G.items()}
out=np.zeros((int(SR*DUR),2),np.float32)
def put(n,t):
    i=int(t*SR); x=S[n]; e=min(len(out),i+len(x)); out[i:e]+=x[:e-i]
for t in [0.0,6.78,19.02]: put("thump",t)
for t in [8.1,42.2]: put("stamp",t)
for c in [6.24,12.64,23.18,32.18,37.16,43.6,46.46]: put("whoosh",c-0.3)
for c in [24.74,27.06,28.88]: put("whoosh",c-0.3)
for t in [14.08,15.76,16.45,44.4]: put("pop",t)
def ease(x): x=min(1,max(0,x)); return x*x*(3-2*x)
prev=0
for i in range(int(20.6*24),int(22.5*24)):
    t=i/24; v=int(round(11*ease((t-20.6)/1.8)))
    if v!=prev: put("tick",t); prev=v
w=wave.open("sfx/sfx_track.wav","wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((np.clip(out,-1,1)*32767).astype(np.int16).tobytes()); w.close()
