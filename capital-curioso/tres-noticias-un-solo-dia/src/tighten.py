import numpy as np, soundfile as sf, sys
x, sr = sf.read(sys.argv[1])
sil=[tuple(map(float,l.split(','))) for l in open('sil.csv') if l.strip()]
sil=[(round(a,2),round(b,2)) for a,b in sil]
dram = {9.04,15.03,32.94,36.43,74.83}
out=[]; pos=0.0
fade=int(0.01*sr)
for a,b in sil:
    keep = 0.05 if a==0 else (0.38 if a in dram else 0.17)
    if b-a <= keep: continue
    seg = x[int(pos*sr):int((a+keep/2)*sr)]
    out.append(seg); pos = b-keep/2
out.append(x[int(pos*sr):int(81.22*sr)])
# join with tiny crossfades (in silence, so safe)
y=out[0]
for s in out[1:]:
    r=np.linspace(0,1,fade)
    y=np.concatenate([y[:-fade], y[-fade:]*(1-r)+s[:fade]*r, s[fade:]])
sf.write(sys.argv[2], y, sr)
print(len(y)/sr)
