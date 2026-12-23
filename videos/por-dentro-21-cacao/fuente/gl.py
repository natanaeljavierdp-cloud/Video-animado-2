import moderngl, numpy as np, cv2
W,H=1080,1920
VS='#version 330\nin vec2 p;out vec2 uv;void main(){uv=p*.5+.5;gl_Position=vec4(p,0,1);}'
COM='''#version 330
in vec2 uv; out vec4 O;
uniform vec2 px; uniform float T; uniform vec2 A; uniform mat4 C; uniform mat4 SV; uniform float SS; uniform vec3 L; uniform vec3 sunc;
float h12(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h12(i),h12(i+vec2(1,0)),f.x),mix(h12(i+vec2(0,1)),h12(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*vn(p);p=p*2.03+7.1;a*=.5;}return s/.94;}
vec3 vray(vec2 u){return vec3((u.x*2.-1.)*A.x,(u.y*2.-1.)*A.y,-1.);}
'''
SHADE=COM+'''
uniform sampler2D aB,nB,zB,aM,nM,zM,sm; uniform int fgp;
uniform vec3 skyT,skyH,ambU,ambD,rimc,fogc,fogs; uniform vec4 fog; // dens, inicio, altura, ruido
uniform vec4 lp0,lp1; uniform vec3 lc0,lc1; uniform float bump, shs, cloud, sunsz, ao, vig, stars; uniform float leafT;
layout(location=1) out vec4 Z;
float shad(vec3 w,float r,float j){vec3 s=(SV*vec4(w,1)).xyz;vec2 q=s.xy/SS+.5;float d=-s.z;if(q.x<0.||q.y<0.||q.x>1.||q.y>1.)return 1.;float a=j*6.28,o=0.;
 for(int i=0;i<9;i++){float f=float(i)+.5;vec2 e=vec2(cos(a+f*2.4),sin(a+f*2.4))*sqrt(f/9.)*r;o+=step(d-shs,texture(sm,q+e).r);}return o/9.;}
float zat(vec2 u){return min(texture(zB,u).r,texture(zM,u).r);}
void main(){
 vec4 ab=texture(aB,uv),am=texture(aM,uv);vec4 nb=texture(nB,uv),nm=texture(nM,uv);float zb=texture(zB,uv).r,zm=texture(zM,uv).r;
 float k=am.a*(zm<=zb+.02?1.:0.); vec4 a=am*k+ab*(1.-k); vec4 n=nm*k+nb*(1.-k); float z=k>.02?min(zm,zb):zb; if(k<=.02) z=zb;
 vec3 r=vray(uv); vec3 wd=normalize(mat3(C)*r); 
 vec3 sky=mix(skyH,skyT,pow(clamp(wd.z*1.6+.02,0.,1.),.7)); float sd=max(dot(wd,L),0.);
 if(cloud>0.){vec2 cp=wd.xy/(abs(wd.z)+.16);float c=fbm(cp*1.6+T*.01);c=smoothstep(.45,.85,c)*smoothstep(0.,.18,wd.z);sky=mix(sky,sunc*.42+skyT*.45+.12,c*cloud);}
 if(stars>0.){float q=fbm(uv*vec2(3.,5.)+vec2(T*.05,-T*.03));sky*=.55+stars*q;}
 sky+=sunc*(pow(sd,900.)*3.+pow(sd,60.)*.35+pow(sd,8.)*.16)*sunsz;
 float al=clamp(a.a,0.,1.); if(z>1e4||al<.004){O=vec4(fgp==1?vec3(0):sky,fgp==1?0.:1.);Z=vec4(1e4,0,0,1);return;}
 vec3 alb=a.rgb/max(al,.01); vec3 nn=n.rgb/max(n.a,.01); float code=nn.b;
 vec2 q=(nn.rg-.5)/.496; vec3 lN=vec3(q,sqrt(max(1.-dot(q,q),0.))); vec3 I=-normalize(r); // hacia cámara
 float ia=1./(1.+I.z),ib=-I.x*I.y*ia; vec3 b1=vec3(1.-I.x*I.x*ia,ib,-I.x),b2=vec3(ib,1.-I.y*I.y*ia,-I.y);
 vec3 Nv=normalize(b1*lN.x+b2*lN.y+I*lN.z); 
 bool cloth=code>.52&&code<.68, lf=code>=.68&&code<.86, em=code>=.86;
 if(!cloth&&bump>0.){ // relieve a partir de la textura
  float l0=dot(alb,vec3(.33)); vec4 ax=texture(aB,uv+vec2(px.x,0))*(1.-k)+texture(aM,uv+vec2(px.x,0))*k,ay=texture(aB,uv+vec2(0,px.y))*(1.-k)+texture(aM,uv+vec2(0,px.y))*k;
  vec2 g=vec2(dot(ax.rgb,vec3(.33))-l0,dot(ay.rgb,vec3(.33))-l0)/(l0+.06); Nv=normalize(Nv-vec3(clamp(g,-.6,.6),0.)*bump);}
 vec3 N=normalize(mat3(C)*Nv),V=mat3(C)*I; vec3 vp=r*z; vec3 w=(C*vec4(vp,1)).xyz;
 float j=h12(gl_FragCoord.xy+fract(T*7.)*61.); float sh=shad(w+N*shs*.6,.0035,j);
 // oclusión ambiental
 float occ=0.; if(ao>0.){float R=ao;for(int i=0;i<10;i++){float f=float(i)+.5;float an=j*6.28+f*2.399;vec2 o=vec2(cos(an),sin(an))*sqrt(f/10.)*R/z/A*.5;o=clamp(o,-.12,.12);vec2 su=uv+o;float sz=fgp==1?texture(zB,su).r:zat(su);vec3 sp=vray(su)*sz;vec3 d=sp-vp;float dl=length(d);occ+=max(dot(d/dl,Nv)-.12,0.)*smoothstep(R*1.8,R*.3,dl);}occ=clamp(1.-occ/10.*2.1,0.,1.);}else occ=1.;
 float nl=dot(N,L); vec3 amb=mix(ambD,ambU,N.z*.5+.5)*occ; vec3 col; float ndv=max(dot(N,V),0.);
 vec3 c2=alb; 
 if(em){col=pow(alb,vec3(1.5))*1.9;}
 else if(cloth){ // la bandera conserva sus colores: luz neutra
  float li=.50+.50*max(nl,0.)+.36*max(-nl,0.); li*=mix(.8,1.,sh); float am2=dot(amb,vec3(.33)); float s=dot(sunc,vec3(.33)); col=alb*(li*min(s,1.15)*.82+am2*.45)*(.72+.38*pow(ndv,.7)); col+=rimc*.05*pow(1.-ndv,3.);}
 else{ float wrap=lf?.25:.05; float df=max((nl+wrap)/(1.+wrap),0.); col=alb*(sunc*df*sh+amb);
  if(lf) col+=pow(alb,vec3(.8))*vec3(1.05,1.1,.45)*sunc*leafT*mix(.25,1.,sh)*(max(-nl,0.)*.6+.35*pow(max(dot(-V,L),0.),3.));
  float gl=code>.5?.12:code; vec3 Hh=normalize(L+V); float e=mix(12.,160.,gl*2.2); float sp=pow(max(dot(N,Hh),0.),e)*gl*gl*9.*sh; col+=sunc*sp;
  vec3 rf=reflect(-V,N); float fr=.04+.96*pow(1.-ndv,5.); col+=mix(ambD,skyH*.8+ambU,smoothstep(-.3,.6,rf.z))*(fr*gl*2.2+gl*gl*.5)*occ;
  col+=rimc*pow(1.-ndv,2.6)*(.35+.65*max(dot(N,normalize(L+vec3(0,0,.3))),0.))*occ;}
 for(int i=0;i<2;i++){vec4 lp=i==0?lp0:lp1;vec3 lc=i==0?lc0:lc1;if(lp.w<=0.)continue;vec3 d=lp.xyz-w;float D=length(d);d/=D;float at=1./(1.+pow(D/lp.w,2.)*4.);if(cloth)lc=vec3(dot(lc,vec3(.33)));float df=max(dot(N,d)*.85+.15,0.);col+=alb*lc*df*at*occ;
  float gl=code>.5?.05:code;col+=lc*at*pow(max(dot(N,normalize(d+V)),0.),mix(14.,150.,gl*2.2))*gl*gl*7.;}
 // niebla
 float fz=max(z-fog.y,0.); float hf=fog.z>0.?clamp(exp(-max(w.z,0.)/fog.z)*1.15,.12,1.):1.; float fn=mix(1.,.45+1.1*fbm(w.xy*.35/max(fog.y*.3,1.)+vec2(T*.12,w.z*.2)),fog.w); float fa=1.-exp(-fog.x*fz*hf*fn); if(cloth)fa*=.35;
 vec3 fc=fogc+fogs*(pow(sd,6.)*.9+pow(sd,2.)*.25); col=mix(col,fc,fa);
 if(fgp==1) O=vec4(col*al,al); else O=vec4(mix(sky,col,al),1.);
 if(any(isnan(O))||any(isinf(O)))O=vec4(fogc,1.); O.rgb=clamp(O.rgb,0.,40.); Z=vec4(z,code,0,1);
}'''
# rayos volumétricos a baja resolución
VOL=COM+'''uniform sampler2D zt,sm; uniform float vmax,vh; 
void main(){float z=min(texture(zt,uv).r,vmax);vec3 r=vray(uv);float j=h12(gl_FragCoord.xy+T*13.);float s=0.;const int NN=36;
 for(int i=0;i<NN;i++){float d=z*(float(i)+j)/float(NN);vec3 w=(C*vec4(r*d,1)).xyz;vec3 q=(SV*vec4(w,1)).xyz;vec2 u=q.xy/SS+.5;float v=1.;if(u.x>0.&&u.y>0.&&u.x<1.&&u.y<1.)v=step(-q.z-.02,texture(sm,u).r);s+=v*(.55+.9*vn(w.xy*1.3+vec2(T*.3,w.z*1.4)))*exp(-max(w.z,0.)/vh);}
 s*=z/float(NN)/vmax;float c=max(dot(normalize(mat3(C)*r),L),0.);O=vec4(vec3(s*(.07+.85*pow(c,3.))),1);}'''
