from rend import *; import guerreros as G,sys,time,cv2
from geo import *
G.BARBA=os.path.isdir(G.MH+'hair/Full_beard')
t0=time.time(); ims=[]; names=sys.argv[1].split(',')
T_=float(sys.argv[2]) if len(sys.argv)>2 else 3.
def go(n,aa=(560,960)):
    setup('8',aa); G.bpy=bpy
    g=G.Guerrero(n).pose(0,mira=-15); g.update(T_); o=[]
    for p,tg,fv in (((.5,-3.3,1.25),(0,g.p.pose['pos'][1],.98),42),((-.35,-1.15,1.60),(0,g.p.pose['pos'][1],1.5),32)):
        M=cam(p,tg,fv); luces(M,(.6,-.5,.7),rim=((-.8,.7,.4),(.5,.45,.38),(.2,.2,.2),0.)); im,z=shot(); save(im,'/tmp/x.png'); o.append(cv2.imread('/tmp/x.png'))
    return np.hstack(o)
for n in names: ims.append(go(n)); print(n,time.time()-t0)
cv2.imwrite('/tmp/w/t.jpg',np.vstack([np.hstack(ims[i:i+2]) for i in range(0,len(ims),2)]) if len(ims)%2==0 else np.hstack(ims))
