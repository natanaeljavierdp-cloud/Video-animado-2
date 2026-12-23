import soundfile as sf,numpy as np,pyloudnorm as pl
from scipy.signal import resample_poly
v,sr=sf.read('in/voz.wav'); m=pl.Meter(sr); w=int(.02*sr); r=np.array([np.sqrt((v[i:i+w]**2).mean()) for i in range(0,len(v)-w,w)]); q=r<10**(-45/20)
# pausas >=0.14 s
c=[0];i=0
while i<len(q):
    if q[i]:
        j=i
        while j<len(q) and q[j]: j+=1
        if (j-i)*.02>=.14: c.append((i+j)/2*.02)
        i=j
    else: i+=1
c.append(len(v)/sr); print(len(c)-1,[round(z,2) for z in c])
g=np.ones(len(v))
for a,b in zip(c,c[1:]):
    s=v[int(a*sr):int(b*sr)]; p=abs(resample_poly(s,4,1)).max() if len(s) else 0; G=min(10**(-1.2/20)/max(p,1e-4),10**(5.96/20)); g[int(a*sr):int(b*sr)]=G; print(f'{a:.2f}-{b:.2f} pico {20*np.log10(p+1e-9):.1f} g {20*np.log10(G):.1f}',end=' | ')
k=int(.06*sr); g=np.convolve(np.pad(g,k,mode='edge'),np.hanning(2*k+1)/np.hanning(2*k+1).sum(),'valid'); print('\nLUFS por frases',m.integrated_loudness(v*g))
