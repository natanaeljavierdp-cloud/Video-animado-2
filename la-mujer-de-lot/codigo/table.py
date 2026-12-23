# Mesa: Biblia, velas, pergamino, pluma, maqueta que nace de la pagina
import numpy as np,rk,math,cv2
from world import Bag,box,cyl,lathe,nz,ss,quadgrid,TX
import human as hu
PWm,PHm=.165,.233   # tamano pagina (m)
def pz(x):
    a=np.abs(x);return .012+.0205*ss(-.004,.036,a)-.0075*ss(.05,.17,a)+.0
def book():
    b=[];nu,nv=70,14;s=np.linspace(0,PWm,nu);v=np.linspace(-PHm/2,PHm/2,nv)
    for sg,n in((1,'R'),(-1,'L')):
        S,Vv=np.meshgrid(s,v);P=np.stack([sg*S,Vv,pz(S)+.0006*np.sin(Vv*40+S*30)*ss(0,.1,S)],-1).reshape(-1,3);i=np.arange((nv-1)*nu).reshape(-1,nu)[:,:-1].ravel();F=np.stack([i,i+1,i+nu+1,i+nu],-1)
        if sg<0:F=F[:,::-1]
        U=np.stack([S/PWm if sg>0 else 1-S/PWm,(Vv+PHm/2)/PHm],-1).reshape(-1,2);rk.mesh('page'+n,P,F,U,TX+('pgA_R' if sg>0 else 'pgA_L')+'.png');b.append('page'+n)
    bag=Bag()
    for sg in(1,-1):
        for y,f in((-PHm/2,1),(PHm/2,-1)):     # cantos cabeza/pie
            top=np.stack([sg*s,0*s+y,pz(s)],-1);bot=np.stack([sg*(s*1.03+.002),0*s+y,0*s+.0055],-1);V=np.concatenate([bot,top]);i=np.arange(nu-1);F=np.stack([i,i+1,i+nu+1,i+nu],-1);F=F if f*sg>0 else F[:,::-1];bag.add('pedge',V,F,np.concatenate([np.stack([s*8,0*s],-1),np.stack([s*8,pz(s)/.032],-1)]))
        y=np.linspace(-PHm/2,PHm/2,24);t=np.linspace(0,1,8);T_,Y=np.meshgrid(t,y);P=np.stack([sg*(PWm+.007*(1-T_)**1.5),Y,.0055+(pz(PWm)-.0055)*T_],-1).reshape(-1,3);i=np.arange(23*8).reshape(23,8)[:,:-1].ravel();F=np.stack([i,i+1,i+9,i+8],-1);F=F if sg<0 else F[:,::-1];bag.add('pedge',P,F,np.stack([Y*8,T_],-1).reshape(-1,2))
        # tapa con borde redondeado
        w,h=PWm+.014,PHm/2+.009;xs=np.r_[0,np.linspace(.004,w-.004,14),w-.0012,w];ys=np.r_[-h,-h+.0012,np.linspace(-h+.004,h-.004,14),h-.0012,h];X,Y=np.meshgrid(xs,ys);e=np.minimum(w-X,h-np.abs(Y));Zt=.0055-.0025*np.clip(1-e/.0035,0,1)**2+.0004*(nz(X*9,Y*9)-.5);P=np.stack([sg*X,Y,Zt],-1).reshape(-1,3);n=len(xs);i=np.arange((len(ys)-1)*n).reshape(-1,n)[:,:-1].ravel();F=np.stack([i,i+1,i+n+1,i+n],-1);F=F if sg>0 else F[:,::-1];bag.add('leather',P,F,np.stack([X*5+.3*sg,Y*5],-1).reshape(-1,2))
        for a,c in(((0,-h),(w,-h)),((w,-h),(w,h)),((w,h),(0,h))): quadgrid(bag,'leather',(sg*a[0],a[1],-.001),(sg*(c[0]-a[0]),c[1]-a[1],0),(0,0,.0042),8,1,uvs=.2)
    lathe(bag,'leather',(0,0,0),[(0,0)],4) if 0 else None
    t=np.linspace(-np.pi/2,np.pi/2,9);yy=np.linspace(-PHm/2-.009,PHm/2+.009,12);Tt,Y=np.meshgrid(t,yy);P=np.stack([.014*np.sin(Tt),Y,.0045-.005*np.cos(Tt)],-1).reshape(-1,3);i=np.arange(11*9).reshape(11,9)[:,:-1].ravel();bag.add('leather',P,np.stack([i,i+1,i+10,i+9],-1),np.stack([Tt*.1,Y*5],-1).reshape(-1,2))
    # cinta dorada
    yy=np.linspace(PHm/2,-PHm/2-.075,70);x=.012+.010*np.sin(yy*16+1)+.018*ss(-PHm/2+.05,-PHm/2-.075,yy);z=np.where(yy>-PHm/2,pz(x)+.0012,np.maximum(.0015,pz(x[np.argmin(np.abs(yy+PHm/2))])-((-PHm/2-yy)*2.4)**1.0+.0012))+.0015*np.sin(yy*60)*ss(-PHm/2+.01,-PHm/2-.02,yy);w=.0042
    P=np.concatenate([np.stack([x-w,yy,z],-1),np.stack([x+w,yy,z+.0004],-1)]);i=np.arange(69);bag.add('gold',P,np.stack([i+70,i,i+1,i+71],-1),np.concatenate([np.stack([0*yy,yy*4],-1),np.stack([0*yy+.05,yy*4],-1)]))
    return b+bag.flush('bk_',True)
