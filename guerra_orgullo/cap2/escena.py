"""Capitulo 2: aplica estado(t) a la escena de Blender. Reutiliza Olimpo, publico, banderas, islas y bailarines del capitulo 1"""
import sys,os; sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rend import *; import texgen, mundo, paises, json, time; from mundo import *; from mathutils import Matrix; import guion as G_
from guion import estado, ORD
import objetos as OB; from objetos import *
from person import Person, BASES; from dance import local
def setm(o,M): o.matrix_world=Matrix(np.asarray(M).tolist())
class Pais2(paises.Pais):
    def _pr(s):
        super()._pr(); L=[p for p in s.props if p['x']>1 and p['y']<-.5]; s.props=[p for p in s.props if not (p['x']>1 and p['y']<-.5)]; [bpy.data.objects.remove(p['o']) for p in L]     # sin panderos delante del tamborero
    def _ve(s):
        super()._ve(); q=s.props[-1]; q.update(x=1.0,y=-1.45,z=.55); s.O(arepa(),-0.86,-2.10,0,.62,0,rx=30,ped=.22,at=.3,food=True)
    def _mx(s):
        super()._mx(); s.O(chiles(),1.30,-1.35,.02,.86,-6,ped=.22,at=.3,food=True,sway=3); s.props[-1]['humo']=1
    def saluda(s):
        """los bailarines dicen adios con la mano"""
        def f(fn,q,sg):
            def g(t):
                p=dict(fn(t)); p['spine']=(0,0,0); p['head']=(-4,3*sin(t*3),0); p['yaw']=p.get('yaw',0)*.3; p['hand_'+q]=local(p,(sg*(.40+.13*sin(t*8)),-.16,1.84)); p['pole_'+q]=(sg*.9,.1,-.5); p['curl_'+q]=6; p['hdir_'+q]=(sg*.25*sin(t*8),0,1); p['hold_'+q]=0; return p
            return g
        a,b=s.people; return [(a[0],f(a[1],'r',-1)),(b[0],f(b[1],'l',1))]
