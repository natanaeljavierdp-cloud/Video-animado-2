"""Monta cada tierra con su guerrero y sus vecinos, mapas de sombra y render por fotograma"""
from rend import *; import guion as G, guerreros as GR, lugares as LU, kit as K, coreos as CO
from geo import *; from mathutils import Matrix
import numpy as np, sys, json, time, cv2
from geo_np import mirada
NAC=dict(taino='#8f5c3a',azteca='#8a5634',maya='#8d5836',inca='#8a5433',guarani='#94603c',mapuche='#935e3f',caribe='#8f5636',muisca='#925f3e')
ROPA=dict(taino=['t_v1','t_v2'],azteca=['a_v1','a_v2'],maya=['m_v1','m_v2'],inca=['i_v1','i_v2'],guarani=['g_v1','g_v2'],mapuche=['p_v1','p_v2'],caribe=['c_v1','c_v2'],muisca=['u_v1','u_v2'])
COLV=dict(taino=('#d8c9a4','#a8482a'),azteca=('#e4dac2','#1f6a6a'),maya=('#e0d4b4','#8a2a1c'),inca=('#9c3a28','#d8a630'),guarani=('#cdb98a','#7a3018'),mapuche=('#2c2826','#7a1f1c'),caribe=('#d0b888','#a83a20'),muisca=('#e0d4b8','#8a2f1e'))
def vecino(n,k,carga=False,manta=False):
    """vecino del pueblo: tunica o falda de algodon con franja"""
    a,b=COLV[n]; ma=f'vec_{n}{k}'
    if ma not in GR.MATS: GR.filas(ma,[(.3,b),(.4,a,b,k%4,72),(.3,b),(3,a)],k=.6)
    r=dict(GR.RAS[n]); r['mm']=.4
    def acc(s): s.proxy('hair/long01' if n not in('inca','taino','guarani') else ('hair/short01' if n=='inca' else 'hair/junglebookhair'),mat='h_v'+n,tint='#1d1714',cut=1.38); g=s.cabeza(GR.hc(s)[2]+.049,GR.hc(s)[2]+.032,out=.017); s.cinta(g,.022,ma,'head',uvs=(8,.3))
    cub=n in('inca','muisca','mapuche','maya','azteca') or k%2
    sk=GR.piel('piel_v'+n,GR.base('male','x',**r),'young_asian_male',NAC[n])
    p=GR.Fig(f'vec{n}{k}','male','x',skin=sk,shoe=None,hair='none',body=r,acc=acc,top=(ma,.020,.75,.0,-.02) if cub else ('#00000000' and ma,.014,.12,-.14,-.02),skirt=[dict(r=.235,length=.80 if n in('muisca','mapuche') else .52,folds=7,amp=.012,mat=ma,waist=.10,uvs=(4,1),nt=72,nh=12,off=.02)]); return p
