"""union, etiquetas y subtitulos (fuera de RunPod): compose.py carpeta_segmentos trabajo salida.mp4 [solo cuadros a,b,c -> png]"""
import sys,os,json,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
import plan,subs
seg,W,out=sys.argv[1:4]; only=[int(x) for x in sys.argv[4].split(',')] if len(sys.argv)>4 else None; FONT=sys.argv[5] if len(sys.argv)>5 else W+'/../assets/Montserrat.ttf'
def font(s):
    f=ImageFont.truetype(FONT,s); f.set_variation_by_axes([900]); return f
FS={s:font(s) for s in range(24,132)}; Y0=262
def alto(g):
    # en las tomas de Puerto Rico el subtitulo se mueve para no tapar la bandera
    t=' '.join(w[0] for w in g)
    if t in ('Pero el boricua','viene con','su caldero.'): return 222
    if t in ('Cayó en','el sofrito,','con arroz','y cerdo,','y ya no hay'): return 640
    if t=='Navidad sin él.': return 700
    return Y0
def arregla(f,j,k):
    from scipy.ndimage import gaussian_filter as gf
    if k==9 and 1318<=j<=1378:   # franja clara del piso bajo el borde de la mesa
        r=(f[1800:].max(2)>120).mean(1); q=np.where(r>.02)[0]
        if len(q): y=1800+q.min()-8; f=f.copy(); f[y:]=f[2*y-1-np.arange(y,1920)]
    if k==6:     # reflejo de luz sobre el mar del mapa
        x0,x1,y0,y1=240,900,1000,1620; a=f[y0:y1,x0:x1].astype(np.float32); yy,xx=np.mgrid[y0:y1,x0:x1]
        cx=np.interp(j,[715,750],[515,590]); d=np.hypot((xx-cx)/150.,(yy-1275)/225.); m=np.clip((1.25-d)/.35,0,1); m=m*m*(3-2*m)
        mar=(a[...,2]>78)&(a[...,0]<175)&(a[...,2]>a[...,1]*.8); mar=gf(mar.astype(np.float32),2)>.6
        k=(mar&(d>1.0)).astype(np.float32); g2=lambda z:gf(z,11.2)+.05*gf(z,32); k4=k[::4,::4]; den=g2(k4)+1e-6; bs=np.stack([g2(a[::4,::4,c]*k4)/den for c in range(3)],-1)
        base=np.asarray(Image.fromarray(bs.clip(0,255).round().astype(np.uint8)).resize((x1-x0,y1-y0),Image.BICUBIC)).astype(np.float32)
        lum=a.mean(2); det=(gf(lum,1.5)-gf(lum,12))*.35; b=base+det[...,None]; w=(m*gf(mar.astype(np.float32),2))[...,None]
        f=f.copy(); f[y0:y1,x0:x1]=np.clip(a*(1-w)+b*w,0,255).round().astype(np.uint8)
    return f
G=subs.groups(json.load(open(W+'/words_raw.json'))); L=json.load(open(W+'/labels.json'))
_c={}
def word(t,key,size):
    k=(t,key,size)
    if k not in _c:
        S=2; f=font(size*S) if (size*S) not in FS else FS[size*S]; st=round(size*.115*S); w=f.getlength(t); im=Image.new('RGBA',(int(w)+4*st+20,int(size*S*1.9)),(0,0,0,0)); d=ImageDraw.Draw(im); o=(2*st+10,int(size*S*.32))
        sh=Image.new('RGBA',im.size,(0,0,0,0)); ImageDraw.Draw(sh).text((o[0],o[1]+st*.5),t,font=f,fill=(0,0,0,150),stroke_width=st,stroke_fill=(0,0,0,150)); im=Image.alpha_composite(sh,im); d=ImageDraw.Draw(im)
        d.text(o,t,font=f,fill=(255,214,10,255) if key else (255,255,255,255),stroke_width=st,stroke_fill=(0,0,0,255)); _c[k]=(im,o,w/S,size)
    return _c[k]
