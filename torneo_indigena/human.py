"""Cuerpo base CC0 (MakeHuman/MPFB) + esqueleto + piel lineal en numpy."""
import numpy as np, gzip, json, cv2, os
from geo import *
D='/tmp/w/any/x/anny/data/mpfb2/'
def load_obj():
    V=[];VT=[];F=[];FT=[]
    for l in open(D+'3dobjs/base.obj'):
        p=l.split()
        if not p: continue
        if p[0]=='v': V.append([float(x) for x in p[1:4]])
        elif p[0]=='vt': VT.append([float(x) for x in p[1:3]])
        elif p[0]=='f':
            a=[q.split('/') for q in p[1:]]; 
            F.append([int(q[0])-1 for q in a]+[-1]*(4-len(a))); FT.append([int(q[1])-1 for q in a]+[0]*(4-len(a)))
    return np.array(V),np.array(VT),np.array(F),np.array(FT)
V0,VT,F0,FT0=load_obj()
def tgt(n,w=1.0):
    o=np.zeros_like(V0)
    with gzip.open(D+'targets/'+n+'.target.gz','rt') as f:
        for l in f:
            p=l.split()
            if len(p)==4 and p[0][0]!='#': o[int(p[0])]=[float(x) for x in p[1:]]
    return o*w
RIG=json.load(open(D+'rigs/standard/rig.game_engine.json')); RIG=RIG.get('bones',RIG)
WJ=json.load(open(D+'rigs/standard/weights.game_engine.json'))['weights']
GR=json.load(open(D+'mesh_metadata/basemesh_vertex_groups.json'))
BN=list(WJ.keys()); BI={b:i for i,b in enumerate(BN)}
W=np.zeros((len(V0),len(BN)),np.float32)
for b,l in WJ.items():
    if not l: continue
    a=np.array(l); W[a[:,0].astype(int),BI[b]]=a[:,1]
W/=W.sum(1,keepdims=True)+1e-9
def grp(n):
    m=np.zeros(len(V0),bool)
    for a,b in GR[n]: m[a:b+1]=True
    return m
def shape(g,race='asian',musc='maxmuscle',wei='averageweight',prop=1.0,mix=None,tg=None,mm=.6,edad=0.):
    """mix: {raza:peso}; tg: {objetivo:peso} rasgos propios de cada figura; mm: mezcla de musculatura"""
    k0=f'{g}-young-averagemuscle-{wei}'; k=f'{g}-young-{musc}-{wei}'
    v=V0.copy()
    for r,w in (mix or {race:1.}).items(): v=v+tgt(f'macrodetails/{r}-{g}-young',w*(1-edad))+(tgt(f'macrodetails/{r}-{g}-old',w*edad) if edad else 0)
    v=v+tgt(f'macrodetails/universal-{k0}',1-mm)+tgt(f'macrodetails/universal-{k}',mm)+tgt(f'macrodetails/proportions/{k0}-idealproportions',prop*.8)
    for n,w in (tg or {}).items():
        if n[:2]=='*/': n1=n[2:]; d,f=n1.split('/'); v=v+tgt(f'{d}/l-{f}',w)+tgt(f'{d}/r-{f}',w)
        else: v=v+tgt(n,w)
    return np.c_[v[:,0],-v[:,2],v[:,1]]*.1
class Base:
    def __init__(s,g,race='caucasian',height=1.7,**k):
        P=shape(g,race,**k); body=grp('body'); z0=P[body,2].min(); h=P[body,2].max()-z0
        s.P=(P-[0,0,z0])*(height/h); s.g=g
        s.head={};s.tail={}
        for b,d in RIG.items():
            for e,o in (('head',s.head),('tail',s.tail)):
                x=d[e]
                if x['strategy']=='CUBE': q=s.P[grp(x['cube_name'])].mean(0)
                elif x['strategy']=='VERTEX': q=s.P[x['vertex_index']]
                else: q=s.P[x['vertex_indices']].mean(0)
                o[b]=q
        # normales en reposo
        F=F0; n=np.zeros_like(s.P); a,b,c=s.P[F[:,0]],s.P[F[:,1]],s.P[F[:,2]]; fn=np.cross(b-a,c-a)
        for k_ in range(4):
            ok=F[:,k_]>=0; np.add.at(n,F[ok,k_],fn[ok])
        s.N=nz(n)
        t=grp('body')[F0[:,0]]; ctr=s.P[body].mean(0)
        if ((s.P[body]-ctr)*s.N[body]).sum()<0: s.N*=-1; s.flip=True
        else: s.flip=False
