"""Capitulo 3: arena sin templo, gran escalera de siete carriles, portones del Olimpo en la cima, nubes, publico real y abanderados"""
from mats import *; import texgen, mundo, paises, dance, props as PR, inspect, json; from mundo import *; from mathutils import Matrix
from person import Person; from dance import local, Rz
import guion as G
def setm(o,M): o.matrix_world=Matrix(np.asarray(M).tolist())
def copia(o,n=None): q=bpy.data.objects.new(n or o.name+'_c',o.data); bpy.context.scene.collection.objects.link(q); return q
def ver(o,v): o.hide_render=not v
RISE,RUN,Y0,NP,LW=G.RISE,G.RUN,G.Y0,G.NP,G.LW; ORD=G.ORD; XT=LW*3.5
# ------------------------------------------------------------ materiales propios
def carril(c):
    """marmol cuyos peldanos ya subidos brillan con los colores del pais; 'nivel' sube cuadro a cuadro"""
    def mk(name):
        m,nt,p,o=base(name,(1,1,1),.25); L=nt.links.new; f=CC+'Marble021/Marble021_1K-JPG_'; tc=N(nt,'TexCoord'); mp=N(nt,'Mapping'); mp.inputs['Scale'].default_value=(.22,.22,.22); L(tc.outputs['Object'],mp.inputs[0])
        t=img(nt,f+'Color.jpg'); t.projection='BOX'; t.projection_blend=.2; L(mp.outputs[0],t.inputs[0]); mar=tinte(nt,t.outputs[0],(.82,.77,.70)); sp=N(nt,'SeparateXYZ'); L(tc.outputs['UV'],sp.inputs[0])
        ra=N(nt,'ValToRGB'); r=ra.color_ramp; r.interpolation='EASE'; cs=[tuple(s2l(hexc(q)))+(1,) for q in G.BANDAS[c]]; e=r.elements; e[0].position=0; e[0].color=cs[0]; e[1].position=.30; e[1].color=cs[0]
        for ps,q in ((.36,cs[1]),(.64,cs[1]),(.70,cs[2])): x=e.new(ps); x.color=q
        L(sp.outputs[0],ra.inputs[0]); nv=N(nt,'Value'); nv.name='nivel'; fu=N(nt,'Value'); fu.name='fuerza'; fu.outputs[0].default_value=1
        d=N(nt,'Math',operation='SUBTRACT'); L(nv.outputs[0],d.inputs[0]); L(sp.outputs[1],d.inputs[1]); on=N(nt,'MapRange'); on.inputs[1].default_value=0; on.inputs[2].default_value=.6; L(d.outputs[0],on.inputs[0])
        fr=N(nt,'MapRange'); fr.inputs[1].default_value=3; fr.inputs[2].default_value=.4; fr.inputs[3].default_value=0; fr.inputs[4].default_value=1; L(d.outputs[0],fr.inputs[0]); fm=N(nt,'Math',operation='MULTIPLY'); L(fr.outputs[0],fm.inputs[0]); L(on.outputs[0],fm.inputs[1])
        mx=N(nt,'Mix',data_type='RGBA'); a=N(nt,'Math',operation='MULTIPLY'); a.inputs[1].default_value=.95; L(on.outputs[0],a.inputs[0]); L(a.outputs[0],mx.inputs[0]); L(mar,mx.inputs[6]); L(tinte(nt,mar,(1,1,1),0),mx.inputs[6]); mu=N(nt,'Mix',data_type='RGBA',blend_type='MULTIPLY'); mu.inputs[0].default_value=.6; L(ra.outputs[0],mu.inputs[6]); L(mar,mu.inputs[7]); L(mu.outputs[2],mx.inputs[7]); ge=N(nt,'NewGeometry'); se=N(nt,'SeparateXYZ'); L(ge.outputs['True Normal'],se.inputs[0]); cr=N(nt,'MapRange'); cr.inputs[1].default_value=-.3; cr.inputs[2].default_value=-.9; L(se.outputs[1],cr.inputs[0]); hu=N(nt,'Mix',data_type='RGBA',blend_type='MULTIPLY'); L(cr.outputs[0],hu.inputs[0]); L(mx.outputs[2],hu.inputs[6]); hu.inputs[7].default_value=(.70,.60,.52,1); L(hu.outputs[2],p.inputs['Base Color'])
        L(ra.outputs[0],p.inputs['Emission Color']); s1=N(nt,'Math',operation='MULTIPLY_ADD'); L(fm.outputs[0],s1.inputs[0]); s1.inputs[1].default_value=.7; s1.inputs[2].default_value=.34; s2=N(nt,'Math',operation='MULTIPLY'); L(s1.outputs[0],s2.inputs[0]); L(on.outputs[0],s2.inputs[1]); s3=N(nt,'Math',operation='MULTIPLY'); L(s2.outputs[0],s3.inputs[0]); L(fu.outputs[0],s3.inputs[1]); L(s3.outputs[0],p.inputs['Emission Strength'])
        q=img(nt,f+'Roughness.jpg',True); q.projection='BOX'; L(mp.outputs[0],q.inputs[0]); mr=N(nt,'MapRange'); mr.inputs[3].default_value=.12; mr.inputs[4].default_value=.5; L(q.outputs[0],mr.inputs[0]); L(mr.outputs[0],p.inputs['Roughness']); p.inputs['Coat Weight'].default_value=.25; m.cycles.emission_sampling='NONE'; return m
    return mk
def luzmat(col,k,muestra=False):
    def mk(name):
        m,nt,p,o=base(name,(0,0,0),.5); p.inputs['Emission Color'].default_value=(*col,1); v=N(nt,'Value'); v.name='fuerza'; v.outputs[0].default_value=k; nt.links.new(v.outputs[0],p.inputs['Emission Strength'])
        if not muestra: m.cycles.emission_sampling='NONE'
        return m
    return mk
