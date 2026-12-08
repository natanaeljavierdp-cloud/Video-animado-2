"""Revisa que música + efectos nunca tapen la voz (ventanas de 400 ms)."""
import subprocess, numpy as np, re, sys
SR = 48000
import json; g=json.load(open('build/ganancias.json')); gv, gm, gs = g['gv'], g['gm'], g['gs']
DUR = 1509 / 30
fc = (f"[0:a]aresample={SR},volume={gv:.5f},apad=whole_dur={DUR:.3f},asplit=2[v][vsc];"
      f"[1:a]aresample={SR},atrim=0:{DUR:.3f},volume={gm*0.35:.5f},afade=t=in:d=1.5,afade=t=out:st={DUR-2:.3f}:d=2.0[m];"
      f"[m][vsc]sidechaincompress=threshold=0.015:ratio=8:attack=50:release=300:makeup=1[md];"
      f"[2:a]volume={gs:.5f}[s];[md][s]amix=inputs=2:normalize=0:duration=first,highpass=f=300,lowpass=f=4000[bed];[v]highpass=f=300,lowpass=f=4000[vo]")
subprocess.run(['ffmpeg','-v','error','-y','-i','assets/voz.mp3','-i','build/musica_comp.wav','-i','build/sfx.wav',
  '-filter_complex',fc,'-map','[bed]','-ac','1','-f','f32le','build/bed.raw','-map','[vo]','-ac','1','-f','f32le','build/vo.raw'],check=True)
bed=np.fromfile('build/bed.raw',np.float32); vo=np.fromfile('build/vo.raw',np.float32)
n=min(len(bed),len(vo)); w=int(.4*SR); ds=[]
for i in range(0,n-w,w):
    rv=np.sqrt((vo[i:i+w]**2).mean()); rb=np.sqrt((bed[i:i+w]**2).mean())
    if rv>0.03: ds.append((20*np.log10(rv/(rb+1e-9)), i/SR))
ds.sort()
print('(banda de la voz 300-4000 Hz) ventanas con voz:', len(ds), ' peor margen voz/fondo: %.1f dB en t=%.1f' % ds[0], ' mediana: %.1f dB' % ds[len(ds)//2][0])
print('5 peores:', [(round(a,1),round(b,1)) for a,b in ds[:5]])