def settex(name,tex): me=rk.OBJ[name].data;me.materials[0]=rk.material(rk.image(TX+tex+'.png'))
def leaf(t,phase=0.,n=26,m=8):
    """hoja girando de derecha (t=0) a izquierda (t=1)"""
    s=np.linspace(0,PWm,n);th0=math.pi*t;bend=1.25*math.sin(math.pi*t);sg=s/PWm;ang=th0+bend*(.55-sg)*(1 if t<.5 else 1)*1.0-(.25*math.sin(math.pi*t*2))*sg
    x=np.r_[0,np.cumsum(np.cos(ang[1:])*np.diff(s))];z=np.r_[0,np.cumsum(np.sin(ang[1:])*np.diff(s))]+.022;z=np.maximum(z,pz(np.clip(x,-PWm,PWm))+.0012+.0006*phase)
    v=np.linspace(-PHm/2,PHm/2,m);X,Y=np.meshgrid(x,v);Zz=np.repeat(z[None],m,0)+.004*math.sin(math.pi*t)*np.sin(v*18+phase*2)[:,None]*sg[None];return np.stack([X,Y,Zz],-1).reshape(-1,3)
def leafmesh(name,tex='pfx',n=26,m=8):
    s,v=np.meshgrid(np.linspace(0,1,n),np.linspace(0,1,m));i=np.arange((m-1)*n).reshape(-1,n)[:,:-1].ravel();rk.mesh(name,leaf(0),np.stack([i,i+1,i+n+1,i+n],-1),np.stack([s,v],-1).reshape(-1,2),TX+tex+'.png')