def triplanar(a,t,sc,gan=1.,nor=.6,ro=(.15,.5)):
    def mk(name):
        m,nt,p,o=base(name,(1,1,1),.3); L=nt.links.new; f=f'{CC}{a}/{a}_1K-JPG_'; mp=N(nt,'Mapping'); mp.inputs['Scale'].default_value=(sc,)*3; L(N(nt,'TexCoord').outputs['Object'],mp.inputs[0]); q=[]
        for n,d in (('Color',0),('Roughness',1)): x=img(nt,f+n+'.jpg',bool(d)); x.projection='BOX'; x.projection_blend=.25; L(mp.outputs[0],x.inputs[0]); q.append(x.outputs[0])
        L(tinte(nt,q[0],tuple(gan*np.array(t))),p.inputs['Base Color']); mr=N(nt,'MapRange'); mr.inputs[3].default_value=ro[0]; mr.inputs[4].default_value=ro[1]; L(q[1],mr.inputs[0]); L(mr.outputs[0],p.inputs['Roughness']); L(bump(nt,q[0],.02,nor),p.inputs['Normal']); p.inputs['Coat Weight'].default_value=.15; return m
    return mk
for c in ORD: EXTRA['carril_'+c]=carril(c)
EXTRA.update({'marmol':triplanar('Marble021',(.86,.81,.74),.16),'marmolA':triplanar('Marble012',(1.35,1.12,.86),.12,1.1),'roca':triplanar('Rock030',(1.5,1.35,1.15),.10,1.3,1.,(.6,1)),'luzP':luzmat((1,.72,.36),0.),'luzfoso':luzmat((1,.40,.07),3.2,True),'farol':luzmat((1,.70,.34),9.)})
def nube_mat(i):
    def mk(name):
        m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); L=nt.links.new; o=N(nt,'OutputMaterial'); t=img(nt,G.NUB+f'nube{i}.png'); t.extension='CLIP'; e=N(nt,'Emission'); L(tinte(nt,t.outputs[0],(1.0,.94,.90)),e.inputs[0]); e.inputs[1].default_value=G.KNUB; tr=N(nt,'BsdfTransparent'); mx=N(nt,'MixShader'); cd=N(nt,'CameraData'); r=N(nt,'MapRange'); r.inputs[1].default_value=2.5; r.inputs[2].default_value=14; L(cd.outputs[2],r.inputs[0]); a=N(nt,'Math',operation='MULTIPLY'); L(t.outputs[1],a.inputs[0]); L(r.outputs[0],a.inputs[1]); L(a.outputs[0],mx.inputs[0]); L(tr.outputs[0],mx.inputs[1]); L(e.outputs[0],mx.inputs[2]); L(mx.outputs[0],o.inputs[0]); m.cycles.emission_sampling='NONE'; return m
    return mk
for i in range(G.NNUB): EXTRA[f'nubeM{i}']=nube_mat(i)
# ------------------------------------------------------------ arena (capitulo 1 sin el templo del fondo)
def _static():
    s=inspect.getsource(mundo.Olimpo.static); a=s.index('# gran fronton'); b=s.index('# roca/nubes base'); s=s[:a]+s[b:]; s=s[:s.index('# antorchas')]+'s.torch={}\n        '+s[s.index('# portones'):]; s=s.replace("m.disc(25.5,'arena',160);","pass;").replace("'marbleC'","'marble'")
    ns=dict(mundo.__dict__); import textwrap; exec(textwrap.dedent(s),ns); return ns['static']
class Arena(mundo.Olimpo):
    static=_static()
    def __init__(s):
        s.static(); [s.gate(c,0.) for c in('do','pr')]
        for c in NAMES:
            a,b=s.cols[c]; bpy.data.objects.remove(b); s.cols[c]=a
            if abs((ang(c)-90+180)%360-180)<34: ver(a,False)
        # piso con hueco para la escalera y dos losas que se abren
        def uv(m): v=np.concatenate(m.v); m.uv=[v[:,:2]/51+.5]
        m=MB(); d=.5; X=np.arange(-23,23,d); q=[]
        for x in X:
            for y in X:
                cx,cy=x+d/2,y+d/2
                if np.hypot(cx,cy)>22.6 or (abs(cx)<XT+.5 and Y0-.5<cy<23): continue
                q.append((x,y))
        q=np.array(q); V=(q[:,None]+np.array([[0,0],[d,0],[d,d],[0,d]])).reshape(-1,2); m.add(np.c_[V,np.zeros(len(V))],np.arange(len(V)).reshape(-1,4),'arena',None,False); uv(m); m.obj('piso')
        m=MB(); m.disc(25.5,'arena',160,T(0,0,.006),r0=22.3); uv(m); m.obj('piso_aro'); s.losa=[]
        for sg in(-1,1):
            m=MB(); w=XT+.5; x0,x1=(0,w) if sg>0 else (-w,0); xs=np.linspace(x0,x1,12); ys=np.linspace(Y0-.5,23,40); Xg,Yg=np.meshgrid(xs,ys,indexing='ij'); m.grid(np.stack([Xg,Yg,0*Xg],-1),'arena',smooth=False); uv(m); q=m.obj('losa%d'%sg); s.losa.append((q,sg))
            m=MB(); m.box(w,23.5-Y0,.5,'marmolA',T((x0+x1)/2,(Y0+22.5)/2,-.26)); r=m.obj('losab%d'%sg); s.losa.append((r,sg))
        m=MB(); [m.box(.4,34.4,13.5,'roca',T(sg*(XT+.75),Y0+16.3,-7.3)) for sg in(-1,1)]; [m.box(2*XT+1.6,.4,13.5,'roca',T(0,y,-7.3)) for y in(Y0-.75,23.2)]; m.obj('foso'); m=MB(); m.box(2*XT+1.2,34,.1,'luzfoso',T(0,Y0+16.2,-13.6)); s.luz=m.obj('luzfoso'); s.bancos()
        # arena abierta por el sur: sin columnas ni cornisa delante de la escalera
        import bmesh; bm=bmesh.new(); bm.from_mesh(s.o.data); q=[]
        for f in bm.faces:
            c=f.calc_center_median(); r=hypot(c.x,c.y)
            if 12.8<c.z<15.2 and 19.5<r<24.5 and abs((degrees(atan2(c.y,c.x))+90+180)%360-180)<44: q.append(f)
        bmesh.ops.delete(bm,geom=q,context='FACES'); bm.to_mesh(s.o.data); bm.free(); m=MB()
        for x in(-90-44.5,-90+44.5): m.box(3.7,1.6,2.3,'marmol',R('z',x)@T(RC,0,14.0),b=.06); m.box(3.9,1.8,.2,'oro',R('z',x)@T(RC,0,15.2),b=.04)
        m.obj('remates')
        for c in NAMES:
            if abs((ang(c)+90+180)%360-180)<44: ver(s.cols[c],False)
    def bancos(s):
        """asientos de marmol: la grada vacia se ve vacia"""
        m=MB(); k=0
        for i,(r,z) in enumerate(s.tiers):
            n=int(2*pi*r/.98)
            for j in range(n):
                x=(j+.5)/n*360
                if min(abs((x-g+180)%360-180) for g in np.arange(0,360,22.5))*r*pi/180<.62: continue
                if any(abs((x-g+180)%360-180)*r*pi/180<5.4 for g in(11.25,191.25)) and z<12.5: continue
                M=R('z',x)@T(r+.42,0,z); m.box(.36,.80,.10,'marmol',M@T(0,0,.34)); m.box(.26,.66,.29,'marmolA',M@T(.02,0,.145))
        m.obj('bancos')
    def abre(s,k):
        for o,sg in s.losa: setm(o,T(sg*k*(XT+.8),0,.03*min(k*20,1))); ver(o,k<1)
