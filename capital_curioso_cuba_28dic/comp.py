"""comp.py dir_cuadros salida.mp4 [--sheet t1,t2,.. hoja.jpg] : textos, tarjetas y subtitulos sobre los cuadros 3D"""
import sys,os,json,math,subprocess,functools; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,plan
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from multiprocessing import Pool
W,H=1080,1920; T=plan.T; P=plan.S; NAVY=(11,31,58); RED=(214,40,40); WH=(255,255,255); GR=(168,184,204); D=sys.argv[1]
NF=round(plan.END*30)
ss=lambda a,b,x: (lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a)))); 
def pop(u,d=.28): 
    t=min(1,max(0,u/d)); return 1+2.2*(t-1)**3+1.2*(t-1)**2
@functools.lru_cache(None)
def F(n,s): 
    f=ImageFont.truetype('fonts/%s.ttf'%('Anton' if n=='A' else 'Montserrat'),s)
    if n!='A': f.set_variation_by_name(n)
    return f
@functools.lru_cache(600)
def txt(t,font,size,fill=WH,stroke=0,box=None,pad=(26,12),shadow=1.,rad=14):
    f=F(font,size); l,a,r,b=f.getbbox(t,stroke_width=stroke); m=44; asc=f.getbbox('ÁÉH',stroke_width=stroke)[1]; base=f.getbbox('H',stroke_width=stroke)[3]
    top=asc if box is None else f.getbbox('É' if any(c in t for c in 'ÁÉÍÓÚÑ') else 'H')[1]
    w=r-l+2*(pad[0] if box else 0); h=base-top+2*(pad[1] if box else 0); im=Image.new('RGBA',(w+2*m,h+2*m)); xy=(m-l+(pad[0] if box else 0),m-top+(pad[1] if box else 0))
    s=Image.new('L',im.size); d=ImageDraw.Draw(s)
    if box: d.rounded_rectangle((m,m,m+w,m+h),rad,fill=150)
    else: d.text((xy[0],xy[1]+5),t,font=f,fill=255,stroke_width=stroke+5)
    s=s.filter(ImageFilter.GaussianBlur(11)).point(lambda v:int(min(255,v*1.1)*.82*shadow)); im.paste((3,9,20,255),(0,0),s)
    d=ImageDraw.Draw(im)
    if box: d.rounded_rectangle((m,m,m+w,m+h),rad,fill=box)
    d.text(xy,t,font=f,fill=fill,stroke_width=stroke,stroke_fill=NAVY); return im
def put(c,im,x,y,a=1.,s=1.,anc='c'):
    if a<=.01: return
    if abs(s-1)>.002: im=im.resize((max(1,round(im.width*s)),max(1,round(im.height*s))),Image.LANCZOS)
    if a<.99: im=im.copy(); im.putalpha(im.getchannel('A').point(lambda v:int(v*a)))
    x=x-im.width/2 if anc=='c' else x-44*s; c.alpha_composite(im,(0,0)) if 0 else c.paste(im,(round(x),round(y-im.height/2)),im)
def tag(c,t,x,y,t0,t1,now,font='A',size=100,anc='c',**k):
    if t0<=now<t1: u=now-t0; put(c,txt(t,font,size,**k),x,y,ss(0,.12,u)*(1-ss(t1-.14,t1,now)),pop(u)*(1+.012*math.sin(now*2.2)),anc)
# --- subtitulos
w=[list(x) for x in json.load(open('work/words.json'))]; w[79][0]=26.90
def mg(i,s): w[i][2]=s; w[i][1]=w[i+1][1]; w[i+1][2]=None
mg(19,'F-35'); mg(61,'Díaz-Canel'); w[97][2]='uno'; w[86][2]='Estados'
w=[x for x in w if x[2]]; G=[]; g=[]
for x in w:
    g.append(x); n=sum(len(q[2])+1 for q in g)
    if x[2][-1] in ',.?:' or n>=16 or len(g)==4: G.append(g); g=[]
if g: G.append(g)
# no dejar palabras cortas sueltas al final de un grupo
for i in range(len(G)-1):
    while len(G[i])>1 and G[i][-1][2].lower() in('de','la','el','y','a','que','un','una','lo','en','con','se','las','desde','hasta','o','es','esta'): G[i+1].insert(0,G[i].pop())
