"""Duelo, America, plaza con los ocho y retratos del cuadro"""
from escena import *
import guardias as GD
NEJ=60   # guerreros de ejemplo que aparecen detras de cada uno
def pos_ej(i,k):
    """lugar del guerrero k en la columna i"""
    f=k//2; return G.XF[i]+(-.33 if k%2 else .33)+(.12 if f%2 else -.12),1.5+f*1.0*(1+f*.018)
def t_ej(i,k): return 53.62+ (k/NEJ)**.8*3.0+.05*((i*5)%8)/8
class Especial(Escena):
    def duelo_monta(s):
        s.limpia(); LU.mats2(); K.foto_mat('duelo_s','Ground037','#3a3430'); f=lambda X,Y:.05*(K.ruido(X,Y,7,2)-.5)+3.*sm(np.hypot(X,Y),14,60)*K.ruido(X,Y,30,4)
        K.terreno('duelo',f,lambda X,Y,H,sl,S,i:K.mez(S('Ground037',2.4,1,.9,'#5a5048'),S('Rock035',3,1,.9,'#58524c'),sm(K.ruido(X,Y,5,3),.4,.62)),24,130,500,(2048,1024,512),(120,100,80))
        s.a=GR.Guerrero('vikingo').pose(-9,(-.70,.05),74,mira=0.); s.b=GR.Guerrero('samurai').pose(-9,(.66,0),-72,mira=0.); s.act='duelo'
    def duelo(s,t,fn):
        if s.act!='duelo': s.duelo_monta()
        s.a.update(t); s.b.update(t+1.3); p,tg,fv,ro=G.CAM['duelo'](t); M=mirada(p,tg,fv,ro); o=bpy.context.scene.camera; o.matrix_world=Matrix(M.tolist()); o.data.lens=18/np.tan(np.radians(fv)/2)
        fl=1+.10*sin(t*11)+.06*sin(t*19.3); luces(M,(.55,.75,.42),(2.1*fl,1.0*fl,.36*fl),(.012,.014,.022),(.02,.028,.05),((-.62,.70,.40),(.42,.66,1.25),(.3,.4,.7),.0),(.03,.018,.01)); im,z=shot(fn+'.exr'); np.savez(fn+'.npz',cam=M,fov=fv,t=t); return im,z
    # ---- plaza
    def plaza(s,n):
        s.limpia(); LU.mats2(); L=s.L=LU.plaza(n=='final'); s.anim=[]; s.gs=[]; s.ej=[]; s.act=n
        for i,q in enumerate(G.ORD):
            g=GR.Guerrero(q); x,y,z=(G.XF[i],0.,0.) if n=='fila' else G.FILAF([0,5,6,3,4,1,2,7].index(i)); 
            t0=G.T_FILA if n=='fila' else G.T_FINAL; co=GD.guardia(q,t0,x,y,G.CAM[n],12.6 if n=='fila' else 8.4,None if n=='fila' else G.T_ALZA,0. if n=='fila' else -x*2.2); CO.arma(g,q,t0,(x,y),z,i,co); s.gs.append(g)
            if n=='fila':
                g.update(t0+3.); o=aligera(hornea(g.objs(),'ej_'+q),.16); o.hide_render=True; A=T(-x,-y,0)
                for k in range(NEJ): X,Y=pos_ej(i,k); c=copia(o,T(X,Y,0)@A); c.hide_render=True; s.ej.append((c,t_ej(i,k),T(X,Y,0),A))
        amb=G.AMB[n]; d=G.dirs(*amb['sol']); [setattr(o,'hide_render',True) for g in s.gs for o in g.objs()]; Sombra(d,(0,10,0),34,3072).render(s.out+n+'_s0.npz'); Sombra(d,(0,110,0),190,3072).render(s.out+n+'_s1.npz'); [setattr(o,'hide_render',False) for g in s.gs for o in g.objs()]
        json.dump(dict(fuego=L.fuego,humo=L.humo,aves=L.aves,spray=[]),open(s.out+n+'.json','w'),default=float)
    def grupo(s,t,fn,n):
        if s.act!=n: s.plaza(n)
        ob=[o for g in s.gs for o in g.objs()]; arm=[a.obj for g in s.gs for a in g.armas]; ra=n=='final' and -.45<t-G.T_ALZA<.6; dd=OBT/24
        if ra: [g.update(t-dd) for g in s.gs]; V0=verts(ob,arm)
        [g.update(t) for g in s.gs]
        for j,(c,te,A,B) in enumerate(s.ej):   # se mecen y respiran, cada uno a su ritmo
            k=G.back((t-te)/.28,1.2) if t>te else 0; c.hide_render=k<=.02; w=2*pi/(1.5+.13*(j%7)); m=np.eye(4); m[0,2]=.016*sin(t*w*.5+j*2.4); m[1,2]=.020*sin(t*w+j*1.7); m[2,2]=1+.008*sin(t*w*1.2+j); c.matrix_world=Matrix((A@m@S(max(k,.02))@B).tolist())
        amb=G.AMB[n]; pos,tg,fv,ro=G.CAM[n](t); d=G.dirs(*amb['sol']); Sm=Sombra(d,(0,5.5 if n=='fila' else 1,0),13.5 if n=='fila' else 7,2048); Sm.render(fn+'_s.npz'); q=np.load(fn+'_s.npz'); os.remove(fn+'_s.npz')
        M=mirada(pos,tg,fv,ro); o=bpy.context.scene.camera; o.matrix_world=Matrix(M.tolist()); o.data.lens=18/np.tan(np.radians(fv)/2); luces(M,d,amb['sc'],amb['amb'],amb['cielo'],rim=(G.dirs(amb['relaz'],22),amb['rel'],(.05,.05,.05),.25),gnd=amb['suelo']); im,z=shot(fn+'.exr'); ex=dict(mv=campo(V0,verts(ob,arm),G.CAM[n](t-dd),M,fv)) if ra else {}; np.savez(fn+'.npz',**ex,cam=M,fov=fv,sM=q['M'],sR=q['R'],sz=q['z'].astype(np.float16),t=t,lo=np.array([-5.8,-.7,0]),hi=np.array([5.8,.7,2.6]) if n=='fila' else np.array([3.4,3.,3.6]),pos=np.array([0,0,0.])); return im,z
    # ---- America: esfera con relieve
    def america_monta(s):
        s.limpia(); s.act='america'; H=alturas(); n=1500; la=np.linspace(37,-58,n); lo=np.linspace(-125,-30,n); LO,LA=np.meshgrid(lo,la); h=cv2.resize(H,(n,n),interpolation=cv2.INTER_AREA); r=100+h*.50; a,b=np.radians(LA),np.radians(LO+77); V=np.stack([r*np.cos(a)*np.sin(b),-r*np.cos(a)*np.cos(b),r*np.sin(a)],-1).reshape(-1,3); ix=np.arange(n*n).reshape(n,n); f=np.stack([ix[:-1,:-1],ix[1:,:-1],ix[1:,1:],ix[:-1,1:]],-1).reshape(-1,4); defmat('tierra','#808080'); mkobj('america',V,f,np.zeros((n*n,2)),np.zeros(len(f),int),np.ones(len(f),bool),['tierra'])
    def america(s,t,fn):
        if s.act!='america': s.america_monta()
        from america import camara as ca; M,fv=ca(t); o=bpy.context.scene.camera; o.matrix_world=Matrix(M.tolist()); o.data.lens=18/np.tan(np.radians(fv)/2); o.data.clip_end=4000; o.data.clip_start=.05; luces(M); im,z=shot(fn+'.exr'); np.savez(fn+'.npz',cam=M,fov=fv,t=t); return im,z
    def cuadro(s,t,fn):
        n=G.esc(t)[0]
        if n in('duelo','america'): return getattr(s,n)(t,fn)
        if n in('fila','final'): return s.grupo(t,fn,n)
        return Escena.cuadro(s,t,fn)
