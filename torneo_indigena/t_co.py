# hoja de movimiento: python t_co.py nombre [t0 t1 paso] [cam x y z]
from rend import *; import guerreros as GR,sys,cv2,time
from geo import *; import coreos as C
n=sys.argv[1]; a=[float(x) for x in sys.argv[2:]]; g=GR.Guerrero.__new__(GR.Guerrero)
import os; RX,RY,FV=[int(x) for x in os.environ.get('RES','250,400,40').split(',')]; setup('5',(RX,RY)); t_=time.time(); g=GR.Guerrero(n); co=C.CO[n](); C.arma(g,n,0.,co=co); DU=dict(taino=4.2,azteca=2.62,maya=3.9,inca=3.68,guarani=3.08,mapuche=3.1,caribe=3.76,muisca=3.08)[n]
t0,t1,dt=(a+[0,min(co.HV+.75,DU),1/12][len(a):])[:3]; cp=a[3:6] or (0.6,-5.2,1.35); T_=np.arange(t0,t1+1e-6,dt)
gr=MB(); 
for k in range(-6,7): gr.box(.012,8,.004,'#5a6a7a',T(k*.5,0,-.004)); gr.box(8,.012,.004,'#5a6a7a',T(0,k*.5,-.004))
gr.obj('suelo'); o=[]; print('HV %.2f'%co.HV)
def seg2(p,q,a,b):
    u=np.linspace(0,1,40)[:,None]; P=p+(q-p)*u; ab=b-a; k=np.clip(((P-a)@ab)/(ab@ab),0,1)[:,None]; d=np.linalg.norm(P-a-ab*k,axis=1); return d.min(),u[d.argmin(),0]
mal=[]; PZ=[]
def verts_min(): return 0
for t in T_:
    g.update(t); X=g.p.X; x,y=g.p.pose['pos'][:2]; M=cam((cp[0]+x*.6,cp[1]+y*.6,cp[2]),(x*.6,y*.6,1.05),FV); luces(M); im,z=shot(os.environ.get('SHM','/dev/shm/f.exr')); XP='/tmp/x_'+n+'.png'; save(im,XP); q=cv2.imread(XP); cv2.putText(q,f'{t:.2f} m{g.p.pose["_m"]:.2f}',(4,16),0,.45,(80,255,255),1); o.append(q)
    # comprobaciones: palma en el arma, arma-cuerpo, pies
    P,d=g.p.wp; e=np.linalg.norm(g.p.palma('r')[0]-P); m=np.array(g.armas[0].obj.matrix_world); me=g.armas[0].obj.data; Lz=max(v.co.z for v in me.vertices) if t==T_[0] else Lz; p0,p1=m[:3,3],m[:3,3]+m[:3,2]*Lz; s=f'{t:.2f}'; bad=''; PZ.append(verts_min())
    if e>.07: bad+=f' mano_r {e:.2f}'
    if g.p.lgw>.9: 
        c=g.p.palma('l')[0]; e=np.linalg.norm(np.cross(c-m[:3,3],m[:3,2])); bad+=f' mano_l {e:.2f}' if e>.03 else ''
    for nm,a_,b_,r in (('torso',X['pelvis'],X['neck_01']+[0,0,-.06],.15),('cabeza',X['head']+[0,0,.02],X['head']+g.p.Rb['head']@np.array([0,-.02,.17]),.115),('musloL',X['thigh_l'],X['calf_l'],.075),('musloR',X['thigh_r'],X['calf_r'],.075),('piernaL',X['calf_l'],X['foot_l'],.05),('piernaR',X['calf_r'],X['foot_r'],.05),('brazoL',X['upperarm_l'],X['lowerarm_l'],.045),('antL',X['lowerarm_l'],X['hand_l'],.035)):
        if nm=='antL' and g.p.lgw>.1: continue
        dd,u=seg2(p0,p1,a_,b_); 
        if dd<r: bad+=f' {nm} {dd-r:.2f}@{u*Lz:.1f}'
    if min(p0[2],p1[2])<-.01: bad+=f' suelo {min(p0[2],p1[2]):.2f}'
    if min(X["calf_l"][2],X["calf_r"][2])<.045: bad+=' rodilla'
    if bad: mal.append(s+bad)
while len(o)%8: o.append(o[-1]*0)
cv2.imwrite(os.environ.get('OUT','/tmp/w/t.jpg'),np.vstack([np.hstack(o[i:i+8]) for i in range(0,len(o),8)])); print('\n'.join(mal)); print(round(time.time()-t_,1),'s')
