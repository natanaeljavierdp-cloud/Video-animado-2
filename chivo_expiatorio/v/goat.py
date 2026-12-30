"El chivo: malla CC BY de dinomaster (Sketchfab), animacion, respiracion, parpadeo y pelaje propios"
from lib import *
from human import rx,ry,rz
from scipy.sparse import csr_matrix
SC=.0128
_d={}
def data():
    if not _d:
        z=np.load(A('chivo/goat.npz')); _d.update({k:z[k] for k in z.files}); _d['hd']=_d['hd']*SC
        for k in list(_d):
            if k.endswith('_V'): _d[k]=_d[k]*SC
        from PIL import Image
        _d['tex']=np.asarray(Image.open(A('chivo/color.jpg')).convert('RGB'),np.float32)/255
    return _d
def lin(c): return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
FR=['leftLeg2_','rightLeg2_'];HI=['leftLeg1_','rightLeg1_']
def norm(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
class Goat:
    """mira a -Y, x = su izquierda. coat: 'claro' | 'pardo'"""
    def __init__(s,coat='claro',fur=90000,seed=0,strand=1.,near=False):
        d=data(); s.B=[str(b) for b in d['B']]; s.ix={}
        for i,b in enumerate(s.B):
            k=b
            for p in('GLTF_created_0_','spine1_','loRes','LoRes'): k=k.replace(p,'')
            k='_'.join(q for q in k.split('_') if not q.isdigit()); s.ix[k]=i; s.nm=getattr(s,'nm',[])+[k]
        s.hd=d['hd']; s.par=d['par']; s.V=d['body_V']; s.F=d['body_F']; s.W=csr_matrix(d['body_W']/np.maximum(d['body_W'].sum(1,keepdims=True),1e-6)); s.coat=coat
        uv=d['body_uv'].copy(); q=M('pelo_'+coat); U=q.n('ShaderNodeUVMap').outputs[0]; im=q.img(A('chivo/color.jpg'),U,'REPEAT').outputs[0]
        nm=q.n('ShaderNodeNormalMap',ins={'Strength':.7,'Color':q.img(A('chivo/normal.jpg'),U,'REPEAT','Non-Color').outputs[0]}).outputs[0]
        hs=q.n('ShaderNodeSeparateColor',ins={0:im},mode='HSV'); isf=q.math('MULTIPLY',q.math('LESS_THAN',hs.outputs[1],.22),q.math('GREATER_THAN',hs.outputs[2],.45)); fm=q.attr('fm').outputs['Fac']
        P=q.coord('Object'); nz=q.noise(P,7.,4.,.6)
        if coat=='claro': c=q.mix(q.math('MULTIPLY',nz,.5),im,q.mix(1.,im,(.80,.66,.50),'MULTIPLY'))
        else: c=q.mix(fm,im,q.mix(1.,im,q.ramp(nz,(.3,(.20,.095,.045)),(.7,(.36,.19,.095))),'MULTIPLY'))
        hz=q.attr('horn').outputs['Fac']; c=q.mix(q.math('MULTIPLY',hz,.75),c,q.ramp(q.noise(P,60.,3.),(.3,(.055,.034,.020)),(.75,(.20,.13,.075)))); s.tint=q.driver(0.); c=q.mix(s.tint,c,(.010,.009,.012))
        q.bsdf(Base_Color=c,Roughness=q.math('SUBTRACT',.82,q.math('MULTIPLY',hz,.35)),Normal=nm,Sheen_Weight=.35,Sheen_Roughness=.5,Subsurface_Weight=.0); s.mat=q.m
        g=s.V; tx=d['tex']; tc=uv.mean(1); col=tx[np.clip(((1-tc[:,1]%1)*1023).astype(int),0,1023),np.clip((tc[:,0]%1*1023).astype(int),0,1023)]
        mx,mn=col.max(1),col.min(1); sat=(mx-mn)/np.maximum(mx,.01); dom=np.asarray(s.W.argmax(1)).ravel()[s.F[:,0]]; nmz=np.array(s.B)[dom]
        fc=g[s.F].mean(1); hb=s.hd[s.ix['Head']]
        horn=(np.char.find(nmz,'Head')>=0)&(fc[:,2]>hb[2]+.075)&((sat>.20)|(mx<.45))&(np.linalg.norm(fc-s.hd[s.ix['leftEye1_EyeballJoint']],axis=1)>.045)&(np.linalg.norm(fc-s.hd[s.ix['rightEye1_EyeballJoint']],axis=1)>.045)
        bad=np.zeros(len(fc),bool)
        for w in('Toe_end','Tongue','EyeLid'): bad|=np.char.find(nmz,w)>=0
        horn|=(np.char.find(nmz,'Head')>=0)&(fc[:,2]>hb[2]+.118)
        ok=(sat<.24)&(mx>.42)&~bad&~horn; s.horn=horn
        hv=np.zeros(len(g));np.maximum.at(hv,s.F.ravel(),np.repeat(horn*1.,3)); fv=np.zeros(len(g));np.maximum.at(fv,s.F.ravel(),np.repeat(ok*1.,3))
        s.o=mesh('chivo_'+coat,g,s.F,s.mat,True,uv.reshape(-1,2),{'horn':('POINT','FLOAT',hv),'fm':('POINT','FLOAT',fv)})
        # ojos
        s.eyes=[]
        for k,j in(('Object_23','leftEye1_EyeballJoint'),('Object_27','rightEye1_EyeballJoint')):
            v=d[k+'_V']; c=(v.min(0)+v.max(0))/2; R=(v.max(0)-v.min(0)).mean()/2; o=mesh('ojo',v-c,d[k+'_F'],s.eyemat(R),True); s.eyes.append((o,v-c,c,R))
        s.fur=None
        if fur: s._fur(fur,ok,tc,col,strand,seed,near)
        s.R0=s._rest(); s.t=0; s.pose()
    def eyemat(s,R):
        "iris ambar con pupila horizontal, en coordenadas del ojo (atributo el)"
        q=M('ojo'); P=q.attr('el').outputs['Vector']; X=[q.n('ShaderNodeSeparateXYZ',ins={0:P}).outputs[i] for i in range(3)]
        # x lateral, y frente(+), z arriba en el espacio del ojo, normalizado a radio 1
        r=q.math('SQRT',q.math('ADD',q.math('POWER',X[0],2.),q.math('POWER',X[2],2.))); an=q.math('ARCTAN2',X[2],X[0])
        fib=q.noise(q.n('ShaderNodeCombineXYZ',ins={0:q.math('MULTIPLY',an,7.),1:q.math('MULTIPLY',r,2.2),2:0.}).outputs[0],3.2,6.,.65); iris=q.ramp(q.math('ADD',q.math('MULTIPLY',r,.75),q.math('MULTIPLY',fib,.62)),(.30,(.10,.030,.006)),(.52,(.50,.21,.035)),(.72,(.66,.36,.08)),(.98,(.05,.018,.006)))
        q.pw=q.driver(.34); q.ph=q.driver(.12); px=q.math('DIVIDE',X[0],q.pw); pz=q.math('DIVIDE',X[2],q.math('ADD',q.ph,q.math('MULTIPLY',fib,.03))); pu=q.math('ADD',q.math('POWER',q.math('ABSOLUTE',px),4.),q.math('POWER',q.math('ABSOLUTE',pz),3.)); pm=q.math('SUBTRACT',1.,q.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP',ins={0:pu,1:.75,2:1.25}).outputs[0])
        c=q.mix(pm,iris,(.002,.002,.003)); lim=q.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP',ins={0:r,1:.62,2:.78}).outputs[0]; c=q.mix(lim,c,(.022,.013,.009))
        s.eyeq=getattr(s,'eyeq',[]); e=q.bsdf(Base_Color=c,Roughness=.35,Coat_Weight=1.,Coat_Roughness=.02,Coat_IOR=1.5,Specular_IOR_Level=.3); s.eyeq.append((q,e)); return q.m
    def _fur(s,n,ok,tc,col,k,seed,near=False):
        r=np.random.default_rng(seed); a,b,c=(s.V[s.F[:,i]] for i in range(3)); N=np.cross(b-a,c-a); ar=np.linalg.norm(N,axis=1)*.5; cen=(a+b+c)/3
        hb=s.hd[s.ix['Head']]; dom=np.array(s.B)[np.asarray(s.W.argmax(1)).ravel()[s.F[:,0]]]; head=np.char.find(dom,'Head')>=0; jaw=np.char.find(dom,'Jaw')>=0; ear=np.char.find(dom,'Ear')>=0; leg=(cen[:,2]<.36*SC/.01*1.0)&~head&~jaw
        w=ar*ok*np.where(head|jaw|ear,2.6,np.where(leg,1.5,1.)); w=w*(.03+np.exp(-(np.linalg.norm(cen-s.hd[s.ix['leftEye1_EyeballJoint']],axis=1)/.075)**2)*6) if near else w; f=r.choice(len(s.F),n,p=w/w.sum()); u=r.random((n,2)); m=u.sum(1)>1; u[m]=1-u[m]; bc=np.c_[1-u.sum(1),u]
        s.ff=f; s.bc=bc; P=np.einsum('ni,nij->nj',bc,s.V[s.F[f]]); nn=norm(N[f])
        nose=hb+np.array((.035,-.11,-.05)); g=np.tile((0.,.9,-.55),(n,1)); h=(head|jaw|ear)[f]; lg=leg[f]; g[lg]=(0,.12,-1); g[h]=norm(P[h]-nose); nk=np.char.find(dom,'Neck')[f]>=0; g[nk]=(0,.55,-.85)
        clump=np.sin(P*np.array((61,47,53))+np.array((0,2,4))).sum(1)*.22+np.sin(P@np.array((130.,95,-110)))*.18; g=g+np.cross(nn,g)*clump[:,None]+r.normal(0,.16,(n,3))
        g=g-(g*nn).sum(1)[:,None]*nn; g=norm(g); L=np.where(h,.010,np.where(lg,.013,.030+.012*np.clip((.52-P[:,2])/.15,0,1)))
        e1,e2=s.hd[s.ix['leftEye1_EyeballJoint']],s.hd[s.ix['rightEye1_EyeballJoint']]; ed=np.minimum(np.linalg.norm(P-e1,axis=1),np.linalg.norm(P-e2,axis=1)); L=np.where(ed<.05,.0045+.05*np.maximum(ed-.026,0),L); L=np.where(ear[f],.007,L)
        beard=(jaw|head)[f]&(nn[:,2]<-.1)&(np.linalg.norm(P-np.array((.148,-.425,.553))*SC*100,axis=1)<.05); L=np.where(beard,.075*r.uniform(.5,1,n),L); g[beard]=(0,.05,-1); lift=np.where(beard,.05,np.where(h,.22,.30)); L=L*r.uniform(.65,1.15,n)*k
        # direccion en el marco del triangulo (e1,e2,n)
        def fr(V):
            a,b,c=(V[s.F[f,i]] for i in range(3)); x=norm(b-a); z=norm(np.cross(b-a,c-a)); return x,np.cross(z,x),z
        s.fr=fr; x,y,z=fr(s.V); D=norm(g+lift[:,None]*nn+r.normal(0,.05,(n,3))); s.D=np.c_[(D*x).sum(1),(D*y).sum(1),(D*z).sum(1)]; S_=norm(np.cross(D,nn)); s.S=np.c_[(S_*x).sum(1),(S_*y).sum(1),(S_*z).sum(1)]; s.L=L; s.wd=np.where(h|lg,.00055,.00085)*r.uniform(.7,1.3,n)*max(1,(90000/n)**.5)*k*(.36 if near else 1); s.droop=np.where(h,.05,.22)
        cc=lin(col[f]); ns=(np.sin(P*np.array((9,8,11))).sum(1)/3*.5+.5)
        if s.coat=='claro': cc=cc*(1-.42*(1-np.array((.86,.70,.52)))*ns[:,None]*1.2)
        else: cc=cc*(np.array((.21,.10,.048))+ns[:,None]*np.array((.17,.10,.055)))*1.05
        cc=cc*r.uniform(.78,1.18,(n,1)); q=M('hebra_'+s.coat); C=q.attr('col').outputs['Color']; C=q.mix(s_t:=q.driver(0.),C,(.010,.009,.012)); s.tint2=s_t
        nr=q.attr('rn').outputs['Vector']; q.bsdf(Base_Color=C,Roughness=.62,Normal=nr,Sheen_Weight=.25,Sheen_Roughness=.4,Specular_IOR_Level=.35)
        i=np.arange(n)*5; F=np.concatenate([np.stack([i,i+1,i+3,i+2],1)]).tolist()+np.stack([i+2,i+3,i+4],1).tolist()
        cv=np.repeat(cc[:,None],5,1)*np.array((.62,.62,.95,.95,1.15))[None,:,None]; s.fur=mesh('pelaje',np.zeros((n*5,3)),F,q.m,False,None,{'col':('POINT','FLOAT_COLOR',np.c_[cv.reshape(-1,3),np.ones(n*5)]),'rn':('POINT','FLOAT_VECTOR',np.zeros((n*5,3)))})
    def _rest(s):
        "ejes de pata: longitudes y angulos en el plano yz"
        o={}
        for l in FR+HI:
            J=[s.ix[l+k] for k in('UpperLeg','LowerLeg','Foot','Toe','Toe_end')]; p=s.hd[J][:,1:]; seg=np.diff(p,axis=0); o[l]=(J,p,np.hypot(seg[:,0],seg[:,1]),np.arctan2(seg[:,0],-seg[:,1]))   # angulo: 0=abajo, + = hacia atras(+y)
        s.y0={l:np.mean([s.hd[s.ix[a+'Toe'],1] for a in(FR if l in FR else HI)]) for l in FR+HI}; return o
    def pose(s,root=(0,0,0),yaw=0.,phase=0.,gait=0.,t=0.,head=(0.,0.,0.),neck=(0.,0.),ear=(0.,0.),blink=0.,gaze=(0.,0.),stride=.62,ground=None,jaw=0.,tail=0.,breath=1.,pitch=0.,noise=1.,tint=0.):
        """head=(yaw,pitch,roll) absolutos aprox respecto al cuerpo (yaw + = a su izquierda; pitch + = abajo); neck=(yaw,pitch)"""
        ix=s.ix; L={}; G={}; ph=2*np.pi*phase; br=math.sin(t*2*np.pi*.42)*breath; n1=math.sin(t*1.3)*.5+math.sin(t*2.17+1)*.3; n1*=noise
        # el modelo viene con la cabeza girada 34 grados a su izquierda: se endereza en cinco articulaciones
        y=-.60+head[0]; ny=neck[0]
        L['Neck01']=rz((y*.22+ny)*1.)@rx(neck[1]*.45+.05*gait*math.cos(2*ph)); L['Neck02']=rz(y*.22)@rx(neck[1]*.30); L['Neck03']=rz(y*.24)@rx(neck[1]*.25)
        L['Head']=rz(y*.32)@rx(head[1]-.05*gait*math.cos(2*ph)+.018*n1)@ry(head[2]+.10+.015*math.sin(t*.9)*noise)
        L['Jaw']=rx(jaw); L['L_Ear01']=rz(ear[0]*.6)@rx(ear[0]*.5)@ry(.07*math.sin(t*1.7)*noise); L['R_Ear01']=rz(-ear[1]*.6)@rx(ear[1]*.5)@ry(-.07*math.sin(t*1.7+1)*noise)
        L['L_UpperEyeLid']=rx(1.1*blink-.42); L['R_UpperEyeLid']=rx(1.1*blink-.42); L['L_LowerEyeLid']=rx(-.25*blink); L['R_LowerEyeLid']=rx(-.25*blink)
        L['Tail']=rz(tail+.12*math.sin(t*3.1)*noise+.15*gait*math.sin(ph))@rx(-.15); L['Spine2']=rz(.045*gait*math.sin(ph)); L['Spine3']=rz(-.05*gait*math.sin(ph)); L['Pelvis']=ry(.035*gait*math.sin(ph))
        dz=gait*(.008*math.cos(2*ph)-.006); n=len(s.B); Rg=[None]*n; T=[None]*n; Ry=rz(yaw); R0=Ry@rx(pitch)
        inv=s.nm; legof={}
        for l in FR+HI: legof[ix[l+'UpperLeg']]=l
        root=np.array(root,float); s.root=root; s.yaw=yaw; skip=set()
        for i in range(n):
            if i in skip: continue
            p=s.par[i]; k=inv[i]
            if p<0: Rg[i]=R0; T[i]=root+np.array((0,0,dz))+R0@s.hd[i]
            else:
                T[i]=T[p]+Rg[p]@(s.hd[i]-s.hd[p]); Rg[i]=Rg[p]@L[k] if k in L else Rg[p]
            if i in legof:
                l=legof[i]; J,pp,ln,an=s.R0[l]; q=(phase+{'leftLeg1_':0.,'leftLeg2_':.25,'rightLeg1_':.5,'rightLeg2_':.75}[l])%1; duty=.62; front=l in FR
                if q<duty: u=q/duty; fy=(-.5+u)*stride*duty; lift=0.; fold=0.; toe=.55*ss(.82,1.,u)
                else: u=(q-duty)/(1-duty); fy=(.5-ss(0,1,u))*stride*duty; lift=math.sin(math.pi*u)*(.055 if front else .045); fold=math.sin(math.pi*min(1,u*1.15))*(1.05 if front else .55); toe=.55*(1-ss(0,.35,u))+.8*math.sin(math.pi*u)
                rest=s.hd[J[3],1]; ty=s.y0[l]+(.02 if front else .0)+fy*gait+(rest-s.y0[l])*(1-gait)*.6
                # pie en el mundo -> altura del suelo
                xw=root+Ry@np.array((s.hd[J[3],0],ty,0)); gz=(ground(xw[0],xw[1])-root[2]) if ground else 0.
                D=np.array((ty,pp[3,1]+gz+(lift+toe*.018)*gait)); H=(Ry.T@(T[i]-root))[1:]
                a3=(an[2]*(1-gait)+(0.05 if front else -.02)*gait)+(fold+(fy*.9 if front else fy*.7))*gait   # cana
                C=D-ln[2]*np.array((math.sin(a3),-math.cos(a3))); v=C-H; dd=np.hypot(*v); mxl=(ln[0]+ln[1])*.998
                if dd>mxl: C=H+v*mxl/dd; v=C-H; dd=mxl
                dd=max(dd,abs(ln[0]-ln[1])*1.05); base=math.atan2(v[0],-v[1]); ca=np.clip((ln[0]**2+dd**2-ln[1]**2)/(2*ln[0]*dd),-1,1); s0=1. if (an[0]-an[1])>0 else -1.; a1=base+s0*math.acos(ca); E=H+ln[0]*np.array((math.sin(a1),-math.cos(a1))); w=C-E; a2=math.atan2(w[0],-w[1])
                R3=math.atan2(D[0]-C[0],-(D[1]-C[1])); q3=D-C
                ang=[a1-an[0],a2-an[1],R3-an[2],toe*gait]
                for j,ag in zip(J[:4],ang): Rg[j]=Ry@rx(ag)
                Rg[J[4]]=Rg[J[3]]
                for a,b in zip(J[:-1],J[1:]): T[b]=T[a]+Rg[a]@(s.hd[b]-s.hd[a])
                skip.update(J[1:])
        X=np.zeros((n,12))
        for i in range(n): X[i,:9]=Rg[i].ravel(); X[i,9:]=T[i]-Rg[i]@s.hd[i]
        B=s.W@X; V=s.V
        # respiracion: el costillar se ensancha
        k=np.exp(-((V[:,1]+.02)/.17)**2)*ss(.30,.50,V[:,2]/SC*.01+.0); V=V+np.c_[V[:,0]*.040*k*br,0*k,(V[:,2]-.55)*.022*k*br]
        v=np.einsum('nij,nj->ni',B[:,:9].reshape(-1,3,3),V)+B[:,9:]; s.v=v; s.Rg=Rg; s.T=T
        s.o.data.vertices.foreach_set('co',v.astype(np.float32).ravel()); s.o.data.update(); s.tint.default_value=tint
        h=ix['Head']; 
        for e,(o,v0,c,R) in enumerate(s.eyes):
            cw=T[h]+Rg[h]@(c-s.hd[h]); sg=1 if e==0 else -1
            o.data.vertices.foreach_set('co',(cw+v0@Rg[h].T).astype(np.float32).ravel()); o.data.update()
            # marco del ojo: eje hacia afuera
            f=rz(.60*1.)@np.array((sg*.96,-.27,.04)); f=rz(gaze[0])@f; f=norm(f+np.array((0,0,gaze[1]))); xx=norm(np.cross(f,(0,0,1))); zz=np.cross(xx,f); el=np.c_[(v0@xx),(v0@f),(v0@zz)]/R
            if 'el' not in o.data.attributes: o.data.attributes.new('el','FLOAT_VECTOR','POINT')
            o.data.attributes['el'].data.foreach_set('vector',el.astype(np.float32).ravel()); s.__dict__['eyec%d'%e]=cw; s.__dict__['eyef%d'%e]=Rg[h]@f
        if s.fur is not None:
            x,yv,z=s.fr(v); P=np.einsum('ni,nij->nj',s.bc,v[s.F[s.ff]]); D=s.D[:,:1]*x+s.D[:,1:2]*yv+s.D[:,2:]*z; Sd=s.S[:,:1]*x+s.S[:,1:2]*yv+s.S[:,2:]*z
            wv=np.sin(P@np.array((9.,7.,5.))+t*2.4)*.06*noise; m=P+D*(s.L*.5)[:,None]; e=P+D*(s.L)[:,None]+(np.array((0,0,-1.))*s.droop[:,None]+Sd*wv[:,None])*s.L[:,None]*.5; w=Sd*s.wd[:,None]
            C=np.stack([P-w,P+w,m-w*.75,m+w*.75,e],1).reshape(-1,3); s.fur.data.vertices.foreach_set('co',C.astype(np.float32).ravel())
            nr=norm(z*.8+D*.25); s.fur.data.attributes['rn'].data.foreach_set('vector',np.repeat(nr,5,0).astype(np.float32).ravel()); s.fur.data.update(); s.tint2.default_value=tint
    def at(s,b,off=(0,0,0)): i=s.ix[b]; return s.T[i]+s.Rg[i]@np.array(off,float)
