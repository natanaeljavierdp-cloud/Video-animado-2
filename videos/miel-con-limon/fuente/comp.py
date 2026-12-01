import json, sys, os, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W,H,FPS=1080,1920,24; TOTAL=90.75; NF=int(round(TOTAL*FPS))
FONT='/usr/share/fonts/opentype/inter/Inter-Black.otf'
subs=json.load(open('subs.json'))
COL={'k':(17,17,17),'g':(63,163,77),'r':(229,72,47)}
def hexrgb(h): return np.array([int(h[i:i+2],16) for i in (1,3,5)],np.float32)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
r=np.sqrt(((xx-W/2)/W)**2+((yy-H*0.42)/H)**2)
rr=np.clip(r/0.75,0,1)[...,None]
BG=hexrgb('#f8fbf4')*(1-rr)+hexrgb('#dfeed8')*rr
BGR=hexrgb('#fdebe6')*(1-rr)+hexrgb('#f2a596')*rr
def clamp(x,a=0,b=1): return max(a,min(b,x))
def sm(t): t=clamp(t); return t*t*(3-2*t)
def back(t):
    t=clamp(t); c1=1.9; c3=c1+1; return 1+c3*(t-1)**3+c1*(t-1)**2
def render_sub(toks):
    size=96
    while True:
        f=ImageFont.truetype(FONT,size); sp=size*0.28
        ws=[f.getbbox(t)[2]-f.getbbox(t)[0] for t,_,_ in toks]
        tw=sum(ws)+sp*(len(ws)-1)
        if tw<=960 or size<=60: break
        size-=4
    stroke=max(8,size//8); pad=stroke+10
    im=Image.new('RGBA',(int(tw)+2*pad,int(size*1.35)+2*pad),(0,0,0,0)); d=ImageDraw.Draw(im)
    x=pad
    for (t,c,_),w in zip(toks,ws):
        bb=f.getbbox(t)
        d.text((x-bb[0],pad),t,font=f,fill=COL[c]+(255,),stroke_width=stroke,stroke_fill=(255,255,255,255))
        x+=w+sp
    return im
CACHE={}
def frame_rgb(n, src):
    t=n/FPS
    # fondo (con tinte rojo en advertencia)
    w=sm((t-51.2)/0.6)*(1-sm((t-62.2)/0.6))
    bg=BG*(1-w)+BGR*w if w>0 else BG
    fp=os.path.join(src,f'f{n:05d}.png')
    im=np.asarray(Image.open(fp).convert('RGBA'),np.float32)
    a=im[...,3:4]/255
    out=im[...,:3]*a+bg*(1-a)
    img=Image.fromarray(out.clip(0,255).astype(np.uint8))
    # subtítulo
    for k,s in enumerate(subs):
        if s['t0']<=t<s['t1']:
            if k not in CACHE: CACHE[k]=render_sub(s['toks'])
            si=CACHE[k]; u=(t-s['t0'])/0.16
            sc=0.6+0.4*back(u); al=clamp(u*2)
            if t>s['t1']-0.06: al*=clamp((s['t1']-t)/0.06)
            sw,sh=int(si.width*sc),int(si.height*sc)
            if sw>2 and sh>2:
                s2=si.resize((sw,sh),Image.LANCZOS)
                if al<1:
                    aa=np.asarray(s2).copy(); aa[...,3]=(aa[...,3]*al).astype(np.uint8); s2=Image.fromarray(aa)
                cy=300+int(18*(1-sm(u)))
                img.paste(s2,(W//2-sw//2,cy-sh//2),s2)
            break
    d=ImageDraw.Draw(img)
    # barra de progreso
    d.rectangle([0,0,W,13],fill=(255,255,255))
    d.rectangle([0,0,int(W*min(1,t/TOTAL)),13],fill=(63,163,77))
    d.rectangle([0,13,W,15],fill=(31,77,58))
    arr=np.asarray(img).astype(np.float32)
    # fundido a negro final
    fo=sm((t-90.1)/0.6)
    if fo>0: arr*=(1-fo)
    return arr.clip(0,255).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='test':
        src=sys.argv[2]; os.makedirs('ctest',exist_ok=True)
        for fn in sorted(os.listdir(src)):
            n=int(fn[1:6]); Image.fromarray(frame_rgb(n,src)).save(f'ctest/{fn}')
    else:
        src='frames'
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
            '-c:v','libx264','-preset','medium','-crf','8','-pix_fmt','yuv420p','main_hq.mp4'],stdin=subprocess.PIPE)
        for n in range(NF):
            p.stdin.write(frame_rgb(n,src).tobytes())
            if n%240==0: print(n,flush=True)
        p.stdin.close(); p.wait()
