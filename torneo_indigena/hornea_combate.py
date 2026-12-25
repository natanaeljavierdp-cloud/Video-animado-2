"""trayectorias, golpes y pisadas de cada coreografia -> combate.json (lo usan camara, polvo, rotulos y sonido)"""
from rend import *; import guerreros as GR, coreos as C, json; from scipy.ndimage import gaussian_filter1d
O={}
for n in C.CO:
    setup('5',(64,64)); g=GR.Guerrero(n); co=C.CO[n](); C.arma(g,n,0.,co=co); per=g.p; dt=1/120; T_=np.arange(0,4.4,dt); P=[];TIP=[]; Lz=C.LARGO.get(n,.5)
    for t in T_:
        p=g.fn(float(t)); per.solve(p); per.pose=p; P.append([p['pos'][0],p['pos'][1],p['dz']]); m=per.palma('r')[0]; TIP.append(m+per.wp[1]*(Lz-p['_g']) if n!='guarani' else per.palma('l')[0])
    P=gaussian_filter1d(np.array(P),.09/dt,axis=0,mode='nearest'); TIP=np.array(TIP); v=np.linalg.norm(np.gradient(TIP,dt,axis=0),axis=1); v=gaussian_filter1d(v,3); pk=[i for i in range(1,len(v)-1) if v[i]>=v[i-1] and v[i]>v[i+1] and v[i]>4.2]
    ev=[]
    for q in 'lr':
        A=co.pies[q]
        for a,b in zip(A,A[1:]): ev.append([round(co.m2v(b[0]),3),b[2],b[3],float(b[6]) if len(b)>6 else 0.,round(float(np.hypot(b[2]-a[2],b[3]-a[3])),2)])
    O[n]=dict(HV=round(co.HV,3),t=[round(float(x),3) for x in T_[::5]],p=np.round(P[::5],4).tolist(),silbos=[[round(float(T_[i]),3),round(float(v[i]),1)] for i in pk],pasos=sorted(ev),golpes=dict(taino=[],caribe=[[co.m2v(.88),.8]],inca=[[co.m2v(.64),.4]],guarani=[[co.m2v(.33),.35]]).get(n,[]))
    print(n,O[n]['HV'],O[n]['silbos'],O[n]['pasos'])
json.dump(O,open('combate.json','w'))
