import numpy as np, wave, subprocess, json
SR=48000
def save(name,x):
    x=np.clip(x,-1,1); st=np.stack([x,x],1)
    w=wave.open(f"sfx/{name}.wav","wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st*32767).astype(np.int16).tobytes()); w.close()
rng=np.random.default_rng(1)
def t(d): return np.arange(int(SR*d))/SR
# thump (golpe grave)
tt=t(1.0); f=40+30*np.exp(-tt*8); ph=2*np.pi*np.cumsum(f)/SR
thump=np.sin(ph)*np.exp(-tt*4.5)+0.25*rng.normal(0,1,len(tt))*np.exp(-tt*60)
save("thump",thump*0.9)
# whoosh
tt=t(0.55); n=rng.normal(0,1,len(tt)); env=np.sin(np.pi*tt/0.55)**2
X=np.fft.rfft(n); fr=np.fft.rfftfreq(len(n),1/SR); X*=np.exp(-((np.log(fr+1)-np.log(1800))**2)/0.8)
w=np.fft.irfft(X,len(n)); w/=np.abs(w).max(); save("whoosh",w*env*0.8)
# tick
tt=t(0.04); save("tick",np.sin(2*np.pi*2400*tt)*np.exp(-tt*180)*0.8)
# stamp
tt=t(0.5); f=70+60*np.exp(-tt*30); ph=2*np.pi*np.cumsum(f)/SR
st=np.sin(ph)*np.exp(-tt*12)+0.6*rng.normal(0,1,len(tt))*np.exp(-tt*45)
save("stamp",st*0.8)
# pop
tt=t(0.15); f=900-500*tt/0.15; save("pop",np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*30)*0.7)