# ------------------------------------------------------------ escalera
class Escalera:
    def __init__(s):
        s.lane={}; s.mesh=[]
        n=NP; i=np.arange(1,n+1); y=Y0+(i-1)*RUN; z=i*RISE; z0=(i-1)*RISE; b=.035
        for k,c in enumerate(ORD):
            x0=(G.CARRIL[c]-3)*LW-LW/2+.10; x1=x0+LW-.20; V=[];U=[]; idx=[]
            for a,(py,pz) in enumerate(((0,-RISE),(0,-b),(b,0),(RUN,0))): 
                for x,u in ((x0,0),(x1,1)): V.append(np.c_[np.full(n,x),y+py,z+pz]); U.append(np.c_[np.full(n,u),i-.01*(3-a)])
            V=np.stack(V,1).reshape(-1,3); U=np.stack(U,1).reshape(-1,2); f=np.concatenate([np.array([[0,1,3,2],[2,3,5,4],[4,5,7,6]])+8*j for j in range(n)]); m=MB(); m.add(V,f,'carril_'+c,U,False); o=m.obj('carril_'+c); s.lane[c]=o; s.mesh.append((o,V.astype(np.float32),np.repeat(i,8)))
        m=MB(); ids=[]
        def caja(xa,xb,mat,h0=0.,h1=0.,full=False):   # franja escalonada con lados hasta abajo
            for j in range(n):
                za=-8. if full else z0[j]-RISE; k=m.n; m.box(xb-xa,RUN,z[j]+h1-za,mat,T((xa+xb)/2,y[j]+RUN/2,(z[j]+h1+za)/2)); ids.append(np.full(m.n-k,j+1))
        for k in range(8): x=(k-3.5)*LW; caja(x-.10,x+.10,'oro',h1=.03)
        for sg in(-1,1): caja(min(sg*XT+sg*.1,sg*(XT+1.5)),max(sg*XT+sg*.1,sg*(XT+1.5)),'marmol',h1=1.05,full=True); caja(min(sg*(XT-.0),sg*(XT+1.6)),max(sg*XT,sg*(XT+1.6)),'oro',h0=0,h1=1.13) if 0 else None
        k=m.n; m.box(2*XT+3.0,.62,8.,'marmol',T(0,Y0-.27,-3.985)); ids.append(np.full(m.n-k,1)); k=m.n; m.box(2*XT+3.0,.06,.05,'oro',T(0,Y0-.57,-.0)); ids.append(np.full(m.n-k,1))
        # pasamanos de oro, faroles
        for sg in(-1,1):
            for j in range(0,n,1): 
                k=m.n; m.box(.42,RUN*1.02,.10,'oro',T(sg*(XT+.8),y[j]+RUN/2,z[j]+1.10)); ids.append(np.full(m.n-k,j+1))
            for j in range(3,n,12): k=m.n; M=T(sg*(XT+.8),y[j]+RUN/2,z[j]+1.1); m.lathe([(.0,0),(.42,0),(.42,.18),(.22,.35),(.16,1.0),(.34,1.2),(.42,1.3)],'marmol',24,M); m.sph(.40,'farol',M@T(0,0,1.65),14); m.lathe([(.43,1.28),(.46,1.34),(.40,1.40)],'oro',24,M); ids.append(np.full(m.n-k,j+1))
        V=np.concatenate(m.v).astype(np.float32); o=m.obj('muros'); s.mesh.append((o,V,np.concatenate(ids))); s.k=None
        s.pt=[(o,V,i_,i_*RISE+2.) for o,V,i_ in s.mesh]
    def sube(s,t0,t):
        """los peldanos brotan del suelo en ola; t0 None = completa"""
        if t0 is None:
            if s.k=='fin': return
            s.k='fin'
        else: s.k=None
        for o,V,i,H in s.pt:
            if t0 is None: W_=V
            else:
                q=np.clip((t-t0-(i-1)*G.DOLA)/.55,0,1); q=1-(1-q)**3; q=q+.04*np.sin(q*pi)*(q<1); W_=V.copy(); W_[:,2]-=((1-q)*H).astype(np.float32)
            o.data.vertices.foreach_set('co',W_.ravel()); o.data.update()
    def show(s,v):
        for o,*_ in s.mesh: ver(o,v)
    def nivel(s,c,n,f=1.): nt=bpy.data.materials.get('carril_'+c).node_tree.nodes; nt['nivel'].outputs[0].default_value=n+.5 if n>0 else 0; nt['fuerza'].outputs[0].default_value=f
