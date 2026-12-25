# comprueba que cada golpe del sonido cae con su golpe final y que la voz no quede tapada
import numpy as np, soundfile as sf; from guion import *
x,sr=sf.read('/tmp/w/aud/mezcla.wav'); x=x.mean(1); v,_=sf.read('/tmp/w/voz.wav'); v=v if v.ndim==1 else v[:,0]
o=[];a=0
for p,d in PAUSA: k=int(p*sr); o+=[v[a:k],np.zeros(int(d*sr))]; a=k
v=np.concatenate(o+[v[a:],np.zeros(sr*9)])[:len(x)]; g=(x@v)/(v@v); r=x-g*v
print('la voz es la toma original: ganancia %.2f dB'%(20*np.log10(g)))
for n in ORD:
    h=TH[n]; q=lambda a,b:20*np.log10(np.sqrt((r[int(a*sr):int(b*sr)]**2).mean())+1e-9); vv=20*np.log10(np.sqrt((g*v[int(h*sr):int((h+.2)*sr)]**2).mean())+1e-9)
    print(n,'golpe %.2f'%h,'fondo antes %.1f  en el golpe %.1f'%(q(h-.3,h-.1),q(h,h+.15)),'voz %.1f'%vv,'fin',round(FIN[n],2))
R=lambda y:np.sqrt(np.convolve(y**2,np.ones(12000)/12000,'same'))[::4800]
a,b=R(g*v),R(r); k=(a>.03)&(a<b*1.6); print('puntos con menos de 4 dB de margen (s):',[(round(i*.1,1),round(float(20*np.log10(a[i]/b[i])),1)) for i in np.where(k)[0]])
