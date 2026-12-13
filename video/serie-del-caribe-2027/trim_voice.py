import subprocess, numpy as np, json, re, sys
W=sys.argv[1]
sr=44100
a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'{W}/assets/voz.mp3','-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True).stdout,dtype=np.float32).copy()
out=subprocess.run(['ffmpeg','-hide_banner','-i',f'{W}/assets/voz.mp3','-af','silencedetect=n=-42dB:d=0.3','-f','null','-'],capture_output=True,text=True).stderr
st=[float(x) for x in re.findall(r'silence_start: ([\d.]+)',out)]
en=[float(x) for x in re.findall(r'silence_end: ([\d.]+)',out)]
sil=list(zip(st,en))
# ellipsis pauses ("...") kept intact
keep=[2.4,20.6,35.9,47.0,58.1,65.95]
target=float(sys.argv[2])
def plan(k):
    cuts=[]
    for s,e in sil:
        d=e-s
        if e>=len(a)/sr-0.05: continue
        if any(abs(s-x)<0.35 for x in keep): continue
        nd=max(0.26, d*k)
        c=d-nd
        if c>0.03:
            mid=(s+e)/2
            cuts.append((mid-c/2, mid+c/2))
    return cuts
lo,hi=0.0,1.0
for _ in range(30):
    k=(lo+hi)/2
    tot=sum(e-s for s,e in plan(k))
    if tot>target: lo=k
    else: hi=k
cuts=plan(lo)
print('k',round(lo,3),'removed',round(sum(e-s for s,e in cuts),3))
for s,e in sil: print(f"  sil {s:.2f}-{e:.2f} ({e-s:.2f})")
# splice with 8ms crossfade
pieces=[];prev=0
for s,e in cuts:
    pieces.append(a[int(prev*sr):int(s*sr)]); prev=e
pieces.append(a[int(prev*sr):])
fx=int(0.008*sr); outa=pieces[0]
for p in pieces[1:]:
    r=np.linspace(0,1,fx,dtype=np.float32)
    outa=np.concatenate([outa[:-fx], outa[-fx:]*(1-r)+p[:fx]*r, p[fx:]])
# cut trailing silence after last word, keep 0.25 s tail
env=np.sqrt(np.convolve(outa**2,np.ones(441)/441,'same'))
idx=np.where(20*np.log10(env+1e-9)>-45)[0]
end=idx[-1]/sr; start=idx[0]/sr
print('speech start',round(start,3),'speech end',round(end,3))
outa=outa[:int((end+0.25)*sr)]
outa.astype(np.float32).tofile(f'{W}/assets/voz_edit.f32')
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(sr),'-ac','1','-i',f'{W}/assets/voz_edit.f32','-c:a','pcm_s24le',f'{W}/assets/voz_edit.wav'])
json.dump({'cuts':cuts,'end':end},open(f'{W}/assets/cuts.json','w'))
print('dur',len(outa)/sr)
