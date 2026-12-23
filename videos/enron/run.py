import sys,time,json; sys.path.insert(0,'/tmp/claude-0/s/393736306516/scratchpad/src')
from scenes import *
import eng
out=ROOT+'fr/'; os.makedirs(out,exist_ok=True); names=sys.argv[1].split(','); lim=int(sys.argv[2]) if len(sys.argv)>2 else 10**9; only=sys.argv[3].split(',') if len(sys.argv)>3 else None
T0=time.time(); n=0
for S in ALL:
    if S.__name__ not in names: continue
    s=S(); print(S.__name__,'build',round(time.time()-T0),flush=True); cam=bpy.data.objects['cam']; cs={}
    for sh,a,b in S.shots:
        if only and sh not in only: continue
        fs=range(math.ceil(a*24-1e-6),math.ceil(b*24-1e-6)); eng._sm.clear(); t1=time.time(); m=0; first=True
        for f in fs:
            if sh[0]=='J' and f/24>=51.4:
                pass
            if os.path.exists(out+'%05d.png'%f): first=True; continue
            if first: s.at(sh,(f-1)/24); bpy.context.view_layer.update(); PREV.clear(); PREV[sh]=np.array(cam.matrix_world.inverted(),F)[:3]; first=False
            im,_=render(s.at(sh,f/24),f,sh); cv2.imwrite(out+'%05d.png'%f,(im[...,::-1]*255+.5).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,1]); n+=1; m+=1
            if S is SJ and f/24>=s.T1:
                I=cam.matrix_world.inverted(); fl=cam.data.lens/36*H; q=I@Vector((.05,-.12,s.th)); e=I@Vector((.05+s.R*1.012,-.12,s.th/2)); pr=lambda p:(p.x/-p.z*fl+W/2,H/2-p.y/-p.z*fl); c=pr(q); d=pr(e); cs[f]=(c[0],c[1],math.hypot(d[0]-c[0],d[1]-c[1]))
                CJ=ROOT+'work/coin.json'; q_=json.load(open(CJ)) if os.path.exists(CJ) else {}; q_[str(f)]=cs[f]; json.dump(q_,open(CJ,'w'))
            if n>=lim: break
        if m: print(sh,m,'fot.',round((time.time()-t1)/m,2),'s/fot. total',round(time.time()-T0),flush=True)
        if n>=lim: break
    if n>=lim: break
print('FIN',n,round(time.time()-T0))