SUB=[]
for i,g in enumerate(G):
    a=T(g[0][0]+.001); e=T(g[-1][1]-.001); n=T(G[i+1][0][0]+.001) if i+1<len(G) else e+.6; SUB.append((a-.04,n-.04 if n-e<.55 else e+.35,[(T(q[0]+.001)-.04,q[2]) for q in g]))
_f=F('Black',88); DY=(_f.getbbox('H')[1]-_f.getbbox('ÁÉH')[1])/2
def subs(c,now):
    for a,b,ws in SUB:
        if a<=now<b:
            size=88; f=F('Black',size); sp=22; L=[[]]; ln=0
            for q in ws:
                wd=f.getlength(q[1])
                if ln+wd>890: L.append([]); ln=0
                L[-1].append((q,wd)); ln+=wd+sp
            cur=[q for q in ws if q[0]<=now]; cur=cur[-1] if cur else None; y=290 if len(L)==1 else 250
            for l in L:
                x=W/2-(sum(k[1] for k in l)+sp*(len(l)-1))/2
                for q,wd in l:
                    if q[0]<=now: 
                        on=q is cur; im=txt(q[1],'Black',size,fill=WH,stroke=0 if on else 6,box=RED if on else None,pad=(14,13)) ; put(c,im,x+wd/2,y+(DY if on else 0) if not any(q_ in q[1] for q_ in 'ÁÉÍÓÚÑ') else y,1,.86+.14*min(1,(now-q[0])/.09))
                    x+=wd+sp
                y+=112
# --- tarjetas
@functools.lru_cache(4)
def photo(n): return Image.open('assets/%s.jpg'%n).convert('RGB')
def card(c,n,crop,name,role,t0,t1,now):
    if not t0<=now<t1: return
    u=now-t0; CW,CH,IH=510,670,528; e=1-(1-min(1,u/.38))**3; x=round(46-600*(1-e)); y=round(432+5*math.sin(now*1.6)); z=1+.018*u
    p=photo(n); cx,cy,s=crop; pw=(CW-20)/s/z; ph=(IH-10)/s/z; im=p.resize((CW-20,IH-10),Image.LANCZOS,box=(cx-pw/2,cy-ph/2,cx+pw/2,cy+ph/2))
    k=Image.new('RGBA',(CW+120,CH+120)); d=ImageDraw.Draw(k); d.rounded_rectangle((60,60,60+CW,60+CH),24,fill=(120,170,240,210)); k=k.filter(ImageFilter.GaussianBlur(22)); d=ImageDraw.Draw(k)
    d.rounded_rectangle((60,60,60+CW,60+CH),22,fill=NAVY,outline=(225,234,246),width=5); m=Image.new('L',im.size); ImageDraw.Draw(m).rounded_rectangle((0,0,im.width-1,im.height-1),14,fill=255); k.paste(im,(70,70),m)
    d.rectangle((60+22,60+IH+12,60+30,60+CH-20),fill=RED); d.text((60+46,60+IH+3),name,font=F('ExtraBold',43 if len(name)<14 else 39),fill=WH); d.text((60+46,60+IH+55),role[0],font=F('SemiBold',30),fill=(205,217,233)); d.text((60+46,60+IH+88),role[1],font=F('SemiBold',30),fill=(205,217,233)) if len(role)>1 else 0
    c.paste(k,(x-60,y-60),k)
def clock(c,now,t0,t1):
    if not t0<=now<t1: return
    u=now-t0; a=ss(0,.15,u)*(1-ss(t1-.12,t1,now)); im=Image.new('RGBA',(820,300)); d=ImageDraw.Draw(im); d.rounded_rectangle((10,20,810,280),36,fill=(8,22,43,225),outline=(168,184,204,255),width=4)
    cx,cy,r=150,150,98; d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=WH,width=6)
    for i in range(12): q=i*math.pi/6; d.line((cx+.80*r*math.sin(q),cy-.80*r*math.cos(q),cx+.90*r*math.sin(q),cy-.90*r*math.cos(q)),fill=GR,width=4)
    mn=ss(.05,.55,u); hh=(1+(57+3*mn)/60)*math.pi/6; mm=(57+3*mn)*math.pi/30; se=u*math.pi/3.0*2
    for q,l,wd,col in((hh,.50,12,WH),(mm,.72,8,WH),(se,.80,4,RED)): d.line((cx,cy,cx+l*r*math.sin(q),cy-l*r*math.cos(q)),fill=col,width=wd)
    d.ellipse((cx-9,cy-9,cx+9,cy+9),fill=RED); s='2:00' if mn>=.999 else '1:%02d'%(57+int(3*mn)); d.text((290,150),s,font=F('A',168),fill=WH,anchor='lm'); x=290+F('A',168).getlength(s)+18; d.text((x,205),'a. m.',font=F('Bold',58),fill=GR,anchor='ls')
    put(c,im,W/2,1400,a,pop(u))