def hornea(objs,name,M=None):
    """une objetos en una malla fija (copias para grupos lejanos)"""
    m=[];V=[];Fs=[];U=[];Mi=[];n=0
    for o in objs:
        me=o.data; a=np.zeros(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',a); v=a.reshape(-1,3); mw=np.array(o.matrix_world); v=v@mw[:3,:3].T+mw[:3,3]; q=len(me.polygons); st=np.zeros(q,np.int32); tt=np.zeros(q,np.int32); mi=np.zeros(q,np.int32); lo=np.zeros(len(me.loops),np.int32); me.polygons.foreach_get('loop_start',st); me.polygons.foreach_get('loop_total',tt); me.polygons.foreach_get('material_index',mi); me.loops.foreach_get('vertex_index',lo); uv=np.zeros(len(lo)*2,np.float32); me.uv_layers[0].uv.foreach_get('vector',uv); uv=uv.reshape(-1,2)
        F=np.full((q,4),-1); Uq=np.zeros((q,4,2),np.float32)
        for k in range(4): j=tt>k; F[j,k]=lo[st[j]+k]; Uq[j,k]=uv[st[j]+k]
        mm=[]; 
        for x in me.materials:
            if x.name not in m: m.append(x.name)
            mm.append(m.index(x.name))
        V.append(v); Fs.append(np.where(F<0,-1,F+n)); U.append(Uq); Mi.append(np.array(mm)[mi]); n+=len(v)
    V=np.concatenate(V); 
    if M is not None: V=V@M[:3,:3].T+M[:3,3]
    F=np.concatenate(Fs); return mkobj(name,V,F,None,np.concatenate(Mi),np.ones(len(F),bool),m,cornerUV=np.concatenate(U))
def copia(o,M,name=None): c=bpy.data.objects.new(name or o.name+'_c',o.data); bpy.context.scene.collection.objects.link(c); c.matrix_world=Matrix(np.asarray(M).tolist()); return c
def aligera(o,r):
    """reduce poligonos para figuras lejanas"""
    md=o.modifiers.new('d','DECIMATE'); md.ratio=r; dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=me; return o
# ------------ mapas de sombra: profundidad vista desde el sol
class Sombra:
    def __init__(s,d,c,R_,n=3072,name='s'):
        s.d=nz(d); s.c=np.asarray(c,float); s.R=R_; s.n=n; s.H=max(R_*3,240); s.M=look(s.c+s.d*s.H,s.d); s.name=name
    def render(s,fn):
        sc=bpy.context.scene; r=sc.render; old=(r.resolution_x,r.resolution_y,sc.display.render_aa); o=sc.camera; mw=o.matrix_world.copy(); o.data.type='ORTHO'; o.data.ortho_scale=2*s.R; o.matrix_world=Matrix(s.M.tolist()); r.resolution_x=r.resolution_y=s.n; sc.display.render_aa='OFF'; _,z=shot(f'/dev/shm/som{os.getpid()}.exr'); o.data.type='PERSP'; o.matrix_world=mw; r.resolution_x,r.resolution_y,sc.display.render_aa=old; np.savez(fn,z=np.minimum(z,s.H*3).astype(np.float32),M=s.M,R=s.R)
def sombra_figura(V,d,c,R_=2.6,n=420):
    """sombra propia del guerrero, por salpicado de vertices"""
    M=look(np.asarray(c,float)+nz(d)*20,d); q=(V-M[:3,3])@M[:3,:3]; x=((q[:,0]/R_*.5+.5)*n).astype(int); y=((.5-q[:,1]/R_*.5)*n).astype(int); k=(x>=0)&(y>=0)&(x<n)&(y<n); z=np.full((n,n),99.,np.float32); np.minimum.at(z,(y[k],x[k]),-q[k,2]); z=cv2.erode(z,np.ones((5,5))); return M,R_,z
_den={}
def densa(o):
    """puntos seguidos a lo largo de las aristas largas (armas)"""
    if o.name not in _den:
        me=o.data; a=np.zeros(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',a); v=a.reshape(-1,3); e=np.zeros(len(me.edges)*2,np.int32); me.edges.foreach_get('vertices',e); e=e.reshape(-1,2); l=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1); o_=[v]
        for i in np.where(l>.012)[0]: k=np.linspace(0,1,int(l[i]/.008)+2)[1:-1,None]; o_.append(v[e[i,0]]*(1-k)+v[e[i,1]]*k)
        _den[o.name]=np.concatenate(o_)
    return _den[o.name]
def verts(objs,arm=()):
    o_=[]
    for o in objs:
        if o in arm: m=np.array(o.matrix_world); o_.append(densa(o)@m[:3,:3].T+m[:3,3]); continue
        a=np.zeros(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',a); m=np.array(o.matrix_world); o_.append(a.reshape(-1,3)@m[:3,:3].T+m[:3,3])
    return np.concatenate(o_)
OBT=.5   # obturador: medio fotograma
def campo(V0,V1,c0,M1,fv,w=270,h=480):
    """velocidad en pantalla del guerrero (pixeles por obturador), por salpicado"""
    def pr(V,M,f): q=(V-M[:3,3])@M[:3,:3]; z=np.maximum(-q[:,2],.05); k=h/2/np.tan(np.radians(f)/2); return w/2+q[:,0]/z*k,h/2-q[:,1]/z*k,z
    x0,y0,_=pr(V0,mirada(*c0),c0[2]); x1,y1,z=pr(V1,M1,fv); i,j=x1.astype(int),y1.astype(int); k=(i>=0)&(j>=0)&(i<w)&(j<h); o=np.zeros((h,w,3),np.float32); r=np.argsort(-z[k]); i,j=i[k][r],j[k][r]; o[j,i,0]=((x1-x0)[k][r])*4; o[j,i,1]=((y1-y0)[k][r])*4; o[j,i,2]=1; return o.astype(np.float16)
class Escena:
    def __init__(s,res=(1080,1920),aa='8',out='/tmp/w/esc/'): s.res,s.aa,s.out=res,aa,out; os.makedirs(out,exist_ok=True); s.act=None
    def limpia(s):
        setup(s.aa,s.res)
        for c in (bpy.data.meshes,bpy.data.materials,bpy.data.images,bpy.data.cameras,bpy.data.lights,bpy.data.curves,bpy.data.hair_curves):
            for x in list(c): c.remove(x)
        setup(s.aa,s.res)
    def pueblo(s,n,gente=True):
        s.limpia(); _den.clear(); t0=time.time(); LU.mats2(); L=s.L=getattr(LU,n)(); print(n,'terreno',round(time.time()-t0,1)); s.anim=[]
        for i,a in enumerate(L.anim):
            o=a['mb'].obj(f'{n}_an{i}'); p=list(a['p']); 
            if a['tipo']=='llama': p[2]=L.z(p[0],p[1])
            s.anim.append((o,a,np.array(p,float),i*1.7))
        s.g=CO.arma(GR.Guerrero(n),n,G.T0[n]); s.vec=[]
        if gente: s.vecinos(n)
        s.act=n; amb=G.AMB[n]; d=G.dirs(*amb['sol'])
        for o in s.g.objs()+[v[0].obj for v in s.vec]: o.hide_render=True
        for v in s.vec: [setattr(o,'hide_render',True) for o in v[0].objs]
        s.anima(G.T0[n]+1.5); Sombra(d,(0,14,0),34,4096).render(s.out+n+'_s0.npz'); Sombra(d,(0,110,0),190,4096).render(s.out+n+'_s1.npz')
        for o in s.g.objs(): o.hide_render=False
        for v in s.vec: [setattr(o,'hide_render',False) for o in v[0].objs]
        json.dump(dict(fuego=L.fuego,humo=L.humo,aves=L.aves,spray=L.spray),open(s.out+n+'.json','w'),default=float); print(n,'listo',round(time.time()-t0,1),sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
    def vecinos(s,n):
        L=s.L; r=np.random.RandomState(len(n)); t0=G.T0[n]; sp=VEC[n]; figs=[vecino(n,k) for k in range(2)]
        # quietos (copias horneadas)
        ho=[]
        for k,(f,br) in enumerate(((figs[0],GR._b(GR.LADO_R,GR.LADO_L)),(figs[1],GR._b(((-.16,-.30,1.02),(.6,-.7,.2),0,(-.7,.5,-.6),40),((.18,-.30,1.0),(-.6,-.7,.2),0,(.7,.5,-.6),40))))): f.update(GR.marcha(f.B,0,br),3.+k); ho.append(aligera(hornea(f.objs,f'q{k}'),.35)); ho[-1].hide_render=True
        for i,(x,y,rt) in enumerate(sp['quietos']): c=copia(ho[i%2],T(x,y,L.z(x,y))@R('z',rt)@S(r.uniform(.93,1.02))); c.hide_render=False
        for i,(x,y,rt) in enumerate(sp['andan'][:2]):
            f=figs[i]; br=GR._b(GR.LADO_R,GR.LADO_L,.16); f0=GR.marcha(f.B,t0+60,br,(0,0),rt); p0=np.array(f0(t0+1.6)['pos']); off=np.array([x,y])-p0[:2]
            def ex(o,t):
                for q in ('pos','foot_l','foot_r'): p=o[q]=np.asarray(o[q],float); 
                z=L.z(o['pos'][0],o['pos'][1]); 
                for q in ('pos','foot_l','foot_r','hand_l','hand_r'): 
                    if o.get(q) is not None: o[q]=np.asarray(o[q],float)+[0,0,z]
            s.vec.append((f,GR.marcha(f.B,t0+60,br,tuple(off),rt,ex)))
        for (o,a,p,ph) in list(s.anim):
            if a['tipo']=='flota': c=copia(ho[1],np.eye(4)); c.hide_render=False; s.anim.append((c,dict(a,tipo='remero'),p,ph))
        for f in figs[len(sp['andan'][:2]):]: [setattr(o,'hide_render',True) for o in f.objs]
        for i in range(len(sp['andan'][:2]),2): s.vec.append((figs[i],None))
        for f,fn in s.vec:
            if fn is None: [bpy.data.objects.remove(o) for o in f.objs]
        s.vec=[v for v in s.vec if v[1] is not None]
    def anima(s,t):
        for o,a,p,ph in s.anim:
            if a['tipo']=='llama': M=T(*p)@R('z',a['rot']+3*np.sin(t*.8+ph))@R('x',1.5*np.sin(t*1.1+ph))
            else:
                w=a.get('olas',1.); v=a.get('v',.25); rt=radians(a['rot']); q=(t-G.T0.get(s.act or 'taino',0))*v; M=T(p[0]+sin(rt)*q,p[1]-cos(rt)*q,p[2]+.025*w*np.sin(t*1.3+ph))@R('z',a['rot'])@R('y',1.2*w*np.sin(t*1.1+ph))@R('x',.7*w*np.sin(t*.9+ph))
                if a['tipo']=='remero': M=M@T(0,.9,-.52)
            o.matrix_world=Matrix(M.tolist())
    def cuadro(s,t,fn):
        n,a,b=G.esc(t)
        if n!=s.act: s.pueblo(n)
        arm=[o.obj for o in s.g.armas]; dd=OBT/24; s.g.update(t-dd); s.g.p.pose; V0=verts(s.g.objs(),arm)
        s.g.update(t); [f.update(p,t) for f,p in s.vec]; s.anima(t); amb=G.AMB[n]; pos,tg,fv,ro=G.CAM[n](t); M=mirada(pos,tg,fv,ro); o=bpy.context.scene.camera; o.matrix_world=Matrix(M.tolist()); o.data.lens=18/np.tan(np.radians(fv)/2)
        d=G.dirs(*amb['sol']); luces(M,d,amb['sc'],amb['amb'],amb['cielo'],rim=(G.dirs(amb['relaz'],22),amb['rel'],(.05,.05,.05),.25),gnd=amb['suelo']); im,z=shot(fn+'.exr'); V=verts(s.g.objs(),arm); c=s.g.p.pose['pos']; mv=campo(V0,V,G.CAM[n](t-dd),M,fv); per=s.g.p; H=per.B.head; ch=lambda b,q:per.X[b]+per.Rb[b]@(np.asarray(q,float)-H[b]); oro=np.array([ch('spine_03',(0,-.17,1.275)),ch('head',(0,-.17,H['head'][2]+.16)),ch('lowerarm_r',H['hand_r'])]); Ms,Rs,zs=sombra_figura(V,d,c+np.array([0,0,1.]))
        lo,hi=V.min(0),V.max(0); np.savez(fn+'.npz',cam=M,fov=fv,sM=Ms,sR=Rs,sz=zs.astype(np.float16),t=t,lo=lo,hi=hi,pos=c,mv=mv,oro=oro); return im,z
VEC=dict(
 taino=dict(quietos=[(-6.6,12.2,-40),(-4.4,18.8,60),(-9,32,30),(-13,36,-60),(-12,28,140),(3.6,14.2,-100),(-25,38,20),(-22,45,-30),(1.2,20.4,80)],andan=[(-3.2,17,150),(-8.4,22,-20)]),
 azteca=dict(quietos=[(-3.8,22,20),(-3.2,23,-50),(3.6,30,-20),(-6,56,0),(4,62,30),(9,58,-40),(-13,66,10),(14,70,0),(-2,80,0),(3,88,20),(-14,9,60),(14,16,-60),(-22,20,90),(-1.5,50,30),(1.8,47,-20),(-8,72,0),(7,78,0)],andan=[(2.6,19,2),(-2.2,33,178)]),
 maya=dict(quietos=[(5.4,14,-60),(4.4,30,20),(-4.8,32,-10),(1.2,38,0),(-1.6,41,30),(-7,14,40),(9.5,26,-40),(8,44,0),(3.2,48,0),(-9.4,21,60)],andan=[(1.6,21,0),(-1.8,27,170)]),
 inca=dict(quietos=[(-3.2,13.4,40),(2.4,9.2,-120),(-3.2,23,20),(2.2,28,-20),(-1.4,29,0),(11.,16,-60),(13.4,22,-90),(-14,28.5,20)],andan=[(.9,19,0),(-1.6,22,175)]),
 guarani=dict(quietos=[(3.7,11.6,-20),(1.6,10.6,60),(-5.3,17.6,-40),(6.2,13.4,-60),(1.6,23.4,160),(-5.8,24,150),(-10,17,40),(8.6,7.6,-30)],andan=[(.2,16,10),(-2.6,13.4,-150)]),
 mapuche=dict(quietos=[(4.1,10.3,-30),(-3.7,13.8,30),(2.5,10.6,50),(-10,19,10),(5.2,18.6,-50),(1.4,33,0),(3.4,41.5,120),(11.8,10,-60)],andan=[(.6,17,5),(-.9,22,-170)]),
 caribe=dict(quietos=[(3.4,16.8,-40),(1.7,17,60),(4.1,13.6,30),(1.6,23,170),(-1.2,24.5,150),(5.4,27,-20),(-.8,31,100),(10.6,13.4,-40)],andan=[(1.8,20,8),(3.0,26,-170)]),
 muisca=dict(quietos=[(-5.2,15.9,-20),(-9.6,21.6,60),(5.0,14.2,-20),(3.5,14.6,40),(-10.4,28,0),(6.1,20.6,-60),(2.1,31,10),(-15,20.4,30),(10,18.4,-40)],andan=[(.9,18,5),(-.4,24.6,-172)]))