CAND=[(-.235,.13,.155,.021),(-.285,.055,.095,.019),(.255,.165,.125,.020),(.30,.05,.075,.022),(-.16,.24,.20,.018)]
def flamepos(i): x,y,h,r=CAND[i];return np.array([x,y,h+.012])
def room():
    b=Bag();r=np.random.RandomState(2)
    for k,(x,y,h,rad) in enumerate(CAND):
        n=40;t=np.linspace(0,2*np.pi,n+1);zs=np.r_[.006,np.linspace(.012,h,16)];V=[]
        dr=[(r.rand()*6.28,r.uniform(.3,.95),r.uniform(.10,.2)) for _ in range(7)]
        for z in zs:
            q=np.full(n+1,rad)*(1+.02*np.sin(3*t+z*30));
            for a,l,w in dr: d=np.angle(np.exp(1j*(t-a)));q+=.0042*np.exp(-(d/w)**2)*(z>h*(1-l))*(1+.5*np.exp(-((z-h*(1-l))/.006)**2))
            if z==zs[-1]: q=q*.93
            V.append(np.stack([x+q*np.cos(t),y+q*np.sin(t),0*t+z+(.004*np.sin(2*t+k) if z==zs[-1] else 0)],-1))
        for f,dz in((.80,-.002),(.45,-.0055),(.02,-.006)): V.append(np.stack([x+rad*f*np.cos(t),y+rad*f*np.sin(t),0*t+h+dz],-1))
        V=np.array(V);m=len(V);i=np.arange((m-1)*(n+1)).reshape(-1,n+1)[:,:-1].ravel();U=np.stack(np.meshgrid(t/6.28,np.linspace(0,h*6,m)),-1);b.add('wax',V.reshape(-1,3),np.stack([i,i+1,i+n+2,i+n+1],-1),U.reshape(-1,2))
        cyl(b,'dark',(x,y,h-.006),(x+.0012,y,h+.0095),.0011,.0008,6);lathe(b,'ceram' if k%2 else 'gold',(x,y,0),[(rad*2.3,.0015),(rad*2.5,.010),(rad*2.35,.011),(rad*2.1,.005),(.001,.005)],40,.1)
    # rollos, tintero, vasija
    def scroll(cx,cy,z,yaw,L,rad):
        d=np.array([math.cos(yaw),math.sin(yaw),0]);c=np.array([cx,cy,z+rad]);t=np.linspace(0,2*np.pi*3.2,90);rr=rad*(.45+.55*t/t[-1]);px=np.array([-d[1],d[0],0]);up=np.array([0,0,1.]);A=np.cos(t)[:,None]*px*rr[:,None]+np.sin(t)[:,None]*up*rr[:,None];V=np.concatenate([c-d*L/2+A,c+d*L/2+A]);i=np.arange(89);b.add('parch',V,np.stack([i,i+1,i+91,i+90],-1),np.concatenate([np.stack([t*rad*.8,0*t+.05],-1),np.stack([t*rad*.8,0*t+.6],-1)]));cyl(b,'c_jesm',c-d*.008,c+d*.008,rad*1.04,rad*1.04,24,.1,False)
    for q in((.05,.33,0,.12,.30,.020),(.09,.375,0,.05,.27,.018),(.065,.352,.036,.1,.28,.019),(-.36,.30,0,1.2,.24,.018),(.42,-.02,0,1.9,.25,.018)): scroll(*q)
    lathe(b,'ceram',(.36,.36,0),[(.045,0),(.075,.03),(.092,.09),(.085,.145),(.05,.19),(.038,.215),(.05,.235),(.046,.236),(.03,.21)],56,.12);lathe(b,'ceram',(-.43,.44,0),[(.05,0),(.10,.06),(.115,.14),(.09,.22),(.045,.27),(.055,.295),(.04,.29)],56,.12)
    r1=b.flush('rm_',True);b=Bag()
    for k in range(9): box(b,'wood',(0,-.62+k*.155),2.4,.1535,-.05,-.0004-.0008*r.rand(),0,seg=.12,jit=.0006,taper=.0,uvs=1.15)
    quadgrid(b,'adobe',(-2.2,1.35,-1),(4.4,0,0),(0,0,3.2),40,30,uvs=1.5,jit=.03);return r1+b.flush('tb_')
def fgcandle():       # vela desenfocada en primer plano
    b=Bag();lathe(b,'wax',(0,0,0),[(.019,0),(.0195,.06),(.018,.118),(.0165,.12),(.01,.116),(.0005,.115)],40,.2);cyl(b,'dark',(0,0,.115),(.001,0,.128),.0011,.0008,6);return b.flush('fg_',True)