def names(c,now): pass
VIG=None
def base(f):
    now=f/30
    for x,y,k in plan.FREEZE:
        if round(x*30)<f<=round(y*30): f0=round(x*30); u=(f-f0)/30; return f0,u
    return f,None
def frame(f):
    global VIG
    now=f/30; b,fr=base(f); im=Image.open(f'{D}/{b:05d}.png').convert('RGB')
    if im.size!=(W,H): im=im.resize((W,H),Image.LANCZOS)
    sc=[n for n in plan.ORDER if P[n]<=now+1e-6][-1]; u=now-P[sc]; z=1.
    if fr is not None: z=1.0+(.055 if sc!='s6' else .022)*(1-math.exp(-fr*9))+(.022 if sc!='s6' else .012)*fr
    elif sc!='s1' and u<.24: z=1+.10*(1-u/.24)**2
    if z>1.0005: w2,h2=W/z,H/z; im=im.resize((W,H),Image.BICUBIC,box=((W-w2)/2,(H-h2)/2,(W+w2)/2,(H+h2)/2))
    a=np.asarray(im).astype(np.float32)
    if VIG is None:
        yy,xx=np.mgrid[0:H,0:W]; r=np.hypot((xx-W/2)/(W*.80),(yy-H/2)/(H*.72)); VIG=(1-.42*np.clip(r-.35,0,1)**1.6)[...,None].astype(np.float32); VIG*=(1-.34*np.exp(-((yy-300)/170.)**2))[...,None].astype(np.float32)
    if sc=='s2a': a[...,1]=np.minimum(a[...,1],a[...,2]*.60+a[...,0]*.34)
    a*=VIG
    if fr is not None: g=a.mean(2,keepdims=True); k=min(1,fr*8)*.45; a=a+(g-a)*k; a=a+(255-a)*max(0,.42*(1-fr/.10))
    elif sc!='s1' and u<.14: a=a+(np.array((150,185,235),np.float32)-a)*.34*(1-u/.14)
    a+=np.random.default_rng(f).normal(0,1.5,(H,W,1)).astype(np.float32); c=Image.fromarray(np.clip(a,0,255).astype(np.uint8))
    over(c,now); return c
