import numpy as np, subprocess, pyloudnorm as pyln, soundfile as sf
from timeline import *
SR=48000
TOTAL=MAIN_DUR+CLOSE_DUR
N=int(TOTAL*SR)+SR
rng=np.random.default_rng(7)
def tt(d): return np.arange(int(d*SR))/SR
def lp(x,fc):
    a=np.exp(-2*np.pi*fc/SR); y=np.empty_like(x); s=0.0
    # vectorised one-pole via scipy
    from scipy.signal import lfilter
    return lfilter([1-a],[1,-a],x)
from scipy.signal import butter, sosfilt
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
def lpf(x,f,o=2): return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x)
def midi(m): return 440*2**((m-69)/12)
# ---------------- voice ----------------
subprocess.run(['ffmpeg','-v','error','-y','-i',f'{S}/assets/voz.mp3','-ar',str(SR),'-ac','1',f'{S}/work/voz48.wav'],check=True)
v,_=sf.read(f'{S}/work/voz48.wav'); meter=pyln.Meter(SR)
lv=meter.integrated_loudness(np.stack([v,v],1)); g=10**((-14-lv)/20); v=v*g
print('voice LUFS',lv,'gain dB',20*np.log10(g),'peak dBFS',20*np.log10(np.abs(v).max()))
voice=np.zeros(N); i0=int(OFF*SR); voice[i0:i0+len(v)]=v
# ---------------- music (Carol of the Bells ostinato, public domain - Leontovych 1916; own arrangement/synthesis) ------
q=0.40; bar=3*q
def bell(f,d=1.6,amp=1.0):
    t=tt(d); parts=[(1,1,1.0),(2.0,0.5,1.8),(3.0,0.25,2.6),(4.2,0.12,4.0),(5.4,0.06,5)]
    y=sum(a*np.sin(2*np.pi*f*r*t+0.3*r)*np.exp(-t*dk*2.2) for r,a,dk in parts)
    att=np.minimum(1,t/0.004); return amp*y*att
def pluck(f,d=0.9,amp=1.0):
    t=tt(d); y=sum((0.6**k)*np.sin(2*np.pi*f*(k+1)*t) for k in range(6))*np.exp(-t*4.5)
    return amp*y*np.minimum(1,t/0.003)
def pad(freqs,d,amp=1.0):
    t=tt(d); y=np.zeros_like(t)
    for f in freqs:
        for det in (-0.12,0.0,0.13):
            ph=rng.uniform(0,6.28); ff=f*2**(det/12)
            y+= ((2*((ff*t+ph/6.28)%1)-1))   # saw
    y=lpf(y,1400,2)/ (len(freqs)*3)
    env=np.minimum(1,t/0.35)*np.minimum(1,(d-t)/0.5)
    return amp*y*env
def timp(f,amp=1.0):
    t=tt(1.6); y=np.sin(2*np.pi*f*t*(1+0.08*np.exp(-t*8)))*np.exp(-t*3.2)+0.3*lpf(rng.normal(0,1,len(t)),300)*np.exp(-t*25)
    return amp*y
def sleigh(amp=1.0):
    t=tt(0.18); y=hp(rng.normal(0,1,len(t)),6000,4)*np.exp(-t*30)*(1+0.5*np.sin(2*np.pi*55*t))
    return amp*y
music=np.zeros(N)
def put(buf,x,at):
    i=int(at*SR); j=min(len(buf),i+len(x));
    if i<len(buf): buf[i:j]+=x[:j-i]