BLUR=COM+'''uniform sampler2D t;uniform vec2 d;void main(){vec4 s=texture(t,uv)*.196;float w[4]=float[](.175,.122,.066,.027);for(int i=1;i<5;i++){s+=(texture(t,uv+d*float(i))+texture(t,uv-d*float(i)))*w[i-1]*1.03;}O=s;}'''
DOF=COM+'''uniform sampler2D c,zt,fgc,vol; uniform float foc,ap,fgr,mb; uniform mat4 PV; uniform vec3 volc; uniform sampler2D pt;
float coc(float z){return clamp(ap*abs(z-foc)/z,0.,22.);}
void main(){float z0=texture(zt,uv).r;float c0=coc(z0);vec3 s=texture(c,uv).rgb;float wt=1.;float j=h12(gl_FragCoord.xy)*.7;
 float m=max(c0,max(coc(texture(zt,uv+vec2(9,4)*px).r),coc(texture(zt,uv-vec2(5,9)*px).r)));
 if(m>.8){for(int i=1;i<44;i++){float f=float(i);float rr=sqrt(f/44.)*m;vec2 o=vec2(cos(f*2.39996+j),sin(f*2.39996+j))*rr*px;float z=texture(zt,uv+o).r;float cc=coc(z);if(z>z0)cc=min(cc,c0*1.5);float w=smoothstep(rr-1.2,rr+.8,cc);vec3 q=texture(c,uv+o).rgb;w*=1.+min(dot(q,vec3(.33)),3.)*.8;s+=q*w;wt+=w;}s/=wt;}
 if(mb>0.){vec4 w=C*vec4(vray(uv)*min(z0,400.),1);vec4 p=PV*w;vec2 u0=vec2(p.x/A.x,p.y/A.y)/max(-p.z,.01)*.5+.5;vec2 v=clamp((uv-u0)*mb,-.03,.03);if(length(v/px)>1.5){vec3 q=s;for(int i=1;i<9;i++)q+=texture(c,uv-v*(float(i)+j-.5)/9.).rgb;s=q/9.;}}
 s+=texture(vol,uv).r*volc;
 vec4 f=vec4(0);for(int i=0;i<32;i++){float fi=float(i)+.5;vec2 o=vec2(cos(fi*2.39996+j),sin(fi*2.39996+j))*sqrt(fi/32.)*fgr*px;f+=texture(fgc,uv+o);}f/=32.;
 vec4 pp=texture(pt,uv); s=s*(1.-pp.a)+pp.rgb; s=s*(1.-f.a)+f.rgb; O=vec4(s,1);}'''
