# voice: volume only (one constant level per phrase, changes happen inside the pauses). No EQ, compression, limiter or reverb.
import json,numpy as np,soundfile as sf,subprocess
from scipy.signal import resample_poly
x,sr=sf.read('/home/user/w/voz.wav');W=json.load(open('/home/user/w/words.json'))
h=480;e=np.array([np.sqrt((x[i:i+h]**2).mean()) for i in range(0,len(x),h)]);q=e<.006
cuts=[0];i=0
while i<len(q):
    if q[i]:
        j=i
        while j<len(q) and q[j]:j+=1
        if j-i>=14 and i>20 and j<len(q)-5:cuts.append((i+j)//2)
        i=j
    else:i+=1
cuts.append(len(q));P=[];G=[]
for a,b in zip(cuts,cuts[1:]):
    s=x[a*h:b*h];pk=20*np.log10(abs(resample_poly(s,4,1)).max());act=e[a:b][e[a:b]>.01];L=20*np.log10(np.sqrt((act**2).mean()));P.append((a*h/sr,b*h/sr,pk,L))
P=np.array(P);g=np.minimum(-1.2-P[:,2],-13-P[:,3]);g=np.clip(g,g.min(),g.min()+5.5)
if __name__=='__main__':
    for p,k in zip(P,g):print(*np.round(p,2),'gain',round(k,2),'->',round(p[3]+k,1))
env=np.zeros(len(x))
for (a,b,_,_),k in zip(P,g):env[int(a*sr):int(b*sr)]=k
env[int(P[-1][1]*sr):]=g[-1]
w=np.hanning(4801);w/=w.sum();env=np.convolve(np.pad(env,2400,mode='edge'),w,'valid')[:len(x)]
v=x*10**(env/20);sf.write('/home/user/w/voz_vol.wav',v,sr,subtype='FLOAT')
