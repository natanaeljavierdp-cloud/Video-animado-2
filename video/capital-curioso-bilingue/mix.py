import numpy as np, wave, json, sys
SR=44100
def rd(f):
    w=wave.open(f); x=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(np.float32)/32768
    return x.reshape(-1,w.getnchannels())
v=rd('narr.wav'); N=len(v); T=N/SR
m=rd('music.wav')[:N].copy()
if len(m)<N: m=np.pad(m,((0,N-len(m)),(0,0)))
rms=lambda x: np.sqrt(np.mean(x[np.abs(x).max(1)>1e-4]**2))
m*= 0.17*rms(v)/rms(m)
t=np.arange(N)/SR
g=np.clip(t/1.5,0,1)*np.clip((T-0.3-t)/2.0,0,1)
m*=g[:,None]
s=np.zeros_like(v); cache={}
for name,t0,gain in json.load(open('sfx.json')):
    if name not in cache: cache[name]=rd(name+'.wav')
    x=cache[name]; i=int(t0*SR)
    if i>=N: continue
    n=min(len(x),N-i); s[i:i+n]+=x[:n]*gain
s*=0.32*rms(v)/0.25
out=v+m+s
pk=np.abs(out).max(); print('peak',pk, 'music/voice', rms(m)/rms(v))
if pk>0.97: out*=0.97/pk
w=wave.open('mix.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out*32767).astype('<i2').tobytes()); w.close()
