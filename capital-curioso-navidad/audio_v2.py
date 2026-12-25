import numpy as np,mido,subprocess,json
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
SR=48000;END=65.43;TOT=END+3.5;N=int(TOT*SR);rg=np.random.RandomState(7)
# ================= musica original
BPM=116;TK=480;BAR=4*TK
P={n+str(o):12*(o+1)+i for o in range(1,8) for i,n in enumerate(['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'])};r=None
CH=dict(D=['D3','A3','D4','F#4','A4'],G=['G2','G3','B3','D4','G4'],A=['A2','G3','C#4','E4','A4'],Bm=['B2','F#3','B3','D4','F#4'],Em=['E2','G3','B3','E4','G4'])
A=[('D',[(r,1),('A4',1),('D5',1),('F#5',2),('E5',1),('D5',2)]),('G',[('G5',3),('F#5',1),('E5',2),('B4',2)]),('A',[(r,1),('C#5',1),('E5',1),('G5',2),('F#5',1),('E5',2)]),('D',[('F#5',3),('D5',1),('A4',4)]),('Bm',[(r,1),('B4',1),('D5',1),('F#5',2),('G5',1),('A5',2)]),('Em',[('G5',3),('E5',1),('D5',2),('B4',2)]),('A',[('C#5',1),('D5',1),('E5',2),('G5',1),('E5',1),('C#5',2)]),('D',[('D5',3),('A4',1),('D5',4)])]
B=[('G',[('B5',2),('A5',1),('G5',2),('D5',1),('G5',2)]),('D',[('A5',3),('F#5',1),('D5',4)]),('A',[('G5',2),('F#5',1),('E5',2),('C#5',1),('E5',2)]),('D',[('F#5',6),(r,2)]),('G',[(r,1),('G5',1),('B5',2),('A5',1),('G5',1),('E5',2)]),('Bm',[('F#5',3),('E5',1),('D5',2),('F#5',2)]),('A',[('E5',1),('E5',1),('F#5',2),('G5',1),('C#5',1),('E5',2)]),('D',[('D5',4),(r,2),('A4',2)])]
SONG=A+B+A+B
def track():
    ev={k:[] for k in('gtr','cua','bass','mel','fl','gl','perc','jin')}
    hum=lambda s=6:int(rg.normal(0,s))
    def n(tr,ch,p,t,d,v):
        t=max(0,int(t)+hum());ev[tr]+= [(t,1,ch,p,int(np.clip(v+rg.normal(0,4),1,127))),(t+int(d),0,ch,p,0)]
    E=TK//2
    for b,(c,m) in enumerate(SONG):
        t0=b*BAR;ch=[P[x] for x in CH[c]];sec=b//8;last=b==31
        # cuatro: rasgueo sincopado agudo
        for k,(e,v,l) in enumerate([(0,82,.9),(1.5,60,.5),(2,72,.5),(3,84,.9),(4,70,.5),(5,62,.5),(5.5,50,.4),(6,80,.8),(7,66,.6)]):
            vo=[x+12 for x in ch[1:]];vo=vo if k%2==0 else vo[::-1]
            for i,p in enumerate(vo):n('cua',0,p,t0+e*E+i*9,l*E,v-14-i*2)
        # guitarra: arpegio
        for e,i in enumerate([0,2,3,4,1,3,4,2]):n('gtr',1,ch[i],t0+e*E,1.6*E,70+(8 if e in(0,3,6) else 0))
        R=ch[0];F5=R+7 if R+7<48 else R-5
        for e,p,d in((0,R,2.6),(3,R,1),(4,F5,1.8),(6,F5,.9),(7,R,.9)):n('bass',2,p,t0+e*E,d*E*.9,92)
        t=t0
        for p,d in m:
            if p:
                n('mel',3,P[p],t,d*E*.95,92)
                if sec%2==1:n('fl',4,P[p],t,d*E*.92,66)
                if sec in(1,2,3):n('gl',5,P[p]+12,t,d*E*.9,50)
                if sec==3 and d>=2:n('mel',3,P[p]-(3 if c in('D','Bm') else 4) if False else P[p]-12,t,d*E*.9,60)
            t+=d*E
        for e in range(16):n('perc',9,70,t0+e*E/2,60,[88,46,64,50][e%4])
        for e,p,v in((0,64,70),(1.5,63,54),(3,63,74),(4,64,70),(5,63,50),(6,62,70),(7,63,66)):n('perc',9,p,t0+e*E,100,v-6)
        if sec>=1:
            for e in(0,2,3,4,6,7):n('perc',9,73 if e%2 else 74,t0+e*E,120,42)
        if b%8==7:
            for e in range(4,8):n('perc',9,61 if e%2 else 60,t0+e*E,90,70+e*3)
    t0=32*BAR
    for i,p in enumerate(['D2','D3','A3','D4','F#4','A4','D5','F#5']):n('gtr',1,P[p],t0+i*14,BAR*1.4,92);n('cua',0,P[p]+(12 if i>1 else 0),t0+i*10,BAR,74)
    n('bass',2,P['D2'],t0,BAR,96);n('gl',5,P['D6'],t0,BAR,70);n('mel',3,P['D5'],t0,BAR,95);n('perc',9,64,t0,200,80)
    for e in range(4):n('perc',9,70,t0+e*30,60,80)
    m=mido.MidiFile(ticks_per_beat=TK);pr={0:(25,84,40),1:(24,44,55),2:(32,64,30),3:(24,70,60),4:(73,54,70),5:(9,80,70)}
    q=mido.MidiTrack();q.append(mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(BPM)));m.tracks.append(q)
    for k,e in ev.items():
        if not e:continue
        q=mido.MidiTrack();c=e[0][2]
        if c in pr:
            q.append(mido.Message('program_change',channel=c,program=pr[c][0]));q.append(mido.Message('control_change',channel=c,control=10,value=pr[c][1]))
        q.append(mido.Message('control_change',channel=c,control=91,value=pr.get(c,(0,0,40))[2]));T=0
        for t,on,ch_,p,v in sorted(e):q.append(mido.Message('note_on' if on else 'note_off',channel=ch_,note=p,velocity=v,time=t-T));T=t
        m.tracks.append(q)
    m.save('audio/musica.mid')
