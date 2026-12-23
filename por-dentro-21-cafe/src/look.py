"""compone un fotograma de una toma a HDR lineal"""
import sys,os,pickle,numpy as np,cv2;sys.path.insert(0,os.path.dirname(__file__))
import comp as C,scenes as A;from stage import unpack
R0=os.path.join(os.path.dirname(__file__),'..');_b={}
def frame(n,f):
    g=unpack(pickle.load(open(f'{R0}/gb/{n}/{f:05d}.pk','rb')));m=g['meta'];L=C.default_look(**m['look']);t=m['t']
    if isinstance(L['fog'],str):L['fog']=A.FOGS[L['fog']]
    if 'bk' in L:
        q=L['bk']
        if q[0] not in _b:_b[q[0]]=A.back(q[0])
        L['back']=A.backview(_b[q[0]],q[1],q[2],sc=q[3])*L.get('dark',1.)
    if n in('s08','s13'):   # sol más suave en la lámina de agua: sin reflejos quemados
        for _,ov in g.get('over',[]):ov['look']=dict(sunc=(.55,.45,.33),wet=0.)
    I,inf=C.render(g,L,t);I=np.minimum(I,L.get('clip',5.));I=C.dof(I,inf,L);I=C.rays(I,inf,L,t);return I,inf,L,m
if __name__=='__main__':
    import glob
    out=[];
    for n in sys.argv[2].split(','):
        for p in sorted(glob.glob(f'{R0}/gb/{n}/*.pk')):
            f=int(os.path.basename(p)[:5]);I,inf,L,m=frame(n,f);o=C.finish(I,L,f);o=o.copy()
            for k,v in m['an'].items():
                if v:cv2.circle(o,(int(v[0]),int(v[1])),12,(255,0,255),3);cv2.putText(o,k,(int(v[0])+14,int(v[1])),0,1,(255,0,255),2)
            cv2.putText(o,f'{n} {f/24:.2f}',(20,1890),0,1.5,(255,255,255),4);out.append(cv2.resize(o,(540,960),interpolation=cv2.INTER_AREA))
    c=int(sys.argv[3]) if len(sys.argv)>3 else 4
    while len(out)%c:out.append(np.zeros_like(out[0]))
    cv2.imwrite(sys.argv[1],np.vstack([np.hstack(out[i:i+c]) for i in range(0,len(out),c)])[...,::-1])