FIN=COM+'''uniform sampler2D c,b1,b2,b3; uniform float expo,sat,vg,bl,lift,con; uniform vec3 tint; uniform float flare; uniform vec2 sp;
void main(){vec3 s=texture(c,uv).rgb;s+=(texture(b1,uv).rgb*.45+texture(b2,uv).rgb*.4+texture(b3,uv).rgb*.45)*bl; s*=expo;
 if(flare>0.){vec2 d=(uv-sp)*vec2(1.,1.78);s+=tint*flare*(.16*exp(-dot(d,d)*7.)+.07*exp(-abs(d.y)*26.)*exp(-abs(d.x)*2.5));vec2 g=(uv-(vec2(1.)-sp))*vec2(1.,1.78);s+=vec3(.05,.09,.08)*flare*.4*smoothstep(.11,.09,length(g));}
 s=s*(1.+s*.12)/(1.+s*.42); s=pow(max(s,0.),vec3(1./2.2)); 
 float l=dot(s,vec3(.3,.59,.11)); s=mix(vec3(l),s,sat); s=(s-.44)*con+.44;
 vec3 navy=vec3(.059,.09,.141); s+=navy*lift*pow(clamp(1.-l,0.,1.),4.); s+=vec3(.022,.008,-.025)*smoothstep(.45,1.,l);
 vec2 d=(uv-.5)*vec2(.9,1.);s*=1.-vg*smoothstep(.22,.75,length(d)); O=vec4(clamp(s,0.,1.),1);}'''
