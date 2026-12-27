"""Los 8 guerreros (y las 2 siluetas del gancho): mismo cuerpo base, cambian cara, pelo, traje, adornos y armas"""
from figura import *
rs=np.random.RandomState
defmat('oro','#c98f2a',rough=.28,metal=.0); defmat('jade','#2f8a5c',rough=.25); defmat('jade2','#4fae7d',rough=.25); defmat('concha','#efe2c8',rough=.3); defmat('concha2','#d9a98a',rough=.35)
defmat('obs','#14161a',rough=.12); defmat('filo','#c8ccd0',rough=.12); defmat('hierro','#6c6a68',rough=.42); defmat('hierro2','#57534e',rough=.5); defmat('madera','#5b3a20',rough=.5); defmat('hueso','#e6dcc2',rough=.4); defmat('cobre','#a8622e',rough=.35)
def wood(n,c):
    im=cv2.imread('/tmp/w/tex/Wood066/Wood066_1K-JPG_Color.jpg')[...,::-1].astype(np.float32)/255; im=im/np.median(im.reshape(-1,3),0); g=im.mean(2,keepdims=True)**.8; cv2.imwrite(TEX+n+'.png',(np.clip(g*hexc(c),0,1)*255)[...,::-1].astype(np.uint8)); defmat(n,None,TEX+n+'.png',.42)
