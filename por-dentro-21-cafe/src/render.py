import sys,os,time,pickle,numpy as np;sys.path.insert(0,os.path.dirname(__file__))
from stage import *;import shots,geo as G
R0=os.path.join(os.path.dirname(__file__),'..')
def anchors2d(fr,g):
    f=g['res'][1]/2/np.tan(np.radians(g['fov'])/2);o={}
    for k,p in fr.get('anchors',{}).items():
        v=np.asarray(g['R']).T@(np.asarray(p,float)-g['e']);o[k]=(g['res'][0]/2+f*v[0]/-v[2],g['res'][1]/2-f*v[1]/-v[2],-v[2]) if v[2]<-1e-3 else None
    return o
def gb(S,sc,t,k):
    fr=sc.frame(t,k);c=dict(eye=fr['eye'],tgt=fr['tgt'],fov=fr['fov'],roll=fr['roll'],near=fr['near'],far=fr['far']);sm=fr.get('sm')
    if fr.get('dynsm'):sm=S.shadow(fr['look']['sun'],*fr['dynsm'])
    elif sm is None and fr.get('statsm'):
        if not hasattr(sc,'_sm'):sc._sm=S.shadow(fr['look']['sun'],*fr['statsm'])
        sm=sc._sm
    ov=[(S.gbuffer(**c,only=n),d) for n,d in fr.get('over',[])]
    for n,_ in fr.get('over',[]):
        for q in n:S.show(q,False)
    g=S.gbuffer(**c)
    for n,_ in fr.get('over',[]):
        for q in n:S.show(q,True)
    if ov:g['over']=ov
    g['sm']=sm;g['meta']=dict(look=fr['look'],an=anchors2d(fr,g),t=t,puff=fr.get('puff'));return g
if __name__=='__main__':
    SH=shots.make();names=sys.argv[1].split(',');step=int(sys.argv[2]) if len(sys.argv)>2 else 1;pick=[float(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else None
    for n in names:
        mk,a,b=SH[n];t0=time.time();sc=mk();S=Stage(aa=sc.aa);sc.build(S);print(n,'build',round(time.time()-t0,1),'polys',sum(len(o.data.polygons) for o in S.objs.values()),flush=True)
        os.makedirs(f'{R0}/gb/{n}',exist_ok=True);f0=max(0,int(np.floor((a-shots.HAND)*24)));f1=min(shots.N,int(np.ceil((b+shots.HAND)*24)));fs=range(f0,f1,step) if pick is None else [int((a+(b-a)*p)*24) for p in pick];T=[]
        for f in fs:
            p=f'{R0}/gb/{n}/{f:05d}.pk'
            if os.path.exists(p) and pick is None and '-f' not in sys.argv:continue
            t1=time.time();t=f/24;g=gb(S,sc,t,np.clip((t-a)/(b-a),-.1,1.1));T1=time.time()-t1
            with open(p+'~','wb') as h:pickle.dump(pack(g),h)
            os.rename(p+'~',p);T.append(time.time()-t1)
            if len(T)%40==1:print(n,f,'render %.2f total %.2f'%(T1,T[-1]),flush=True)
        if T:print(n,'media %.2f max %.2f'%(np.mean(T),max(T)),flush=True)
