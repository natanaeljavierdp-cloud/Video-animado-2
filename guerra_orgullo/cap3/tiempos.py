"""tiempos de palabra: Whisper local ajustado con la onda (el inicio tras una pausa es el de la energia real)"""
import json,numpy as np,soundfile as sf
x,sr=sf.read('/tmp/w3/voz_raw.wav'); h=int(.005*sr); e=20*np.log10(np.sqrt(np.convolve(x*x,np.ones(int(.02*sr))/int(.02*sr),'same')[::h])+1e-6); t=np.arange(len(e))*.005
W=[list(a) for a in json.load(open('/tmp/w3/w_raw.json'))]; W=[['cincuenta' if a=='50' else a,b,c] for a,b,c in W]
q=e<-38; i=0; S=[]
while i<len(q):
    if q[i]:
        j=i
        while j<len(q) and q[j]: j+=1
        if (j-i)*.005>=.07: S.append((t[i],t[min(j,len(t)-1)]))
        i=j
    else: i+=1
for a,b in S:      # cada pausa cae entre dos palabras: la de fin mas cercano y la siguiente
    if b>=t[-1]-.02 or a<.02: 
        if a<.02: W[0][1]=round(b,3)
        continue
    m=(a+b)/2; k=min(range(1,len(W)),key=lambda k:min(abs(W[k][1]-b),abs(W[k][1]-m))+.3*abs(W[k-1][2]-a)); d=b-W[k][1]
    if abs(d)<.62 and (b-a>.10 or abs(d)<.12): print(f'{a:.2f}-{b:.2f} {W[k-1][0]} | {W[k][0]} {W[k][1]} -> {b:.2f}'); W[k][1]=round(float(b),3); W[k-1][2]=round(float(min(a,b)),3)
for k in range(1,len(W)): assert W[k][1]>W[k-1][1],(k,W[k-1],W[k])
json.dump(W,open('/tmp/w3/w_cut.json','w'),ensure_ascii=False)
