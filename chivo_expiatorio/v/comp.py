"Composicion: transiciones, luz, grano y subtitulos. python comp.py ROOT FRAMES OUT.mkv f0 f1 [escala]"
import sys,os,json,subprocess,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import plan,subs
cv2.setNumThreads(1); ROOT=sys.argv[1]; FD=sys.argv[2]; W,H=1080,1920; f32=np.float32
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def ns(seed,o=5,g=.55,c0=3,w=W,h=H,ax=1.):
    r=np.random.default_rng(seed); t=np.zeros((h,w),f32); a=1;S=0
    for k in range(o): c=c0*2**k; t+=a*cv2.resize(r.random((int(c*h/w*ax)+2,c+2)).astype(f32),(w,h),interpolation=cv2.INTER_CUBIC); S+=a; a*=g
    t/=S; lo,hi=np.percentile(t[::8,::8],[1,99]); return np.clip((t-lo)/(hi-lo),0,1)
y,x=np.mgrid[0:H,0:W].astype(f32); u,v=x/W,y/H
N=[ns(i) for i in range(4)]; NF=ns(9,4,.6,10)
VG=(1-.50*np.clip(((u-.5)/.72)**2+((v-.5)/.78)**2,0,1)**1.5)[...,None]
rg=np.random.default_rng(5); GR=[cv2.GaussianBlur(rg.normal(0,1,(H+64,W+64)).astype(f32),(0,0),.8) for _ in range(3)]
LIN=cv2.resize(cv2.imread(f'{ROOT}/tex/Fabric030_Color.jpg')[...,::-1],(W,W)).astype(f32)/255; LIN=np.tile(LIN,(2,1,1))[:H]; LIN=LIN/LIN.mean()
PAP=cv2.resize(cv2.imread(f'{ROOT}/t/base_L.jpg')[...,::-1],(W,H)).astype(f32)/255
def noisewipe(A,B,a,field,soft=.18): m=ss(0,1,(a*(1+2*soft)-soft-field)/soft+.5)[...,None]; return A*(1-m)+B*m,m
def trans(ty,A,B,a,fi):
    if ty is None: return B
    b=np.sin(np.pi*a)
    if ty in('polvo','arena','humo'):
        d={'polvo':-1,'arena':1,'humo':1}[ty]; M=np.float32([[1,0,d*(a-.5)*420],[0,1,(a-.5)*(-260 if ty=='humo' else -40)]]); n=cv2.warpAffine(N[fi%3],M,(W,H),borderMode=cv2.BORDER_REFLECT); n2=cv2.warpAffine(N[3],np.float32([[1.3,0,-d*(a-.5)*600-100],[0,1.3,-200]]),(W,H),borderMode=cv2.BORDER_REFLECT)
        fd=.55*n+.45*(u if d<0 else 1-u); k=int(3+26*b)|1; bl=lambda I:cv2.blur(I,(k,3)); I,_=noisewipe(bl(A),bl(B),a,fd,.3); col=f32([.055,.045,.06]) if ty=='humo' else f32([.78,.44,.20])*(.55+.55*(1-v[...,None])); al=(b**1.1*np.clip(.25+1.15*n*n2*1.8,0,.96 if ty!='polvo' else .85))[...,None]; return I*(1-al)+col*al*(.75+.5*n2[...,None])
    if ty=='oro':
        fd=.75*N[fi%3]+.25*np.hypot(u-.5,(v-.5)*1.4); s=.10; I,_=noisewipe(A,B,a,fd,s); e=np.exp(-((a*(1+2*s)-s-fd)/.045)**2)*min(1,b*2.); g=cv2.GaussianBlur(e,(0,0),14); return I*(1-.5*e[...,None])+e[...,None]*f32([1.,.60,.24])*.72+g[...,None]*f32([1.,.45,.12])*.34
    if ty=='tela':
        c=(-1.15+2.6*a); w=1.35; q=(u-c)/w+.018*np.sin(v*3.1+a*4)+.010*np.sin(v*7.3+2+a*6)
        # pliegues irregulares: altura 1D con varias escalas que se abren hacia abajo; luz lateral + contraluz
        r1=np.random.default_rng(12); g_=np.arange(1400)/1000.-.2; hh=sum(A_*np.sin(2*np.pi*(k_*g_+p_)+1.1*np.sin(2*np.pi*(k_*.37*g_+p_*3))) for k_,A_,p_ in zip((2.3,4.1,7.7,13.,21.),(1.,.8,.55,.30,.16),r1.random(5))); d_=np.gradient(hh)*1000; d_/=np.abs(d_).max(); lit=.50-.34*d_/(np.sqrt(.12+d_*d_))+.10*(hh/np.abs(hh).max()); ld=np.interp((q+.05*(v-.5)*(q-.5)).ravel(),g_,lit).reshape(q.shape).astype(f32); ld=ld*(.86+.28*N[1])*(.55+.55*(1-v)**1.2)
        m=(ss(0,.03,q)*(1-ss(.97,1.,q)))[...,None]; I=B*(q<.5)[...,None]+A*(q>=.5)[...,None]; C=(LIN**.6)*(f32([.80,.50,.27])*ld[...,None]+f32([.10,.06,.05])*(1-ld[...,None])); C=cv2.blur(C,(25,1)); m=cv2.blur(m,(41,1))[...,None]; return I*(1-m)+C*m
    if ty=='llama':
        nn=np.vstack([N[2],N[2][::-1]]); r=nn[int(a*900):int(a*900)+H]; fd=.5*r+.5*np.hypot((u-.5)*1.5,(v-.55)); I,_=noisewipe(A,B,a,fd,.25); al=b**.8*np.clip(.55+.8*r-.5*np.abs(u-.5),0,1); c=np.stack([np.clip(1.05*al,0,1.),np.clip(al*(.20+.50*al),0,.75),np.clip(al*al*al*.34,0,.4)],-1); return I*(1-.90*al[...,None])+c*min(1,b*1.4)
    if ty=='pagina':
        ea=ss(-.05,1.05,a); R_=150.; sl=.16; p=x+(v-.5)*H*sl; xf=W*1.25-(W*1.25+R_*2.2+W*.35)*ea; d=p-xf      # d>0: ya se ve B ; borde curvo entre 0 y R
        I=np.where((d>0)[...,None],B,A); sdw=np.where(d>0,1-.62*np.exp(-np.maximum(d-R_,0)/90.)*(ea<.99),1.); I=I*sdw[...,None]; q=np.clip(d/R_,0,1); al=((d>-2)&(d<R_)); th=np.arcsin(np.clip(q,0,1)); back=PAP[:,::-1]*(.45+.62*np.cos(th*1.15-.35))[...,None]*f32([1.,.93,.80]); m=cv2.GaussianBlur(al.astype(f32),(3,3),0)[...,None]; I=I*(1-m)+back*m; dk=np.where(d<=0,1-.35*np.exp(d/70.),1.); return I*dk[...,None]
    if ty=='iris':
        z=1+2.6*a**1.6; A=cv2.warpAffine(A,cv2.getRotationMatrix2D((W/2,H/2),0,z),(W,H),flags=cv2.INTER_LINEAR); r=np.hypot((u-.5),(v-.5)*H/W*1.); fd=np.clip(r/1.05,0,1)*.8+.2*N[0]; I,_=noisewipe(A*(1-.7*b),B,a,fd,.22); return I
    return A*(1-a)+B*a
