"""Cambia solo el fondo sonoro del tramo de la pela; el resto de la mezcla queda bit a bit igual que en la primera version"""
import numpy as np, soundfile as sf, pyloudnorm as pl, guion as G
from scipy.signal import butter,sosfilt
from scipy.ndimage import uniform_filter1d
O,N='/tmp/w2/aud/','/tmp/w2/aud2/'; m0,SR=sf.read(O+'mezcla.wav'); f0,_=sf.read(O+'fondo.wav'); f1,_=sf.read(N+'fondo.wav'); m1,_=sf.read(N+'mezcla.wav')
v=(m0-f0); assert np.abs(v-(m1-f1)).max()<2e-3,'la voz debe ser la misma'
T=np.arange(len(m0))/SR; k=np.interp(T,[4.52,4.72,7.86,8.16],[0,1,1,0])[:,None]
# cuerpo grave del golpe (por debajo de la voz: no tapa la palabra)
d=T-G.TPE; w=np.clip(d,0,None); sub=np.where(d>=0,np.sin(2*np.pi*(46*w+34*(1-np.exp(-w*16))/16))*np.exp(-w*5.5)*np.clip(w/.003,0,1),0)*.16*np.interp(T,[7.8,8.1],[1,0])
sube=10**(np.interp(T,[5.9,6.06,6.12,6.2,6.26,7.1,7.16,7.255,7.265,7.8],[0,1,5,5,2,6,8,9,1.5,0])/20)[:,None]          # la tension crece hasta el golpe
f1=f1*sube; m=m0.copy(); z=(T>4.5)&(T<8.2); m[z]=(v+f0*np.cos(k*np.pi/2)+f1*np.sin(k*np.pi/2)+sub[:,None])[z]; b=m-v
assert (m[T<4.5]==m0[T<4.5]).all() and (m[T>8.2]==m0[T>8.2]).all()
sf.write(N+'final.wav',m.astype(np.float32),SR,subtype='FLOAT'); M=pl.Meter(SR); print('LUFS voz %.1f total %.1f pico %.2f dBFS'%(M.integrated_loudness(v),M.integrated_loudness(m),20*np.log10(np.abs(m).max())))
db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9); L=lambda x,a,n:x[int(a*SR):int((a+n)*SR)]
q=np.arange(4.5,7.9,.02); r=np.array([db(L(m,a,.02)) for a in q]); rb=np.array([db(L(b,a,.02)) for a in q]); i=rb.argmin(); print('minimo 20 ms: mezcla %.1f dB en %.2f; fondo %.1f dB en %.2f'%(r.min(),q[r.argmin()],rb[i],q[i]))
for a in np.arange(5.9,7.95,.1): print('%.1f'%a,'voz %.1f fondo %.1f antes %.1f'%(db(L(v,a,.1)),db(L(b,a,.1)),db(L(f0,a,.1))))
bp=sosfilt(butter(4,[300,4000],'band',fs=SR,output='sos'),np.c_[v.mean(1),b.mean(1)],axis=0); print('ESTO FUE UNA 300-4000 Hz: voz sobre fondo %.1f dB'%(db(L(bp[:,0],G.TES,.9))-db(L(bp[:,1],G.TES,.9)))); print('PELA 300-4000 Hz: voz sobre fondo %.1f dB'%(db(L(bp[:,0],G.TPE,.45))-db(L(bp[:,1],G.TPE,.45))))
lo=sosfilt(butter(4,120,fs=SR,output='sos'),b.mean(1)); e=np.sqrt(uniform_filter1d(lo**2,int(.006*SR))); j=(T>6.3)&(T<7.8); h=T[j][np.argmax(np.diff(e[j],prepend=e[j][0]))]; print('golpe grave en %.3f; palabra %.3f; diferencia %.2f fotogramas'%(h,G.TPE,(h-G.TPE)*24))