# ------------------------------------------------------------ cima: terraza, templo y portones de oro
class Cima:
    def __init__(s):
        m=MB(); zt=G.ZT; yt=G.YT; M=T(0,yt,zt)
        m.box(60,44,3,'marmol',M@T(0,22,-1.5)); m.box(60.6,44.6,.35,'oro',M@T(0,22,-.35)) if 0 else None
        for sg in(-1,1): m.box(18.0,.5,1.1,'marmol',M@T(sg*(XT+1.6+9.0),.3,.55)); m.box(18.2,.7,.14,'oro',M@T(sg*(XT+1.6+9.0),.3,1.15)); m.box(.5,44,1.1,'marmol',M@T(sg*29.8,22,.55))
        g=np.linspace(0,2*pi,61); 
        for r,z in ((31,-3),(27,-7),(18,-13),(7,-19)): pass
        m.lathe([(34,-2.9),(31,-6),(24,-11),(13,-18),(3,-25),(0,-26)],'roca',60,M@T(0,22,0)@S(1,.62,1))
        for i in range(4): m.box(44-i*1.2,18-i*1.2,.45,'marmol',M@T(0,19,.22+i*.45))
        F=M@T(0,11.5,1.8); H=17.; xs=[-18,-12.4,-7.4,7.4,12.4,18]
        for x in xs: column(m,'marmol','oro',H,1.35,F@T(x,0,0)@S(1.25,1.25,1))
        m.box(46,9,2.0,'marmol',F@T(0,3,H+1.0)); m.box(46.8,9.8,.5,'oro',F@T(0,3,H+2.2),b=.06); 
        for i in range(24): m.box(.8,.25,1.1,'oro',F@T(-21.8+i*1.9,-1.62,H+1.0),b=.05)
        m.prism([(-24,0),(24,0),(0,9.6)],8.6,'marmol',F@T(0,7.4,H+2.4)@R('x',90))
        for a_,b_ in (((-24,0),(0,9.6)),((24,0),(0,9.6)),((-24,0),(24,0))): m.tube([(a_[0],-1.3,H+2.5+a_[1]),(b_[0],-1.3,H+2.5+b_[1])],.42,'oro',10,M=F)
        m.lathe([(0,.5),(2.1,.35),(2.4,0)],'oro',40,F@T(0,-1.2,H+6.0)@R('x',90))
        for i in range(24): m.prism([(-.26,2.6),(.26,2.6),(0,4.2 if i%2 else 3.5)],.3,'oro',F@T(0,-1.2,H+6.0)@R('x',90)@R('z',i*15))
        # muro con vano de la puerta
        w,h=G.PW,G.PH
        for sg in(-1,1): m.box(18-w,1.2,H,'marmolA',F@T(sg*(w+(18-w)/2),6,H/2))
        m.box(2*w,1.2,H-h,'marmolA',F@T(0,6,h+(H-h)/2))
        for sg in(-1,1): m.box(1.0,1.8,h+1,'oro',F@T(sg*(w+.5),5.6,(h+1)/2),b=.1)
        m.box(2*w+3.2,2.0,1.2,'oro',F@T(0,5.6,h+.9),b=.12); m.lathe([(0,.35),(1.0,.25),(1.2,0)],'oro',32,F@T(0,4.6,h+1.9)@R('x',90))
        m.obj('cima'); q=MB(); q.grid(np.array([[(-w-.6,7.8,0),(-w-.6,7.8,h+.6)],[(w+.6,7.8,0),(w+.6,7.8,h+.6)]]),'luzP',smooth=False,M=F); s.luz=q.obj('luzpuerta'); s.F=F
        s.hojas=[]
        for sg in(-1,1):
            d=MB(); d.box(w,.30,h,'oro',T(-sg*w/2,0,h/2),b=.03)
            for i in range(4):
                for j in range(2): d.box(w*.36,.16,h*.19,'oro',T(-sg*w*(.27+.46*j),-.18,h*(.14+.24*i)),b=.07); d.lathe([(0,.16),(.30,.10),(.38,0)],'oro',20,T(-sg*w*(.27+.46*j),-.26,h*(.14+.24*i))@R('x',90))
            for z_ in np.linspace(.2,h-.2,14): d.sph(.10,'oro',T(-sg*.16,-.2,z_),8); d.sph(.10,'oro',T(-sg*(w-.16),-.2,z_),8)
            a=np.linspace(0,2*pi,33)[:-1]; d.tube(np.c_[-sg*(w-.55)+.42*np.cos(a),np.full(32,-.42),h*.42+.42*np.sin(a)],.08,'oro',8,closed=True); s.hojas.append((d.obj('hoja%d'%sg),sg))
        l=bpy.data.lights.new('puertaL','AREA'); l.shape='RECTANGLE'; l.size=2*w; l.size_y=h; l.color=(1,.72,.38); s.L=l; o=bpy.data.objects.new('puertaL',l); bpy.context.scene.collection.objects.link(o); setm(o,F@T(0,4.7,h/2)@R('x',-90)); s.Lo=o
    def puerta(s,op,k):
        for h,sg in s.hojas: setm(h,s.F@T(sg*G.PW,5.9,0)@R('z',-sg*op*100))
        bpy.data.materials['luzP'].node_tree.nodes['fuerza'].outputs[0].default_value=k*4; s.L.energy=k*9000; ver(s.Lo,k>0)