_c={}
def shot(n,f):
    k=(n,f)
    if k not in _c:
        if len(_c)>6: _c.pop(next(iter(_c)))
        p=f'{FD}/{n}/{f:05d}.png'; I=cv2.imread(p)
        if I is None:
            q=sorted(int(z[:5]) for z in os.listdir(f'{FD}/{n}') if z.endswith('.png')); assert os.environ.get('PREV') and q,p; g=min(q,key=lambda z:abs(z-f)); I=cv2.imread(f'{FD}/{n}/{g:05d}.png'); p=f'{FD}/{n}/{g:05d}.png'
        if I.shape[1]!=W: assert os.environ.get('PREV'),I.shape; I=cv2.resize(I,(W,H),interpolation=cv2.INTER_CUBIC)
        j=p[:-3]+'json'; _c[k]=((I[...,::-1].astype(f32)/255),json.load(open(j)) if os.path.exists(j) else None)
    return _c[k]
def rays(I,s,k=.5):
    "rayos de luz desde el sol"
    if s is None or s[2]<0 or not(-.6<s[0]<1.6 and -.5<s[1]<1.3): return I
    w,h=W//4,H//4; S=cv2.resize(I,(w,h),interpolation=cv2.INTER_AREA); l=S@f32([.3,.59,.11]); hz=ss(.42,.85,l)[...,None]; B=S*hz; cx,cy=s[0]*w,s[1]*h; n=5; D=1.
    for i in range(n): z=1+D*.16; M=np.float32([[z,0,cx*(1-z)],[0,z,cy*(1-z)]]); B=.5*B+.5*cv2.warpAffine(B,M,(w,h),flags=cv2.INTER_LINEAR); D*=1.45
    B=cv2.GaussianBlur(B,(0,0),3); R=cv2.resize(B,(W,H),interpolation=cv2.INTER_CUBIC); return 1-(1-np.clip(I,0,1))*(1-np.clip(R*k*f32([1.,.78,.52]),0,.8))