def parchment():
    nu,nv=130,180;w,h=.29,.41;U_,Vv=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv));e=lambda a,s:(nz(a*3.1+s,a*0+.2*s)-.5)*.022+(nz(a*13+s,a*0+.4)-.5)*.008
    X=(U_-.5)*w;Y=(Vv-.5)*h;X=X+e(Vv,.1)*np.clip(1-U_/.06,0,1)+e(Vv,.6)*np.clip(1-(1-U_)/.06,0,1);Y=Y+e(U_,.3)*np.clip(1-Vv/.05,0,1)
    wr=(nz(X*2.4,Y*2.4)-.5)*.020+(1-np.abs(2*nz(X*4.1+.3,Y*3.4)-1))**6*.0052+(nz(X*15,Y*15)-.5)*.0016;ed=np.minimum(U_,1-U_);Zz=.004+wr*.9+.030*np.clip(1-ed/.16,0,1)**2*(.6+.6*nz(Vv*1.2+U_.round(),Vv*0+.5));Zz=np.maximum(Zz,.0012)
    # extremo superior enrollado
    k=np.clip((Vv-.90)/.10,0,1);a=k*2*np.pi*1.35;R_=.016-.004*k;Y0=(.90-.5)*h;Y=np.where(Vv>.9,Y0+np.sin(a)*R_,Y);Zz=np.where(Vv>.9,Zz*(1-k)+.002+(1-np.cos(a))*R_,Zz)
    i=np.arange((nv-1)*nu).reshape(-1,nu)[:,:-1].ravel();P=np.stack([X,Y,Zz],-1).reshape(-1,3);F=np.stack([i,i+1,i+nu+1,i+nu],-1);rk.mesh('parch',P,F,np.stack([U_,Vv],-1).reshape(-1,2),TX+'parch.png');return P.reshape(nv,nu,3)
def quill():
    """pluma con la punta en el origen; eje hacia arriba (z)"""
    n=90;t=np.linspace(0,1,n);L=.23;cx=.030*t**2;V=[];F=[];U=[];b=Bag();sh=np.stack([cx,0*t,t*L],-1)
    for i in range(0,n-6,6): cyl(b,'wax',sh[i],sh[i+6],.0019*(1-.75*t[i])*(min(1,.25+t[i]*12)),.0019*(1-.75*t[i+6]),7,.1,False)
    r=np.random.RandomState(3);b.d and None;tq=np.linspace(.24,1.0,170);g=np.cumsum(r.rand(170)<.05)
    for sg,wd in((1,.021),(-1,.015)):
        P=[];Uu=[]
        for k,q in enumerate(tq):
            c=np.array([.030*q*q,0,q*L]);w=wd*np.sin(np.pi*np.clip((q-.22)/.80,0,1))**.55*(1+.04*math.sin(g[k]*5));w=max(w,.0006)
            for j in range(7): u=j/6;P.append(c+np.array([sg*w*u,.005*u*u*(1+.3*math.sin(g[k])),w*u*.95+.0008*math.sin(k*2.1)*u]));Uu.append([u*.25+g[k]*.13,q*3])
        i=np.arange(169*7).reshape(169,7)[:,:-1].ravel();b.add('c_cream',P,np.stack([i,i+1,i+8,i+7],-1),Uu)
    out=[]
    for k,(V,F,U_,_) in b.d.items(): V=np.concatenate(V);rk.mesh('ql_'+k,V,np.concatenate(F),np.concatenate(U_),TX+k+'.png');out.append(('ql_'+k,V))
    return out