# ------------------------------------------------------------ nubes: volumenes reales prerrenderizados
class Polvo:
    """polvareda que sale del suelo al abrirse"""
    def __init__(s,n=30):
        rg=np.random.RandomState(5); me=[]
        for i in range(G.NNUB): m=MB(); m.add([(-.5,0,-.25),(.5,0,-.25),(.5,0,.25),(-.5,0,.25)],[[0,1,2,3]],f'nubeM{i}',[(0,0),(1,0),(1,1),(0,1)],False); me.append(m.obj('polv%d'%i))
        s.o=[]
        for k in range(n):
            o=copia(me[k%G.NNUB],'pol%d'%k); s.o.append((o,-1 if k%2 else 1,rg.rand(),rg.uniform(4.5,8.5),rg.uniform(0,.8),rg.choice([-1,1])))
            for a in('visible_shadow','visible_diffuse','visible_glossy','visible_transmission'): setattr(o,a,False)
        for q in me: bpy.data.objects.remove(q)
    def update(s,cam,u,k):
        """u = segundos desde que empieza; k = apertura"""
        for o,sg,y,w,d,f in s.o:
            a=(u-d*.9)/2.6; v=0<a<1; ver(o,v)
            if v: g=(1-(1-a)**2); q=np.array([sg*(k*(XT+.8)+.5+3.0*g),Y0-1.5+y*20,.3+2.4*g]) if d<.45 else np.array([sg*(.5+y*11),Y0-1.2-1.6*g,.2+1.6*g]); e=cam-q; S_=w*(.35+.9*g)*min(1,(1-a)*3); setm(o,T(*q)@R('z',degrees(atan2(e[1],e[0])+pi/2))@S(S_*f,1,S_*1.3))
class Nubes:
    def __init__(s):
        s.o=[]; me=[]
        for i in range(G.NNUB):
            m=MB(); w,h=1.,G.NAS; m.add([(-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2)],[[0,1,2,3]],f'nubeM{i}',[(0,0),(1,0),(1,1),(0,1)],False); me.append(m.obj('nube%d'%i))
        for k,(p,w,i,f) in enumerate(G.nubes()):
            o=copia(me[i%G.NNUB],'nb%d'%k); s.o.append((o,np.array(p,float),w,f))
            for a in('visible_shadow','visible_diffuse','visible_glossy','visible_transmission'): setattr(o,a,False)
        for q in me: bpy.data.objects.remove(q)
    def update(s,cam,t):
        s.cam=cam
        for o,p,w,f in s.o:
            q=p+np.array([.35*t*(1 if w>25 else .5),0,0]); d=cam-q; a=atan2(d[1],d[0])+pi/2; el=atan2(d[2],hypot(d[0],d[1])); setm(o,T(*q)@R('z',degrees(a))@R('x',-degrees(el)*.8)@S(w*f,1,w))
# ------------------------------------------------------------ telas al viento
class Tela:
    """bandera de asta: ondea de verdad, cuelga al plegarse; nace en el asta (origen = vaina, borde superior)"""
    def __init__(s,c,W=3.3,nu=64,mat=None,name=''):
        s.W=W; s.H=W/ASP[c] if c in ASP else W/1.5; nv=int(nu/1.6); s.u,s.v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij'); m=MB(); m.grid(np.stack([s.u,0*s.u,-s.v],-1),mat or 'fl_'+c); m.uv[-1]=np.stack([s.u,1-s.v],-1).reshape(-1,2); s.o=m.obj('tela_'+name+c)
    def forma(s,t,cae=0.,wind=1.,amp=1.):
        u,v,W_,H=s.u,s.v,s.W,s.H; k=u**.75; f=6.5; w=t*7.5*wind
        y=amp*W_*(.060*np.sin(u*f-w+v*1.3)+.030*np.sin(u*11.5-w*1.45+v*3.1+1)+.014*np.sin(u*19-w*1.9-v*5)+.022*np.sin((u*.8+v)*7-w*.8))*k*(1-.55*cae)
        th=radians(5)+radians(4)*np.sin(t*2.3)*(1-cae)+cae*radians(82)*np.clip(u*3,0,1)**.5+radians(3)*np.sin(u*6-w)*(1-cae)
        # integra a lo largo de u para conservar el largo de la tela
        dy=np.gradient(y,axis=0); du=W_/(s.u.shape[0]-1); dl=np.sqrt(np.maximum(du*du-dy*dy,(du*.35)**2)); x=np.cumsum(dl*np.cos(th),0)-dl*np.cos(th); z=-(np.cumsum(dl*np.sin(th),0)-dl*np.sin(th)); x-=x[:1]; z-=z[:1]
        hv=v*H; x=x+cae*(.10*W_*np.sin(v*pi)*u); y=y+cae*.13*np.sin(u*24)*(.4+v)*W_/3.3
        return np.stack([x,y,z-hv*(1-.02*np.abs(np.sin(u*5-w)))],-1)
    def update(s,M,az,t,**k):
        """az: rumbo hacia donde vuela (grados, 0=+x)"""
        P=s.forma(t,**k); s.o.data.vertices.foreach_set('co',P.astype(np.float32).ravel()); s.o.data.update(); q=np.eye(4); q[:3,3]=np.asarray(M)[:3,3]; setm(s.o,q@R('z',az))
def asta(h,r=.045):
    m=MB(); m.cyl(r,h,'oro',16); m.sph(r*2.6,'oro',T(0,0,h+r*1.6),14); m.prism([(-r*1.6,0),(0,-r*1.2),(r*1.6,0),(0,r*7)],r*.8,'oro',T(0,r*.4,h+r*3.2)@R('x',90)); 
    for z in (.02*h,.98*h): m.lathe([(r*1.02,z-r),(r*1.5,z),(r*1.02,z+r)],'oro',16)
    return m
