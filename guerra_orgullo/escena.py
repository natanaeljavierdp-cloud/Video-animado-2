"""Aplica estado(t) a la escena de Blender y guarda EXR + metadatos"""
from rend import *; import texgen, mundo, paises, json, sys, time; from mundo import *; from mathutils import Matrix; import guion as G_
from guion import estado, ORD
FILAS=[3,2,3,3,2,3]
def setm(o,M): o.matrix_world=Matrix(M.tolist())
class Escena:
    def __init__(s,solo=None):
        s.C=[c for c in ORD if solo is None or c in solo]
        texgen.make(); textures(); more_tex(); setup('8')
        s.O=Olimpo(); s.P={c:paises.Pais(c,Mstage(ang(c))) for c in s.C}; s.B={c:Bandera(c) for c in ORD}
        s.I={c:isla(c).obj('isla_'+c) for c in('do','pr')}; s.IB={c:Bandera(c,3.3,name='i') for c in('do','pr')}
        s.cor=corona().obj('corona'); s.mar=marcador().obj('marcador')
        s.oli=[o for o in bpy.data.objects if o.type=='MESH']; n=set(o.name for o in s.oli)
        s.M=Mapa(paises.COL); s.MB_={c:Bandera(c,1.,nx=44,bar=False,name='m') for c in ORD}
        s.map=[o for o in bpy.data.objects if o.type=='MESH' and o.name not in n]; s.w=None
        # orden de la formacion: por latitud para que no se crucen
        o=sorted(ORD,key=lambda c:s.M.cen[c][1]); s.form={}; i=0
        for r,k in enumerate(FILAS):
            for c,x in zip(sorted(o[i:i+k],key=lambda c:s.M.cen[c][0]),np.arange(k)-(k-1)/2): s.form[c]=(x,r-2.5)
            i+=k
    def world(s,w):
        if s.w==w: return
        s.w=w
        for o in s.oli: o.hide_render=w!='oli'
        for o in s.map: o.hide_render=w!='map'
    def aplica(s,t):
        st=estado(t); s.world(st['w']); meta={'blobs':[],'foods':[],'tr':[]}
        p,q,f,g=st['cam']; m=cam(p,q,f,g); meta['cam']=np.asarray(m).tolist(); meta['fov']=float(f)
        if st['w']=='map':
            s.M.sea_up(p[0]*.6-4,p[1]+(40 if p[2]<60 else 75),t)
            for c in ORD:
                k=st['on'][c]; on=s.M.on[c]; on.hide_render=bool(k<=0); h=k+.8*np.sin(np.clip(k,0,1)*pi)*(k<1); setm(on,T(0,0,-.55*(1-min(k,1)))@S(1,1,max(h,.01)))
                b=s.MB_[c]; i=ORD.index(c); t0=2.74+.05*i; d=t-t0; b.show(bool(d>0))
                if d>0:
                    a=np.array([*s.M.cen[c],1.5]); k=G_.sm5(d,.18,1.9); x,y=s.form[c]; sh=np.array([x*8.6+.5*np.sin(t*1.3+i),y*6.7-5.2+.5*np.sin(t*1.7+i*2)+34*max(t-5.0,0)**2.2,-52-1.2*(i%3)]); e=ap(np.asarray(m),[sh])[0]
                    a=a+np.array([0,0,16*d**1.6]); pos=a*(1-k)+e*k; W_=(3.0+4.6*k)*back(d/.35)
                    d_=np.asarray(p)-pos; yaw=degrees(atan2(d_[1],d_[0]))+90; H=1/ASP[c]
                    Mb=T(*pos)@R('z',yaw+7*np.sin(t*1.9+i))@R('x',-degrees(atan2(d_[2],np.hypot(d_[0],d_[1])))*.85)@S(W_)@T(0,0,H/2); b.W=1.; b.H=H; b.update(T(),t+i,1.,.30); setm(b.o,Mb); meta['tr'].append([*pos.tolist(),float(W_*H/2),c,float(min(d*3,1))])
            return st,meta
        E=st['E']; s.O.crowd_update(t,E)
        for c in ORD: s.O.light(c,st['lit'][c]>.5)
        for c in('do','pr'): s.O.gate(c,st['gate'][c])
        sh=dict(st['show']); cp=np.asarray(p); fw=G_.sm(0) if 0 else (np.asarray(q)-cp); fw=fw/np.linalg.norm(fw)
        def vis(c,r): 
            v=G_.loc(c,(0,0,2),r)-cp; return v@fw/np.linalg.norm(v)>.62 or np.linalg.norm(v)<6
        for c in ORD:
            fl=st['flag'].get(c); v=fl is not None and vis(c,20); s.B[c].show(bool(v))
            rk=st.get('ring',0)
            if rk>0:
                i=NAMES.index(c); v=True; s.B[c].show(True); A=G_.loc(c,(0,2.75,4.95),G_.RS); h=radians(ang(c)); B_=np.array([13.3*np.cos(h),13.3*np.sin(h),28.5+(st['ringup'] if c not in('do','pr') else 0)]); kk=1-(1-rk)**1.0; pos=A*(1-kk)+B_*kk+np.array([0,0,5*np.sin(pi*kk)]); d_=cp-pos; y1=degrees(atan2(d_[1],d_[0]))+90; y0=ang(c)-90; dy=(y1-y0+180)%360-180; el=degrees(atan2(d_[2],np.hypot(d_[0],d_[1])))
                s.B[c].update(T(*pos)@R('z',y0+dy*kk)@R('x',-el*.7*kk)@S(1+.24*kk)@T(0,0,1.1*kk),t+i*1.7,1.,.7)
            elif v: s.B[c].update(Mstage(ang(c))@T(0,2.75,4.95+fl['drop']),t+ORD.index(c)*1.7,fl['un'],fl['amp'])
        for c in s.C:
            P=s.P[c]; isl=st['isl'].get(c); v=(c in sh and vis(c,G_.RS)) or isl is not None; P.show(bool(v))
            if not v: continue
            if isl is not None: pos,rz,adv=isl; M=T(*pos)@R('z',rz); P.setM(M); te=99
            else: M=Mstage(ang(c)); P.setM(M); te=sh[c]
            P.update(t,te); z0=M[2,3]
            for pr,fn in P.people: a=fn(t)['pos']; a=ap(M,[[a[0],a[1],0]])[0]; meta['blobs'].append([*a.tolist(),.34])
            for q_ in P.props:
                if q_['z']<.45: a=ap(M,[[q_['x'],q_['y'],0]])[0]; meta['blobs'].append([*a.tolist(),.32*max(q_['sc'],.7)])
            if te>.5: meta['foods']+=[[*x.tolist(),c] for x in P.foods()]
        for c in('do','pr'):
            isl=st['isl'].get(c); v=isl is not None; s.I[c].hide_render=not v; s.IB[c].show(v)
            if v: M=T(*isl[0])@R('z',isl[1]); setm(s.I[c],M); s.IB[c].update(M@T(0,1.9,4.6),t,1.,1.)
        c=st['cor']; s.cor.hide_render=c is None
        if c: setm(s.cor,T(*c[0])@R('z',c[2])@S(c[1]))
        c=st['mar']; s.mar.hide_render=c is None
        if c: setm(s.mar,T(*c[0])@R('z',c[2])@S(c[1]*.98))
        return st,meta
