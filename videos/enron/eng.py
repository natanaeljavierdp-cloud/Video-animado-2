import bpy,os,time,math,numpy as np,cv2,numba as nb
import OpenImageIO as oiio
from mathutils import Matrix,Vector
ROOT='/tmp/claude-0/s/393736306516/scratchpad/'
SH="/dev/shm/r%d/"%os.getpid(); os.makedirs(SH,exist_ok=True)
import atexit,shutil; atexit.register(lambda:shutil.rmtree(SH,ignore_errors=True))
W,H=1080,1920; SS=1.5
RW,RH=int(W*SS),int(H*SS)
F=np.float32
# ---------- escena / materiales ----------
MATS=[]  # tabla: cls,gloss,F0,emis, p1,p2,p3
MI={}
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear(); MI.clear(); MATS.append([0]*8)
    s=bpy.context.scene; r=s.render; r.engine='BLENDER_WORKBENCH'
    r.image_settings.media_type='MULTI_LAYER_IMAGE'; r.image_settings.file_format='OPEN_EXR_MULTILAYER'
    r.image_settings.color_depth='32'; r.image_settings.exr_codec='NONE'; r.film_transparent=True
    r.resolution_percentage=100
    s.view_settings.view_transform='Raw'
    s.view_layers[0].use_pass_z=True
    s.display.render_aa='OFF'
    sh=s.display.shading; sh.show_cavity=False; sh.show_shadows=False; sh.show_object_outline=False; sh.show_specular_highlight=False; sh.show_backface_culling=False
    c=bpy.data.cameras.new('cam'); o=bpy.data.objects.new('cam',c); s.collection.objects.link(o); s.camera=o
    c.sensor_fit='VERTICAL'; c.sensor_height=36; c.clip_start=.02; c.clip_end=4000
    c=bpy.data.cameras.new('sun'); o=bpy.data.objects.new('sun',c); s.collection.objects.link(o); c.type='ORTHO'
    mk_matcap()
_mc=None
def mk_matcap():
    global _mc
    p=ROOT+'work/nmc.exr'
    if not os.path.exists(p):
        n=1024; a=np.ones((n,n,3),F); v=(np.arange(n)+.5)/n
        a[...,0]=v[None,:]; a[...,1]=v[::-1][:,None]
        o=oiio.ImageOutput.create(p); o.open(p,oiio.ImageSpec(n,n,3,'float')); o.write_image(a); o.close()
    _mc=bpy.context.preferences.studio_lights.load(p,'MATCAP').name
def solid(name,rgb):
    im=bpy.data.images.new('c_'+name,4,4,float_buffer=False); c=[max(0,min(1,x)) for x in rgb]
    im.pixels[:]=[*c,1]*16; im.pack(); return im
def teximg(n):
    import glob
    p=n if os.path.exists(n) else glob.glob(ROOT+f'tex/{n}/*_Color.jpg')[0]
    return bpy.data.images.load(p,check_existing=True)
def mat(name,tex=None,rgb=None,cls=0,gloss=.2,f0=.04,emis=0.,p=(0,0,0),tint=None,):
    """cls 0 dielectrico,1 metal,2 fachada de vidrio,3 emisivo"""
    if name in MI: return MI[name]
    m=bpy.data.materials.new(name); nt=m.node_tree
    if nt is None: m.use_nodes=True; nt=m.node_tree
    if tex is None: im=solid(name,rgb)
    else:
        im=teximg(tex)
        if tint is not None:
            a=cv2.imread(bpy.path.abspath(im.filepath))[...,::-1].astype(F)/255
            if len(tint)>3: g=a.mean(2,keepdims=True); a=a*(1-tint[3])+g*tint[3]
            a=np.clip(a*np.array(tint[:3]),0,1); p2=SH+name+'.png'; cv2.imwrite(p2,(a[...,::-1]*255).astype(np.uint8)); im=bpy.data.images.load(p2); im.pack()
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=im; nt.nodes.active=t
    i=len(MATS); MATS.append([cls,gloss,f0,emis,*p,0]); assert i<250
    m.diffuse_color=(1,1,i/256,1); MI[name]=m; m['i']=i; return m