# ------------------------------------------------------------ abanderados
A_=paises.A; ah=paises.ahat; WH='#f4f0e6'
TRAJE=dict(
 do=dict(skin=paises.SK['c'],top=('#f4f0e6',.018,1.9,.012,-.06),bottom=paises.pants('#1a3a86'),acc=lambda:A_(paises.neck('#c8102e'),ah('panama','#f3e6c0','#1746a8'),faja('#c8102e'))),
 pr=dict(skin=paises.SK['b'],top=('#f4f0e6',.018,1.9,.012,-.06),bottom=paises.pants('#f0ece0'),acc=lambda:A_(paises.neck('#e01020'),ah('pava','#ecd9a4','#e01020'),faja('#e01020'))),
 pa=dict(skin=paises.SK['c'],top=('#f6f2e8',.036,1.9,.012,-.12),bottom=paises.pants('#20242e'),acc=lambda:A_(ah('panama','#f0e4c4','#15151a'),paises.botones('oro',5,0,-.06,-.40,.007))),
 cu=dict(skin=paises.SK['d'],top=('#f4f0e4',.036,1.88,.012,-.14),bottom=paises.pants('#ece6d6'),acc=lambda:A_(ah('panama','#ecdcae','#1c40c0'),paises.neck('#d01828'),paises.botones('#dcd8cc',5,0,-.06,-.42,.007))),
 hn=dict(skin=paises.SK['b'],top=('#1690c8',.018,1.9,.012,-.06),bottom=paises.pants('#f0ece0'),acc=lambda:A_(ah('chupalla','#e8d49a','#1690c8'),paises.neck('#ffffff'),faja('#ffffff'))),
 gt=dict(skin=paises.SK['b'],race='asian',top=('maya',.020,1.6,.012,.0),bottom=('#f6f2e6',.026,.05,.03),acc=lambda:A_(ah('chupalla','#e6cf94','#c8102e'),faja('#c8102e'),paises.neck('#c8102e'))),
 ni=dict(skin=paises.SK['b'],top=('#f4f0e6',.018,1.9,.012,-.06),bottom=paises.pants('#1c4ab0'),acc=lambda:A_(ah('chupalla','#f4ead0','#1c60c8'),paises.neck('#1c60c8'),faja('#1c60c8'))))
def faja(c): return paises.belt(.095,.11,c,.052,.8)
_belt=paises.belt
def belt(z=.10,h=.05,mat='#c8102e',off=.026,tail=None): return _belt(z,h,mat,off+.012,tail)
paises.belt=belt
def paso(s,x,yaw=180.,Y=None,Z=None,wob_=0.):
    """pose de subir escalones: s = escalon continuo. Cada pie pisa un escalon de su paridad"""
    Y=Y or (lambda k:Y0+(k-.42)*RUN); Z=Z or (lambda k:k*RISE); n=ceil(s-1e-6); f=s-(n-1); f=min(max(f,0),1); g=f*f*(3-2*f); p={}
    for q,sg,par in(('l',1,0),('r',-1,1)):
        xs=x-sg*.11*cos(radians(yaw-180)); 
        if n%2==par: k0,k1=n-2,n; a=np.array([xs,Y(k0),Z(k0)]); b=np.array([xs,Y(k1),Z(k1)]); v=a+(b-a)*g; v[2]=a[2]+(b[2]-a[2])*min(1,g*1.7)+.10*sin(pi*f); p['foot_'+q]=v; p['fpitch_'+q]=14*sin(pi*f)
        else: p['foot_'+q]=np.array([xs,Y(n-1),Z(n-1)]); p['fpitch_'+q]=0
        p['fyaw_'+q]=yaw+sg*7
    sb=(n-1)+g-.55; e=sin(pi*f); p.update(pos=np.array([x,Y(sb)-.02,Z(sb)-.10]),yaw=yaw,dz=.01*e-.02,pel=(4,2.5*(1 if n%2 else -1)*e,0),spine=(4+1.5*e,0,wob_),head=(-9,0,0)); return p
class Abanderado:
    HP=5.1
    def __init__(s,c):
        k=dict(TRAJE[c]); acc=k.pop('acc')(); s.c=c; s.p=Person('ab_'+c,g='male',hair='short',lip='#8a4a40',shoe='#2a1a10',acc=acc,gorro=True,**k); s.gr=c=='do'; s.hp=G.HDO if s.gr else s.HP; s.W=G.WDO if s.gr else 3.9; s.a=asta(s.hp,.10 if s.gr else .042).obj('asta_'+c); s.t=Tela(c,s.W,96 if s.gr else 64); s.o=[*s.p.objs,s.a,s.t.o]
    def show(s,v,persona=True):
        for o in s.o: ver(o,v)
        if v and not persona:
            for o in s.p.objs: ver(o,False)
    def update(s,t,st):
        """st: s (escalon), x, az (viento), cae, yaw, alza, lado"""
        sc=st['s']; yaw=st.get('yaw',180.); x=st['x']; al=st.get('alza',0.); base_=paso(sc,x,yaw,st.get('Y'),st.get('Z')); la=st.get('lado',1)
        def f(_):
            p=dict(base_); off=np.array([-.02 if not s.gr else -.30,-.33 if not s.gr else -.28,0]); g=[.02*sin(t*2.1),.02*cos(t*1.7),0]
            if s.gr: p['hand_r']=local(p,off+[.05,.0,1.52]); p['hand_l']=local(p,off+[.09,-.02,1.16])
            else: p['hand_r']=local(p,off+np.array(g)+[-.03,.03,1.20+al]); p['hand_l']=local(p,off+np.array(g)+[.03,.03,1.50+al])
            p.update(curl_l=78,curl_r=78,pole_l=(1,.2,-.8),pole_r=(-1,.2,-.8)); p['hdir_l']=Rz(yaw)@np.array([-.7,-.7,.1]); p['hdir_r']=Rz(yaw)@np.array([.7,-.7,.1]); p['spine']=(p['spine'][0]-6*al,3*sin(t*1.9),p['spine'][2]); p['head']=(st.get('mira',-14),2*sin(t*1.3),st.get('gira',0)); s.off=off; s.g=np.array(g); return p
        s.p.update(f,t); p=s.p.pose; b=local(p,s.off+(0 if s.gr else s.g)); b[2]=(s.p.pose['pos'][2]+(.12 if s.gr else .55+al)); s.b=b; ti=(0,0) if s.gr else (4+2*sin(t*1.8),2.5*sin(t*1.4+1)); M=T(*b)@R('x',ti[0]*cos(radians(yaw)))@R('y',ti[1]); setm(s.a,M); s.t.update(M@T(0,0,s.hp-.12),st.get('az',0.),t+ORD.index(s.c)*.73,cae=st.get('cae',0.),wind=.62 if s.gr else 1.,amp=st.get('amp',1.))