class Escena:
    def __init__(s,solo=None):
        s.C=[c for c in ('do','pr','ve','mx') if solo is None or c in solo]
        texgen.make(); textures(); more_tex(); mats2(); setup('8')
        s.O=Olimpo(); s.limpia(); s.Q0=s.O.Q.copy(); s.P={c:Pais2(c,Mstage(ang(c))) for c in s.C}; s.B=Bandera('do'); s.BA={c:Bandera(c,3.3,bar=False,name='a') for c in ('do','pr')}
        s.I={c:(isla('pr') if c=='pr' else isla2(c)).obj('isla_'+c) for c in('pr','ve','mx')}; s.IB={c:Bandera(c,3.3,name='i') for c in('pr','ve','mx')}
        s.ojos(); s.cor=corona().obj('corona'); s.mar=marcador0().obj('marcador0'); a,b=caja(); r,h,mi=reloj()
        ped=pedestal().obj('ped'); D={'maleta':maleta().obj('maleta'),'mangu':PR.mangu().obj('mangu_'),'mofongo':PR.pilon().obj('mofongo_'),'tablero':tablero().obj('tablero'),'caja':a.obj('caja'),'tapa':b.obj('tapa'),'sofa':sofa().obj('sofa'),'reloj':r.obj('reloj'),'horario':h.obj('horario'),'minutero':mi.obj('minutero'),'unico':burbuja().obj('unico')}
        def cp(o,n): q=bpy.data.objects.new(n,o.data); bpy.context.scene.collection.objects.link(q); return q
        for i in (1,2,3): D[f'ped{i}']=cp(ped,f'ped{i}')
        bpy.data.objects.remove(ped); q=asta().obj('asta'); D['asta_do']=q; D['asta_pr']=cp(q,'asta2'); q=barra().obj('b1'); D['b1']=q; D['b2']=cp(q,'b2'); q=barra_tapa().obj('tb1'); D['tb1']=q; D['tb2']=cp(q,'tb2')
        g={c:burbuja(c).obj('gb_'+c) for c in('ve','mx')}
        for i,b_ in enumerate(G_.BUR): D[f'bur{i}']=cp(g[b_[5]],f'bur{i}')
        for o in g.values(): bpy.data.objects.remove(o)
        s.D=D; k='#0d1226'; s.pri=Person('primo',g='male',skin='#141b34',lip='#141b34',hair='short',hairc='#090c1a',top=(k,.024,1.9,.012,-.10),bottom=(k,.024,.045,.022),shoe='#090c1a'); s.cel=celular().obj('celular'); s.prim=[*s.pri.objs,s.cel]
        s.oli=[o for o in bpy.data.objects if o.type=='MESH']; n=set(o.name for o in s.oli); s.pl=Playa(); s.ba=BanderaAsta('pr'); s.play=[o for o in bpy.data.objects if o.type=='MESH' and o.name not in n]; s.w=None
    def limpia(s):
        """el cordon dorado del muro no cruza el hueco de los portones"""
        d=s.O.o.data; n=len(d.vertices); V=np.zeros(n*3,np.float32); d.vertices.foreach_get('co',V); V=V.reshape(-1,3); r=np.hypot(V[:,0],V[:,1]); a=np.degrees(np.arctan2(V[:,1],V[:,0])); k=np.zeros(n,bool)
        for g in (11.25,191.25): k|=np.abs((a-g+180)%360-180)<8.7
        k&=(r>25.2)&(r<25.6)&((np.abs(V[:,2]-3.0)<.16)|(np.abs(V[:,2]-.25)<.11)); k|=(np.hypot(V[:,0],V[:,1])>26.4)&(np.hypot(V[:,0],V[:,1])<26.7)&(np.abs(V[:,2]-3.0)<.02)&((np.abs((a-11.25+180)%360-180)<8.7)|(np.abs((a-191.25+180)%360-180)<8.7)); V[k,2]-=3.6; d.vertices.foreach_set('co',V.ravel()); d.update()
    # ---- ojos caricatura del publico: solo se ven cuando la grada entera mira a un lado
    def ojos(s):
        O=s.O; n=len(O.Q); a=np.linspace(0,2*pi,9)[:-1]; V=[]; F=[]; MI=[]
        for sg in (-1,1):
            for r,y,mi in ((.052,-.150,0),(.026,-.160,1)): b=len(V); V+= [[sg*.052+r*cos(x),y,1.665+r*1.15*sin(x)] for x in a]; F+=[[b,b+1,b+2,b+3],[b,b+3,b+4,b+7],[b+4,b+5,b+6,b+7]]; MI+=[mi]*3
        s.oV=np.array(V); s.oM=np.array([m for m in ([0]*8+[1]*8)*2]); F=np.array(F); k=len(V); FF=(F[None]+np.arange(n)[:,None,None]*k).reshape(-1,4); s.oo=mkobj('ojos',np.zeros((n*k,3)),FF,np.zeros((n*k,2)),np.tile(MI,n),np.zeros(len(FF),bool),['#ffffff','#07070c'])
    def ojos_up(s,t,E,mira):
        O=s.O; Q=O.Q; n=len(Q); q=2*pi*t*O.sp+O.ph*.6; act=np.clip(E*1.5-O.fw*.42,0,1.2); jump=np.abs(np.sin(q))*act*.30; sway=.05*np.sin(q*.5+O.ph)*(.3+E); P=np.broadcast_to(s.oV[None],(n,*s.oV.shape)).copy(); P[...,2]*=O.h[:,None]; P[...,0]+=sway[:,None]*P[...,2]+np.where(s.oM==1,1.,0.)[None]*np.asarray(mira).reshape(-1,1)*.022; P[...,2]+=jump[:,None]; O._put(s.oo,P,Q,slice(None))
    def world(s,w):
        if s.w==w: return
        s.w=w
        for o in s.oli: o.hide_render=w!='oli'
        for o in s.play: o.hide_render=w!='playa'
    def aplica(s,t):
        st=estado(t); s.w=None; s.world(st['w']); meta={'blobs':[],'foods':[],'tr':[]}
        p,q,f,g=st['cam']; m=cam(p,q,f,g); meta['cam']=np.asarray(m).tolist(); meta['fov']=float(f); ta=st['ta']
        if st['w']=='negro': return st,meta
        def pais(c,M,te,people=None):
            P=s.P[c]; P.show(True); P.setM(M); o=P.people
            if people: P.people=people
            P.update(t,te); L=P.people; P.people=o
            for pr,fn in L: a=fn(t)['pos']; a=ap(M,[[a[0],a[1],0]])[0]; meta['blobs'].append([*a.tolist(),.34])
            for q_ in P.props:
                if q_['z']<.45: a=ap(M,[[q_['x'],q_['y'],0]])[0]; meta['blobs'].append([*a.tolist(),.32*max(q_['sc'],.7)])
            if te>.4:
                meta['foods']+=[[*x.tolist(),c] for x in P.foods()]
                for q_ in P.props:
                    if q_.get('humo'): meta['foods']+=[[*(M@np.array([q_['x']+dx,q_['y'],1.05,1]))[:3].tolist(),c] for dx in (-.25,.2)]
        if st['w']=='playa':
            for o in s.oli: o.hide_render=True
            s.pl.update(t); z=lambda x,y:OB.hs(x,y); s.ba.show(True); s.ba.update(T(-2.0,5.0,z(-2.0,5.0)-.05),t,1.)
            pais('pr',T(0,3.0,.42),99); return st,meta
        # publico
        O=s.O; Q=s.Q0.copy(); gi=st['giro']; mira=0
        if gi:
            k,a=gi
            if k=='todos': d=np.sin(O.ph*3); Q[:,3]+=np.radians(a)*np.where(d>-.35,1,-1)*(.55+.45*np.abs(d))
            else: d=(np.degrees(Q[:,3])-45+180)%360-180; v=-np.sign(d); Q[:,3]+=np.radians(a*.42)*v; mira=v*(a/95)
        if st['sit']>0: Q[:,2]-=.50*st['sit']*np.clip(1.15-.3*O.fw,.5,1)
        O.Q=Q; O.crowd_update(ta if t<G_.TP else t,st['E']); s.oo.hide_render=gi is None
        if gi: s.ojos_up(t,st['E'],np.broadcast_to(mira,(len(Q),)))
        for c in ORD: O.light(c,st['lit'][c]>.5)
        for c in('do','pr'): O.gate(c,st['gate'][c])
        for P in s.P.values(): P.show(False)
        for c in st['show']: pais('do',Mstage(ang('do')),c[1])
        fl=st['flag'].get('do'); s.B.show(fl is not None)
        if fl: s.B.update(Mstage(ang('do'))@T(0,2.75,4.95+fl['drop']),t,fl['un'],fl['amp'])
        for c in('pr','ve','mx'):
            isl=st['isl'].get(c); v=isl is not None; s.I[c].hide_render=not v; s.IB[c].show(v)
            if v: M=T(*isl[0])@R('z',isl[1]); setm(s.I[c],M); s.IB[c].update(M@T(0,1.9,4.6),t+(.7 if c=='mx' else 0),1.,1.15 if st.get('saluda') else 1.); pais(c,M,99,s.P[c].saluda() if st.get('saluda') else None)
        ob=st['obj']
        if ob.pop('maleta_isla',None): isl=st['isl']['pr']; ob['maleta']=T(*isl[0])@R('z',isl[1])@T(1.62,-1.55,-.02)@R('z',-16)@S(.60)
        for n,o in s.D.items():
            M=ob.get(n); o.hide_render=M is None
            if M is not None: setm(o,M)
        for c in('do','pr'):
            M=ob.get('asta_'+c); s.BA[c].show(M is not None)
            if M is not None: s.BA[c].update(M@T(0,0,4.62),ta+(c=='pr')*1.3,1.,1.15); meta['blobs']+=[[*(M@np.array([x,0,0,1]))[:3].tolist(),.40] for x in (-2,2)]
        for n,r in (('maleta',.95),('caja',.0),('ped1',1.1),('ped2',1.1),('ped3',1.1),('sofa',1.6),('tablero',1.9)):
            if n in ob and r: a=np.asarray(ob[n])[:3,3]; meta['blobs'].append([float(a[0]),float(a[1]),float(a[2]) if n!='tablero' else 0.,r if n!='maleta' else r*float(ob[n][2,2])])
        v='primo' in st
        for o in s.prim: o.hide_render=not v
        if v:
            a=st['primo']; k=st['cong']; sh=.006*np.sin(t*42)*k*exp(-max(t-G_.TNV-.2,0)*3); H=s.pri.B.head['pelvis'][2]; ph=np.array([sh,-.60,1.06-.05*k])
            def pose(_): return dict(pos=(0,-.08,0),yaw=0,dz=.63-H+.012*np.sin(a*3)*(1-k),pel=(-10,0,0),spine=(24-14*k,2*np.sin(a*1.7),0),head=(20-26*k,3*np.sin(a*2.3)*(1-k),0),hand_l=ph+[.055,.03,-.03],hand_r=ph+[-.055,.03,-.03],pole_l=(.8,.3,-.8),pole_r=(-.8,.3,-.8),curl_l=48,curl_r=48,hdir_l=(-.3,-.6,.7),hdir_r=(.3,-.6,.7),foot_l=np.array([.21,-.92,.0]),foot_r=np.array([-.21,-.88,.035*max(0,np.sin(a*9))*(1-k)]),fyaw_l=10,fyaw_r=-10)
            s.pri.update(pose,a); setm(s.cel,T(*ph)@R('x',-28)@S(1.25))
        meta['foods']+=[[*x,'x'] for x in st['foods']]
        c=st['cor']; s.cor.hide_render=c is None
        if c: setm(s.cor,T(*c[0])@R('z',c[2])@S(c[1]))
        c=st['mar']; c=c if isinstance(c,tuple) else None; s.mar.hide_render=c is None
        if c: setm(s.mar,T(*c[0])@R('z',c[2])@S(c[1]))
        return st,meta