def link(o,parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent=parent
    return o
def look(o,loc,tgt,roll=0):
    loc=Vector(loc); q=(Vector(tgt)-loc).to_track_quat('-Z','Y'); o.matrix_world=Matrix.Translation(loc)@q.to_matrix().to_4x4()@Matrix.Rotation(roll,4,'Z')
# ---------- render ----------
def _read(p):
    f=oiio.ImageInput.open(p); a=f.read_image('float'); d=None
    if f.seek_subimage(1,0): d=f.read_image('float')[...,0]
    f.close(); return a,(0,1,2,3),d
def rpass(kind,w,h):
    s=bpy.context.scene; r=s.render; sh=s.display.shading
    r.resolution_x,r.resolution_y=w,h
    if kind=='alb': sh.light='FLAT'; sh.color_type='TEXTURE'
    else: sh.light='MATCAP'; sh.studio_light=_mc; sh.color_type='MATERIAL'
    p=SH+kind+'.exr'; r.filepath=p; bpy.ops.render.render(write_still=True); return _read(p)
def gbuf(cam,w=RW,h=RH):
    s=bpy.context.scene; s.camera=cam
    a,c,iz=rpass('alb',w,h); alb=np.ascontiguousarray(a); z=np.ascontiguousarray(iz)
    b,c,_=rpass('nrm',w,h); nr=np.ascontiguousarray(b[...,:3])
    return alb,z,nr
def shadow(sun,center,rad,res=2048):
    """mapa de profundidad desde la luz"""
    s=bpy.context.scene; o=bpy.data.objects['sun']; d=Vector(sun).normalized(); c=Vector(center)
    o.data.ortho_scale=2*rad; o.data.clip_start=.01; o.data.clip_end=8*rad; look(o,c+d*4*rad,c); s.camera=o
    bpy.context.view_layer.update()
    a,ch,iz=rpass('alb',res,res); M=np.array(o.matrix_world.inverted(),F)
    z=np.ascontiguousarray(iz); return z,M,F(rad)
# ---------- cielo ----------
class Env:
    def __init__(s,n,sun=None,k=1.,ground=None,sat=1.):
        import glob
        p=glob.glob(ROOT+f'tex/{n}/*.exr')[0]; f=oiio.ImageInput.open(p); a=f.read_image('float')[...,:3]; f.close(); a=np.nan_to_num(a)*k
        if sat!=1: g=a.mean(2,keepdims=True); a=np.maximum(0,g+(a-g)*sat)
        h,w=a.shape[:2]; lum=cv2.GaussianBlur(a.mean(2),(0,0),w/300); y,x=np.unravel_index(lum[:h//2+h//20].argmax(),lum[:h//2+h//20].shape)
        az=(x/w)*2*math.pi; el=math.pi/2-(y/h)*math.pi; s.el=el
        s.rot=0. if sun is None else (az-math.atan2(sun[1],sun[0]))
        s.sundir=np.array([math.cos(el)*math.cos(az-s.rot),math.cos(el)*math.sin(az-s.rot),math.sin(el)],F)
        a=np.minimum(a,60)
        if ground is not None:
            yy=(np.arange(h)/h)[:,None,None]; t=np.clip((yy-.497)/.012,0,1); a=a*(1-t)+np.array(ground,F)*t
        s.l0=np.ascontiguousarray(a.astype(F))
        sm=cv2.resize(np.minimum(a,12),(512,256),interpolation=cv2.INTER_AREA)
        def bl(m,sg): 
            q=int(sg*4); m=np.concatenate([m[:,-q:],m,m[:,:q]],1); m=cv2.copyMakeBorder(m,q,q,0,0,cv2.BORDER_REPLICATE); return np.ascontiguousarray(cv2.GaussianBlur(m,(0,0),sg)[q:-q,q:-q])
        s.l1=bl(sm,2.5); s.l2=bl(sm,12)
        # irradiancia por convolucion de coseno
        t=cv2.resize(np.minimum(a,6),(64,32),interpolation=cv2.INTER_AREA); th=(np.arange(32)+.5)/32*math.pi; ph=(np.arange(64)+.5)/64*2*math.pi
        D=np.stack([np.sin(th)[:,None]*np.cos(ph),np.sin(th)[:,None]*np.sin(ph),np.repeat(np.cos(th)[:,None],64,1)],-1).reshape(-1,3); wg=np.repeat(np.sin(th),64)
        C=np.maximum(0,D@D.T)*wg; C/=C.sum(1,keepdims=True); s.ir=(C@t.reshape(-1,3)).reshape(32,64,3).astype(F)
@nb.njit(fastmath=True,inline='always')
def envs(m,rot,x,y,z):
    h,w=m.shape[0],m.shape[1]
    u=((math.atan2(y,x)+rot)/(2*math.pi))%1.0*w-.5; v=math.acos(min(1.,max(-1.,z)))/math.pi*h-.5
    x0=int(math.floor(u)); y0=int(math.floor(v)); fx=u-x0; fy=v-y0; x1=(x0+1)%w; x0=x0%w; y1=min(h-1,max(0,y0+1)); y0=min(h-1,max(0,y0))
    a=(1-fx)*(1-fy);b=fx*(1-fy);c=(1-fx)*fy;d=fx*fy
    return (m[y0,x0,0]*a+m[y0,x1,0]*b+m[y1,x0,0]*c+m[y1,x1,0]*d, m[y0,x0,1]*a+m[y0,x1,1]*b+m[y1,x0,1]*c+m[y1,x1,1]*d, m[y0,x0,2]*a+m[y0,x1,2]*b+m[y1,x0,2]*c+m[y1,x1,2]*d)
@nb.njit(fastmath=True,inline='always')
def h3(a,b,c):
    s=math.sin(a*12.9898+b*78.233+c*37.719)*43758.5453; return s-math.floor(s)
@nb.njit(fastmath=True,inline='always')
def shad(sz,M,rad,px,py,pz,bias,ox,oy):
    x=M[0,0]*px+M[0,1]*py+M[0,2]*pz+M[0,3]; y=M[1,0]*px+M[1,1]*py+M[1,2]*pz+M[1,3]; z=-(M[2,0]*px+M[2,1]*py+M[2,2]*pz+M[2,3])
    n=sz.shape[0]; i=int((x/rad*.5+.5)*n+ox); j=int((.5-y/rad*.5)*n+oy)
    if i<0 or j<0 or i>=n or j>=n: return 1.
    return 1. if z<sz[j,i]+bias else 0.
@nb.njit(parallel=True,fastmath=True,cache=True)
def ssao(z,rays,ao,rad,fy,sc):
    h,w=ao.shape; K=12
    for j in nb.prange(h):
        for i in range(w):
            d=z[j*sc,i*sc]
            if d>3000: ao[j,i]=1; continue
            r=rad*fy/d/sc
            r=min(r,120.); o=0.; 
            if r<1.: ao[j,i]=1; continue
            ph=h3(i%4,j%4,1.)*6.283
            for k in range(K):
                a=ph+k*2.39996; q=r*math.sqrt((k+.6)/K); dx=int(q*math.cos(a)); dy=int(q*math.sin(a))
                x1=i+dx;y1=j+dy;x2=i-dx;y2=j-dy
                if x1<0 or x1>=w or x2<0 or x2>=w or y1<0 or y1>=h or y2<0 or y2>=h: continue
                # curvatura: compara 1/z (lineal en pantalla para planos)
                m=.5*(1/z[y1*sc,x1*sc]+1/z[y2*sc,x2*sc])
                g=(d-1/m)/rad
                if g>0.008: o+=min(1.,g*4)*max(0.,1-max(0.,g-1.)*.7)
            ao[j,i]=1-min(1.,o/K*1.25)
@nb.njit(parallel=True,fastmath=True,cache=True)
def shade(alb,z,nr,ao,out,T,cam,R,fx,fy,l0,l1,l2,ir,rot,sun,sunc,sz,SM,srad,sbias,ambk,L,fog,fogc,wp,bgk,ssr):
    # wp: parametros de ventanas: [k_encendidas, piso_corte, altura_piso, ancho, glitch, tiempo, brillo, reflejo]
    h,w=z.shape
    for j in nb.prange(h):
        for i in range(w):
            vx=(i+.5-w*.5)/fx; vy=-(j+.5-h*.5)/fy; ln=1/math.sqrt(vx*vx+vy*vy+1); 
            dx=(R[0,0]*vx+R[0,1]*vy-R[0,2])*ln; dy=(R[1,0]*vx+R[1,1]*vy-R[1,2])*ln; dz=(R[2,0]*vx+R[2,1]*vy-R[2,2])*ln
            d=z[j,i]; a=alb[j,i,3]
            if a<.5 or d>3900:
                r,g,b=envs(l0,rot,dx,dy,dz); hk=fog[3]*math.exp(-abs(dz)*11.)+(fog[3] if dz<0 else 0.)*(1-math.exp(-abs(dz)*11.)); out[j,i,0]=r*bgk*(1-hk)+hk*fogc[0];out[j,i,1]=g*bgk*(1-hk)+hk*fogc[1];out[j,i,2]=b*bgk*(1-hk)+hk*fogc[2]; continue
            t=d/ln; px=cam[0]+dx*t;py=cam[1]+dy*t;pz=cam[2]+dz*t
            mi=int(nr[j,i,2]*256+.5); cls=int(T[mi,0]); gl=T[mi,1]; f0=T[mi,2]; em=T[mi,3]
            # normal desde matcap
            u=(nr[j,i,0]-.5)/.496; v=(nr[j,i,1]-.5)/.496; q=u*u+v*v; 
            if q>1: q=1/math.sqrt(q);u*=q;v*=q;q=1.
            Ix=-vx*ln;Iy=-vy*ln;Iz=ln; aa=1/(1+Iz); bb=-Ix*Iy*aa; wq=math.sqrt(1-q)
            nx=u*(1-Ix*Ix*aa)+v*bb+wq*Ix; ny=u*bb+v*(1-Iy*Iy*aa)+wq*Iy; nz=-u*Ix-v*Iy+wq*Iz
            NX=R[0,0]*nx+R[0,1]*ny+R[0,2]*nz; NY=R[1,0]*nx+R[1,1]*ny+R[1,2]*nz; NZ=R[2,0]*nx+R[2,1]*ny+R[2,2]*nz
            A=ao[j,i]; ar=alb[j,i,0];ag=alb[j,i,1];ab=alb[j,i,2]
            if cls==3:
                out[j,i,0]=ar*em;out[j,i,1]=ag*em;out[j,i,2]=ab*em
            else:
                ndl=NX*sun[0]+NY*sun[1]+NZ*sun[2]; s=0.
                if ndl>0:
                    ph=h3(i%7,j%7,3.)*6.283; e=.015*srad*0+sbias
                    for k in range(8):
                        aq=ph+k*2.39996; rr=2.6*math.sqrt((k+.5)/8); s+=shad(sz,SM,srad,px+NX*e,py+NY*e,pz+NZ*e,sbias,rr*math.cos(aq),rr*math.sin(aq))
                    s=s/8*ndl
                er,eg,eb=envs(ir,rot,NX,NY,NZ); k=ambk*A
                lr=sunc[0]*s+er*k; lg=sunc[1]*s+eg*k; lb=sunc[2]*s+eb*k
                sr=0.;sg=0.;sb=0.
                rdn=dx*NX+dy*NY+dz*NZ
                rx=dx-2*rdn*NX; ry=dy-2*rdn*NY; rz=dz-2*rdn*NZ
                pw=2.+gl*gl*400
                for q2 in range(L.shape[0]):
                    ax=L[q2,0]-px;ay=L[q2,1]-py;az=L[q2,2]-pz; r2=ax*ax+ay*ay+az*az; iv=1/math.sqrt(r2+1e-6); att=1/(r2+L[q2,6]*L[q2,6])
                    nl=(ax*NX+ay*NY+az*NZ)*iv; nl=max(0.,nl*.85+.15)*att*(.4+.6*A)
                    lr+=L[q2,3]*nl;lg+=L[q2,4]*nl;lb+=L[q2,5]*nl
                    sp=max(0.,(ax*rx+ay*ry+az*rz)*iv)**pw*att*gl*(pw*(.04 if cls==1 else .006))
                    sr+=L[q2,3]*sp;sg+=L[q2,4]*sp;sb+=L[q2,5]*sp
                if cls==2:
                    fl=math.floor(pz/wp[2]+.02); th=math.atan2(NY,NX); tx=-math.sin(th);ty=math.cos(th); un=math.floor((px*tx+py*ty)/wp[3])
                    h1=h3(fl,un,math.floor(th*3)); h2=h3(un,fl,math.floor(th*3)+7.); jx=(h1-.5)*.022; jy=(h2-.5)*.022
                    N1=NX+tx*jx; N2=NY+ty*jx; N3=NZ+jy; q=1/math.sqrt(N1*N1+N2*N2+N3*N3); N1*=q;N2*=q;N3*=q
                    dn=dx*N1+dy*N2+dz*N3; rx=dx-2*dn*N1;ry=dy-2*dn*N2;rz=dz-2*dn*N3
                    fr=f0+(1-f0)*(1-min(1.,abs(dn)))**4
                    r,g,b=envs(l0,rot,rx,ry,rz); r=min(r,14.);g=min(g,14.);b=min(b,14.)
                    if rz<.02: 
                        # reflejo de la ciudad
                        c=h3(math.floor(math.atan2(ry,rx)*28),2.,1.); qh=.02+c*.22-.2
                        kk=.35+.35*c
                        if rz<qh*.5+.02: r*=kk;g*=kk;b*=kk
                    cl=.8+.35*h2
                    R_=ar*lr*.55*cl+r*fr*wp[7]*(.92+.16*h1); G_=ag*lg*.55*cl+g*fr*wp[7]*(.92+.16*h1); B_=ab*lb*.55*cl+b*fr*wp[7]*(.92+.16*h1)
                    if h1<wp[0] and fl<wp[1]:
                        q=wp[6]*(.35+.65*h2); fv=pz/wp[2]-fl; q*=.55+.45*fv
                        R_+=q;G_+=q*.74;B_+=q*.42
                    if wp[4]>0:
                        gy=math.floor(pz/2.2); g1=h3(gy,math.floor(wp[5]*14),5.)
                        ln2=1. if (pz*1.6-math.floor(pz*1.6))<.12 or ((px*tx+py*ty)*.5-math.floor((px*tx+py*ty)*.5))<.05 else 0.
                        m=wp[4]*(1. if g1<.75 else .25); 
                        R_=R_*(1-m)+m*(.01+.10*ln2*1.2);G_=G_*(1-m)+m*(.035+.62*ln2*1.6);B_=B_*(1-m)+m*(.02+.3*ln2*1.4)
                    out[j,i,0]=R_;out[j,i,1]=G_;out[j,i,2]=B_
                else:
                    c=min(1.,abs(rdn)); fr=f0+(1-f0)*(1-c)**5*gl
                    if gl>.8: r,g,b=envs(l1,rot,rx,ry,rz)
                    elif gl>.45:
                        r,g,b=envs(l1,rot,rx,ry,rz); r2_,g2_,b2_=envs(l2,rot,rx,ry,rz); m=(gl-.45)/.35; r=r*m+r2_*(1-m);g=g*m+g2_*(1-m);b=b*m+b2_*(1-m)
                    else: r,g,b=envs(l2,rot,rx,ry,rz)
                    ek=T[mi,4]; ek=1. if ek==0 else ek
                    r=min(r,9.)*ambk*ek;g=min(g,9.)*ambk*ek;b=min(b,9.)*ambk*ek; oc=.35+.65*A
                    # reflejos en pantalla
                    if ssr>0 and gl>.4 and cls!=1:
                        stp=ssr/18; hit=False
                        for k2 in range(1,19):
                            q=stp*(k2-.5*h3(i%5,j%5,k2)); X=px+rx*q-cam[0];Y=py+ry*q-cam[1];Z=pz+rz*q-cam[2]
                            cx=R[0,0]*X+R[1,0]*Y+R[2,0]*Z; cy=R[0,1]*X+R[1,1]*Y+R[2,1]*Z; cz=-(R[0,2]*X+R[1,2]*Y+R[2,2]*Z)
                            if cz<.05: break
                            ii=int(cx/cz*fx+w*.5); jj=int(-cy/cz*fy+h*.5)
                            if ii<0 or jj<0 or ii>=w or jj>=h: break
                            zz=z[jj,ii]
                            if zz<cz-.004*cz and cz-zz<stp*2.2:
                                kz=min(1.,(18-k2)/5); er,eg,eb=envs(ir,rot,-NX,-NY,.3)
                                hh=ambk*1.1
                                mm=int(nr[jj,ii,2]*256+.5); e2=T[mm,3] if T[mm,0]==3 else 0.
                                r=r*(1-kz)+kz*alb[jj,ii,0]*(er*hh+e2+lr*.25);g=g*(1-kz)+kz*alb[jj,ii,1]*(eg*hh+e2+lg*.25);b=b*(1-kz)+kz*alb[jj,ii,2]*(eb*hh+e2+lb*.25); hit=True; break
                    # brillo del sol
                    hs=max(0.,rx*sun[0]+ry*sun[1]+rz*sun[2])**pw*(pw*.03)*gl*(1. if s>.02 else 0.)*min(1.,s*4)
                    sr+=sunc[0]*hs;sg+=sunc[1]*hs;sb+=sunc[2]*hs
                    if cls==1:
                        fc=(1-c)**5*.6; q=(rz+.10)/.16; q=1-.55*math.exp(-q*q); q*=.55+.55*min(1.,max(0.,rz*1.6+.45)); ex=1.15 if T[mi,5]==0 else T[mi,5]; r=q*r**ex;g=q*g**ex;b=q*b**ex
                        out[j,i,0]=(r*oc*1.15+sr*2)*(ar+(1-ar)*fc)+ar*lr*.07;out[j,i,1]=(g*oc*1.15+sg*2)*(ag+(1-ag)*fc)+ag*lg*.07;out[j,i,2]=(b*oc*1.15+sb*2)*(ab+(1-ab)*fc)+ab*lb*.07
                    else:
                        out[j,i,0]=ar*lr*(1-fr*.5)+r*fr*oc+sr*f0*4+ar*em;out[j,i,1]=ag*lg*(1-fr*.5)+g*fr*oc+sg*f0*4+ag*em;out[j,i,2]=ab*lb*(1-fr*.5)+b*fr*oc+sb*f0*4+ab*em
            # niebla
            hh=fog[1]
            fk=1-math.exp(-t*fog[0]*(math.exp(-max(0.,pz)*hh) if hh>0 else 1.)); sd=max(0.,dx*sun[0]+dy*sun[1]+dz*sun[2]); ins=fog[2]*sd**8
            for c3 in range(3): out[j,i,c3]=out[j,i,c3]*(1-fk)+fk*(fogc[c3]+sunc[c3]*ins)
@nb.njit(parallel=True,fastmath=True,cache=True)
def shafts(z,out,cam,R,fx,fy,sun,sz,SM,srad,mx,dens,sc,t0,frame):
    h,w=out.shape; N=28
    for j in nb.prange(h):
        for i in range(w):
            x=i*sc;y=j*sc; vx=(x+.5-z.shape[1]*.5)/fx; vy=-(y+.5-z.shape[0]*.5)/fy; ln=1/math.sqrt(vx*vx+vy*vy+1)
            dx=(R[0,0]*vx+R[0,1]*vy-R[0,2])*ln; dy=(R[1,0]*vx+R[1,1]*vy-R[1,2])*ln; dz=(R[2,0]*vx+R[2,1]*vy-R[2,2])*ln
            t=min(z[y,x]/ln,mx); st=(t-t0)/N
            if st<=0: out[j,i]=0; continue
            o=h3(i%4,j%4,2.); s=0.
            for k in range(N):
                q=t0+(k+o)*st; X=cam[0]+dx*q;Y=cam[1]+dy*q;Z=cam[2]+dz*q
                v=shad(sz,SM,srad,X,Y,Z,0.,0.,0.)
                if v>0: s+=.75+.25*math.sin(X*1.7+Y*1.1+Z*2.3+frame*.03)
            c=dx*sun[0]+dy*sun[1]+dz*sun[2]; ph=.35+.9*max(0.,c)**4
            out[j,i]=s*st*dens*ph
@nb.njit(parallel=True,fastmath=True,cache=True)
def mblur(img,z,out,cam,R,fx,fy,P,amt):
    # P: 3x4 mundo->camara previa
    h,w=z.shape
    for j in nb.prange(h):
        for i in range(w):
            vx=(i+.5-w*.5)/fx; vy=-(j+.5-h*.5)/fy; d=min(z[j,i],900.)
            X=cam[0]+(R[0,0]*vx+R[0,1]*vy-R[0,2])*d;Y=cam[1]+(R[1,0]*vx+R[1,1]*vy-R[1,2])*d;Z=cam[2]+(R[2,0]*vx+R[2,1]*vy-R[2,2])*d
            cx=P[0,0]*X+P[0,1]*Y+P[0,2]*Z+P[0,3];cy=P[1,0]*X+P[1,1]*Y+P[1,2]*Z+P[1,3];cz=-(P[2,0]*X+P[2,1]*Y+P[2,2]*Z+P[2,3])
            if cz<.02: 
                out[j,i]=img[j,i]; continue
            mx=(i-(cx/cz*fx+w*.5-.5))*amt; my=(j-(-cy/cz*fy+h*.5-.5))*amt; l=math.sqrt(mx*mx+my*my)
            if l<1.: out[j,i]=img[j,i]; continue
            if l>90: mx*=90/l;my*=90/l;l=90.
            n=int(min(14,3+l/4)); a=0.;b=0.;c=0.; o=h3(i%4,j%4,9.)
            for k in range(n):
                f=(k+o)/n-.5; x=min(w-1,max(0,int(i+mx*f)));y=min(h-1,max(0,int(j+my*f))); a+=img[y,x,0];b+=img[y,x,1];c+=img[y,x,2]
            out[j,i,0]=a/n;out[j,i,1]=b/n;out[j,i,2]=c/n
@nb.njit(parallel=True,fastmath=True,cache=True)
def dofmix(img,b1,b2,c1,c2,coc,out):
    h,w=coc.shape
    for j in nb.prange(h):
        for i in range(w):
            c=max(coc[j,i],c1[j,i]*0+c2[j,i])
            if c<=.5:
                m=c/.5
                for k in range(3): out[j,i,k]=img[j,i,k]*(1-m)+b1[j,i,k]*m
            else:
                m=min(1.,(c-.5)/.5)
                for k in range(3): out[j,i,k]=b1[j,i,k]*(1-m)+b2[j,i,k]*m
def disk(r):
    n=2*r+1; y,x=np.ogrid[-r:r+1,-r:r+1]; k=(x*x+y*y<=(r+.3)**2).astype(F); return k/k.sum()
def tonemap(x,exp=1.):
    x=np.maximum(0,x*exp); a,b,c,d,e=2.51,.03,2.43,.59,.14
    x=x*.62; y=(x*(a*x+b))/(x*(c*x+d)+e); return np.clip(y,0,1)
_rng=np.random.default_rng(3); GR=[cv2.GaussianBlur(_rng.normal(0,1,(H,W)).astype(F),(0,0),.7)*1.6 for _ in range(6)]
yy,xx=np.mgrid[0:H,0:W].astype(F); VG=1-.42*np.clip((((xx-W/2)/(W*.78))**2+((yy-H/2)/(H*.66))**2),0,1)[...,None]**1.4
class Look:
    """parametros de luz/post de una toma"""
    def __init__(s,**k):
        s.env=None; s.sun=(0.3,-.5,.8); s.sunc=(3,2.8,2.5); s.amb=1.; s.lights=[]; s.fog=(0.,0.,0.); s.fogc=(.6,.7,.8)
        s.sc=(0,0,0); s.srad=50; s.sres=2048; s.sbias=.03; s.sdyn=False; s.shaft=0.; s.shmax=60; s.aor=.5
        s.win=[0,999,3.6,1.5,0,0,1.5,1.]; s.bgk=1.; s.focus=None; s.ap=0.; s.maxc=1.; s.exp=1.; s.ssr=0.; s.bloom=.10; s.dust=0; s.dustr=(4,4,3); s.dustc=(1,.95,.85)
        s.mb=.5; s.sat=1.06; s.tint=(1,1,1); s.shs=(0,0,0); s.t=0; s.fade=1.; s.con=1.; s.fg=None; s.nosh=[]; s.haze=0.; s.lift=0.
        s.__dict__.update(k)
_sm={}
DBG=0
PREV={}
TIM={}
def tick(k,t): TIM[k]=TIM.get(k,0)+time.time()-t; return time.time()
DP=_rng.uniform(-1,1,(900,3)); DS=_rng.uniform(.4,1,(900,)); DV=_rng.uniform(-1,1,(900,3))
def render(lk,frame,key='x'):
    s=bpy.context.scene; cam=bpy.data.objects['cam']; bpy.context.view_layer.update(); t=time.time()
    fg=lk.fg
    if fg: 
        for o in fg: o.hide_render=True
    if lk.sdyn or key not in _sm:
        if not lk.sdyn: _sm.clear()
        for o in lk.nosh: o.hide_render=True
        _sm[key]=shadow(lk.sun,lk.sc,lk.srad,lk.sres)
        for o in lk.nosh: o.hide_render=False
        t=tick('shadow',t)
    sz,SM,sr=_sm[key]
    alb,z,nr=gbuf(cam); t=tick('gbuf',t)
    M=np.array(cam.matrix_world,F); R=np.ascontiguousarray(M[:3,:3]); C=M[:3,3].copy(); fy=F(cam.data.lens/36*RH); fx=fy
    sc=3; ao=np.empty((RH//sc,RW//sc),F); ssao(z,0,ao,F(lk.aor),fy,sc); ao=cv2.bilateralFilter(cv2.blur(ao,(4,4)),5,.3,3); ao=cv2.resize(ao,(RW,RH),interpolation=cv2.INTER_LINEAR)
    out=np.empty((RH,RW,3),F); E=lk.env; sd=np.array(lk.sun,F); sd/=np.linalg.norm(sd)
    L=np.array(lk.lights if len(lk.lights) else [(0,0,-999,0,0,0,1)],F).reshape(-1,7); T=np.array(MATS,F)
    shade(alb,z,nr,ao,out,T,C,R,fx,fy,E.l0,E.l1,E.l2,E.ir,F(E.rot),sd,np.array(lk.sunc,F),sz,SM,sr,F(lk.sbias),F(lk.amb),L,np.array([*lk.fog,lk.haze],F),np.array(lk.fogc,F),np.array(lk.win,F),F(lk.bgk),F(lk.ssr))
    bad=~np.isfinite(out).all(2)
    if bad.any():
        if DBG: jj,ii=np.nonzero(bad); print('NaN',len(jj),jj[0],ii[0],z[jj[0],ii[0]],alb[jj[0],ii[0]],nr[jj[0],ii[0]],ao[jj[0],ii[0]])
        out[bad]=0
    t=tick('shade',t)
    if lk.shaft>0:
        q=6; sh=np.empty((RH//q,RW//q),F); shafts(z,sh,C,R,fx,fy,sd,sz,SM,sr,F(lk.shmax),F(lk.shaft),q,F(.1),frame); sh=cv2.GaussianBlur(sh,(0,0),1.6)
        sh=cv2.resize(sh,(RW,RH),interpolation=cv2.INTER_LINEAR); out+=sh[...,None]*np.array(lk.sunc,F)
    P=np.array(cam.matrix_world.inverted(),F)[:3]
    if lk.mb>0 and key in PREV:
        o2=np.empty_like(out); mblur(out,z,o2,C,R,fx,fy,PREV[key],F(lk.mb)); out=o2
    PREV.clear(); PREV[key]=P
    # antialias: reduccion con recorte de altas luces
    out=out/(1+out.max(2,keepdims=True)*.25); im=cv2.resize(out,(W,H),interpolation=cv2.INTER_AREA); im=im/np.maximum(.02,1-im.max(2,keepdims=True)*.25)
    zz=cv2.resize(z,(W,H),interpolation=cv2.INTER_NEAREST); t=tick('mb',t)
    # polvo
    if lk.dust:
        n=lk.dust; c0=C+(-R[:,2])*lk.dustr[1]; ext=np.array(lk.dustr,F); p=DP[:n]*ext+DV[:n]*frame*.004; p=c0+((p-c0+ext)%(2*ext))-ext
        q=(p-C)@R; dd=-q[:,2]; lay=np.zeros((H,W),F); f1=cam.data.lens/36*H
        for k in np.nonzero(dd>.15)[0]:
            X=q[k,0]/dd[k]*f1+W/2;Y=-q[k,1]/dd[k]*f1+H/2
            if 0<=X<W and 0<=Y<H and zz[int(Y),int(X)]>dd[k]:
                fd=lk.focus or 5.; rr=1.2+min(16,abs(1/dd[k]-1/fd)*22); cv2.circle(lay,(int(X*8),int(Y*8)),int(rr*8),float(DS[k]*min(1.,5./rr**1.6)),-1,cv2.LINE_AA,3)
        im+=cv2.GaussianBlur(lay,(0,0),1.1)[...,None]*np.array(lk.dustc,F)*.35
    # desenfoque
    if lk.ap>0 and lk.focus:
        coc=np.clip(np.abs(1/lk.focus-1/np.minimum(zz,2000))*lk.ap,0,lk.maxc).astype(F); near=np.where(zz<lk.focus*.93,coc,0).astype(F)
        c2=cv2.resize(cv2.GaussianBlur(cv2.resize(near,(W//4,H//4),interpolation=cv2.INTER_AREA),(0,0),4),(W,H))
        hd=cv2.resize(im,(W//2,H//2),interpolation=cv2.INTER_AREA); hd=np.minimum(hd,25)
        # evita sangrado del sujeto enfocado hacia el fondo
        wt=np.clip(cv2.resize(coc,(W//2,H//2),interpolation=cv2.INTER_AREA)*2.5,.04,1)[...,None]; hw=np.concatenate([hd*wt,wt],2)
        def bl(r): q=cv2.filter2D(hw,-1,disk(r)); return cv2.resize(cv2.GaussianBlur(q[...,:3]/q[...,3:],(0,0),1.),(W,H))
        b1=bl(4); b2=bl(11); o2=np.empty_like(im); dofmix(im,b1,b2,c2,c2,coc,o2); im=o2
    t=tick('dof',t)
    if fg:
        # capa de primer plano: solo objetos cercanos, muy desenfocada
        hid=[o for o in s.objects if o.type in('MESH','FONT') and not o.hide_render]
        for o in hid: o.hide_render=True
        for o in fg: o.hide_render=False
        a,c,iz=rpass('alb',W//2,H//2); 
        for o in hid: o.hide_render=False
        l=a[...,list(c)].copy(); l[...,:3]*=l[...,3:]*np.array(lk.fgk if hasattr(lk,'fgk') else (.5,.5,.5),F); r=getattr(lk,'fgr',14); l=cv2.GaussianBlur(cv2.filter2D(l,-1,disk(r)),(0,0),2); l=cv2.resize(l,(W,H)); im=im*(1-l[...,3:])+l[...,:3]; t=tick('fg',t)
    # brillo
    br=np.maximum(0,cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA)-1.5); br=np.minimum(br,8)
    b=cv2.GaussianBlur(br,(0,0),4)*.5+cv2.resize(cv2.GaussianBlur(cv2.resize(br,(W//16,H//16),interpolation=cv2.INTER_AREA),(0,0),6),(W//4,H//4))*.8
    im=im+cv2.resize(b,(W,H))*lk.bloom*4
    im=np.nan_to_num(im)*np.array(lk.tint,F); y=tonemap(im,lk.exp); g=y.mean(2,keepdims=True); y=np.clip(g+(y-g)*lk.sat,0,1)
    y=np.power(y,1/2.2); y=np.clip(.5+(y-.5)*(1.06*lk.con)-.01,0,1)*VG
    y=y*lk.fade; y+=GR[frame%6][...,None]*.014*(.4+y.mean(2,keepdims=True)); t=tick('post',t)
    return np.clip(y,0,1).astype(F),zz
def save(p,im): cv2.imwrite(p,(im[...,::-1]*255+.5).astype(np.uint8))