# ------------------------------------------------------------ publico: personas de verdad, aligeradas e instanciadas
def aligera(V,F,Mi,h=.030,cabeza=None):
    """agrupa vertices en celdas; devuelve grupo de cada vertice, caras nuevas y material"""
    hh=np.where(V[:,2]>cabeza-.02,h*.55,h)[:,None]; k=np.floor(V/hh).astype(np.int64)+500; key=(k[:,0]*1000003+k[:,1])*1000003+k[:,2]+np.where(V[:,2]>cabeza-.02,7,0); vm=np.zeros(len(V),np.int64); [vm.__setitem__(np.maximum(F[:,c],0),np.asarray(Mi)) for c in range(F.shape[1])]; key=key*64+vm; u,g=np.unique(key,return_inverse=True); f=np.where(F<0,-1,g[np.maximum(F,0)]); o=[];mo=[]
    for q,m in zip(f,Mi):
        a=[]; [a.append(x) for x in q if x>=0 and x not in a]
        if len(a)>=3: o.append((a+[-1])[:4] if len(a)<4 else a); mo.append(m)
    return len(u),g,np.array(o),np.array(mo)
class Publico:
    NF=12
    def __init__(s,tiers):
        cs=[('female','caucasian','b','#c8202c','long'),('male','caucasian','c','#f2eee4','short'),('male','african','d','#1c48b0','short'),('female','caucasian','c','#f2eee4','braids'),('male','caucasian','a','#d8b040','short'),('female','african','d','#e8e0d0','bun'),('male','caucasian','b','#c8202c','short'),('female','caucasian','f','#2a78c8','long')]
        s.M=[];s.H=[]; s.cel=MB(); nF=s.NF
        for i,(g,r,sk,c,h) in enumerate(cs):
            p=Person('pub%d'%i,g=g,race=r,skin=paises.SK[sk],hair=h,top=(c,.034,.75,.0,-.07),bottom=paises.pants(['#22304e','#38302a','#1c2434','#4a5a74'][i%4])); o=p.obj; me=o.data; n=len(me.vertices); F=np.concatenate(p.mb.f); Mi=np.concatenate(p.mb.m); nu,gr,FF,Mm=aligera(p.V,F,Mi,cabeza=p.B.head['head'][2]); cnt=np.bincount(gr,minlength=nu)[:,None]; UV=np.zeros((nu,2)); uv=np.concatenate(p.mb.uv); UV[gr]=uv; ms=[];hs=[]
            for f in range(nF):
                t=f/nF; q=2*pi*t; j=abs(sin(q+i))
                def pose(_,q=q,j=j,i=i):
                    a=sin(q+i); d=dict(pos=(0,0,.10*j),yaw=6*a,dz=-.03,pel=(0,3*a,0),spine=(-3,4*a,0),head=(-6,3*a,0),curl_l=70,curl_r=70,pole_l=(1,.1,-.4),pole_r=(-1,.1,-.4),foot_l=np.array([.12,-.1,.10*j]),foot_r=np.array([-.12,-.1,.10*j]))
                    d['hand_r']=np.array([-.34+.10*a,-.16,1.86+.10*j]) if i%8!=4 else np.array([-.12,-.34,1.30]); d['hand_l']=np.array([.36+.08*a,-.18,1.80+.10*sin(2*q)]) if i%3 else np.array([.10+.05*sin(2*q),-.36,1.34]); return d
                p.update(pose,t); v=np.zeros(n*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); V=np.zeros((nu,3)); np.add.at(V,gr,v); V/=cnt; uo=mkobj(f'pubm{i}_{f}',V,FF,UV,Mm,np.ones(len(FF),bool),p.mb.mats); ms.append(uo.data); bpy.data.objects.remove(uo); hs.append(p.X['hand_r'].copy())
            for q in p.objs: bpy.data.objects.remove(q)
            s.M.append(ms); s.H.append(hs)
        # banderitas
        s.F={}
        for c in ORD:
            fr=[]
            for f in range(nF):
                w=Tela(c,.92,18,name='p'); P=w.forma(f/nF*2*pi/7.5,amp=1.3); m=MB(); q=2*pi*f/nF; m.grid(P*[1,1,1]+[0,0,.86],'fs2_'+c); m.uv[-1]=np.stack([w.u,1-w.v],-1).reshape(-1,2); m.cyl(.012,1.0,'woodL',5,T(0,0,-.12)); bpy.data.objects.remove(w.o); o=m.obj(f'bp_{c}_{f}'); fr.append(o.data); bpy.data.objects.remove(o)
            s.F[c]=fr
        rg=np.random.RandomState(8); s.P=[]
        for i,(r,z) in enumerate(tiers):
            n=int(2*pi*r/.80); a=(np.arange(n)+rg.uniform(-.2,.2,n)+(i%2)*.5)/n*360
            for x in a:
                p=np.array([r*cos(radians(x)),r*sin(radians(x)),z]); 
                if any(abs((x-g+180)%360-180)*r*pi/180<5.4 for g in(11.25,191.25)) and z<12.5: continue
                if abs((x-270+180)%360-180)*r*pi/180<6.5 and i<1: continue
                s.P.append((p,x,rg.randint(8),rg.randint(nF),rg.rand(),rg.randint(7)))
        s.ob=[]
        for j,(p,x,v,f,q,c) in enumerate(s.P):
            o=bpy.data.objects.new('pu%d'%j,s.M[v][0]); bpy.context.scene.collection.objects.link(o); b=bpy.data.objects.new('pb%d'%j,s.F['do'][0]); bpy.context.scene.collection.objects.link(b); s.ob.append((o,b))
        s.modo=None; s.tras=False; s.MP=[T(*p)@R('z',x-90) for p,x,*_ in s.P]; s.cb={}; s.ul=[None]*len(s.P); [setm(o,M) for (o,_),M in zip(s.ob,s.MP)]; print('publico',len(s.P))
    def update(s,fr,modo,cam,fwd,ctd=None):
        """modo: None vacio | 'do' una sola grada dominicana | 'todos'"""
        for j,((o,b),(p,x,v,f0,q,c)) in enumerate(zip(s.ob,s.P)):
            on=modo=='todos' or (modo=='do' and abs((x-G.ADO+180)%360-180)<G.DDO)
            if on and modo!='todos4' and abs(p[0])<XT+2.4 and p[1]>0 and not s.tras: on=False
            if on: d=p-cam; on=(d@fwd)>-3 and hypot(d[0],d[1])<140
            if o.hide_render==on: o.hide_render=not on
            if not on:
                if not b.hide_render: b.hide_render=True
                continue
            f=(fr//2+f0)%s.NF; bf=q<(.62 if modo=='do' else .52); k=(f,modo)
            if b.hide_render==bf: b.hide_render=not bf
            if s.ul[j]==k: continue
            s.ul[j]=k; o.data=s.M[v][f]; M=s.MP[j]
            cc='do' if modo=='do' else (G.zona(x) or ORD[c])
            if bf:
                b.data=s.F[cc][f]; kk=(j,f,modo=='do'); e=s.cb.get(kk)
                if e is None: h=s.H[v][f]; az=G.AZP if modo=='do' else x-90; w=(M@np.array([*h,1]))[:3]; e=T(*w)@R('z',az)@R('y',10*sin(2*pi*f/s.NF)); e=e@S(1. if modo!='do' else 1.05); e=s.cb[kk]=Matrix(e.tolist())
                b.matrix_world=e
# ------------------------------------------------------------ objetos
def planta():
    """planta rodadora"""
    rg=np.random.RandomState(4); m=MB()
    for i in range(170):
        a=nz(rg.normal(size=3)); b=nz(np.cross(a,rg.normal(size=3))); t0=rg.uniform(0,6.3); L=rg.uniform(1.0,3.4); t=np.linspace(t0,t0+L,16); r=.62*(rg.uniform(.35,1.02)+.12*np.sin(t*3+i)); p=(a*np.cos(t)[:,None]+b*np.sin(t)[:,None])*r[:,None]; p+=.03*rg.normal(size=p.shape); m.tube(p,np.linspace(.013,.004,16),['#8a6236','#a87c48','#6e4c28','#b89058'][i%4],5,caps=False)
        for j in range(3): k=rg.randint(3,15); q=p[k]; m.tube([q,q+nz(q)*.10+rg.normal(size=3)*.06],[.006,.002],'#a87c48',4,caps=False)
    return m
def burbuja(c,texto=None):
    """globo de comentario brillante con la bandera"""
    w,h,r=1.0,.72,.24; m=MB(); q=[]
    for cx,cz,a0 in ((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
        for a in np.radians(np.linspace(a0,a0+90,10)): q.append((cx+r*cos(a),cz+r*sin(a)))
    q=np.array(q); ks=np.linspace(-1,1,15); sc=np.sqrt(np.maximum(1-np.abs(ks)**3.2,0)); m.grid(np.stack([np.c_[q[:,0]*(.72+.28*s_),np.full(len(q),.13*k),q[:,1]*(.66+.34*s_)] for k,s_ in zip(ks,sc)],1),'globo',cu=True)
    for y,sg in((-.13,1),(.13,-1)): v=np.c_[q[:,0]*.72,np.full(len(q),y),q[:,1]*.66]; v=np.r_[[[0,y*1.04,0]],v]; n=len(q); i=np.arange(n); f=np.c_[np.zeros(n,int),1+i,1+(i+1)%n,np.full(n,-1)]; m.add(v,f if sg>0 else f[:,[0,2,1,3]],'globo',None,True)
    m.tube([(-.20,0,-.30),(-.30,0,-.44),(-.40,0,-.52)],[.10,.055,.008],'globo',12)
    W_=.60; H_=min(W_/ASP[c],.40); W_=H_*ASP[c]
    for y,sg in((-.142,1),(.142,-1)): m.box(W_+.03,.012,H_+.03,'oro',T(0,y*.985,0),b=.004); m.add([(-sg*W_/2,y*1.04,-H_/2),(sg*W_/2,y*1.04,-H_/2),(sg*W_/2,y*1.04,H_/2),(-sg*W_/2,y*1.04,H_/2)],[[0,1,2,3]],'fb_'+c,[(0,0),(1,0),(1,1),(0,1)],False)
    return m
def _globo(name): m,nt,p,o=base(name,(.86,.86,.88),.16); p.inputs['Coat Weight'].default_value=1; p.inputs['Coat Roughness'].default_value=.04; p.inputs['Subsurface Weight'].default_value=.2; p.inputs['Subsurface Scale'].default_value=.05; return m
EXTRA['globo']=_globo
def _calco(c,sm_):
    def mk(name): m,nt,p,o=base(name,(1,1,1),.35); t=img(nt,GEN+('fs_' if 0 else 'fl_')+c+'.png'); nt.links.new(t.outputs[0],p.inputs['Base Color']); return m if sm_ else tela(m,nt,p,o,t.outputs[0],False)
    return mk
for c in [*ORD,'mx','ve']: EXTRA['fb_'+c]=_calco(c,True); EXTRA['fs2_'+c]=_calco(c,False)
def losa_voto():
    m=MB(); m.box(LW-.24,RUN+.06,RISE*.55,'marmol',T(0,0,0),b=.03); m.box(LW-.20,.05,.05,'oro',T(0,-RUN/2-.03,RISE*.24),b=.01); return m
def telefono():
    """telefono sin marca; pantalla = plano con textura que cambia"""
    m=MB(); from objetos2 import rbox; rbox(m,.080,.0085,.166,.012,'#0b0c10'); rbox(m,.0815,.0060,.1675,.0125,'acero'); return m
def balcon(r=2.35):
    """descanso redondo de marmol para los bailarines"""
    m=MB(); m.lathe([(0,0),(r,0),(r+.06,-.05),(r+.06,-.22),(r-.05,-.30),(r-.15,-.5),(r-.7,-1.0),(r*.45,-1.9),(r*.18,-2.7),(0,-3.0)],'marmol',72); a=np.linspace(0,2*pi,97)[:-1]; m.tube(np.c_[(r+.05)*np.cos(a),(r+.05)*np.sin(a),np.full(96,-.03)],.05,'oro',8,closed=True); m.tube(np.c_[(r+.05)*np.cos(a),(r+.05)*np.sin(a),np.full(96,-.24)],.05,'oro',8,closed=True); return m