wood('maco','#4a2c18'); wood('macl','#8a5a30'); wood('marco','#7a4a26')
def escamas(n,cols,W_=1024,H=1024,cw=64,ch=46,tip=None):
    """plumon superpuesto"""
    im=np.ones((H,W_,3),np.float32)*hexc(cols[0])*.6; rg=rs(4); rows=H//ch+3
    for j in range(rows,-2,-1):
        for i in range(-1,W_//cw+2):
            cx=(i+.5*(j%2))*cw; cy=j*ch; c=hexc(cols[rg.randint(len(cols))])*(.85+.3*rg.rand())
            x0,x1=int(max(cx-cw*.6,0)),int(min(cx+cw*.6,W_)); y0,y1=int(max(cy-ch*.4,0)),int(min(cy+ch*1.5,H))
            if x1<=x0 or y1<=y0: continue
            y,x=np.mgrid[y0:y1,x0:x1].astype(np.float32); u=(x-cx)/(cw*.56); v=(y-cy)/(ch*1.35); m=(np.abs(u)<np.sqrt(np.clip(1-np.clip(v,0,1)**3,0,1)))&(v<1)
            t=np.ones((*u.shape,3),np.float32)*c; 
            if tip: t=np.where((v>.72)[...,None],hexc(tip),t)
            t=t*(.72+.3*(.5+.5*np.sin((v*16+np.abs(u)*7)))[...,None])*(1.05-.35*(np.abs(u)<.06)[...,None])*(.65+.5*np.clip(v,0,1))[...,None]; im[y0:y1,x0:x1][m]=t[m]
    im=cv2.GaussianBlur(im,(0,0),.6); cv2.imwrite(TEX+n+'.png',(np.clip(im,0,1)*255)[...,::-1].astype(np.uint8)); defmat(n,None,TEX+n+'.png',.6)
def filas(n,rows,H=1024,W_=1024,base='Fabric061',k=.5):
    """tela por franjas: rows=[(alto,color)|(alto,a,b,kind,cell)] de abajo arriba"""
    im=[];tot=sum(r[0] for r in rows)
    for r in rows:
        h=max(int(round(r[0]/tot*H)),2); im.append(greca(n,W_,h,r[1],r[2],r[4],r[3]) if len(r)>2 else np.ones((h,W_,3),np.float32)*hexc(r[1]))
    im=np.concatenate(im)[::-1]; return tela(n,cv2.resize(im,(W_,H),interpolation=cv2.INTER_AREA),base,k)
# ---------- cuerpos
RAS=dict(
 taino=dict(mix={'asian':.72,'caucasian':.25,'african':.1},tg={'nose/nose-scale-horiz-incr':.4,'*/cheek/cheek-bones-incr':.7,'chin/chin-width-incr':.5}),
 azteca=dict(mix={'asian':.8,'caucasian':.3},tg={'nose/nose-hump-incr':.6,'nose/nose-scale-depth-incr':.4,'*/cheek/cheek-bones-incr':1.,'chin/chin-width-incr':.7}),
 maya=dict(mix={'asian':.8,'caucasian':.3},tg={'nose/nose-hump-incr':1.,'nose/nose-scale-depth-incr':.8,'*/cheek/cheek-bones-incr':.6,'chin/chin-width-incr':.4}),
 inca=dict(mix={'asian':.8,'caucasian':.3},tg={'nose/nose-hump-incr':.9,'nose/nose-scale-horiz-incr':.4,'*/cheek/cheek-bones-incr':1.1,'chin/chin-width-incr':.9}),
 guarani=dict(mix={'asian':.95,'caucasian':.12},tg={'nose/nose-scale-horiz-incr':.3,'*/cheek/cheek-bones-incr':.8,'chin/chin-width-incr':.5}),
 mapuche=dict(mix={'asian':.72,'caucasian':.38},tg={'nose/nose-scale-depth-incr':.4,'*/cheek/cheek-bones-incr':1.,'chin/chin-width-incr':1.1}),
 caribe=dict(mix={'asian':.8,'african':.18,'caucasian':.1},tg={'nose/nose-scale-horiz-incr':.5,'*/cheek/cheek-bones-incr':.8,'chin/chin-width-incr':.9}),
 muisca=dict(mix={'asian':.85,'caucasian':.22},tg={'nose/nose-hump-incr':.4,'*/cheek/cheek-bones-incr':.9,'chin/chin-width-incr':.6}),
 vikingo=dict(mix={'caucasian':1.05},tg={'chin/chin-width-incr':1.}), samurai=dict(mix={'asian':1.05},tg={'chin/chin-width-incr':.6}))
EDAD=dict(taino=.16,azteca=.34,maya=.24,inca=.38,guarani=.20,mapuche=.40,caribe=.28,muisca=.34,vikingo=.42,samurai=.38)
MASC={'chin/chin-width-incr':.55,'chin/chin-prominent-incr':.35,'*/eyes/eye-height2-decr':.35,'neck/neck-scale-horiz-incr':.35,'head/head-square':.30,'forehead/forehead-nubian-incr':.25}
for n_,r in RAS.items():
    r['mm']=.75; r['edad']=EDAD[n_]
    for a_,b_ in MASC.items(): r['tg'][a_]=r['tg'].get(a_,0)+b_
def cuerpo(n): return base('male','x',**RAS[n])
ROJO='#9c2a18'; NEG='#1c1512'; BLA='#e6dcc8'
def cara(c,x0,x1,z0,z1): return st(np.abs(c['x']),x0,x1)*st(c['z']-c['ez'][2],z0,z1)*(c['w_head']>.5)*(c['y']<c['ez'][1]+.06)
def p_taino(c,im):
    for t in (.32,.42,.52): im=pon(im,st(c['ua'],t,t+.05,.02)*(c['w_arm']>.6)*(c['w_fore']<.4),NEG if t==.42 else ROJO,.85,c)
    for t in (.30,.42,.66): im=pon(im,st(c['fa'],t,t+.06,.02)*(c['w_fore']>.6),ROJO if t!=.42 else NEG,.85,c)
    im=pon(im,cara(c,.018,.070,-.030,-.018),ROJO,.9,c); im=pon(im,cara(c,.022,.070,-.044,-.034),NEG,.85,c); im=pon(im,cara(c,0,.004,-.10,-.075),NEG,.8,c)
    zz=c['z']-1.27; w=.018*np.abs(((c['x']*16)%2)-1); m=(st(zz,-.02+0*w,.0+0*w)*0)
    for k in (0,.045,.09): m=np.maximum(m,st(zz+.05-w*1.6,-k-.012,-k,.003))
    im=pon(im,m*(c['w_torso']>.6)*(c['y']<.0),ROJO,.85,c)
    for z in (.30,.36): im=pon(im,st(c['z'],z,z+.025)*(c['w_leg']>.6),ROJO,.8,c)
    return im
def p_guarani(c,im):
    for t in (.2,.3,.62): im=pon(im,st(c['ua'],t,t+.04,.02)*(c['w_arm']>.6)*(c['w_fore']<.4),NEG,.85,c)
    q=np.abs(((c['fa']*9)%2)-1); an=np.arctan2(c['x'],c['y']); im=pon(im,st(np.abs(((c['fa']*7+c['x']*30)%1)-.5),0,.16,.05)*(c['w_fore']>.6)*st(c['fa'],.15,.8,.02),NEG,.8,c)
    im=pon(im,cara(c,.014,.068,-.036,-.024),NEG,.85,c); im=pon(im,cara(c,.030,.034,-.075,-.036),NEG,.85,c); im=pon(im,cara(c,.044,.048,-.066,-.036),NEG,.85,c); im=pon(im,cara(c,.0,.05,.045,.052),ROJO,.8,c)
    u=np.abs(((c['x']*14)%2)-1); m=st(np.abs(c['z']-1.24-.03*u),0,.006,.003)+st(np.abs(c['z']-1.20-.03*u),0,.006,.003)+st(np.abs(c['z']-1.36),0,.005); im=pon(im,m*(c['w_torso']>.6),NEG,.8,c)
    for z in (.28,.34,.40): im=pon(im,st(c['z'],z,z+.015)*(c['w_leg']>.6),NEG,.8,c)
    return im
def p_caribe(c,im):
    im=pon(im,np.ones_like(c['x'])*(.75+.25*c['nz']),'#a83a20',.45)
    im=pon(im,cara(c,.012,.080,-.012,.012)*0+cara(c,.0,.078,-.034,-.016),NEG,.85,c); im=pon(im,cara(c,.0,.07,-.052,-.045),NEG,.8,c)
    for t in (.25,.5): im=pon(im,st(c['ua'],t,t+.10,.02)*(c['w_arm']>.6)*(c['w_fore']<.4),NEG,.8,c)
    im=pon(im,st(np.abs(((c['fa']*5)%1)-.5),0,.14,.05)*(c['w_fore']>.6)*st(c['fa'],.2,.8,.02),NEG,.8,c)
    u=np.abs(((c['x']*9)%2)-1); im=pon(im,(st(np.abs(c['z']-1.20-.05*u),0,.010,.003)+st(np.abs(c['z']-1.14-.05*u),0,.006,.003))*(c['w_torso']>.6),NEG,.8,c)
    for z in (.26,.34): im=pon(im,st(c['z'],z,z+.03)*(c['w_leg']>.6),NEG,.8,c)
    return im
def p_azteca(c,im): im=pon(im,cara(c,.0,.09,-.034,-.022),NEG,.85,c); return pon(im,cara(c,.0,.09,-.014,-.0085)*0+cara(c,.025,.07,-.050,-.042),'#b8862e',.8,c)
def p_maya(c,im): im=pon(im,cara(c,.03,.068,-.055,-.020),ROJO,.6,c); return pon(im,cara(c,.016,.066,-.018,-.012),'#1f5f66',.8,c)
def p_mapu(c,im): return pon(im,cara(c,.016,.066,-.034,-.027),'#1d2a44',.6,c)
def p_muisca(c,im): im=pon(im,cara(c,.012,.072,-.030,-.022),ROJO,.85,c); return pon(im,cara(c,.018,.072,-.044,-.037),ROJO,.8,c)
def p_inca(c,im): return pon(im,cara(c,.024,.07,-.034,-.026),ROJO,.6,c)
# ---------- utilidades de cabeza
def hc(s): e=s.B.P[grp('helper-l-eye')].mean(0); return np.array([0,s.B.head['head'][1]+.012,e[2]+.030])
def casco(m,c,rad,mat,op=62,n=40,tilt=0,uvs=(4,2),a0=0,a1=360,top=None):
    """media cascara con abertura circular para la cara; op=angulo de abertura desde el frente"""
    th=np.radians(np.linspace(op,180,18)); a=np.radians(np.linspace(a0,a1,n+1)); G=np.stack([np.outer(np.sin(a),np.sin(th))*rad[0],-np.tile(np.cos(th),(n+1,1))*rad[1],np.outer(np.cos(a),np.sin(th))*rad[2]],-1)
    G=ap(T(*c)@R('x',tilt),G.reshape(-1,3)).reshape(G.shape); m.grid(G,mat,uvs=uvs); m.tube(G[:,0],.006,mat,6); return G
def abanico(m,c,r0,L,n,a0,a1,mats,w=.045,tilt=.25,curve=-.1,var=.0,z=(1,1)):
    """plumas en abanico en plano XZ detras de la cabeza"""
    for i,a in enumerate(np.radians(np.linspace(a0,a1,n))):
        d=np.array([sin(a),tilt,cos(a)]); p=np.asarray(c)+np.array([sin(a)*r0*z[0],0.0015*(i%3),cos(a)*r0*z[1]]); l=L*(1+var*cos(a)*1.0)*(1-.06*(i%2)); pluma(m,p,d,(0,-1,0),l,w,mats[i%len(mats)],curve)
def disco(mat,r,rim=None,n=40,dome=.03):
    m=MB(); q=np.linspace(0,1,8); m.lathe([(r*k,dome*(1-k*k)) for k in q[::-1]],mat,n); m.uv[-1][:]=(np.concatenate(m.v)[:,:2]/(2*r)+.5); m.disc(r,'marco',n,T(0,0,-.004)@R('x',180)); 
    a=np.linspace(0,2*pi,n+1)[:-1]; m.tube(np.c_[np.cos(a)*r,np.sin(a)*r,0*a],.011,rim or 'marco',8,closed=True); return m
def disco_tex(n,fn,N=1024):
    y,x=np.mgrid[:N,:N].astype(np.float32); x=x/N*2-1; y=1-y/N*2; r=np.hypot(x,y); a=np.arctan2(x,y); im=np.ones((N,N,3),np.float32); im=fn(im,x,y,r,a); g=rs(2).rand(N//4,N//4).astype(np.float32); g=cv2.resize(g,(N,N),interpolation=cv2.INTER_CUBIC); im=im*(.88+.2*g[...,None]); cv2.imwrite(TEX+n+'.png',(np.clip(im,0,1)*255)[...,::-1].astype(np.uint8)); defmat(n,None,TEX+n+'.png',.55)
def pinta(im,m,c): im[m]=hexc(c); return im
class Arma:
    """objeto en la mano; fn(per,t)->matriz 4x4"""
    def __init__(s,name,mb,fn): s.obj=mb.obj(name); s.fn=fn
    def update(s,per,t):
        from mathutils import Matrix
        M=np.array(s.fn(per,t),float); f=t*24
        if per.name=='mapuche' and s.obj.name.startswith('lanza_ma') and 878<f<893:   # la punta trasera no cruza la falda: la lanza cae al suelo tras pasar la cadera
            z=M[:3,2]; lo=min((per.X['hand_'+q]-M[:3,3])@z for q in 'lr'); M[:3,3]+=z*max(lo-.09,0)*float(sm(f,880,883)*(1-sm(f,888,892.6)))
        s.obj.matrix_world=Matrix(M.tolist())
def eje(p,z,x=None):
    """matriz con z del objeto hacia z y su cara x lo mas cercana a x"""
    z=nz(z); x=np.asarray(x if x is not None else (1,0,0),float); x=nz(x-z*(x@z)); m=np.eye(4); m[:3,0]=x; m[:3,1]=np.cross(z,x); m[:3,2]=z; m[:3,3]=p; return m
def yw(per,v): return R('z',per.pose.get('yaw',0))[:3,:3]@np.asarray(v,float)
def lanza(L=2.05,kind='obs',c='macl',deco=None):
    m=MB(); z=np.linspace(0,L,14); m.tube(np.c_[.004*np.sin(z*3),0*z,z],.0145,c,10)
    if kind=='obs':
        h=.24; P=[(0,-.0),(.034,.05),(.042,.09),(.026,.17),(0,h),(-.026,.17),(-.042,.09),(-.034,.05)]
        for sg in (1,-1): v=np.r_[[[0,.012*sg,.09+L]],[[x,0,y+L] for x,y in P]]; i=np.arange(8); f=np.c_[np.zeros(8,int),1+i,1+(i+1)%8,np.full(8,-1)]; m.add(v,f if sg>0 else f[:,[0,2,1,3]],'obs',smooth=False)
        m.tube(np.c_[0*z[:2],0*z[:2],[L-.05,L+.03]],.02,'#c9b184',10)
    elif kind=='palo': m.tube(np.c_[[0,0],[0,0],[L,L+.22]],[.0155,.002],'#4a2f1c',10); m.tube(np.c_[[0,0],[0,0],[L-.05,L+.02]],.02,'#9a7a4a',10)
    if deco:
        for i in range(14): a=i/14*2*pi; pluma(m,(cos(a)*.016,sin(a)*.016,L-.07),(cos(a)*.35,sin(a)*.35,-1),(cos(a),sin(a),.3),.17,.035,deco[i%len(deco)],-.1)
    return m
def pal(rib,mat,th=.02,edge=None):
    """paleta de madera: rib=[(z,semiancho)]"""
    r=np.array(rib,float); n=len(r); m=MB(); a=np.linspace(0,2*pi,17)[:-1]; G=np.stack([np.stack([np.sign(np.cos(a))*np.abs(np.cos(a))**.7*w,np.sign(np.sin(a))*np.abs(np.sin(a))**.8*min(th,w),np.full(16,z)],-1) for z,w in r]); m.grid(G,mat,cv=True,uvs=(1,1),flip=True)
    for k in (0,-1): m.grid(np.stack([G[k],np.repeat(G[k].mean(0)[None],16,0)],0),mat,cv=True,flip=k==0)
    return m
def arco(L=1.55,c='maco'):
    m=MB(); u=np.linspace(-1,1,40); x=.20*(1-u*u)-.03*np.exp(-((np.abs(u)-1)/.12)**2)*0; m.tube(np.c_[x-.2,0*u,u*L/2],.015*(1-.55*np.abs(u)**2),c,10); m.tube(np.c_[[-.2,-.2],[0,0],[-L/2,L/2]],.0028,'#d8c8a0',5)
    m.v=[v+[0,0,L/2] for v in m.v]
    for z in (-.10,.10,0): m.tube(np.c_[[-.0-.2*(z/ (L/2))**2]*2,[0,0],[z-.012+L/2,z+.012+L/2]],.0185,'#b89a62',10)
    return m
def flechas(n=4,L=1.15):
    m=MB()
    for i in range(n):
        x,y=.012*cos(i*2.4),.012*sin(i*2.4); e=.02*np.array([cos(i*2),sin(i*2)]); m.tube([(x,y,0),(x+e[0],y+e[1],L)],.0048,'#c8a868',6); m.tube([(x+e[0],y+e[1],L),(x+e[0],y+e[1],L+.10)],[.007,.001],'#4a2f1c',6)
        for k in range(3): a=k*2.09; pluma(m,(x,y,.17),(0,0,-1),(sin(a),cos(a),0),.13,.03,('pl_roja','pl_neg')[i%2],0)
    return m
for n_,a_ in dict(pl_roja='#c22a1c',pl_neg='#241c1a',pl_verde='#157a4c',pl_quet='#0f8a6a',pl_azul='#1f5fb0',pl_blanca='#efe8d8',pl_cafe='#6a4526',pl_ama='#e0a51e').items(): pluma_tex(n_,a_,'#e8dcc0' if n_ not in('pl_blanca',) else '#b8a888',tip={'pl_blanca':'#3a2a20','pl_cafe':'#efe4cc'}.get(n_))
# ---------- pose: camina, se detiene, mira
PASO=.70; CAD=1.75
def marcha(per_B,tstop,brazos,pos=(0,0),yaw=0,extra=None,mira=0.):
    Y=R('z',yaw)[:3,:3]; tw=3.
    def f(t):
        ph=(t-tstop)*CAD
        def body(p):
            if p<-.9: return p*PASO
            if p>.5: return 0.
            u=(p+.9)/1.4; return (2*u**3-3*u*u+1)*(-.9*PASO)+(u**3-2*u*u+u)*1.4*PASO
        d=body(ph); k=float(sm(ph,.6,-.9)); br=np.sin(t*1.75)
        o=dict(yaw=yaw,pos=Y@np.array([.012*np.sin(ph*pi)*k,-d,0])+[pos[0],pos[1],0]); 
        for q,sg,off in (('l',1,0),('r',-1,1)):
            js=np.arange(-40,2); js=js[(js%2)==off]; j=None
            fin={'l':.06,'r':-.05}; X=lambda j:(j*PASO if j<0 else fin[q])
            x=X(js[-1]);z=0.;fp=0.
            for j in js[::-1]:
                a,b=j-1.45,j-.55
                if ph>=b: 
                    x=X(j); e=ph-j; 
                    if j<js[-1]: fp=34*float(sm(e,.12,.55))
                    fp+=-14*float(sm(e,-.42,-.55)) if j<0 else 0
                    break
                if ph>a: 
                    u=(ph-a)/(b-a); us=u*u*(3-2*u); x=X(j-2)*(1-us)+X(j)*us; z=.075*np.sin(pi*u)**1.2+.02*(1-u)*(u>0); amp=1 if j<0 else .55; fp=amp*(np.interp(u,[0,.25,.7,1],[34,40,-6,-14 if j<0 else 0])); z*=amp; break
            z+=.20*np.sin(radians(max(-fp,0)))
            o['foot_'+q]=Y@np.array([sg*(.095+.035*(1-k)),-x,z])+[pos[0],pos[1],0]; o['fyaw_'+q]=yaw+sg*np.interp(k,[0,1],[14,5]); o['fpitch_'+q]=fp
        c=np.cos(ph*pi); o['dz']=-.012-k*.018+.016*k*np.cos(2*pi*ph)*-1+.002*br
        o['pel']=(2*k,2.0*k*np.sin(ph*pi),7*k*c); o['spine']=(-4+3*k+.8*br,-1.5*k*np.sin(ph*pi),-13*k*c); o['head']=(2+(-1)*k+.6*np.sin(t*.9),0,6*k*c+mira*k+2.*np.sin(t*.7)*(1-k))
        o['_k']=k; o['_c']=c; o['_t']=t; o['_ph']=ph; pp=np.array([o['pos'][0],o['pos'][1],o['dz']]); 
        W_=lambda v:Y@np.asarray(v,float)+pp
        brazos(o,W_,k,c,br,t); 
        if extra: extra(o,t)
        return o
    return f
def _b(rh,lh,sw=.05):
    """rh/lh=(pos, hdir, twist, pole, curl); oscilan al andar"""
    def g(o,W_,k,c,br,t):
        for q,h,s in (('r',rh,1),('l',lh,-1)):
            p,hd,tw,pole,cu=h; p=np.array(p,float)+[0,-s*c*k*sw,.006*br+.01*k*abs(c)]; o['hand_'+q]=W_(p); Y=W_([0,0,0]); o['hdir_'+q]=nz(W_(hd)-Y) if hd is not None else None; o['twist_'+q]=tw; o['pole_'+q]=pole; o['curl_'+q]=cu
    return g
PALO_R=((-.36,-.27,1.10),(-.15,-1,.10),0,(-.7,.5,-.6),62); HOMBRO_R=((-.27,-.25,1.16),(.25,-.75,.55),0,(-.6,.2,-.8),64); LADO_R=((-.36,-.06,.83),(-.10,-.35,-1),0,(-.5,.8,-.2),62)
ESC_L=((.29,-.25,1.06),(-.45,-.8,.1),0,(.7,.3,-.6),60); PALO_L=((.36,-.25,1.06),(.15,-1,.1),0,(.7,.5,-.6),62); LADO_L=((.35,-.04,.85),(.05,-.25,-1),0,(.5,.8,-.2),34)
# ---------- matrices de armas
def vertical(q,z0=.0,tilt=(0,0),face=(1,0,0),alza=.10,g=None):
    def f(per,t):
        c,k_,pn=per.palma(q); k=per.pose['_k']; z=yw(per,(tilt[0],tilt[1]-.10*k,1)); m=eje(c,z,yw(per,face)); base_=per.pose['pos'][2]+alza*sm(k,0,.6)
        if g is None: m[:3,3]=c-m[:3,2]*((c[2]-base_)/m[2,2])
        else: m[:3,3]=c-m[:3,2]*g
        return m
    return f
def enmano(q,d,g,face=(1,0,0),dk=None):
    def f(per,t):
        c,k_,pn=per.palma(q); k=per.pose['_k']; dd=np.asarray(d,float)+(np.asarray(dk,float)*k*per.pose['_c'] if dk is not None else 0); m=eje(c,yw(per,dd),yw(per,face)); m[:3,3]=c-m[:3,2]*g; return m
    return f
def escudo(d=(.35,-1,.08),off=(.03,-.05,.02)):
    def f(per,t):
        c=per.X['hand_l']*.75+per.X['lowerarm_l']*.25; k=per.pose['_k']; z=nz(yw(per,np.asarray(d,float)+[.12*k*per.pose['_c'],0,0])); m=look(c+yw(per,off)+z*.125,z); return m
    return f
def yugo(s,mat,rad,off):
    """cuello ancho redondo sobre los hombros"""
    B=s.B; P=B.P; n=B.head['neck_01']; q=np.hypot(P[:,0]*.92,(P[:,1]-n[1]+.0)*1.05)+np.clip(n[2]-.06-P[:,2],0,9)*.75; d=np.minimum(rad-q,n[2]+.008-P[:,2]); d[(TW['hand']+TW['fore']>.2)|(P[:,2]<1.15)]=-1; s.shell(grp('helper-tights'),d,off,mat,uv=lambda X:np.c_[np.arctan2(X[:,0],-(X[:,1]-n[1]))/pi*4,1-(np.hypot(X[:,0]*.92,(X[:,1]-n[1])*1.05)+np.clip(n[2]-.06-X[:,2],0,9)*.75-.07)/(rad-.07)])
filas('az_yugo',[(.8,'#b8862e'),(1.2,'#1f6a6a','#e8dcc0',4,60),(.5,'#b8862e'),(1.6,'#a8261c','#e8dcc0',0,80),(.5,'#b8862e'),(1,'#1f6a6a')]); filas('my_yugo',[(1.3,'#2f8a5c','#1f6a5a',2,40),(.5,'#d8a630'),(1.6,'#8a2a1c','#e4d8b8',1,80),(.5,'#d8a630'),(1.2,'#2f8a5c','#1f6a5a',2,40)])
def collares(s,rows,z0=None,ex=0.):
    """hileras de cuentas sobre el pecho"""
    zc=s.B.head['clavicle_l'][2]-.005 if z0 is None else z0
    for i,(r,mats,dz) in enumerate(rows): s.cuentas(s.torso(zc-dz,zc+.045-dz*.12,n=80,out=r*.8+ex),r,mats)
def colgante(s,mb,z,out=.012):
    P=s.torso(z,z); i=len(P)//2; s.placa(P[i]+[0,-out,0],(0,-1,.12),mb,'spine_03')
def brazaletes(s,mat,ts=(('upperarm','lowerarm',.38),('lowerarm','hand',.84)),h=.045,edge=None):
    for a,b,t in ts:
        for q in 'lr':
            g,d=s.miembro(a,b,q,t); s.cinta(g,h,mat,a+'_'+q,d); 
            if edge:
                for e in (-.5,.5): s.cinta(g+d*h*e,.008,edge,a+'_'+q,d,.006)
def sash(s,mat,off=.012,a=.55,w=.16,side=1,xs=None):
    """banda diagonal de algodon hombro->cadera"""
    B=s.B; P=B.P; z=P[:,2]; x=P[:,0]*side; L=(z-1.14)-x*1.35; d=np.minimum(w-np.abs(L-a+.55),1); d=np.minimum(d,z-1.045); d[(TW['arm']>.35)&(z<1.33)]=-1; d[TW['leg']>.5]=-1; d=np.minimum(d,B.head['neck_01'][2]+.02-z); s.shell(grp('helper-tights'),d*.6,off,mat)
def mk(n,tono,src,pint,**k):
    B=cuerpo(n); sk=piel('piel_'+n,B,src,tono,pint); return Fig(n,'male','x',skin=sk,shoe=None,hair=k.pop('hair','none'),body=RAS[n],**k)
# =================== PUEBLOS
def taino():
    filas('t_alg',[(1,'#d8c9a4'),(.10,'#a8482a'),(.05,'#d8c9a4'),(.12,'#d8c9a4','#8a3020',0,64),(.05,'#d8c9a4'),(.06,'#a8482a'),(1.6,'#dccdaa')]); filas('t_sash',[(1,'#d2c19a'),(.25,'#d2c19a','#7a2a1c',1,90),(1,'#d8c8a4')])
    def acc(s):
        sash(s,'t_sash',w=.13)
        collares(s,[(.0075,['concha'],.035),(.0095,['concha','concha2','concha'],.075),(.007,['#8a2a1a','concha','concha'],.115)]); m=MB(); m.lathe([(0,.006),(.030,.004),(.036,0)],'oro',28); m.sph((.007,.007,.006),'oro',T(0,.010,.006),8); m.sph((.005,.005,.004),'oro',T(.010,-.010,.006),8); m.sph((.005,.005,.004),'oro',T(-.010,-.010,.006),8); colgante(s,m,1.255)
        brazaletes(s,'t_alg'); g=s.cabeza(hc(s)[2]+.048,hc(s)[2]+.03,out=.016); s.cinta(g,.026,'t_sash','head',uvs=(10,.2))
        m=MB(); c=hc(s)
        for i,(x,l) in enumerate(((-.03,.15),(-.005,.19),(.02,.14))): pluma(m,(x-.045,c[1]+.09,c[2]+.05),(-.25+.2*i,.35,1),(0,-1,0),l,.035,('pl_roja','pl_ama','pl_blanca')[i],-.1)
        s.rigid(m,'head')
        for q in 'lr': g,d=s.miembro('calf','foot',q,.18); s.cuentas(g,.007,['concha','concha2'],'calf_'+q)
    p=mk('taino','#8f5c3a','young_asian_male',p_taino,acc=acc,skirt=[dict(r=.235,length=.52,folds=9,amp=.012,mat='t_alg',waist=.10,uvs=(4,1),bell=0,nt=120,nh=20),dict(r=.20,length=.055,folds=20,amp=.004,mat='t_sash',waist=.115,uvs=(8,.2),off=.018,nh=5)])
    w=pal([(0,.016),(.02,.020),(.22,.017),(.42,.024),(.60,.045),(.80,.062),(.92,.058),(.97,.035)],'maco',.017)
    for z in (.03,.07,.11,.15,.19): w.tube(np.c_[[0,0],[0,0],[z-.012,z+.012]],.0185,'#cdb98a',10)
    return p,[Arma('macana',w,enmano('r',(.10,.42,.9),.12,(1,0,.0)))],_b(HOMBRO_R,LADO_L),None
def azteca():
    escamas('plum_ag',['#6a4a2c','#5a3c24','#7a5836','#4c321e'],tip='#c8a878'); escamas('plum_bl',['#e8dcc4','#d8c8a8','#f2e8d4']); filas('az_ribete',[(1,'#b8862e'),(1.2,'#1f6a6a'),(1.6,'#a8261c','#e8dcc0',0,80),(1,'#b8862e')])
    def acc(s):
        B=s.B;P=B.P;z=P[:,2]; tg=grp('helper-tights')
        d=np.minimum(B.head['neck_01'][2]+.012-z,.4); re=np.where(TW['arm']+TW['hand']<.5,0,np.where(s.fore_t>0,1+s.fore_t,np.clip(s.arm_t,0,1))); d=np.minimum(d,(1.72-re)*.24); d=np.minimum(d,z-.13); d[(z<1.02)&(z>.70)&(TW['arm']+TW['hand']<.1)]=-1; s.shell(tg,d,.017,'plum_ag')
        c=hc(s); m=MB(); casco(m,c+[0,.012,.012],(.118,.140,.150),'plum_ag',op=52,uvs=(3,1.4),tilt=20)
        # pico
        def pico(path,ws,hs,mat,up=1):
            G=[]
            for (y,z_),w,h in zip(path,ws,hs): a=np.linspace(-pi/2,pi/2,13); G.append(np.stack([np.sin(a)*w,np.full(13,y),z_+up*np.cos(a)*h],-1))
            G=np.array(G); m.grid(G,mat); m.grid(np.stack([G[:,0],G[:,-1]],1),'#7a3a20',flip=True)
        cy,cz=c[1],c[2]; pico([(cy-.045,cz+.098),(cy-.10,cz+.094),(cy-.150,cz+.084),(cy-.195,cz+.066),(cy-.222,cz+.038),(cy-.226,cz+.012)],[.088,.076,.058,.038,.020,.004],[.050,.050,.046,.036,.020,.004],'#d69a24'); pico([(cy-.03,cz-.135),(cy-.10,cz-.140),(cy-.150,cz-.134),(cy-.175,cz-.122)],[.076,.056,.032,.006],[.022,.024,.018,.004],'#c98a20',-1)
        for sg in (1,-1): m.sph(.019,'#f0c030',T(sg*.080,cy-.052,cz+.108),10); m.sph(.011,'obs',T(sg*.090,cy-.064,cz+.110),8); m.tube([(sg*.050,cy-.085,cz+.142),(sg*.095,cy-.050,cz+.134),(sg*.108,cy-.0,cz+.120)],[.006,.013,.006],'plum_bl',8)
        abanico(m,c+[0,.05,.02],.10,.26,13,-62,62,['pl_cafe','pl_blanca','pl_quet'],.055,.55,-.12,.3); s.rigid(m,'head')
        yugo(s,'az_yugo',.205,.026); collares(s,[(.010,['jade','jade','oro'],.085)],ex=.022)
        brazaletes(s,'oro',(('lowerarm','hand',.80),('upperarm','lowerarm',.45)),.04,'az_ribete'); s.sandalias()
        for q in 'lr': g,d=s.miembro('calf','foot',q,.30); s.cinta(g,.05,'az_ribete','calf_'+q,d,.018)
        m=MB(); 
        for sg in (1,-1):
            for i in range(9): a=-1.1+2.2*i/8; pluma(m,(sg*(.165+.02*cos(a)),.0+.07*sin(a),1.425),(sg*1.,.5*sin(a),-.55),(sg*.4,0,1),.15,.045,['pl_cafe','pl_blanca'][i%2],-.2)
        s.near(m)
    p=mk('azteca','#85522f','middleage_asian_male',p_azteca,acc=acc,skirt=[dict(r=.262,length=.40,folds=8,amp=.008,bands=[(0,.80,'plum_bl'),(.80,1.1,'az_ribete')],waist=.12,uvs=(3,1),nt=120,nh=22,off=.02),dict(r=.21,length=.07,folds=2,amp=.0,mat='az_ribete',waist=.135,uvs=(5,1),off=.026,nh=5)])
    def ch(im,x,y,r,a): im[:]=hexc('#1d6a6e'); pinta(im,(r>.86),'#b8862e'); g=np.abs(((a/(2*pi)*16)%1)-.5)*2; pinta(im,(r>.62)&(r<.86)&(r-.62<.24*g),'#e8dcc0'); xi=(np.abs(np.maximum(np.abs(x),np.abs(y+.0))-.30)<.055); pinta(im,xi&(y>-.36),'#c02a1c'); pinta(im,(np.floor((x+y)*7)%2==0)&(np.maximum(np.abs(x),np.abs(y))<.2),'#d8a630'); return im
    disco_tex('chimalli',ch); e=disco('chimalli',.27,'oro')
    for i in range(17): a=radians(180-68+136*i/16); pluma(e,(sin(a)*.265,cos(a)*.265,.0),(sin(a)*.35,cos(a),-.1),(0,0,1),.17,.045,['pl_quet','pl_roja','pl_blanca'][i%3],.05)
    w=pal([(0,.015),(.02,.019),(.22,.016),(.30,.040),(.36,.047),(.84,.052),(.88,.044)],'macl',.016)
    for i in range(8):
        for sg in (1,-1): w.box(.034,.009,.052,'obs',T(sg*.062,0,.365+i*.062),.004)
    return p,[Arma('macua',w,enmano('r',(-.12,-.42,-.9),.12,(1,0,0),(0,.25,0))),Arma('chim',e,escudo())],_b(LADO_R,ESC_L),None
def maya():
    im=liso('#dccfae'); y,x=np.mgrid[:1024,:1024]; q=(np.abs(((x+y)%128)-64)<5)|(np.abs(((x-y)%128)-64)<5); im[q]=hexc('#a8936a'); b=((x%128-64)**2+(y%128-64)**2<130)|(((x+64)%128-64)**2+((y+64)%128-64)**2<130); im[b]=hexc('#8a2a1c'); tela('my_acol',im); filas('my_borde',[(1,'#8a2a1c'),(1.8,'#dccfae','#1f6a5a',0,72),(1,'#8a2a1c')]); escamas('jaguar',['#c08a3c','#b87f34','#c99548'])
    im=np.ones((512,512,3),np.float32)*hexc('#c48d3e'); rg=rs(1)
    for i in range(150): p_=tuple(int(v) for v in rg.rand(2)*512); r=rg.randint(12,20); cv2.circle(im,p_,r,tuple(float(v) for v in hexc('#8a5520')),-1); cv2.ellipse(im,p_,(r,r),rg.rand()*360,0,250,tuple(float(v) for v in hexc('#20140c')),6)
    tela('jaguar',im,'Fabric083',.4)
    def acc(s):
        c=hc(s); m=MB(); g=s.cabeza(c[2]+.050,c[2]+.03,out=.016); s.cinta(g,.05,'my_borde','head',uvs=(6,1),out=.006)
        for i in range(9): a=radians(-60+15*i); q=g[len(g)//2+int(round((i-4)*2.6))]; m.box(.024,.012,.030,'jade' if i%2 else 'jade2',look(q+[0,-.012,.0],(0,-1,0))@S(1,1,1),.004)
        m.sph((.020,.012,.024),'jade2',T(0,g[len(g)//2][1]-.014,c[2]+.075),10)
        abanico(m,c+[0,.075,.030],.035,.36,17,-52,52,['pl_quet','pl_verde','pl_quet','pl_azul'],.05,.45,-.22,.35)
        for sg in (1,-1): m.lathe([(0,.012),(.010,.012),(.022,.0),(.020,-.006)],'jade',20,look((sg*.083,c[1]-.0,c[2]-.040),(sg,-.5,0)))
        s.rigid(m,'head'); yugo(s,'my_yugo',.19,.032); collares(s,[(.012,['jade','jade2'],.075),(.014,['jade2','jade','jade'],.115)],ex=.030); m=MB(); m.box(.09,.055,.014,'jade',None,.006); m.sph((.016,.02,.01),'jade2',T(0,0,.008),8); 
        for k in (-1,0,1): m.sph((.007,.007,.007),'jade2',T(k*.028,-.04,0),6)
        colgante(s,m,1.27,.03); brazaletes(s,'my_borde',(('upperarm','lowerarm',.86),),.04); 
        for q in 'lr': g,d=s.miembro('lowerarm','hand',q,.80); [s.cuentas(g+d*k,.0085,['jade','jade2'],'lowerarm_'+q) for k in (-.018,0,.018)]
        s.sandalias(); 
        for q in 'lr': g,d=s.miembro('calf','foot',q,.22); s.cinta(g,.05,'jaguar','calf_'+q,d,.012,uvs=(2,.4))
    p=mk('maya','#8d5836','young_asian_male',p_maya,acc=acc,top=('my_acol',.024,.92,.0,-.02),skirt=[dict(r=.235,length=.30,folds=6,amp=.006,bands=[(0,.82,'my_acol'),(.82,1.1,'my_borde')],waist=.10,uvs=(2.2,.62),nt=120,nh=22,off=.026),dict(r=.215,length=.44,folds=7,amp=.01,mat='jaguar',waist=.08,uvs=(4,1.2),off=.006),dict(r=.215,length=.075,folds=2,amp=.0,mat='my_borde',waist=.13,uvs=(6,1),off=.034,nh=5)])
    im=liso('#c9b58a'); y,x=np.mgrid[:1024,:1024]; pinta(im,(np.maximum(np.abs(x-512),np.abs(y-512))>440),'#8a2a1c'); pinta(im,((x-512)**2+(y-512)**2<300**2)&((x-512)**2+(y-512)**2>250**2),'#1f6a5a'); q=np.abs(x-512)+np.abs(y-512); pinta(im,(q<200)&(q>140),'#8a2a1c'); pinta(im,(q<85),'#1f6a5a'); [pinta(im,((x-a)**2+(y-b)**2<34**2),'#8a2a1c') for a,b in ((200,200),(824,200),(200,824),(824,824))]; tela('my_esc',im,'Wicker007A' if os.path.exists('/tmp/w/tex/Wicker007A/Wicker007A_1K-JPG_Color.jpg') else 'Fabric061',.7)
    e=MB(); u=np.linspace(-1,1,12); G=np.array([[(a*.19,b*.27,.05*(1-a*a)) for b in u] for a in u]); e.grid(G,'my_esc'); e.grid(G-[0,0,.012],'marco',flip=True); r=np.r_[G[0],G[1:,-1],G[-1,-2::-1],G[-2:0:-1,0]]; e.tube(r,.010,'jaguar',8,closed=True)
    for i in range(9): pluma(e,(-.17+i*.0425,-.27,.02),(0,-1,0),(0,0,1),.12,.04,['pl_verde','pl_ama'][i%2],0)
    return p,[Arma('lanza_my',lanza(2.0,'obs','maco',['pl_quet','pl_roja']),vertical('r')),Arma('esc_my',e,escudo())],_b(PALO_R,ESC_L),None
def inca():
    N=1024; im=liso('#efe6d0'); y,x=np.mgrid[:N,:N]; ck=((x//85)+(y//85))%2==0; im[ck]=hexc('#1c1815'); tela('in_aj',im,k=.6); filas('in_rojo',[(1,'#9c1f1a')]); filas('in_borde',[(1,'#9c1f1a'),(1.6,'#d8a630','#1c1815',2,60),(1,'#9c1f1a')]); filas('in_capa',[(.4,'#d8a630'),(.5,'#7a1a16','#d8a630',1,70),(3,'#7a1a16')])
    def acc(s):
        B=s.B;P=B.P;z=P[:,2]; c=hc(s)
        d=np.minimum(z-(1.245+np.abs(P[:,0])*.95),B.head['neck_01'][2]+.0-z); d[(TW['arm']>.5)]=-1; s.shell(grp('helper-tights'),d,.026,'in_rojo')
        m=MB(); C=c+[0,.008,.035]; 
        n=48; a=np.linspace(0,2*pi,n+1)[:-1]; hs=np.linspace(0,1,12); G=np.stack([np.stack([np.sin(a)*.106*np.sqrt(1-(h*.98)**2.4),-np.cos(a)*.128*np.sqrt(1-(h*.98)**2.4),np.full(n,-.012+h*.125)+(.0+.03*(np.cos(a)<-.2))*(-1)*(1-h)*1.6],-1)+C for h in hs],1); m.grid(G,'in_caña' if 0 else 'in_cas',cu=True,uvs=(6,1)); m.tube(G[:,0],.011,'in_borde',8,closed=True); 
        m.box(.075,.060,.010,'oro',look(C+[0,-.132,.040],(0,-1,.25)),.004); m.lathe([(0,.010),(.018,.006),(.024,0)],'oro',20,look(C+[0,-.137,.040],(0,-1,.25)))
        for i in range(21): q=radians(-90+9*i); p0=C+[sin(q)*.022,cos(q)*.0+.0,.112]; pluma(m,C+[0,-.10+.0095*i,.075+.045*sin(pi*i/20)],(0,-.5+.05*i,1),(1,0,0),.10+.02*sin(pi*i/20),.04,['pl_roja','pl_ama'][i%2],0)
        for sg in (1,-1): m.lathe([(0,.012),(.020,.010),(.026,0),(.020,-.01)],'oro',24,look((sg*.088,c[1]-.0,c[2]-.040),(sg,-.6,0)))
        s.rigid(m,'head'); 0; m=MB(); m.lathe([(0,.012),(.035,.010),(.050,.004),(.052,0)],'oro',36); m.sph((.016,.016,.010),'oro',T(0,0,.010),10); colgante(s,m,1.27,.022)
        brazaletes(s,'oro',(('lowerarm','hand',.80),),.055,'in_rojo'); s.sandalias('#c8b07a','#b03a2a'); 
        for q in 'lr':
            g,d=s.miembro('calf','foot',q,.12); s.cinta(g,.03,'in_rojo','calf_'+q,d,.006); m=MB(); 
            for i in range(0,28,1): m.tube([g[i],g[i]+nz(g[i]-g.mean(0))*.012-[0,0,.05]],[.003,.0045],'#c02a1c',5)
            s.rigid(m,'calf_'+q)
    im=liso('#c8a860',512); y,x=np.mgrid[:512,:512]; im*=(.75+.25*np.abs(np.sin(y/512*pi*9)))[...,None]; im[(y//57)%4==1]*=hexc('#b84a30')/hexc('#c8a860'); tela('in_cas',im,'Fabric083',.5)
    p=mk('inca','#8a5433','middleage_asian_male',p_inca,acc=acc,top=('in_aj',.020,.95,-.0,-.02),skirt=[dict(r=.250,length=.50,folds=6,amp=.008,bands=[(0,.86,'in_aj'),(.86,1.1,'in_borde')],waist=.10,uvs=(1.52,.60),nt=120,nh=22,off=.02),dict(r=.215,length=.075,folds=2,amp=.0,mat='in_borde',waist=.125,uvs=(5,1),off=.030,nh=5)])
    cp=Capa(p,'in_capa',w=.36,L=.95,z=1.43,uvs=(3,1))
    im=liso('#7a1a16'); y,x=np.mgrid[:1024,:1024]/1024.; pinta(im,np.maximum(np.abs(x-.5),np.abs(y-.5))>.43,'#d8a630'); q=(np.floor(x*8)+np.floor(y*8))%2==0; pinta(im,q&(np.abs(y-.5)<.125)&(np.abs(x-.5)<.43),'#efe6d0'); pinta(im,(np.hypot(x-.5,y-.76)<.10),'#d8a630'); a=np.abs(x-.5)*8; pinta(im,(y>.12)&(y<.34)&(np.floor(a)<np.floor((.36-y)*16)*.5+.5)&(a<2.5),'#efe6d0'); tela('in_esc',im[::-1])
    e=MB(); u=np.linspace(-1,1,10); G=np.array([[(a*.20,b*.22,.03*(1-a*a)) for b in u] for a in u]); e.grid(G,'in_esc'); e.grid(G-[0,0,.012],'marco',flip=True); r=np.r_[G[0],G[1:,-1],G[-1,-2::-1],G[-2:0:-1,0]]; e.tube(r,.010,'marco',8,closed=True); k=np.linspace(0,1,14)
    P=np.array([[(-.18+.36*a+.006*sin(a*30),-.22-.20*b,.02+.012*sin(a*16+b*2)) for b in np.linspace(0,1,8)] for a in np.linspace(0,1,30)]); e.grid(P,'in_capa',uvs=(1,.6))
    w=MB(); z=np.linspace(0,.80,8); w.tube(np.c_[0*z,0*z,z],.015,'macl',10); st_=[]; 
    for i in range(12): a=i*pi/6; st_.append((cos(a)*(.066 if i%2==0 else .036),sin(a)*(.066 if i%2==0 else .036)))
    w.prism(st_,.030,'#8f8a7c',T(0,0,.775)); w.cyl(.022,.05,'#8f8a7c',16,T(0,0,.765)); w.tube(np.c_[[0,0],[0,0],[.0,.20]],.0175,'in_rojo',10)
    return p,[Arma('porra',w,enmano('r',(.10,.35,.92),.13,(0,1,0))),Arma('esc_in',e,escudo((.3,-1,.0)))],_b(HOMBRO_R,ESC_L),cp
def guarani():
    filas('gu_f',[(.25,'#8a3a22'),(.35,'#d2bd8e','#5a2a1a',1,64),(.2,'#8a3a22'),(2.6,'#d2bd8e'),(.2,'#5a2a1a','#d2bd8e',2,40),(.8,'#d2bd8e')]); filas('gu_s',[(1,'#cbb583'),(.35,'#cbb583','#6a2a1a',0,64),(.4,'#cbb583'),(.35,'#cbb583','#6a2a1a',3,64),(1,'#cbb583')])
    def acc(s):
        sash(s,'gu_s',w=.17,side=-1,a=.55); c=hc(s); g=s.cabeza(c[2]+.050,c[2]+.034,out=.016); s.cinta(g,.030,'gu_s','head',uvs=(8,.3)); m=MB()
        for i in range(27): q=g[(len(g)//2-13+i)%len(g)]; o=nz(q-g.mean(0)); pluma(m,q+o*.006+[0,0,.004],o*.25+[0,0,1],o,.075+.018*cos((i-13)/13*1.4),.028,['pl_ama','pl_roja','pl_verde'][i%3],.02)
        s.rigid(m,'head'); collares(s,[(.006,['#3a2414','hueso'],.03),(.008,['#8a2a1a','#3a2414'],.06),(.0065,['hueso','#3a2414','#3a2414'],.10)]); m=MB(); 
        for x in (-.02,0,.02): m.tube([(x,0,0),(x*1.2,-.045,.004)],[.006,.0015],'hueso',7)
        colgante(s,m,1.285); brazaletes(s,'gu_s',(('upperarm','lowerarm',.42),('lowerarm','hand',.86)),.035)
        m=MB(); 
        for sg,q in ((1,'l'),(-1,'r')):
            g,d=s.miembro('upperarm','lowerarm',q,.42); m=MB(); 
            for i in range(0,28,4): o=nz(g[i]-g.mean(0)); pluma(m,g[i]+o*.008,-o*.0+d*1.+o*.35,o,.085,.025,['pl_roja','pl_ama'][i//4%2],0)
            s.rigid(m,'upperarm_'+q); g,d=s.miembro('calf','foot',q,.15); s.cinta(g,.03,'gu_s','calf_'+q,d,.004); 
    p=mk('guarani','#94603c','young_asian_male',p_guarani,acc=acc,skirt=[dict(r=.235,length=.50,folds=10,amp=.013,mat='gu_f',waist=.10,uvs=(4,1),nt=120,nh=20),dict(r=.20,length=.05,folds=20,amp=.003,mat='gu_s',waist=.115,uvs=(8,.3),off=.018,nh=5)])
    return p,[Arma('arco_g',arco(1.62),vertical('l',face=(-1,-.35,0),alza=.06,g=None)),Arma('fl_g',flechas(5),enmano('r',(-.08,-.35,-.95),.45,(1,0,0),(0,.2,0)))],_b(LADO_R,PALO_L),None
class Poncho:
    """manta de lana con abertura para la cabeza: cae por delante y detras y sigue hombros y brazos"""
    def __init__(s,per,mat,wx=.50,Lf=.74,nu=56,nv=60,fleco=None):
        s.__dict__.update(locals()); B=per.B; x=np.linspace(-1,1,nu); v=np.linspace(-1,1,nv); X_,V_=np.meshgrid(x,v,indexing='ij'); i=np.arange(nu*nv).reshape(nu,nv); f=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
        xc=(X_[:-1,:-1]+X_[1:,1:])/2; vc=(V_[:-1,:-1]+V_[1:,1:])/2; k=((xc*wx/.105)**2+(vc*Lf/.095)**2>1).ravel(); s.x,s.v=X_,V_
        s.obj=mkobj(per.name+'_poncho',np.zeros((nu*nv,3)),f[k],np.stack([(X_+1)/2,(V_+1)/2],-1).reshape(-1,2),np.zeros(k.sum(),int),np.ones(k.sum(),bool),[mat])
    def update(s,fn,t,p):
        per=s.per; X,Rb,H=per.X,per.Rb,per.B.head; Y=R('z',p.get('yaw',0))[:3,:3]; C=X['spine_03']+Rb['spine_03']@(H['neck_01']-H['spine_03']); lo=lambda a:Y.T@(a-C); jl,jr=[lo(X['upperarm_'+q]) for q in 'lr']; el,er=[lo(X['lowerarm_'+q]) for q in 'lr']; hl,hr=[lo(X['hand_'+q]) for q in 'lr']
        xs=s.x*s.wx; vv=s.v*s.Lf; ax=np.abs(xs); fr=vv<0
        # linea de hombro: arco por cuello, hombro, codo
        sh=.215; zsh=np.interp(ax,[0,.10,.19,.26,.5],[.012,.0,-.045,-.10,-.33]); xw=np.interp(ax,[0,.19,.26,.5],[0,.19,.245,.36])*np.sign(xs)
        r0=np.interp(ax,[0,.12,.22,.5],[.150,.150,.105,.07]); a=np.clip(np.abs(vv)/(r0*1.35),0,pi/2); arc=r0*1.35*pi/2; dn=np.maximum(np.abs(vv)-arc,0)
        yy=np.sign(vv)*(r0*np.sin(a)+.055*sm(dn,0,.35)+.02*(1-np.abs(s.x))); z=zsh+r0*.55*(np.cos(a)-1)-dn-.0; yy=yy+.012
        fo=.016*np.sin(xs*34+np.sign(vv)*1.3+.8*np.sin(t*1.5))*sm(dn,.05,.5)+.012*np.sin(t*2.2-dn*7+xs*5)*sm(dn,.1,.6); yy=yy+fo*np.where(vv<0,-1,1); xw=xw+fo*.35
        q=np.stack([xw,yy,z],-1)
        # antebrazos adelantados levantan la tela
        for h,e,sg in ((hl,el,1),(hr,er,-1)):
            for k_ in np.linspace(0,1,5):
                pt=e*(1-k_)+h*k_; g=np.exp(-((q[...,0]-pt[0])/.10)**2-((q[...,2]-pt[2])/.16)**2)*(xs*sg>0)*fr; push=np.maximum(q[...,1]-(pt[1]-.06),0); q[...,1]-=push*g
            pt=h; k2=sm(ax,.26,.44)*(xs*sg>0)*fr; zlim=pt[2]+.03; q[...,2]=np.where((k2>0)&(q[...,2]<zlim),q[...,2]*(1-k2*.85)+zlim*k2*.85,q[...,2])
        # y por fuera del pecho y la espalda
        co=np.empty(len(per.obj.data.vertices)*3,np.float32); per.obj.data.vertices.foreach_get('co',co); co=co.reshape(-1,3)
        L_=(co-C)@Y; m_=(L_[:,2]<-.06)&(L_[:,2]>-.62)&(np.abs(L_[:,0])<.17); L_=L_[m_][::2].astype(np.float32)
        ql=q.reshape(-1,3).astype(np.float32); fl=fr.ravel(); nb=(np.abs(ql[:,None,0]-L_[None,:,0])<.03)&(np.abs(ql[:,None,2]-L_[None,:,2])<.03); yb=np.abs(L_[None,:,1])<.24
        fy=np.where(nb&yb,L_[None,:,1],9).min(1)-.016; by=np.where(nb&yb,L_[None,:,1],-9).max(1)+.016; pu=np.where(fl,np.maximum(ql[:,1]-fy,0),np.maximum(by-ql[:,1],0)).reshape(fr.shape); pu=np.minimum(pu,.16); m=pu.copy()
        for _ in range(8): z_=np.pad(m,1,mode='edge'); m=np.maximum(pu,(z_[:-2,1:-1]+z_[2:,1:-1]+z_[1:-1,:-2]+z_[1:-1,2:]+2*m)/6)
        q[...,1]+=np.where(fr,-m,m)
        # la tela descansa sobre hombro y brazo: el brazo nunca la atraviesa
        for e,j in ((el,jl),(er,jr)):
            for fr_,sg in ((fr,-1),(~fr,1)):
                ab=(e-j)[[0,2]]; c=q[...,[0,2]]-j[[0,2]]; k_=np.clip((c@ab)/(ab@ab+1e-6),0,1); d2=((c-k_[...,None]*ab)**2).sum(-1); r_=.100-.022*k_; ej=j[1]+k_*(e-j)[1]; ny=ej+sg*np.sqrt(np.maximum(r_*r_-d2,0)); pu=np.where((d2<r_*r_)&fr_,np.maximum((ny-q[...,1])*sg,0),0); m=pu.copy()
                for _ in range(8): z_=np.pad(m,1,mode='edge'); m=np.maximum(pu,(z_[:-2,1:-1]+z_[2:,1:-1]+z_[1:-1,:-2]+z_[1:-1,2:]+2*m)/6)
                q[...,1]+=sg*m*fr_
        w=q@Y.T+C; s.obj.data.vertices.foreach_set('co',w.astype(np.float32).ravel()); s.obj.data.update()
def mapuche():
    N=1024; im=liso('#23201f'); y,x=np.mgrid[:N,:N]; u=x/N; v=y/N
    for c0 in (.17,.83):
        im[np.abs(u-c0)<.115]=hexc('#7a1f1c')
        for j in range(8):
            cy=(j+.5)/8; dx=np.floor(np.abs(u-c0)/.018); dy=np.floor(np.abs(v-cy)/.0125); m=(dx+dy<5)&~((dx+dy<2)); im[m]=hexc('#e8dfc8')
    for c0 in (.40,.60): im[np.abs(u-c0)<.008]=hexc('#e8dfc8')
    im[(np.abs(u-.5)<.035)]=hexc('#7a1f1c'); im[(v<.012)|(v>.988)]=hexc('#e8dfc8'); tela('ma_manta',im,'Fabric083',.75,rough=.95); filas('ma_ch',[(3,'#2a2523'),(.2,'#e8dfc8'),(.2,'#7a1f1c')],base='Fabric083'); filas('ma_tr',[(1,'#7a1f1c'),(2.4,'#e8dfc8','#23201f',0,64),(1,'#7a1f1c')],base='Fabric083')
    def acc(s):
        c=hc(s); g=s.cabeza(c[2]+.050,c[2]+.034,out=.018); s.cinta(g,.040,'ma_tr','head',uvs=(7,1),out=.008); 
        brazaletes(s,'ma_tr',(('lowerarm','hand',.84),),.035); s.sandalias('#5a3a22','#6a4a2c')
        for q in 'lr': g,d=s.miembro('calf','foot',q,.35); s.cinta(g,.26,'#6a4e34','calf_'+q,d,.012,bulge=.012); 
    p=mk('mapuche','#935e3f','middleage_asian_male',p_mapu,acc=acc,top=('ma_ch',.009,1.55,.0,-.02),skirt=[dict(r=.225,length=.56,folds=9,amp=.012,mat='ma_ch',waist=.10,uvs=(4,1),nt=120,nh=20,off=.012)])
    return p,[Arma('lanza_ma',lanza(3.1,'palo','macl'),vertical('r'))],_b(PALO_R,LADO_L),Poncho(p,'ma_manta')
def caribe():
    filas('ca_f',[(.3,'#1d1714'),(.5,'#b8452a','#1d1714',0,72),(.3,'#e0cfa4'),(2.6,'#b04026'),(.3,'#e0cfa4','#1d1714',2,40)]); filas('ca_s',[(1,'#d8c79c'),(.5,'#d8c79c','#1d1714',1,80),(1,'#d8c79c')])
    def acc(s):
        sash(s,'ca_s',w=.12,side=1); c=hc(s); g=s.cabeza(c[2]+.048,c[2]+.030,out=.018); s.cinta(g,.028,'ca_s','head',uvs=(8,.3),out=.006); m=MB(); 
        abanico(m,c+[0,.085,.035],.05,.24,7,-38,38,['pl_roja','pl_azul','pl_ama'],.045,.3,-.12,.3); s.rigid(m,'head')
        collares(s,[(.009,['hueso'],.03),(.010,['#2f7a5c','hueso','#8a2a1a'],.065),(.0085,['concha','#1d1714'],.105)]); m=MB(); q=np.linspace(-70,70,20); 
        a=np.radians(np.linspace(200,340,16)); P=np.r_[np.c_[np.cos(a)*.062,np.sin(a)*.062+.02],np.c_[np.cos(a[::-1])*.045,np.sin(a[::-1])*.045+.032]]; m.grid(np.stack([np.c_[P[:16],np.zeros(16)],np.c_[P[:15:-1],np.zeros(16)+.006]],1),'oro'); m.grid(np.stack([np.c_[P[:16],np.zeros(16)],np.c_[P[:15:-1],np.zeros(16)+.006]],1),'oro',flip=True); colgante(s,m,1.235,.014)
        brazaletes(s,'ca_s',(('upperarm','lowerarm',.40),('lowerarm','hand',.85)),.04)
        for q in 'lr':
            for t in (.10,.72): g,d=s.miembro('calf','foot',q,t); s.cinta(g,.05,'ca_s','calf_'+q,d,.006,uvs=(4,.5))
    p=mk('caribe','#8a5434','young_asian_male',p_caribe,acc=acc,skirt=[dict(r=.235,length=.50,folds=9,amp=.012,mat='ca_f',waist=.10,uvs=(4,1),nt=120,nh=20),dict(r=.20,length=.055,folds=20,amp=.003,mat='ca_s',waist=.115,uvs=(8,.3),off=.018,nh=5)])
    w=pal([(0,.024),(.03,.026),(.20,.020),(.40,.034),(.62,.066),(.76,.080),(.80,.074)],'maco',.020)
    for z in (.44,.70):
        for i in range(-2,3): w.box(.010,.0415,.020,'hueso',T(i*.022*(1 if z>.6 else .5),0,z)@R('y',45),.0)
    w.tube(np.c_[[0,0],[0,0],[.05,.20]],.024,'ca_s',10)
    return p,[Arma('boutou',w,enmano('r',(-.10,-.40,-.92),.12,(1,0,0),(0,.25,0))),Arma('arco_c',arco(1.70,'macl'),vertical('l',face=(-1,-.35,0),alza=.06))],_b(LADO_R,PALO_L),None
def muisca():
    N=1024; im=liso('#e4d8ba'); y,x=np.mgrid[:N,:N]/N
    for v0,c in ((.10,'#8a2f1e'),(.13,'#2c2620'),(.62,'#8a2f1e')): im[np.abs(y-v0)<.012]=hexc(c)
    for v0 in (.22,.34): q=np.abs(((x*10)%1)-.5)*2; im[np.abs(y-v0-.035*(q-.5))<.011]=hexc('#8a2f1e' if v0<.3 else '#2c2620')
    q=(np.abs(((x*8)%1)-.5)*2+np.abs((y-.48)/.05)); im[np.abs(q-.8)<.18]=hexc('#8a2f1e'); tela('mu_m',im[::-1]); im2=liso('#e4d8ba'); 
    for v0 in (.08,.92): im2[np.abs(y-v0)<.02]=hexc('#8a2f1e')
    for k in range(5): im2[np.abs(((x*5+.5*(k%2))%1)-.5)*1.1+np.abs((y-.2-.15*k)/.07)<.45]=hexc('#8a2f1e' if k%2 else '#2c2620')
    tela('mu_capa',im2); filas('mu_b',[(1,'#8a2f1e'),(2,'#e4d8ba','#2c2620',0,64),(1,'#8a2f1e')])
    def acc(s):
        c=hc(s); g=s.cabeza(c[2]+.050,c[2]+.034,out=.018); s.cinta(g,.030,'oro','head',out=.006); m=MB(); q=g[len(g)//2]; 
        a=np.radians(np.linspace(-90,90,24)); P=np.r_[np.c_[np.sin(a)*.085,np.cos(a)*.075],[[.0,-.012]]]; F=look(q+[0,-.014,.012],(0,-1,.12)); m.prism(P,.004,'oro',F); m.lathe([(0,.012),(.014,.008),(.018,0)],'oro',18,F@T(0,.030,.004)); 
        for i in (-2,-1,1,2): m.sph((.006,.006,.005),'oro',F@T(i*.027,.030-abs(i)*.004,.005),7)
        for i,x in enumerate((-.05,-.025,0,.025,.05)): pluma(m,(x,c[1]+.02,c[2]+.09),(x*4,.15,1),(0,-1,0),.17-.6*abs(x),.036,['pl_azul','pl_ama','pl_roja'][i%3],-.06)
        for sg in (1,-1): m.lathe([(0,.006),(.018,.004),(.022,0)],'oro',20,look((sg*.086,c[1]-.0,c[2]-.045),(sg,-.6,0)))
        s.rigid(m,'head'); collares(s,[(.008,['oro','oro','#2f7a5c'],.045),(.009,['oro'],.08)],ex=.022); m=MB(); a=np.linspace(0,2*pi,40)[:-1]; P=np.c_[np.sin(a)*.085*(1+.0*np.cos(a)),np.cos(a)*.062]; P[:,0]*=np.where(P[:,1]<0,.8,1.1); m.prism(P,.005,'oro'); m.sph((.016,.016,.010),'oro',T(0,.012,.006),10); m.sph((.009,.009,.008),'oro',T(.040,.010,.006),8); m.sph((.009,.009,.008),'oro',T(-.040,.010,.006),8); m.tube(np.c_[P*.90,np.full(len(P),.006)],.0028,'oro',6,closed=True)
        for i in range(-3,4): m.sph((.007,.012,.003),'oro',T(i*.018,-.066+.0015*i*i,0),7)
        colgante(s,m,1.275,.034); brazaletes(s,'oro',(('lowerarm','hand',.80),),.05,'mu_b'); s.sandalias('#c8b07a','#a8905a'); 
    p=mk('muisca','#925f3e','middleage_asian_male',p_muisca,acc=acc,top=('mu_capa',.018,.85,-.0,-.02),skirt=[dict(r=.250,length=.82,folds=8,amp=.014,mat='mu_m',waist=.10,uvs=(2,1),nt=132,nh=26,off=.036),dict(r=.215,length=.07,folds=2,amp=.0,mat='mu_b',waist=.125,uvs=(6,1),off=.052,nh=5)])
    cp=Capa(p,'mu_capa',w=.40,L=1.02,z=1.435,uvs=(2,1))
    def es(im,x,y,r,a): im[:]=hexc('#7a5a34'); pinta(im,np.abs(((r*9)%1)-.5)<.12,'#5a3f22'); pinta(im,r>.88,'#8a2f1e'); g=np.abs(((a/(2*pi)*10)%1)-.5)*2; pinta(im,(r>.45)&(r<.75)&(np.abs(r-.6-.08*(g-.5))<.05),'#e4d8ba'); pinta(im,r<.2,'#c98f2a'); return im
    disco_tex('mu_esc',es); e=disco('mu_esc',.26,'marco',dome=.045)
    return p,[Arma('lanza_mu',lanza(2.05,'palo','maco',['pl_roja','pl_blanca']),vertical('r')),Arma('esc_mu',e,escudo())],_b(PALO_R,ESC_L),cp
def anillas(n,N=1024,k=26):
    """cota de malla: anillas enlazadas en filas alternas"""
    y,x=np.mgrid[:N,:N].astype(np.float32); c=N/k; h=np.zeros((N,N),np.float32)
    for o in (0,1):
        yy=y/(c*.5); f=np.floor((yy-o)/2)*2+o; cy=(f+1)*c*.5; 
        for dy in (0,):
            u=(x+(o*.5)*c)%c-c/2; v=y-cy; r=np.hypot(u,v*1.15); q=np.exp(-((r-c*.40)/(c*.105))**2)*(.75+.25*np.sign(u)*(1 if o else -1)*np.clip(np.abs(u)/(c*.3),0,1)); h=np.maximum(h,q)
    im=np.stack([.10+.42*h,.105+.43*h,.115+.46*h],-1); cv2.imwrite(TEX+n+'.png',(np.clip(im,0,1)*255)[...,::-1].astype(np.uint8)); defmat(n,None,TEX+n+'.png',.36); return n
def vikingo():
    anillas('malla'); filas('vk_t',[(.35,'#6a5530','#2a2018',1,64),(3,'#4a3226')],base='Fabric083',k=.9); filas('vk_l',[(1,'#3a332a')],base='Fabric083',k=.9); filas('vk_cp',[(1,'#2c2a28')],base='Fabric083',k=.9); defmat('hierro','#6c6a68',rough=.42)
    def acc(s):
        c=hc(s); m=MB(); C=c+[0,.012,.030]; m.lathe([(.120*sqrt(max(1-(h/1.0)**2.3,0)),-.01+h*.158) for h in np.linspace(0,1,16)],'hierro',48,T(*C)@S(.92,1.06,1)); m.tube([C+[.114*sin(a),-.130*cos(a),-.008] for a in np.linspace(0,2*pi,61)[:-1]],.0085,'hierro2',8,closed=True,flat=1.6); 
        for a0 in (0,90): a=np.linspace(-1.45,1.45,24); m.tube([C+R('z',a0)[:3,:3]@np.array([0,-.132*np.sin(q),-.01+.158*np.cos(q)**.75]) for q in a],.0065,'hierro2',6,flat=1.8)
        for i in range(20): a=i*pi/10; m.sph(.0042,'hierro',T(*(C+[.119*sin(a),-.136*cos(a),-.008])),5)
        m.box(.024,.007,.070,'hierro2',T(0,C[1]-.140,C[2]-.036),.003); s.rigid(m,'head'); brazaletes(s,'cuero',(('lowerarm','hand',.62),),.15,'#3a2414')
        m=MB(); m.tube([s.torso(1.02,1.02)[i] for i in range(0,72,2)],.004,'cuero',6,closed=True); s.near(m)
        for q in 'lr': g_,d=s.miembro('calf','foot',q,.42); s.cinta(g_,.30,'vk_v','calf_'+q,d,.014,bulge=.006,uvs=(2,3))
    defmat('hierro2','#57534e',rough=.5); im=liso('#5a4a36',512); y,x=np.mgrid[:512,:512]; im*=(.55+.45*np.abs(np.sin((y+x*.3)/512*pi*7))**.5)[...,None]; tela('vk_v',im,'Fabric083',.8); foto=cv2.imread('/tmp/w/tex/Leather026/'+[f for f in sorted(os.listdir('/tmp/w/tex/Leather026')) if 'Color' in f][0]); foto=cv2.resize(foto,(1024,1024)); cv2.imwrite(TEX+'cuero.png',(foto*.55).astype(np.uint8)); defmat('cuero',None,TEX+'cuero.png',.6)
    p=Fig('vikingo','male','x',skin=piel('piel_vikingo',cuerpo('vikingo'),'middleage_caucasian_male','#a8765c'),hair='none',body=RAS['vikingo'],acc=acc,top=('malla',.024,.92,.0,-.02),extra=[dict(mat='vk_t',neck=.012,bot=0,sl=1.72,off=.015)],bottom=('vk_l',.018,.10,.0),shoe='#2a1c12',skirt=[dict(r=.255,length=.34,folds=8,amp=.012,mat='malla',waist=.10,uvs=(2.4,.75),off=.026,nt=120,nh=20),dict(r=.24,length=.46,folds=9,amp=.014,mat='vk_t',waist=.09,uvs=(3,1),off=.018,nt=120,nh=20),dict(r=.215,length=.055,folds=2,amp=0,mat='cuero',waist=.12,uvs=(4,.3),off=.034,nh=5)])
    def es(im,x,y,r,a):
        t=cv2.imread('/tmp/w/tex/Planks037A/'+[f for f in sorted(os.listdir('/tmp/w/tex/Planks037A')) if 'Color' in f][0])[...,::-1].astype(np.float32)/255; t=cv2.resize(t,(im.shape[1],im.shape[0])); im[:]=t/np.median(t)*.34; g=(im.mean(2,keepdims=True)/.34); w=np.random.RandomState(4).rand(64,64).astype(np.float32); w=cv2.resize(w,(im.shape[1],im.shape[0]),interpolation=cv2.INTER_CUBIC); q=(w<.80)[...,None]; im[:]=np.where(q&(x*y>0)[...,None],hexc('#a89a78')*g,im); im[:]=np.where(q&(x*y<=0)[...,None],hexc('#6e2018')*g,im); return im
    disco_tex('vk_esc',es); e=disco('vk_esc',.42,'cuero',dome=.02); e.lathe([(0,.080),(.045,.065),(.072,.022),(.090,.018)],'hierro',32)
    for i in range(12): a=i*pi/6; e.sph(.007,'hierro2',T(.385*cos(a),.385*sin(a),.016),6)
    w=MB(); w.tube(np.c_[.012*np.sin(np.linspace(0,3,12)),np.zeros(12),np.linspace(0,.92,12)],.0155,'maco',10); P=[(-.022,-.032),(.05,-.040),(.11,-.085),(.150,-.115),(.172,-.02),(.160,.085),(.10,.045),(.04,.030),(-.022,.028)]; w.prism(P,.020,'hierro',T(.0,.010,.86)@R('x',90)); E_=np.array([(.146,-.112),(.176,-.02),(.157,.083)]); w.prism(np.r_[E_,(E_-[.022,0])[::-1]],.010,'acero',T(.0,.005,.86)@R('x',90)); w.tube(np.c_[[0,0],[0,0],[.02,.20]],.018,'cuero',10)
    return p,[Arma('hacha',w,enmano('r',(.16,.30,.93),.22,(-.3,-1,0))),Arma('esc_vk',e,escudo((.5,-1,.05)))],_b(HOMBRO_R,ESC_L),Capa(p,'vk_cp',w=.42,L=1.05,uvs=(3,3),choca=True)
BARBA=True
def samurai():
    im=liso('#3a1412'); y,x=np.mgrid[:1024,:1024]; im[(y%64)<8]=hexc('#c8a04a'); im[((x%32)<5)&((y%64)>=8)]=hexc('#7a2a20'); im*=(.55+.6*((y%64)/64))[...,None]; tela('sa_lam',im,k=.3); filas('sa_h',[(1,'#1f2430')]); filas('sa_p',[(1,'#2a2a30')])
    def acc(s):
        c=hc(s); C=c+[0,.012,.035]; m=MB(); m.lathe([(.120*sqrt(max(1-(h)**2.6,0)),h*.13) for h in np.linspace(0,1,12)],'#1c1a1e',40,T(*C)@S(.95,1.08,1))
        for i in range(16): a=i*pi/8; m.tube([C+[.115*sin(a),-.130*cos(a),.0],C+[.095*sin(a),-.108*cos(a),.085],C+[.03*sin(a),-.034*cos(a),.128]],.004,'#6a5a3a',5)
        a=np.radians(np.linspace(55,305,40)); G=np.stack([np.stack([C[0]+np.sin(a)*(.118+.075*h),C[1]-np.cos(a)*(.132+.07*h),np.full(40,C[2]-.0-.125*h)],-1) for h in np.linspace(0,1,8)],1); m.grid(G,'sa_lam',uvs=(4,1)); m.grid(G,'sa_lam',uvs=(4,1),flip=True)
        a=np.radians(np.linspace(-62,62,24)); m.grid(np.stack([np.stack([C[0]+np.sin(a)*(.116+.05*h),C[1]-np.cos(a)*(.128+.06*h),np.full(24,C[2]+.002-.018*h)],-1) for h in (0,1)],1),'#1c1a1e')
        for sg in (1,-1): L=np.linspace(0,1,14); m.tube(np.c_[C[0]+sg*(.02+.105*np.sin(L*1.9)),C[1]-.145-.01*L,C[2]+.035+.21*L],.011*(1-L*.85)+.002,'cobre',8,flat=.35)
        s.rigid(m,'head'); m=MB()
        for sg,q in ((1,'l'),(-1,'r')):
            m=MB(); A=s.B.head['upperarm_'+q]; D_=nz(s.B.head['lowerarm_'+q]-A); o=np.array([sg*.75,0,.65]); o=nz(o-D_*(o@D_)); v=np.cross(D_,o); u=np.linspace(-1,1,10); G=np.array([[A+D_*(-.05+.29*h)+o*(.075+.02*(1-k*k))+v*k*.105 for h in np.linspace(0,1,8)] for k in u]); m.grid(G,'sa_lam',uvs=(1.2,1)); m.grid(G,'sa_lam',uvs=(1.2,1),flip=True); s.rigid(m,'upperarm_'+q)
        brazaletes(s,'sa_lam',(('lowerarm','hand',.55),),.17)
        for q in 'lr': g,d=s.miembro('calf','foot',q,.45); s.cinta(g,.28,'sa_lam','calf_'+q,d,.02)
        m=MB(); L=np.linspace(0,1,16); P=np.c_[.19+.01*L,-.20+.80*L,1.00-.10*L-.05*L*(1-L)*0+.04*np.sin(L*pi)*-1]; m.tube(P[4:],.017,'#141218',10); m.tube(P[:4],.015,'#4a3a2a',10); m.lathe([(.0,-.004),(.036,-.004),(.036,.004),(0,.004)],'oro',20,look(P[4],P[5]-P[4])); s.rigid(m,'pelvis')
    p=Fig('samurai','male','x',skin=piel('piel_samurai',cuerpo('samurai'),'middleage_asian_male','#a87c58'),hair='none',body=RAS['samurai'],acc=acc,top=('sa_lam',.032,.15,-.0,-.02),extra=[dict(mat='sa_h',neck=.01,bot=0,sl=1.85,off=.018)],bottom=('sa_p',.030,.16,.02),shoe='#4a3c28',skirt=[dict(r=.27,length=.36,folds=7,amp=.018,mat='sa_lam',waist=.10,uvs=(3,1),off=.03),dict(r=.22,length=.06,folds=2,amp=0,mat='sa_h',waist=.12,off=.036,nh=5)])
    w=MB(); L=np.linspace(0,1,26); cx=lambda q:-.030*q*q; zz=.30+.72*L; an=.0145*(1-.25*L); an[-1]=.001; an[-2]*=.55; B0=np.array([[(cx(l)-a_*.9,0,z_),(cx(l)-a_*.3,.0034,z_),(cx(l)+a_,0,z_),(cx(l)-a_*.3,-.0034,z_)] for l,a_,z_ in zip(L,an,zz)]); w.grid(B0,'filo',cv=True,smooth=False,flip=True)
    w.lathe([(0,.292),(.037,.292),(.039,.296),(.037,.300),(0,.300)],'hierro2',28); w.tube(np.c_[[0]*10,[0]*10,np.linspace(.0,.292,10)],.0150,'sa_t',10,uvs=(1,3)); w.tube(np.c_[[0,0],[0,0],[-.006,.012]],.0165,'hierro2',10)
    im=np.ones((512,256,3),np.float32)*hexc('#d8ccb0'); y,x=np.mgrid[:512,:256]; q=np.abs(((x/64+y/64)%2)-1)+0; q2=np.abs(((x/64-y/64)%2)-1); im[(q>.32)&(q2>.32)]=hexc('#16151a'); tela('sa_t',im,k=.5)
    return p,[Arma('katana',w,enmano('r',(0,-.7,.7),.27,(0,-.7,-.7)))],_b(LADO_R,((.24,-.20,1.02),(-.2,-.9,-.15),0,(.7,.5,-.5),58)),None
PUEBLOS=['taino','azteca','maya','inca','guarani','mapuche','caribe','muisca']
NEG_=(.0045,.0032,.0026)
PELOS=dict(taino=[dict(L=.34,flequillo=1,cinta=.048)],azteca=[],maya=[dict(L=.40,cinta=.050)],inca=[dict(L=.13,n=5000,tapa=1)],guarani=[dict(L=.36,flequillo=1,cinta=.050)],mapuche=[dict(L=.36,cinta=.050)],caribe=[dict(L=.44,cinta=.048)],muisca=[dict(L=.38,cinta=.050)],vikingo=[dict(L=.34,col=(.13,.062,.024),tapa=1,rizo=.004),dict(barba=True,L=.070,n=4600,col=(.10,.045,.018),vol=.016,rizo=.004,seed=3)],samurai=[dict(L=.12,n=3500,tapa=1),dict(barba=True,L=.020,n=1100,col=NEG_,vol=.01,seed=3)])
class Guerrero:
    def __init__(s,n):
        import pelo; s.n=n; s.p,s.armas,s.br,s.capa=globals()[n](); s.fn=None; z=hc(s.p)[2]; s.pelos=[]
        for k in PELOS[n]:
            k=dict(k); 
            if k.get('cinta'): k['cinta']+=z
            if k.get('tapa'): k['tapa']=z+.03
            s.pelos.append(pelo.Pelo(s.p,**k))
    def pose(s,tstop=0,pos=(0,0),yaw=0,mira=0.,extra=None): s.fn=marcha(s.p.B,tstop,s.br,pos,yaw,extra,mira); return s
    def objs(s): return s.p.objs+[a.obj for a in s.armas]+([s.capa.obj] if s.capa else [])
    def todo(s): return s.objs()+[q.obj for q in s.pelos]
    def update(s,t):
        s.p.update(s.fn,t); [a.update(s.p,t) for a in s.armas]
        if s.capa: s.capa.update(s.fn,t,s.p.pose)
        for q in s.pelos: q.update(t)
    def show(s,v):
        for o in s.objs(): o.hide_render=not v