def glow(I,k=.42):
    S=cv2.resize(I,(W//4,H//4),interpolation=cv2.INTER_AREA); l=S.max(-1); B=S*ss(.66,1.05,l)[...,None]; G=cv2.GaussianBlur(B,(0,0),4)*.55+cv2.GaussianBlur(B,(0,0),14)*.6+cv2.GaussianBlur(B,(0,0),42)*.6; G=cv2.resize(G,(W,H),interpolation=cv2.INTER_CUBIC)*f32([1.,.80,.55]); return 1-(1-np.clip(I,0,1))*(1-np.clip(G*k,0,.9))
def grade(I):
    l=(I@f32([.3,.59,.11]))[...,None]; I=I+(1-ss(0,.38,l))*f32([-.006,.000,.020]); I=l+(I-l)*1.03; I=np.clip(I,0,1); s=I*I*(3-2*I); return I*.72+s*.28
FZ=[5.44,40.15]
SUB=subs.build(ROOT+'/palabras.json'); FT=ImageFont.truetype(ROOT+'/fonts/Mont800.ttf',92); _s={}
CR,NV,GO=(247,244,236),(14,26,43),(236,178,72)
def layout(L):
    ws=[FT.getlength(w.upper()) for w,*_ in L]; sp=FT.getlength(' ')*1.05; rows=[];r=[];wd=0
    for i,w in enumerate(ws):
        if r and wd+sp+w>900: rows.append((r,wd)); r=[];wd=0
        wd+=w+(sp if r else 0); r.append(i)
    rows.append((r,wd)); pos={}
    for j,(r,wd) in enumerate(rows):
        X=(W-wd)/2
        for i in r: pos[i]=(X,255+j*108); X+=ws[i]+sp
    return pos,ws
def word(w,g):
    k=(w,g)
    if k not in _s:
        s=2; F=ImageFont.truetype(ROOT+'/fonts/Mont800.ttf',92*s); b=F.getbbox(w,stroke_width=11*s); pad=34*s; im=Image.new('RGBA',(b[2]-b[0]+2*pad,150*s+2*pad),(0,0,0,0)); d=ImageDraw.Draw(im); o=(pad-b[0],pad); d.text(o,w,font=F,fill=(*NV,255),stroke_width=11*s,stroke_fill=(*NV,255)); d.text(o,w,font=F,fill=(*(GO if g else CR),255)); a=np.asarray(im).astype(f32)/255; a=cv2.resize(a,None,fx=1/s,fy=1/s,interpolation=cv2.INTER_AREA); sh=cv2.GaussianBlur(a[...,3],(0,0),9)*.55; _s[k]=(a,sh,(b[0]/s-pad/s),-pad/s)
    return _s[k]
def subt(I,t):
    for a,e,L in SUB:
        if a<=t<e:
            pos,ws=layout(L)
            for i,(w,g,s0,s1) in enumerate(L):
                k=np.clip((t-(s0-.04))/.11,0,1)
                if k<=0: continue
                q,sh,ox,oy=word(w.upper(),g); z=1+.16*(1-k)**2 if k<1 else 1.; act=s0-.04<=t<s1+.02; al=k*min(1,(e-t)/.06+.2)
                if z!=1.: h,w_=q.shape[:2]; M=cv2.getRotationMatrix2D((w_/2,h/2),0,z*.97); q=cv2.warpAffine(q,M,(w_,h)); 
                X=int(round(pos[i][0]+ox)); Y=int(round(pos[i][1]+oy)); h,w_=q.shape[:2]; x0,y0=max(0,X),max(0,Y); x1,y1=min(W,X+w_),min(H,Y+h); cx=slice(x0-X,x1-X); cy=slice(y0-Y,y1-Y); R=I[y0:y1,x0:x1]; S_=(sh[cy,cx]*al)[...,None]; R=R*(1-S_*.8); A_=(q[cy,cx,3]*al)[...,None]; I[y0:y1,x0:x1]=R*(1-A_)+q[cy,cx,:3]*A_
    return I
def frame(f):
    t=f/24; i=next(k for k,s in enumerate(plan.SH) if round(s[1]*24)<=f<round(s[2]*24) or k==len(plan.SH)-1); n,a,b,tr,h=plan.SH[i]; I,s=shot(n,f); P=None
    fa=round(a*24)
    if tr and f<fa+h: P=(plan.SH[i-1][0],n,(f-(fa-h)+.5)/(2*h),tr)
    elif i+1<len(plan.SH):
        n2,a2,_,tr2,h2=plan.SH[i+1]; fb=round(a2*24)
        if f>=fb-h2: P=(n,n2,(f-(fb-h2)+.5)/(2*h2),tr2)
    ry=lambda n:rays(glow(shot(n,f)[0]),shot(n,f)[1])
    if P: I=trans(P[3],ry(P[0]),ry(P[1]),P[2],i)
    else: I=ry(n)
    I=grade(np.clip(I,0,1))
    for z in FZ:
        if 0<=t-z<.5: k=np.exp(-(t-z)*9); I=I*(1+.38*k)+f32([.10,.07,.03])*k
    I=I*VG; r=np.random.default_rng(f); ox,oy=r.integers(0,64,2); G=GR[f%3][oy:oy+H,ox:ox+W]; I=I+(G*.0125*(1.1-.6*I.mean(-1)))[...,None]
    I=np.clip(I,0,1); 
    fo=1-ss(plan.END-.62,plan.END-.08,t); I=I*fo; I=subt(I,t); return (np.clip(I,0,1)*255+.5).astype('u1')
if __name__=='__main__':
    out,f0,f1=sys.argv[3],int(sys.argv[4]),int(sys.argv[5])
    if out.endswith('.png'):
        for f in range(f0,f1+1): Image.fromarray(frame(f)).save(out%f)
    else:
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264rgb','-crf','0','-preset','ultrafast',out],stdin=subprocess.PIPE)
        for f in range(f0,f1+1): p.stdin.write(frame(f).tobytes())
        p.stdin.close(); assert p.wait()==0; print('COMP',out,f0,f1)