# ---- maqueta que nace de la pagina
DS=.00072;GV=.36
def droad(v): return .022*np.sin(v*5.2+.6)*(1-v*.35)-.004
def dground(u,v):
    """u -1..1 (x), v 0..1 (frente->fondo)"""
    x=u*.158;r=np.abs(x-droad(v));e=np.minimum((1-np.abs(u))/.10,np.minimum(v/.05,5))+(nz(u*1.3+.2,v*2)-.5)*1.1;rim=np.clip(e,0,1)
    xw=(x-droad(GV))/DS;yw=(v-GV)*.235/DS;cty=ss(105,70,np.abs(xw))*ss(8,-6,yw);h=.0045+(nz(u*1.6,v*1.6)-.5)*.010*ss(.006,.03,r)*(1-cty)+cty*ss(-8,-95,yw)*15*ss(95,30,np.abs(xw))*DS*1.9+(nz(u*7,v*7)-.5)*.0022*ss(.004,.012,r);m=ss(.64,1.0,v+.10*(nz(u*1.7+.3,v*0+.2)-.5)*2);rd=1-np.abs(2*nz(u*1.05+.63,v*1.1+.3)-1);r2=1-np.abs(2*nz(u*3.3,v*3.3+.6)-1);r3=1-np.abs(2*nz(u*10,v*10)-1)
    m2=ss(.60,.95,np.abs(u))*ss(.50,.75,v)*.5;h=h+np.maximum(m,m2)*(.012+.080*rd**1.5+.024*r2+.007*r3)*(.55+.45*ss(0,.03,r));return h*rim-.010*(1-rim),rim,r
def diorama():
    nu,nv=300,380;u=np.linspace(-1,1,nu);v=np.linspace(0,1.12,nv);Uu,Vv=np.meshgrid(u,v);h,rim,r=dground(Uu,Vv);X=Uu*.158;Y=-.105+Vv*.235;i=np.arange((nv-1)*nu).reshape(-1,nu)[:,:-1].ravel();F=np.stack([i,i+1,i+nu+1,i+nu],-1);UV=np.stack([Uu*.5+.5,Vv/1.12],-1).reshape(-1,2)
    N=2048;gu,gv=np.meshgrid(np.linspace(-1,1,N),np.linspace(1.12,0,N));hh,ri,rr=dground(gu,gv);I=lambda n:cv2.resize(cv2.imread(TX+n+'.png'),(N,N)).astype(np.float32)/255
    D=np.tile(cv2.resize(I('dirt'),(700,700)),(3,3,1))[:N,:N];Rk=np.tile(cv2.resize(I('rock'),(900,900)),(3,3,1))[:N,:N];Rd=np.tile(cv2.resize(I('road'),(500,500)),(5,5,1))[:N,:N];Pp=np.full((N,N,3),1,np.float32)*np.float32([.62,.80,.87])
    k=ss(.012,.032,hh)[...,None];T=D*(1-k)+Rk*1.15*k;q=ss(.0068,.0050,rr+.0012*(nz(gu*9,gv*9)-.5))[...,None]*ss(1.0,.8,gv)[...,None];T=T*(1-q)+np.clip(Rd*1.3,0,1)*q;e=ss(.95,.35,ri)[...,None];T=T*(1-e)+Pp*e;sh=(1-.6*np.exp(-((ri-.75)/.12)**2))[...,None];cv2.imwrite(TX+'dio.png',(np.clip(T*sh,0,1)*255).astype('u1'))
    P=np.stack([X,Y,h],-1).reshape(-1,3);rk.mesh('dio',P,F,UV,TX+'dio.png');parts={'dio':(P,None)}
    g=np.array([droad(GV),-.105+GV*.235,.0045])
    for k in list(rk.OBJ):
        if k.startswith(('wl_','hs_')) and 'wood' not in k:
            me=rk.OBJ[k].data;V=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',V);V=V.reshape(-1,3)*np.array([DS,DS,DS*1.9])+g;me2=me.copy();o=__import__('bpy').data.objects.new('d_'+k,me2);__import__('bpy').context.scene.collection.objects.link(o);rk.OBJ['d_'+k]=o;rk.setv('d_'+k,V);parts['d_'+k]=(V,None)
    return parts
