import json,numpy as np,subprocess
SR=44100
x=np.fromfile("voz_ed.f32",np.float32).copy()
W=json.load(open("words.json"))
# group into sentences at . ? (and keep commas in same)
groups=[];cur=[]
for w in W:
    cur.append(w)
    if w["w"][-1] in ".?": groups.append(cur);cur=[]
if cur: groups.append(cur)
lv=[]
for g in groups:
    a=int(g[0]["s"]*SR); b=int(g[-1]["e"]*SR)
    seg=x[a:b]; f=2048; n=len(seg)//f
    r=np.sqrt((seg[:n*f].reshape(n,f)**2).mean(1)); r=r[r>np.percentile(r,40)]
    lv.append(20*np.log10(np.sqrt((r**2).mean())+1e-9))
ref=np.median(lv)
gain=np.ones(len(x),np.float32)
for g,L in zip(groups,lv):
    a=int(max(0,g[0]["s"]-0.05)*SR); b=int((g[-1]["e"]+0.08)*SR)
    gain[a:b]=10**(np.clip(ref-L,-6,6)/20)
    print(f"{ref-L:+.1f} dB  "+" ".join(w['w'] for w in g))
k=int(0.06*SR); gain=np.convolve(gain,np.ones(k)/k,mode="same").astype(np.float32)
y=x*gain
y.tofile("voz_lv.f32")
subprocess.run(["ffmpeg","-y","-v","error","-f","f32le","-ar",str(SR),"-ac","1","-i","voz_lv.f32","-c:a","pcm_s16le","voz_lv.wav"])
