# Exporta pistas separadas: voz, música, efectos (cada una solo hasta 25.08 s; el cierre conserva su audio)
import numpy as np, wave, json
import audio as A
SR=A.SR; N=int(A.VOICE_DUR*SR)
def save(name,x):
    x=np.clip(x,-1,1)
    with wave.open(name,'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).astype(np.int16).tobytes())
v=A.load_voice()[:N]; v=np.pad(v,(0,N-len(v))); save('st_voz.wav',v)
m=A.music(A.VOICE_DUR)[:N]; m=np.pad(m,(0,N-len(m))); save('st_musica.wav',m/np.abs(m).max()*0.5)
sfx=np.zeros(N)
gen={'wind':lambda:A.sfx_wind(3.0),'wind2':lambda:A.sfx_wind(2.5),'hop':A.sfx_hop,'boom':A.sfx_boom,'stamp':A.sfx_stamp,
     'shimmer':A.sfx_shimmer,'page':A.sfx_page,'whoosh':A.sfx_whoosh}
for name,at in json.load(open('events.json')):
    s=gen[name](); s=s/np.abs(s).max()*(0.5 if name.startswith('wind') else 0.9)
    n=len(s); fi=int(0.01*SR); fo=min(int(0.15*SR),n//2)
    s[:fi]*=np.linspace(0,1,fi); s[-fo:]*=np.linspace(1,0,fo)
    i=int(at*SR); sfx[i:i+n]+=s[:N-i]
save('st_efectos.wav',sfx/max(1,np.abs(sfx).max()/0.9))
print('ok')