def alturas():
    fn='/tmp/w/esc/alt.npy'
    if os.path.exists(fn): return np.load(fn)
    a=cv2.imread('/home/user/w/bm/ASTER_GDEM_Color_Shaded_Relief.jpg').astype(np.float32); mar=(np.abs(a-np.array([145,111,76],np.float32)).sum(-1)<34); land=cv2.GaussianBlur((~mar).astype(np.float32),(0,0),1.); P=np.array([[60,92,72,0],[72,124,96,.25],[100,150,158,.8],[80,102,150,1.6],[138,122,150,2.8],[172,172,172,4.3]],np.float32); b=cv2.GaussianBlur(a,(0,0),2.5); best=np.full(b.shape[:2],1e9,np.float32); H=np.zeros_like(best)
    for i in range(len(P)-1):
        p,q=P[i],P[i+1]; d=q[:3]-p[:3]; k=np.clip(((b-p[:3])@d)/(d@d),0,1); e=((b-p[:3]-k[...,None]*d)**2).sum(-1); m=e<best; best[m]=e[m]; H[m]=(p[3]+k*(q[3]-p[3]))[m]
    sh=a.mean(-1)-b.mean(-1); H=np.clip(cv2.GaussianBlur(H,(0,0),2.)+cv2.GaussianBlur(sh,(0,0),.8)*.012*np.clip(H,0,3),0,5)*(land>.5)*land; H=cv2.GaussianBlur(H,(0,0),1.2); np.save(fn,H.astype(np.float32)); cv2.imwrite('/tmp/w/esc/mar.png',(land*255).astype(np.uint8)); return H
def retratos():
    """bustos para el cuadro"""
    os.makedirs('/tmp/w/ret',exist_ok=True)
    for q in G.ORD:
        setup('8',(420,520)); g=GR.Guerrero(q).pose(-9,mira=0.); g.update(2.); z=GR.hc(g.p)[2]+.02; M=cam((.42,-2.6,z+.02),(0,0,z-.10),20.5); luces(M,(-.5,-.6,.6),(1.15,1.0,.82),(.20,.20,.22),(.2,.25,.3),((.6,.7,.4),(1.3,1.0,.6),(.3,.3,.2),0.)); im,_=shot(); a=im[...,3:]; r=l2s(im[...,:3]/np.maximum(a,1e-3)); cv2.imwrite(f'/tmp/w/ret/{q}.png',np.dstack([r[...,::-1]*255,a*255]).clip(0,255).astype(np.uint8))