# G minor ostinato Bb A Bb G
G4,A4,Bb4=67,69,70
bass_cycle=[43,41,39,38]           # G2 F2 Eb2 D2 (2 bars each)
chords={43:[55,58,62],41:[53,58,62],39:[55,58,63],38:[54,57,62]}
mend=MAIN_DUR+1.2
nb=int(mend/bar)+1
t0=0.0
for b in range(nb):
    s=t0+b*bar
    if s>mend: break
    hi = 12 if (b//8)%2==1 and s>T['s4'] else 0
    for (n,dt) in [(Bb4,0),(A4,q),(Bb4,1.5*q),(G4,2*q)]:
        put(music,bell(midi(n+hi),1.4,0.22),s+dt)
    bn=bass_cycle[(b//2)%4]
    if b%2==0:
        put(music,pad([midi(x) for x in chords[bn]],2*bar+0.3,0.55),s)
    if s>T['venez']-0.2:
        put(music,pluck(midi(bn),1.0,0.5),s); put(music,pluck(midi(bn+12),0.6,0.2),s+2*q)
    if s>T['s3']:
        for k in range(6): put(music,sleigh(0.10 if k%2 else 0.16),s+k*q/2)
    if (T['s4']<s<T['s8']+6 and b%4==0) or (T['s7']<s<T['s8'] and b%2==0):
        put(music,timp(midi(31),0.55),s)
# ending chord under the closing card (G minor -> sustained, with bell)
endt=nb*bar
fin=MAIN_DUR-0.1
put(music,pad([midi(x) for x in [55,58,62,67]],CLOSE_DUR+1.0,0.7),fin)
put(music,bell(midi(79),3.0,0.3),fin); put(music,bell(midi(74),3.0,0.25),fin+0.1); put(music,timp(midi(31),0.6),fin)
music[int((MAIN_DUR+1.2)*SR):int((MAIN_DUR+1.2)*SR)+1]+=0
# fade music in, cut ostinato at fin, fade out over closing
tm=np.arange(N)/SR
music*=np.clip(tm/1.2,0,1)
music*=np.clip((TOTAL+0.2-tm)/2.0,0,1)
m_l=meter.integrated_loudness(np.stack([music,music],1)[:int(MAIN_DUR*SR)])
music*=10**((-23-m_l)/20)    # -9 dB below the voice (-14 LUFS)
print('music LUFS before',m_l)
# ducking from the voice envelope
env=np.abs(voice); env=lpf(env,8,1)
from scipy.ndimage import maximum_filter1d
env=maximum_filter1d(env,int(0.25*SR))
env=lpf(env,4,1)
thr=0.02; d=np.clip(env/thr,0,1)
duck_db=-7.0*d
music*=10**(duck_db/20)
# ---------------- SFX ----------------
def whoosh(d=0.7):
    t=tt(d); n=rng.normal(0,1,len(t)); env=np.sin(np.pi*np.clip(t/d,0,1))**2
    lo=bp(n,300,2500)*env; hi=bp(n,2500,8000)*env*np.clip(t/d,0,1)
    return lo+0.6*hi
def boom():
    t=tt(1.8); f=55*np.exp(-t*1.2)+32
    ph=2*np.pi*np.cumsum(f)/SR
    y=np.sin(ph)*np.exp(-t*2.4)+0.5*lpf(rng.normal(0,1,len(t)),180,2)*np.exp(-t*14)+0.25*np.sin(2*np.pi*90*t)*np.exp(-t*30)
    return y
def pop():
    t=tt(0.14); f=520+900*np.exp(-t*40); ph=2*np.pi*np.cumsum(f)/SR
    return np.sin(ph)*np.exp(-t*38)*np.minimum(1,t/0.002)
def tick():
    t=tt(0.05); return bp(rng.normal(0,1,len(t)),2000,6000)*np.exp(-t*120)
def chime(notes,gap=0.07):
    y=np.zeros(int((len(notes)*gap+1.8)*SR))
    for k,n in enumerate(notes):
        b=bell(midi(n),1.6,1.0); i=int(k*gap*SR); y[i:i+len(b)]+=b
    return y
def jingle():
    y=np.zeros(int(0.9*SR))
    for k in range(7): s=sleigh(1.0); i=int((k*0.07+rng.uniform(0,0.02))*SR); y[i:i+len(s)]+=s
    return y
sfx=np.zeros(N)
LEV=-26.0   # -12 dB below the voice
def add(x,at,rel=0.0):
    m=pyln.Meter(SR,block_size=min(0.2,len(x)/SR*0.9))
    pad_=x if len(x)>=int(0.25*SR) else np.concatenate([x,np.zeros(int(0.25*SR)-len(x))])
    l=m.integrated_loudness(np.stack([pad_,pad_],1))
    put(sfx,x*10**((LEV+rel-l)/20),at)
add(chime([79,83,86,91],0.09),0.05,-2)
add(whoosh(0.55),T['venez']-0.25)
for k in ['venez','mexico','republica','puerto1','colombia','cuba','peru']: add(pop(),T[k],-1)
add(pop(),T['venezuela'],-4)
add(boom(),T['y_prep']); add(boom(),T['manda']); add(boom(),T['solo'],1)
for k in ['s2','s3','s4','s5','s6','s7','s8']: add(whoosh(0.6),T[k]-0.2,-1)
for k in ['hallaca','masa','guiso','hoja','familia','tamales','bacalao','romeritos','mesa','cerdo','pasteles','coquito','bunuelos','natilla','lechon','pleno','paneton','chocolate']:
    add(pop(),T[k],-6)
for k in range(10): add(tick(),T['trabajando']+k*0.16,-6)
add(jingle(),T['s3']+0.1,-4); add(jingle(),T['coquito']+0.1,-4); add(chime([86,91],0.1),T['verano'],-5)
add(chime([91,95,98],0.08),T['escribe'],-3)
# battle: 7 glows one by one
for k in range(7): add(chime([72+[0,2,3,5,7,8,10][k]+12],0.05),T['s7']+0.3+k*0.36,-7)
for k in range(7): add(pop(),T['s8']+0.35+k*0.12,-9)
add(whoosh(0.6),MAIN_DUR-0.35,-1); add(chime([86,91,95],0.08),MAIN_DUR+0.4,-4)
mix=voice+music+sfx
pk=np.abs(mix).max(); print('mix peak dBFS',20*np.log10(pk))
print('samples over 0dBFS (float, not clipped):',(np.abs(mix)>1).sum())
mix=mix[:int(TOTAL*SR)]
sf.write(f'{S}/work/mix.wav',np.stack([mix,mix],1),SR,subtype='FLOAT')
sf.write(f'{S}/work/stem_voice.wav',voice[:len(mix)],SR,subtype='FLOAT')
sf.write(f'{S}/work/stem_music.wav',music[:len(mix)],SR,subtype='FLOAT')
sf.write(f'{S}/work/stem_sfx.wav',sfx[:len(mix)],SR,subtype='FLOAT')
st=lambda x:np.stack([x,x],1)
print('STEREO voice LUFS',meter.integrated_loudness(st(voice[:len(mix)])),'music',meter.integrated_loudness(st(music[:int(MAIN_DUR*SR)])),'mix',meter.integrated_loudness(st(mix)),'voice peak',20*np.log10(np.abs(voice).max()))