def env(n,a,d):t=np.arange(n)/SR;return np.minimum(t/a,1)*np.exp(-np.maximum(t-a,0)/d)
def bp(x,lo,hi,o=2):return sosfilt(butter(o,[lo,min(hi,23000)],'band',fs=SR,output='sos'),x)
def lp(x,f):return sosfilt(butter(2,f,'low',fs=SR,output='sos'),x)
def nz(d):return rg.randn(int(d*SR))
def rev(x,d=1.2,w=.25):
    n=int(d*SR);y=np.zeros((len(x)+n-1,2))
    for c in(0,1):y[:,c]=fftconvolve(x if x.ndim==1 else x[:,c],lp(rg.randn(n),6000)*np.exp(-np.arange(n)/SR/(d/5)))
    y*=w*np.abs(x).max()/max(1e-9,np.abs(y).max());x2=np.stack([x,x],1) if x.ndim==1 else x;y[:len(x)]+=x2;return y
def whoosh(d=.9,f0=250,f1=2600,pk=.55):
    n=int(d*SR);x=rg.randn(n);y=np.zeros(n);u=np.arange(n)/n;B=2048;w=np.hanning(B);out=np.zeros(n+B)
    fr=np.fft.rfftfreq(B,1/SR)
    for i in range(0,n-B,B//2):
        q=i/n;c=f0*(f1/f0)**np.sin(np.pi*min(1,q/pk/2) if q<pk else np.pi*(.5+.5*(q-pk)/(1-pk)));X=np.fft.rfft(x[i:i+B]*w);g=np.exp(-(np.log2(np.maximum(fr,20)/c)/.8)**2);out[i:i+B]+=np.fft.irfft(X*g)*w
    e=np.where(u<pk,(u/pk)**2.2,((1-u)/(1-pk))**1.8);y=out[:n]*e;pan=np.linspace(.75,.25,n);return np.stack([y*pan,y*(1-pan)],1)*1.6
def jingle(d=1.1,rate=9.):
    n=int(d*SR);y=np.zeros((n+SR,2));t=np.arange(int(.35*SR))/SR
    for k in np.arange(0,d,1/rate):
        for _ in range(4):
            i=int((k+rg.rand()*.02)*SR);f=rg.uniform(4200,8800);s=sum(np.sin(2*np.pi*f*h*t+rg.rand()*6)*a for h,a in((1,1),(1.47,.6),(2.09,.35)) if f*h<20000)*np.exp(-t/.07);p=rg.uniform(.3,.7);v=.5+.5*rg.rand();j=min(len(t),len(y)-i);y[i:i+j]+=np.outer(s[:j]*v,[p,1-p])
    return y
def bell(f=330,d=3.2):
    t=np.arange(int(d*SR))/SR;y=sum(a*np.sin(2*np.pi*f*h*t+k)*np.exp(-t/(d*q)) for k,(h,a,q) in enumerate([(.5,.7,.5),(1,1,.38),(1.19,.7,.3),(1.5,.4,.25),(2,.75,.2),(2.52,.35,.12),(3.0,.3,.1),(4.1,.2,.07)]));y+=bp(rg.randn(len(t)),1500,6000)*np.exp(-t/.012)*.7;return rev(y,2.,.35)
def hit(d=1.6):
    t=np.arange(int(d*SR))/SR;ph=2*np.pi*np.cumsum(38+70*np.exp(-t/.06))/SR;y=np.sin(ph)*np.exp(-t/.45)+.35*np.sin(2*ph)*np.exp(-t/.2)+lp(rg.randn(len(t)),900)*np.exp(-t/.05)*1.6;return rev(np.tanh(1.5*y),1.4,.22)
def sparkle(d=1.6,up=True,n=26):
    y=np.zeros((int((d+1)*SR),2));t=np.arange(int(.6*SR))/SR;sc=[0,2,4,7,9]
    for k in range(n):
        q=k/n;o=q if up else 1-q;st=int(o*14);f=880*2**((sc[st%5]+12*(st//5))/12);i=int(q*d*SR);s=(np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*f*2.76*t)*np.exp(-t/.05))*np.exp(-t/.16);p=rg.uniform(.2,.8);y[i:i+len(s)]+=np.outer(s,[p,1-p])*(.5+.5*rg.rand())
    return rev(y,1.2,.2)
def wheels(d):
    n=int(d*SR);t=np.arange(n)/SR;x=bp(rg.randn(n),180,900)*1.+bp(rg.randn(n),1800,4500)*.35;m=.55+.45*np.abs(np.sin(2*np.pi*1.15*t))**.7;tick=np.zeros(n)
    for k in np.arange(.1,d,.145):
        i=int((k+rg.rand()*.02)*SR);e=int(.03*SR)
        if i+e<n:tick[i:i+e]+=rg.randn(e)*np.exp(-np.arange(e)/SR/.006)
    y=x*m+bp(tick,700,3500)*1.6;y*=np.minimum(1,np.minimum(t/.25,(d-t)/.12));return np.stack([y,np.roll(y,300)],1)
def break_():
    n=int(1.6*SR);t=np.arange(n)/SR;y=bp(rg.randn(n),300,5000)*np.exp(-t/.05)*2.2+np.sin(2*np.pi*150*t*np.exp(-t*2))*np.exp(-t/.07)*1.4
    for k in range(16):
        i=int((.01+rg.rand()**2*.22)*SR);e=int(.05*SR);y[i:i+e]+=bp(rg.randn(e),900,7000)*np.exp(-np.arange(e)/SR/.008)*1.6
    for k in range(46):
        i=int((.18+rg.rand()*1.)*SR);e=int(.04*SR);f=rg.uniform(1600,4200);y[i:i+e]+=np.sin(2*np.pi*f*np.arange(e)/SR)*np.exp(-np.arange(e)/SR/.007)*.45*rg.rand()
    return rev(y,.8,.15)
def step():
    n=int(.3*SR);t=np.arange(n)/SR;return rev(np.sin(2*np.pi*(62+40*np.exp(-t/.02))*t)*np.exp(-t/.06)+bp(rg.randn(n),250,2200)*np.exp(-t/.045)*.6+bp(rg.randn(n),2000,6000)*np.minimum(t/.03,1)*np.exp(-t/.05)*.22,.6,.12)
def munch():
    y=np.zeros(int(.35*SR))
    for k in range(9):
        i=int(rg.rand()*.2*SR);e=int(.06*SR);y[i:i+e]+=bp(rg.randn(e),700,4500)*np.exp(-np.arange(e)/SR/.014)*rg.rand()
    return np.stack([y,y],1)
def pop():
    t=np.arange(int(.14*SR))/SR;y=np.sin(2*np.pi*(420+500*t/.14)*t)*np.exp(-t/.03);return np.stack([y,y],1)
def riser(d):
    n=int(d*SR);t=np.arange(n)/SR;f=180*(6)**(t/d);y=np.sin(2*np.pi*np.cumsum(f)/SR)*.5+bp(rg.randn(n),600,6000)*.7;y*=(t/d)**2.2*np.minimum(1,(d-t)/.02);return np.stack([y,np.roll(y,200)],1)
def crowd_paper(d=.4):y=whoosh(d,900,4000,.4);return y
def lufs(x,extra=''):
    wavfile.write('audio/_t.wav',SR,x.astype(np.float32));o=subprocess.run(['ffmpeg','-hide_banner','-i','audio/_t.wav','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr.split('Summary')[1];g=lambda k:float(o.split(k)[1].split()[0]);return g('I:'),g('Peak:')
db=lambda x:10**(x/20)
track();subprocess.run('fluidsynth -ni -q -g 0.7 -r 48000 -o synth.reverb.active=1 -F audio/musica_raw.wav /usr/share/sounds/sf2/FluidR3_GM.sf2 audio/musica.mid',shell=True,check=True,stdout=subprocess.DEVNULL)
_,m=wavfile.read('audio/musica_raw.wav');m=m.astype(np.float64)/32768;mu=np.zeros((N,2));k=min(N,len(m));mu[:k]=m[:k]
# cascabeles en la musica (sintesis propia)
bt=60/BPM
J=jingle(.05,30)[:int(.5*SR)];J/=np.abs(J).max()
for i in range(int(33*4)):
    if i<132:
        a=int(i*bt*SR);e=min(N,a+len(J));mu[a:e]+=J[:e-a]*np.abs(m).max()*(.10 if i%2 else .06)
subprocess.run(['ffmpeg','-v','error','-y','-i','audio/voz.mp3','-ac','1','-ar',str(SR),'-c:a','pcm_f32le','audio/voz48.wav'],check=True)
_,v=wavfile.read('audio/voz48.wav');v=v.astype(np.float64);vo=np.zeros((N,2));k=min(N,len(v));vo[:k]=v[:k,None]
l,_=lufs(vo);vo*=db(-14-l);print('voz',l,lufs(vo))
fx=np.zeros((N,2))
def add(x,t,g):
    """g = pico relativo"""
    if x.ndim==1:x=np.stack([x,x],1)
    x=x/np.abs(x).max()*g;i=max(0,int(t*SR));e=min(N,i+len(x));fx[i:e]+=x[:e-i]
add(sparkle(1.9,False,30),.1,.28);add(whoosh(2.1,300,1800,.93),0,.4);add(hit(),2.1,1.);add(jingle(1.4,9),2.2,.3);add(sparkle(2.,True,34),2.3,.25);add(jingle(.9,9),4.42,.28)
for t in(10.2,16.15,17.35,21.75,22.75,23.85,27.95,29.25,34.7,35.95,42.2,45.0,53.3):add(whoosh(.85,220,2400,.5),t-.45,.5)
add(whoosh(1.4,200,1500,.5),58.4,.35)
add(jingle(1.6,7),11.8,.26);add(hit(),15.04,.95);add(sparkle(1.,False,14),15.35,.2)
add(bell(392,2.6),18.2,.2);add(sparkle(1.4),20.0,.2)
add(bell(294),23.3,.3);add(bell(349),24.4,.24);add(bell(294),25.5,.24);add(wheels(3.45),23.85,.42);add(hit(),27.27,.95)
for i in range(9):add(pop(),29.62+.125*i,.3)
add(jingle(.7,8),31.4,.2);add(whoosh(.35,500,2500,.7),32.05,.4);add(break_(),32.34,.8);add(hit(1.),32.36,.4)
for i in range(7):add(step(),37.9+.42*i,.42-.02*i)
for t in(41.15,41.45,41.75,42.02):add(munch(),t,.26)
add(jingle(1.,8),36.2,.18);add(bell(440,2.2),48.6,.16);add(jingle(1.2,8),49.4,.24);add(sparkle(1.3),51.75,.24)
add(riser(1.95),54.0,.45);add(hit(2.),55.95,1.);add(sparkle(1.6,True,30),56.05,.22)
for i in range(5):add(crowd_paper(),58.92+.17*i,.22);add(pop(),58.95+.17*i,.2)
add(pop(),60.38,.25);add(pop(),63.33,.3);add(bell(523,3.),65.55,.22);add(jingle(1.8,8),65.5,.25)
for a in(16.46,21.88,28.52,34.84,43.72):add(crowd_paper(.5),a-.05,.28)
# mezcla v2: base musica -18 dB y efectos -20 dB respecto a la voz; sidechain fuerte en ambos
from scipy.ndimage import maximum_filter1d,uniform_filter1d,minimum_filter1d
e=np.sqrt(np.maximum(lp(np.abs(vo[:,0])**2,12),0));h=(e>db(-36)).astype(float)
h=uniform_filter1d(maximum_filter1d(h,int(.34*SR)),int(.16*SR))
t=np.arange(N)/SR;mu*=(np.minimum(1,t/.05)*np.clip((TOT-t)/.9,0,1))[:,None];fx*=np.clip((TOT-t)/.3,0,1)[:,None]
l,_=lufs(mu);mu*=db(-32-l);l,_=lufs(fx);fx*=db(-34-l);print('base: musica',lufs(mu),'efectos',lufs(fx))
DK=8;g=db(-DK*h)[:,None];mu=mu*g;fx=fx*g
bed=mu+fx;C=.87;need=np.min(np.where(np.abs(vo+bed)>C,np.clip((C-np.minimum(np.abs(vo),C))/np.maximum(np.abs(bed),1e-6),0,1),1.),1)
lim=uniform_filter1d(minimum_filter1d(need,int(.012*SR)),int(.006*SR));bed*=lim[:,None];mix=vo+bed
r=lambda x,m:20*np.log10(np.sqrt((x[m]**2).mean())+1e-9);on=h>.98;off=h<.02
print('RMS con voz: voz %.1f musica %.1f efectos %.1f'%(r(vo,on),r(mu,on),r(fx,on)));print('RMS sin voz: musica %.1f efectos %.1f'%(r(mu,off),r(fx,off)))
a=np.array([r(vo,slice(i,i+9600))-r(bed,slice(i,i+9600)) for i in range(0,int(65*SR),9600) if on[i:i+9600].all() and r(vo,slice(i,i+9600))>-35]);print('margen voz/fondo por ventana de 0.2 s: min %.1f p5 %.1f mediana %.1f'%(a.min(),np.percentile(a,5),np.median(a)))
print('voz',lufs(vo),'mix',lufs(mix),'voz intacta:',np.abs((mix-bed)-vo).max()<1e-9)
for n,x in(('mix',mix),('musica',mu),('fx',fx)):wavfile.write(f'audio/{n}.wav',SR,x.astype(np.float32))