def over(c,now):
    # rotulo de recreacion: escenas del ataque y del almacen
    rec=[(0,P['s2b']),(P['s2c'],P['s3']),(P['s4'],P['s5'])]
    for x,y in rec:
        if x<=now<y: put(c,txt('RECREACIÓN 3D','ExtraBold',30,fill=WH,box=(11,31,58),pad=(18,11),rad=10),44,166,1,1,'l')
    # 1 gancho
    if now<3.95: k=1-ss(3.8,3.95,now); s=1+.035*math.exp(-now*3)+.010*math.sin(now*2.4); put(c,txt('¿BOMBARDEÓ','A',164,box=RED,pad=(34,20)),W/2,1255,k,s); put(c,txt('CUBA?','A',164,box=NAVY,pad=(34,20)),W/2,1462,k,s)
    clock(c,now,P['s2a']-.0,P['s2b'])
    tag(c,'CUBA',540,1330,P['s2b']+.12,P['s2b']+.98,now,size=120); tag(c,'PUERTO DE LA HABANA',540,1330,P['s2b']+1.0,P['s2c'],now,size=92,box=NAVY)
    # contador
    a,b=P['s2c'],P['s3']
    if a<=now<b:
        t0,t1=a+.10,T(11.40); n=max(1,round(1+31*ss(0,1,(now-t0)/(t1-t0)))); s=1+.10*max(0,1-abs(now-t1)/.16); k=ss(0,.12,now-a)
        put(c,txt('SEGÚN TRUMP','ExtraBold',52,box=RED),W/2,1090,k); put(c,txt(f'{n} BOMBAS' if n>1 else '1 BOMBA','A',206),W/2,1290,k,s)
    # historia
    tag(c,'1961',540,1240,P['s3']+.15,T(15.04)-.05,now,size=170) if 0 else None
    tag(c,'BAHÍA DE COCHINOS · 1961',540,1330,P['s3']+.55,T(16.0),now,size=88,box=NAVY)
    a=T(16.18); b=P['s4']
    if a<=now<b:
        t1=T(17.45); y=round(1961+65*ss(a-.25,t1,now)); k=ss(a,a+.12,now)
        if now<t1: put(c,txt(str(y),'A',230),W/2,1345,k)
        else: put(c,txt('MÁS DE 65 AÑOS','A',142,box=RED,pad=(34,20)),W/2,1330,1,pop(now-t1)*(1+.02*(now-t1)))
    # trump / diaz-canel
    card(c,'Trump',CROP['Trump'],'Donald Trump',('presidente de','Estados Unidos'),P['s4']+.05,P['s5'],now)
    tag(c,'SEGÚN TRUMP',540,1475,T(18.70),P['s5'],now,size=132,box=RED,pad=(34,18))
    card(c,'Diaz_Canel',CROP['Diaz_Canel'],'Miguel Díaz-Canel',('presidente','de Cuba'),P['s5']+.05,P['s6'],now)
    a=T(22.95); b=T(24.18); tag(c,'1 HERIDO',540,1330,a,b,now,size=170,box=NAVY,pad=(34,18)); tag(c,'“AGRESIÓN COBARDE”',540,1330,b,P['s6'],now,size=118,box=NAVY,pad=(30,18))
    tag(c,'SEGÚN DÍAZ-CANEL',540,1480,a,P['s6'],now,font='ExtraBold',size=46,box=RED)
    # ruptura
    a=T(27.90); b=T(30.62); tag(c,'CUBA ROMPE',540,1290,a,b,now,size=150,box=RED,pad=(34,18)); tag(c,'RELACIONES',540,1480,a+.14,b,now,size=150,box=NAVY,pad=(34,18))
    a=T(32.22); tag(c,'FASE 1',540,1225,a,P['s7'],now,size=250); tag(c,'SEGÚN TRUMP',540,1430,a+.1,P['s7'],now,font='ExtraBold',size=54,box=RED)
    s7(c,now); a=T(41.98); tag(c,'¿QUIÉN TIENE',540,1345,a,99,now,size=140,box=RED,pad=(34,18)); tag(c,'LA RAZÓN?',540,1525,a+.12,99,now,size=140,box=NAVY,pad=(34,18))
    subs(c,now)
BA,BB=(224,142,30),(38,120,190)
def s7(c,now):
    tag(c,'CONDENAN',765,560,T(37.55),P['s8'],now,size=112,box=BB,pad=(24,16)); tag(c,'RESPALDAN',285,1330,T(40.12),P['s8'],now,size=112,box=BA,pad=(24,16))
CROP=dict(Trump=(350,400,.76),Diaz_Canel=(307,380,.86))
def frame_bytes(f): return frame(f).tobytes()
if __name__=='__main__':
    if len(sys.argv)>3:
        ts=[int(x) for x in sys.argv[4].split(',')]; q=[frame(f).resize((432,768),Image.LANCZOS) for f in ts]; n=int(sys.argv[5]) if len(sys.argv)>5 else 6; S=Image.new('RGB',(n*436,((len(q)-1)//n+1)*772))
        for i,x in enumerate(q): S.paste(x,(i%n*436,i//n*772))
        S.save(sys.argv[3 - 1],quality=88); sys.exit()
    p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','12','-preset','fast','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',sys.argv[2]],stdin=subprocess.PIPE)
    with Pool(4) as po:
        for x in po.imap(frame_bytes,range(NF),4): p.stdin.write(x)
    p.stdin.close(); print('ffmpeg',p.wait(),NF)