class Comp:
    def __init__(s):
        s.g=g=moderngl.create_context(standalone=True,backend='egl'); s.vb=g.buffer(np.array([-1,-1,3,-1,-1,3],'f4').tobytes()); s.pr={}
        for n,f in dict(shade=SHADE,vol=VOL,blur=BLUR,dof=DOF,fin=FIN).items():
            p=g.program(vertex_shader=VS,fragment_shader=f); s.pr[n]=(p,g.vertex_array(p,[(s.vb,'2f','p')]))
        def T(w,h,n=4,d='f2'):
            t=g.texture((w,h),n,dtype=d); t.repeat_x=t.repeat_y=False; return t
        s.T=T; s.tx={}
        for l in('bg','main','fg'):
            s.tx[l]=(T(W,H),T(W,H),T(W,H,1,'f4')); s.tx[l][2].filter=(moderngl.NEAREST,)*2
        def F(w,h,n=1): 
            c=[T(w,h) if i==0 else T(w,h,4,'f4') for i in range(n)]; return g.framebuffer(c),c
        s.fs,s.cs=F(W,H,2); s.ff,s.cf=F(W,H,2); s.cs[1].filter=(moderngl.NEAREST,)*2; s.cf[1].filter=(moderngl.NEAREST,)*2
        s.fv,s.cv=F(W//4,H//4); s.fv2,s.cv2=F(W//4,H//4); s.fd,s.cd=F(W,H); s.fo=g.framebuffer([T(W,H,4,'f1')])
        s.bl=[(F(W//k,H//k),F(W//k,H//k)) for k in(4,12,36)]; s.sm=None; s.pt=T(W,H); s.none=T(W,H,1,'f4'); s.none.write(np.full((H,W),1e5,np.float32).tobytes())
    def run(s,n,fb,tex,**u):
        p,va=s.pr[n]; fb.use(); 
        for i,(k,t) in enumerate(tex.items()):
            if k in p: t.use(i); p[k].value=i
        for k,v in {**s.com,'px':(1/W,1/H),**u}.items():
            if k in p:
                if isinstance(v,np.ndarray) and v.shape==(4,4): p[k].write(v.T.astype('f4').tobytes())
                else: p[k].value=tuple(map(float,v)) if hasattr(v,'__len__') else (int(v) if k=='fgp' else float(v))
        va.render(moderngl.TRIANGLES)
    def setsun(s,sun): 
        z,m,sz=sun; h,w=z.shape
        if s.sm is None or s.sm.size!=(w,h): s.sm=s.T(w,h,1,'f4'); s.sm.filter=(moderngl.NEAREST,)*2
        s.sm.write(np.ascontiguousarray(z[::-1]).tobytes()); s.sv=m; s.ss=sz
    def frame(s,g,cam,A,P,prev=None,part=None):
        for l,(a,n,z) in g.items():
            t=s.tx[l]; t[0].write(np.ascontiguousarray(a[::-1]).astype('f2').tobytes()); t[1].write(np.ascontiguousarray(n[::-1]).astype('f2').tobytes()); t[2].write(np.ascontiguousarray(np.minimum(z,1e5)[::-1]).astype('f4').tobytes())
        s.pt.write((part[::-1] if part is not None else np.zeros((H,W,4))).astype('f2').tobytes())
        L=np.asarray(P['L'],float); L=L/np.linalg.norm(L)
        s.com=dict(T=P['t'],A=A,C=cam,SV=s.sv,SS=s.ss,L=L,sunc=P['sunc'])
        t=s.tx; b=P['shade']
        s.run('shade',s.fs,dict(aB=t['bg'][0],nB=t['bg'][1],zB=t['bg'][2],aM=t['main'][0],nM=t['main'][1],zM=t['main'][2],sm=s.sm),fgp=0,**b)
        s.run('shade',s.ff,dict(aB=t['fg'][0],nB=t['fg'][1],zB=t['fg'][2],aM=s.pt0,nM=s.pt0,zM=s.none,sm=s.sm),fgp=1,**b) if P.get('fgr',0)>0 else (s.ff.use(),s.ff.clear())
        s.run('vol',s.fv,dict(zt=s.cs[1],sm=s.sm),vmax=P['vmax'],vh=P.get('vh',50))
        q=(4/W,4/H); s.run('blur',s.fv2,dict(t=s.cv[0]),d=(q[0]*1.3,0)); s.run('blur',s.fv,dict(t=s.cv2[0]),d=(0,q[1]*1.3))
        s.run('dof',s.fd,dict(c=s.cs[0],zt=s.cs[1],fgc=s.cf[0],vol=s.cv[0],pt=s.pt),foc=P['foc'],ap=P['ap'],fgr=max(P.get('fgr',0),.01),mb=.5 if prev is not None else 0,PV=prev if prev is not None else np.eye(4),volc=P['volc'])
        src=s.cd[0]
        for i,((fa,ca),(fb,cb)) in enumerate(s.bl):
            k=(4,12,36)[i]; s.run('blur',fb,dict(t=src),d=(k/W,0)); s.run('blur',fa,dict(t=cb[0]),d=(0,k/H)); src=ca[0]
        sp=P.get('sp',(-9,-9)); s.run('fin',s.fo,dict(c=s.cd[0],b1=s.bl[0][0][1][0],b2=s.bl[1][0][1][0],b3=s.bl[2][0][1][0]),expo=P.get('expo',1),sat=P.get('sat',1.2),vg=P.get('vg',.5),bl=P.get('bl',.12),lift=P.get('lift',.42),con=P.get('con',1.3),tint=P.get('tint',(1,.75,.4)),flare=P.get('flare',0),sp=sp)
        return np.frombuffer(s.fo.read(components=3),np.uint8).reshape(H,W,3)[::-1]
    @property
    def pt0(s):
        if not hasattr(s,'_z'): s._z=s.T(W,H); s._z.write(np.zeros((H,W,4),'f2').tobytes())
        return s._z
