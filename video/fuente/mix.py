import numpy as np, json, subprocess, wave
SR=44100; N=int(48.0*SR)
raw=subprocess.run(['ffmpeg','-loglevel','error','-i','work/audio_eddy.mp3','-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout
v=np.frombuffer(raw,np.float32).copy(); vv=np.zeros(N,np.float32); vv[:min(N,len(v))]=v[:N]
mus=np.load('work/mus.npy'); sfx=np.load('work/sfx.npy')
rms=lambda x:np.sqrt(np.mean(x**2))
W=json.load(open('work/words.json'))
act=np.zeros(N)
for w in W: act[int((w['s']-.15)*SR):int((w['e']+.25)*SR)]=1
# suavizar envolvente de ducking
k=int(.25*SR); ker=np.ones(k)/k; act=np.convolve(act,ker,'same')
vr=rms(vv[act>.5]); mr=rms(mus)
g=vr/mr*10**(-23/20)          # música ~25 dB por debajo de la voz
duck=10**((-5*act)/20)         # baja 5 dB extra cuando habla
m=mus*(g*duck)[:,None]
s=sfx/np.abs(sfx).max()*vr*2.2*10**(-16/20)
out=np.stack([vv,vv],1)+m+s
out/=max(1,np.abs(out).max()/0.95)
out.astype(np.float32).tofile('work/mix.f32')
print('voice rms',vr,'music gain',g)
