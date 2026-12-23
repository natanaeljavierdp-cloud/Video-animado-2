import sys,json,os,time; sys.path.insert(0,'/tmp/claude-0/s/730810499583/scratchpad/src'); os.chdir('/tmp/claude-0/s/730810499583/scratchpad')
from shots import *; from gl import Comp
FPS=24; HD=6  # fotogramas extra para transiciones
def go(names,times=None,prev=False):
    C_=None; 
    for n,cls,a,b in LIST:
        if n not in names: continue
        t0=time.time(); W=World(); s=cls(W); f0,f1=max(0,round(a*FPS)-HD),min(1426,round(b*FPS)+HD); fr=range(f0,f1) if times is None else [round(x*FPS) for x in times if a<=x<b]
        s.up(fr[0]/FPS); P=s.up(fr[0]/FPS); bpy.context.view_layer.update(); mv=[o for o in bpy.data.objects if o.type=='MESH' and o.data.name.startswith('flag_')]+[o for o in s.W.lay['fg'].objects]
        W.shadow(P['L'],s.sc,s.ssz,2048 if s.ssz<30 else 3072,hide=mv); C_=C_ or Comp(); C_.setsun(W.sunm); b_=Bits(); aj=f'frames/{n}/an.json'; an={int(k):v for k,v in json.load(open(aj)).items()} if (not prev and os.path.exists(aj)) else {}
        print(n,'build',round(time.time()-t0,1),'verts',sum(len(o.data.vertices) for o in bpy.data.objects if o.type=='MESH'),'fr',len(fr),flush=True)
        os.makedirs(f'frames/{n}',exist_ok=True); tr=[];pc=None
        for i in fr:
            fn=f'frames/{n}/{i:05d}.png' if not prev else f'out/p_{n}_{i:05d}.png'
            t=i/FPS; t1=time.time()
            if not prev and os.path.exists(fn) and i in an: continue
            s.up(t-1/FPS); bpy.context.view_layer.update(); pc=np.array(W.cam.matrix_world.inverted()); P=s.up(t); g=W.render(); t2=time.time(); cam=np.array(W.cam.matrix_world); b_.new(0) if 0 else b_.new(); s.bits(b_,g,t)
            if n=='A' and 2.94<=t<3.3: pc=None
            im=C_.frame(g,cam,W.P(),P,pc,b_.b); an[i]={k:[round(float(v),1) for v in W.proj(p)] for k,p in s.anchors(t).items()}
            if n in('N','C','M'): an[i]['F']=[[ [round(float(v),1) for v in W.proj(f.o.matrix_world@v_.co)] for v_ in (f.me.vertices[0],f.me.vertices[f.nu-1],f.me.vertices[f.nu*(f.nv-1)],f.me.vertices[-1])] for f in s.F]
            cv2.imwrite(fn,im[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1]); tr.append((t2-t1,time.time()-t2))
            if not prev and i%10==0: json.dump(an,open(aj,'w'))
        if not prev and an: json.dump(an,open(f'frames/{n}/an.json','w'))
        if tr: print(n,'render/comp s',np.round(np.mean(tr,0),2),'max',np.round(np.max(tr,0),2),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='prev': go(sys.argv[2].split(','),[float(x) for x in sys.argv[3].split(',')],True)
    else: go(sys.argv[2].split(','))