def put(fr,t,key,size,x,y,sc=1,al=1):
    """x = borde izquierdo de la palabra, y = centro"""
    im,o,w,_=word(t,key,size); s=sc/2; g=im.resize((max(1,round(im.width*s)),max(1,round(im.height*s))),Image.LANCZOS)
    if al<1: g.putalpha(g.getchannel('A').point(lambda v:int(v*al)))
    cx=x+w/2; cy=y; px=cx-(o[0]+w)*s; py=cy-(o[1]+size*1.22)*s; fr.alpha_composite(g,(max(0,round(px)),max(0,round(py)))) if px>=0 and py>=0 else fr.paste(g,(round(px),round(py)),g)
def layout(ws,size,mx):
    while True:
        sp=FS[24].getlength(' ')*size/24*1.6; q=[FS[24*1].getlength('x') and font_w(t,size) for t in ws]; tot=sum(q)+sp*(len(ws)-1)
        if tot<=mx or size<=60: return size,q,sp,tot
        size-=2
_f={}
def font_w(t,s):
    if s not in _f: _f[s]=font(s)
    return _f[s].getlength(t)
def pop(q): return 1 if q>.2 else (.6+.52*min(1,q/.085) if q<.085 else 1.12-.12*(q-.085)/.115)
def overlay(fr,i):
    t=i/24+.02
    for l in L:
        p=l['p'].get(str(i))
        if not p or not l['a']<=t<=l['b']: continue
        x,y=p; y+=280 if 'ISLAS' in l['t'] else 0
        if not 60<x<1020: continue
        big=l['a']>58; size=56 if big else 60; y=min(y,1440); ls=l['t'].split('|'); a=min(1,(t-l['a'])/.12,1 if big else (l['b']-t)/.12+.01)
        ws=max(font_w(z,size) for z in ls)
        if big:   # nombres de los platos: repartidos bajo cada plato, sin salirse
            size=48; ws=max(font_w(z,size) for z in ls); 
        x=min(max(x,ws/2+44),1080-44-ws/2)
        for k,z in enumerate(ls): put(fr,z,True if big else False,size,x-font_w(z,size)/2,y+(k+(0 if big else 0))*size*1.08,pop(t-l['a']),max(0,a))
    for a,b,g in G:
        if a<=t<b:
            size,q,sp,tot=layout([w[0] for w in g],94,930); x=540-tot/2
            for (tx,key,s,e),w in zip(g,q):
                if t>=s-.03: put(fr,tx,key,size,x,alto(g),pop(t-s+.03))
                x+=w+sp
    return fr
def reader(i):
    p=subprocess.Popen(['ffmpeg','-v','error','-i',f'{seg}/s{i}.mp4','-vf','scale=in_color_matrix=bt709:out_range=full,format=rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE,bufsize=1<<24); return p
def frames():
    N=1080*1920*3; rd=lambda p:(lambda b:np.frombuffer(b,np.uint8).reshape(1920,1080,3) if len(b)==N else None)(p.stdout.read(N)); cur=None
    n=len(plan.SEG); nxt={}; 
    prev=None
    for k in range(n):
        w,a,b=plan.ext(k); p=reader(k); head=2*plan.PAD if k else 0
        for j in range(a,b+1):
            f=rd(p); assert f is not None,(k,j)
            if os.path.exists(f'{seg}/p{j:05d}.png'): f=np.asarray(Image.open(f'{seg}/p{j:05d}.png').convert('RGB'))   # cuadro repetido suelto
            f=arregla(f,j,k)
            if k and j<a+head: m=(j-a+1)/(head+1); m=m*m*(3-2*m); f=(prev[j].astype(np.float32)*(1-m)+f*m).round().astype(np.uint8)
            if k<n-1 and j>b-2*plan.PAD: nxt[j]=f; continue
            yield j,f
        prev=nxt; nxt={}; p.wait()
if __name__=='__main__':
    enc=None if only else subprocess.Popen(f'ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -c:v libx264 -preset medium -crf 8 -color_primaries bt709 -color_trc bt709 -colorspace bt709 {out}'.split(),stdin=subprocess.PIPE)
    c=0
    for j,f in frames():
        assert j==c,(j,c); c+=1
        if only and j not in only: continue
        im=overlay(Image.fromarray(f).convert('RGBA'),j).convert('RGB'); a=np.asarray(im)
        k=(j-1464)/11
        if k>0: a=(a*(1-min(1,k))).astype(np.uint8)
        if only: Image.fromarray(a).save(f'{out}/f{j:05d}.png')
        else: enc.stdin.write(a.tobytes())
    if enc: enc.stdin.close(); enc.wait()
    print('cuadros',c)
