import soundfile as sf,numpy as np,json,subprocess,re
x,sr=sf.read('/tmp/w2/voz_raw.wav'); o=subprocess.run('ffmpeg -hide_banner -i /tmp/w2/voz_raw.wav -af silencedetect=-38dB:d=0.06 -f null -',shell=True,capture_output=True,text=True).stderr
S=list(zip(map(float,re.findall(r'silence_start: ([\d.\-]+)',o)),map(float,re.findall(r'silence_end: ([\d.]+)',o))))
W=json.load(open('/tmp/w2/w_raw.json')); G=[]
E={17.3806:.52,31.2843:.46,18.95:.16,34.0071:.16}          # pausas de efecto (segundos de silencio finales)
for a,b in S:
    a=max(a,0); d=b-a; t=min(d,.105)
    for k,v in E.items():
        if abs(b-k)<.03: t=v
    if b>len(x)/sr-.12: t=.05
    if a<.03: t=.02
    G.append((a,b,t))
out=[];p=0;f=int(.004*sr); mp=[]; n=0
def seg(a,b): 
    s=x[int(a*sr):int(b*sr)].copy(); m=min(f,len(s)//2)
    if m: r=np.linspace(0,1,m); s[:m]*=r; s[-m:]*=r[::-1]
    return s
for a,b,t in G+[(len(x)/sr,len(x)/sr,0)]:
    d=b-a; k=min(t,d); m1=a+k*.55; m2=b-k*.45; s=seg(p,m1); mp.append((p,m1,n/sr)); out.append(s); n+=len(s)
    if t>d: z=np.zeros(int((t-d)*sr)); out.append(z); n+=len(z)
    p=m2
v=np.concatenate(out); sf.write('/tmp/w2/voz.wav',v,sr,subtype='FLOAT'); print('dur',len(v)/sr,len(G))
def M(t):
    for a,b,o_ in mp:
        if t<b: return o_+max(t-a,0)
    return o_+t-a
R=[]
sp={'88':['ochenta','y','ocho'],'%':['por','ciento'],'12':['doce'],'50':['cincuenta']}
for w,a,b in W:
    a,b=M(a),M(b); q=sp.get(w,[w]); 
    for i,c in enumerate(q): R.append((c,round(a+(b-a)*i/len(q),3),round(a+(b-a)*(i+1)/len(q),3)))
json.dump(R,open('/tmp/w2/w_cut.json','w'),ensure_ascii=False); print(' '.join(f'{i}:{c}[{a}]' for i,(c,a,b) in enumerate(R)),R[-1])
