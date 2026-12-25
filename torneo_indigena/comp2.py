"""Composicion de duelo, cristal, America, cuadro y titulos; une todo por fotograma"""
from comp import *
import rotulos as Q, america as A, especial_np as X
hexl=lambda h:(np.array([int(h[i:i+2],16)/255 for i in (1,3,5)],F)**2.2)
CARP=os.environ.get('CARP','/tmp/w/fr/')
def fnm(i): return f'{CARP}{i:05d}'
class Todo(Comp):
    def __init__(s): super().__init__(); s.geoA=None; s.shard=None
    def carga(s,fn):
        f=OpenEXR.File(fn+'.exr'); im=f.parts[0].channels['ViewLayer.Combined'].pixels.astype(F); Z=f.parts[1].channels['ViewLayer.Depth.Z'].pixels.astype(F); me=dict(np.load(fn+'.npz')); al=im[...,3]; rgb=im[...,:3]/np.maximum(al,1e-3)[...,None]*(al>.02)[...,None]; Z=np.where(al<.02,1e9,Z); M=me['cam']; s.C=M[:3,3]; s.R=M[:3,:3]; s.tf=tan(radians(float(me['fov']))/2); s.Z=Z; R=s.R.astype(F); rx,ry=s.rx*F(s.tf),s.ry*F(s.tf); d=[(R[i,0]*rx+R[i,1]*ry-R[i,2]) for i in range(3)]; return rgb,al,Z,d,me
    def duelo(s,fn,t,fr):
        rgb,al,Z,(dx,dy,dz),me=s.carga(fn); ln=np.sqrt(dx*dx+dy*dy+dz*dz); ux,uy,uz=dx/ln,dy/ln,dz/ln; s.cuerpo=((Z<8)&(F(s.C[2])+dz*np.minimum(Z,50)>.12)).astype(F)
        fl=1+.10*sin(t*11)+.06*sin(t*19.3); a=np.degrees(np.arctan2(ux,uy)); e=np.degrees(np.arcsin(uz)); s.nzs=getattr(s,'nzs',None) if getattr(s,'nzs',None) is not None else cv2.GaussianBlur(s.nz3,(0,0),14,borderType=cv2.BORDER_REFLECT); n=cv2.remap(s.nzs,((a*6+t*14+300)%1024).astype(F),((e*7-t*5+400)%1024).astype(F),1,borderMode=3); n2=cv2.remap(s.nzs,((a*8-t*20+500)%1024).astype(F),((e*9+t*9+200)%1024).astype(F),1,borderMode=3)
        g1=np.exp(-((a-3)/15)**2-((e-1)/11)**2)[...,None]*V(1.0,.36,.08)*fl; g2=np.exp(-((a+20)/24)**2-((e-9)/20)**2)[...,None]*V(.06,.13,.32); bk=(g1*(.2+1.1*n[...,None]**1.5)+g2*(.1+.9*n2[...,None]**1.6))*.46+V(.004,.006,.012); m=al[...,None]; out=rgb*m+bk*(1-m)
        Zc=np.minimum(Z,400); f=(1-np.exp(-np.maximum(Zc*ln-3.6,0)*.045))[...,None]*(Zc<399)[...,None]; out=out*(1-f)+bk*f*.8; low=np.exp(-np.maximum(F(s.C[2])+dz*np.minimum(Zc,9),0)/.30)[...,None]*np.clip(Zc*ln-1.8,0,1)[...,None]*(.25+.75*n[...,None]); out=out*(1-low*.55)+(g1+g2*.8+.006)*low*.50
        b=cv2.resize(out,(270,480),interpolation=3); h=cv2.GaussianBlur(np.clip(b-.35,0,2),(0,0),14); out=out+cv2.resize(h,(W_,H_))*.6
        for i,(p,q,r,u,v) in enumerate(s.pol[:110]):
            x=((p+.06*t*(.4+r)+.015*sin(t*2+i))%1)*W_; y=((q-.10*t*(.5+u))%1)*H_; k=1.5+3.5*v**4; c=(.35+.65*sin(t*5+i)**2)*fl; x0,y0,x1,y1=int(x-4*k),int(y-4*k),int(x+4*k)+1,int(y+4*k)+1
            if x0<0 or y0<0 or x1>=W_ or y1>=H_: continue
            yy,xx=np.ogrid[y0:y1,x0:x1]; out[y0:y1,x0:x1]+=np.exp(-((xx-x)**2+(yy-y)**2)/(k*k))[...,None].astype(F)*V(1.6,.62,.14)*c*(1-.5*s.cuerpo[y0:y1,x0:x1,None])
        out*=F(sm(t,-.25,.5)); return s.final(out,1.05,1.08,fr)
    def america(s,fn,t,fr):
        if s.geoA is None:
            c=cv2.imread('/home/user/w/bm/BlueMarble_ShadedRelief_Bathymetry.jpg')[...,::-1].astype(F)/255; c=c**2.2; L=cv2.imread(ESC+'mar.png',0).astype(F)/255; H=np.load(ESC+'alt.npy').astype(F); c=np.where(L[...,None]>.5,c*2.1+.012,c*V(.9,1.35,1.55)+V(.001,.006,.014)); gy,gx=np.gradient(cv2.GaussianBlur(H,(0,0),1.)); yy,xx=np.mgrid[:4096,:4096].astype(F); la=37-(yy+.5)/4096*95; lo=-125+(xx+.5)/4096*95; Zm={}
            for k,(t0,pts,co) in A.ZON.items():
                m=np.zeros((1024,1024),F); la4,lo4=la[::4,::4],lo[::4,::4]
                for (a,b,r) in pts: m+=np.exp(-(((lo4-b)*cos(radians(a)))**2+(la4-a)**2)/(r*r)*1.1)
                m=cv2.resize(sm(m+.55*(s.nz2-.5)+.45*(s.nz-.5),.30,.78).astype(F),(4096,4096)); m*=.12+.88*L; e=np.clip(cv2.GaussianBlur(m*L,(0,0),14)*(1-L)*1.5,0,1); Zm[k]=(m+e*.5).astype(np.float16)
            s.geoA=(c.astype(F),L,H,gx.astype(F),gy.astype(F),Zm)
        c,L,H,gx,gy,Zm=s.geoA; rgb,al,Z,(dx,dy,dz),me=s.carga(fn); C=s.C.astype(F); ln2=dx*dx+dy*dy+dz*dz; ln=np.sqrt(ln2); hit=al>.5; Zc=np.where(hit,Z,0); b=(dx*C[0]+dy*C[1]+dz*C[2]); cc=float(C@C)-100.**2; D=b*b-ln2*cc; sp=(D>0); tz=np.where(sp,(-b-np.sqrt(np.maximum(D,0)))/ln2,0); Zc=np.where(hit,Zc,tz); on=hit|sp; Px,Py,Pz=C[0]+dx*Zc,C[1]+dy*Zc,C[2]+dz*Zc; r=np.sqrt(Px*Px+Py*Py+Pz*Pz)+1e-6; nx,ny,nz=Px/r,Py/r,Pz/r; la=np.degrees(np.arcsin(np.clip(nz,-1,1))); lo=np.degrees(np.arctan2(nx,-ny))-77; u=((lo+125)/95*4096-.5).astype(F); v=((37-la)/95*4096-.5).astype(F); rm=lambda a,bv=0.:cv2.remap(a,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=bv)
        co=cv2.remap(c,u,v,cv2.INTER_AREA if 0 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(.006,.022,.06)); ed=np.clip(np.minimum(np.minimum(lo+125,-30-lo),np.minimum(37-la,la+58))/3.,0,1)[...,None]; co=co*ed+V(.006,.022,.06)*(1-ed); lv=rm(L)
        # amanecer: el sol sube por el este
        k=sm(t,7.8,13.); sl=radians(-77+80-16*k); sun=np.array([cos(radians(8))*sin(sl+radians(77)),-cos(radians(8))*cos(sl+radians(77)),sin(radians(8))],F); ge,gn=rm(gx),rm(gy); E=(np.cos(np.radians(lo+77)),np.sin(np.radians(lo+77))); nl=nx*sun[0]+ny*sun[1]+nz*sun[2]; ex=sun[0]*E[0]+sun[1]*E[1]; rel=1-ex*ge*5.5+gn*1.2; day=sm(nl,-.14,.42); wa=np.exp(-((nl-.10)/.17)**2)[...,None]; lit=(np.clip(nl*1.1+.10,0,1)*np.clip(rel,.25,2.3))[...,None]*(V(1.35,1.24,1.08)*(1-wa)+V(1.75,.86,.42)*wa)+V(.045,.065,.12); out=co*lit*1.15
        ux,uy,uz=dx/ln,dy/ln,dz/ln; hx,hy,hz=sun[0]-ux,sun[1]-uy,sun[2]-uz; hl=np.sqrt(hx*hx+hy*hy+hz*hz); sg=np.clip((hx*nx+hy*ny+hz*nz)/hl,0,1)**90*(1-lv); out=out+(sg*day)[...,None]*V(1.,.62,.32)*.55
        # nubes
        cu=((lo*13+t*2.2)%1024).astype(F); cv_=((la*13)%1024).astype(F); q=cv2.remap(s.nz,cu,cv_,1,borderMode=3)*.55+cv2.remap(s.nz2,((lo*31-t*3)%1024).astype(F),((la*31)%1024).astype(F),1,borderMode=3)*.45; cov=np.clip((q-.57)*3.4,0,1)*(.20+.75*np.clip(1-lv,0,1)*np.clip((np.abs(la+10)-6)/24,.15,1)); cov=np.maximum(cov,np.clip((la-27)/8+q*.9-.45,0,.94)); alt=float(np.linalg.norm(C)-100); cov*=np.clip(alt/16,.25,1); ap=[t-z[0] for z in A.ZON.values()]; cov*=1-.45*sm(t,10.4,12.); out=out*(1-cov[...,None])+(np.clip(nl*1.2+.12,0,1)[...,None]*(V(1.,.98,.96)*(1-wa)+V(1.3,.74,.50)*wa)*.80+V(.03,.04,.07))*cov[...,None]
        # zonas encendidas
        for i,(n,(t0,pts,cz)) in enumerate(A.ZON.items()):
            d=t-t0
            if d<=0: continue
            m=rm(Zm[n].astype(F)); fl=exp(-d*3.2)*1.7; w=(.62+.10*sin(t*3+i)+fl)*(1-sm(t,16.6,17.4)*.75); cl=hexl(cz); out=out*(1-m[...,None]*.45*min(1,d*4))+m[...,None]*cl*w*min(1,d*6)*(.55+.45*np.clip(rel,.3,1.6))[...,None]
            a0,b0,_=pts[0]; p0=A.P(np.mean([p[0] for p in pts]),np.mean([p[1] for p in pts]),100.6); gr=(np.arccos(np.clip((nx*p0[0]+ny*p0[1]+nz*p0[2])/100.6,-1,1))*57.3); rr=d*15; out+=(np.exp(-((gr-rr)/1.1)**2)*max(0,1-d/1.0)*.8)[...,None]*cl
        out=np.where(on[...,None],out,0)
        # atmosfera y estrellas
        cp=np.sqrt(np.maximum(float(C@C)-(b/ln)**2,0)); hh=cp-100; out+= (np.where(on,np.clip(1-np.maximum(-(nx*ux+ny*uy+nz*uz),0),0,1)**3.2*.85,np.exp(-np.maximum(hh,0)/2.6)*.85))[...,None]*(V(.16,.38,.95)*day[...,None]+V(1.1,.42,.16)*wa*.8) if on.any() else 0
        sx,sy,sz=s.pj(s.C+sun*3000)
        if alt<60:
            q0=float(np.clip((60-alt)/40,0,1)); hz_=(q0*np.where(on,.62*(1-np.exp(-Zc*ln/42)),.95*np.exp(-np.maximum(hh,0)/7.5)))[...,None]; az_=np.clip(ux*sun[0]+uy*sun[1]+uz*sun[2],0,1)[...,None]; hc=V(.60,.70,.86)*.75 if t>14 else V(.92,.50,.34)*(.55+.75*az_**2)+V(.10,.14,.26)*(1-az_); out=out*(1-hz_)+hc*hz_+q0*(~on)[...,None]*V(.020,.045,.12)*1.4
        st=(s.gr[1]>.0305)&~on; out[st]+=.6; b_=cv2.resize(out,(270,480),interpolation=3); out+=cv2.resize(cv2.GaussianBlur(np.clip(b_-.62,0,2),(0,0),9),(W_,H_))*.55
        # nubes que la camara atraviesa al bajar
        kn=float(sm(t,17.35,18.0)); out=s.nubes(out,kn,t); return s.final(out,1.12,1.16,fr)
    def nubes(s,out,k,t,c=(.92,.93,.96)):
        """capa de nube que cubre la imagen (k 0..1)"""
        if k<=.001: return out
        z=1+1.6*((t*1.1)%1); q=cv2.remap(s.nz,(((s.px-540)/z*.42+300)%1024).astype(F),(((s.py-960)/z*.42+400)%1024).astype(F),1,borderMode=3)*.7+cv2.remap(s.nz2,(((s.px-540)/z*.7+200)%1024).astype(F),(((s.py-960)/z*.7)%1024).astype(F),1,borderMode=3)*.3; m=np.clip((q-1+k*1.65)*2.2,0,1)[...,None]; return out*(1-m)+V(*c)*(.62+.42*q[...,None])*m
    # ---- cristal
    def cristal(s,out,base,d):
        """pedazos de la imagen anterior que salen volando (d segundos desde la rotura)"""
        if s.shard is None:
            rg=np.random.RandomState(5); c=np.array([560.,900.]); P=[]
            for r,n in ((60,7),(170,11),(330,15),(560,19),(860,22),(1200,22)):
                a=np.arange(n)/n*2*pi+rg.uniform(0,1); P+=[c+np.array([cos(x),sin(x)])*r*rg.uniform(.82,1.18) for x in a]
            P=np.array(P); sub=cv2.Subdiv2D((-2600,-2600,6400,7200)); [sub.insert((float(x),float(y))) for x,y in P]; fc,ce=sub.getVoronoiFacetList([]); cj=np.array([[-30,-30],[1110,-30],[1110,1950],[-30,1950]],F); s.shard=[]; s.cc=c
            for f,q in zip(fc,ce):
                g=rg.normal(size=6); ar,p=cv2.intersectConvexConvex(f.astype(F),cj)
                if ar>50 and p is not None: p=p.reshape(-1,2); s.shard.append((p,p.mean(0),g))   # nunca trozos mayores que la pantalla
        L=[]
        for f,q,g in s.shard:
            r=np.hypot(*(q-s.cc)); t0=r/5200.; e=d-t0; L.append((e,f,q,g,r))
        for e,f,q,g,r in sorted(L,key=lambda x:x[0]):
            e=max(e,0); u=(q-s.cc)/(r+30); w=q+u*e*(520+260*abs(g[0]))*(1+e*2)+np.array([0,900*e*e]); sc=1+e*(1.3+.9*g[1]*.4); a=g[2]*e*2.2; t1=cos(g[3]*e*4.4); ca,sa=cos(a),sin(a); B=np.array([[ca,-sa],[sa,ca]])@np.diag([sc*(t1 if abs(t1)>.06 else .06),sc]); M=np.zeros((2,3)); M[:,:2]=B; M[:,2]=w-B@q; al=float(np.clip(1.25-e*1.35,0,1))
            if al<=0: continue
            p=(f@B.T+M[:,2]); x0,y0=np.floor(p.min(0)).astype(int)-2; x1,y1=np.ceil(p.max(0)).astype(int)+2; x0,y0,x1,y1=max(x0,0),max(y0,0),min(x1,W_),min(y1,H_)
            if x1-x0<2 or y1-y0<2: continue
            M2=M.copy(); M2[:,2]-=[x0,y0]; im=cv2.warpAffine(base,M2,(x1-x0,y1-y0),flags=1,borderMode=cv2.BORDER_REFLECT); m=np.zeros((y1-y0,x1-x0),np.uint8); pi_=np.round((p-[x0,y0])*16).astype(np.int32); cv2.fillPoly(m,[pi_],255,cv2.LINE_AA,4); ed=np.zeros_like(m); cv2.polylines(ed,[pi_],True,255,2 if e<.02 else 3,cv2.LINE_AA,4); m=(m/255.*al).astype(F)[...,None]; ed=(ed/255.*al).astype(F)[...,None]; lu=.10+.35*max(0,sin(g[4]*3+e*9))*min(e*6,1); out[y0:y1,x0:x1]=out[y0:y1,x0:x1]*(1-m)+np.clip(im*(1+lu*.6)+lu*.16,0,1)*m; out[y0:y1,x0:x1]=np.clip(out[y0:y1,x0:x1]+ed*V(.75,.88,1.)*(.55 if d>.03 else .85),0,1)
        return out
    # ---- cuadro del torneo
    def cuadro(s,t,fr):
        if not hasattr(s,'fondo'): 
            b=s.frame(fnm(int(round(G.T_CUADRO*24))-1),G.T_CUADRO-.05,0); b=cv2.GaussianBlur(cv2.resize(b,(540,960)),(0,0),11); s.fondo=cv2.resize(b,(W_,H_))*V(.40,.32,.30)*.8
        d=t-G.T_CUADRO; z=1.12+.05*d; im=cv2.warpAffine(s.fondo,np.array([[z,0,540*(1-z)],[0,z,960*(1-z)-14*d]],F),(W_,H_),borderMode=cv2.BORDER_REFLECT); im=X.cuadro(im,t); 
        for i,(p,q,r,u,v) in enumerate(s.pol[:60]):
            x=p*W_; y=((q-.05*t*(.5+u))%1)*H_; k=1.2+2.6*v**4; x0,y0,x1,y1=int(x-4*k),int(y-4*k),int(x+4*k)+1,int(y+4*k)+1
            if x0<0 or y0<0 or x1>=W_ or y1>=H_: continue
            yy,xx=np.ogrid[y0:y1,x0:x1]; im[y0:y1,x0:x1]+=np.exp(-((xx-x)**2+(yy-y)**2)/(k*k))[...,None].astype(F)*V(1.,.75,.35)*.5*sin(t*3+i)**2
        return np.clip(im+s.gr[fr%4][...,None]*.6,0,1)
    # ---- fotograma completo
    def total(s,i,rot=True):
        t=i/24; n,a,b=G.esc(t); fn=fnm(i)
        if n=='duelo': im=s.duelo(fn,t,i)
        elif n=='america':
            im=s.america(fn,t,i); d=t-G.T_ROTO
            if d<1.15:
                if not hasattr(s,'bas'): j=int(ceil(G.T_ROTO*24))-1; s.bas=np.clip(s.duelo(fnm(j),j/24,j)*1.05,0,1)
                im=s.cristal(im,s.bas,d); im=np.clip(im+max(0,.55-d*5),0,1)
        elif n=='cuadro': im=s.cuadro(t,i)
        elif n=='final' and t>=G.T_LOGO+.55: im=np.zeros((H_,W_,3),F)
        else:
            im=s.frame(fn,t,i)
        # nube rapida entre tierras
        k=0.
        if n in G.T0: k=max(float(sm(a+.24-t,0,.30))*1. if n=='taino' else float(sm(a+.17-t,0,.20)),float(sm(t,b-.12,b+.04))*(n!='muisca' or 1))
        if n=='fila': k=float(sm(a+.24-t,0,.28))
        if n=='final': k=0
        if k>0: im=np.clip(s.nubes(im,k,t),0,1)
        if n=='cuadro' or n=='fila' and t>b-.12: 
            w=max(0,1-abs(t-G.T_CUADRO)/.12); im=np.clip(im+w*.5*V(1.,.85,.55),0,1)
        if n=='final' and t<a+.2: im=np.clip(im+(1-(t-a)/.2)*.6*V(1.,.88,.62),0,1)
        if rot: X.textos(s,im,t,n,a,b)
        return np.clip(im,0,1)
