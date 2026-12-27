"""Materiales, texturas y ayudante de nodos."""
import bpy, numpy as np, os
class N:
    """Envoltura para escribir matematica de nodos como expresiones."""
    def __init__(s,T,sock): s.T=T;s.s=sock
    def _m(a,op,b=None,c=None): return a.T.math(op,a,b,c)
    def __add__(a,b):return a._m('ADD',b)
    __radd__=__add__
    def __sub__(a,b):return a._m('SUBTRACT',b)
    def __rsub__(a,b):return a.T.math('SUBTRACT',b,a)
    def __mul__(a,b):return a._m('MULTIPLY',b)
    __rmul__=__mul__
    def __truediv__(a,b):return a._m('DIVIDE',b)
    def __rtruediv__(a,b):return a.T.math('DIVIDE',b,a)
    def __pow__(a,b):return a._m('POWER',b)
    def __neg__(a):return a._m('MULTIPLY',-1.)
    def abs(a):return a._m('ABSOLUTE')
    def sin(a):return a._m('SINE')
    def cos(a):return a._m('COSINE')
    def exp(a):return a._m('EXPONENT')
    def sqrt(a):return a._m('SQRT')
    def max(a,b):return a._m('MAXIMUM',b)
    def min(a,b):return a._m('MINIMUM',b)
    def clamp(a):return a.max(0.).min(1.)
    def ss(a,lo,hi):
        t=((a-lo)/(hi-lo)).clamp();return t*t*(3-2*t)
class T:
    def __init__(s,tree): s.t=tree;s.geo=tree.bl_idname=='GeometryNodeTree'
    def node(s,idn,_out=0,_props=None,**inp):
        n=s.t.nodes.new(idn)
        for k,v in(_props or {}).items(): setattr(n,k,v)
        for k,v in inp.items():
            k2=int(k[1:]) if k[0]=='i' and k[1:].isdigit() else k.replace('_',' ')
            s.set(n.inputs[k2],v)
        return n
    def set(s,sock,v):
        if isinstance(v,N): s.t.links.new(v.s,sock)
        elif isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,sock)
        else: sock.default_value=v
    def math(s,op,a,b=None,c=None):
        n=s.t.nodes.new('ShaderNodeMath');n.operation=op
        for i,v in enumerate((a,b,c)):
            if v is not None:s.set(n.inputs[i],v)
        return N(s,n.outputs[0])
    def w(s,sock):return N(s,sock)
    def xyz(s,vec):
        n=s.t.nodes.new('ShaderNodeSeparateXYZ');s.set(n.inputs[0],vec);return[N(s,o) for o in n.outputs]
    def vec(s,x,y,z):
        n=s.t.nodes.new('ShaderNodeCombineXYZ')
        for i,v in enumerate((x,y,z)):s.set(n.inputs[i],v)
        return N(s,n.outputs[0])
    def noise(s,vec,scale,detail=4.,rough=.55,dist=0.,w=None,out=0):
        n=s.t.nodes.new('ShaderNodeTexNoise')
        if w is not None:n.noise_dimensions='4D';s.set(n.inputs['W'],w)
        s.set(n.inputs['Vector'],vec);s.set(n.inputs['Scale'],scale);s.set(n.inputs['Detail'],detail);s.set(n.inputs['Roughness'],rough);s.set(n.inputs['Distortion'],dist)
        return N(s,n.outputs[out])
    def mix(s,f,a,b):
        n=s.t.nodes.new('ShaderNodeMix');n.data_type='RGBA';n.clamp_factor=True
        s.set(n.inputs[0],f);s.set(n.inputs[6],a);s.set(n.inputs[7],b);return N(s,n.outputs[2])
    def mul(s,a,b,f=1.):
        n=s.t.nodes.new('ShaderNodeMix');n.data_type='RGBA';n.blend_type='MULTIPLY'
        s.set(n.inputs[0],f);s.set(n.inputs[6],a);s.set(n.inputs[7],b);return N(s,n.outputs[2])
    def bump(s,h,strength,dist,normal=None):
        n=s.t.nodes.new('ShaderNodeBump');s.set(n.inputs['Height'],h);s.set(n.inputs['Strength'],strength);s.set(n.inputs['Distance'],dist)
        if normal is not None:s.set(n.inputs['Normal'],normal)
        return N(s,n.outputs[0])
    def grey(s,rgb):
        n=s.t.nodes.new('ShaderNodeRGBToBW');s.set(n.inputs[0],rgb);return N(s,n.outputs[0])

TEX=os.environ.get('TEX','tex')
def img(name,color=True):
    p=os.path.abspath(os.path.join(TEX,name));im=bpy.data.images.load(p,check_existing=True)
    im.colorspace_settings.name='sRGB' if color else 'Non-Color';return im
def new(name):
    m=bpy.data.materials.new(name)
    if m.node_tree is None: m.use_nodes=True
    t=m.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputMaterial');return m,T(t),o
def tex(t,im,vec,box=False):
    n=t.t.nodes.new('ShaderNodeTexImage');n.image=im;t.set(n.inputs[0],vec)
    if box:n.projection='BOX';n.projection_blend=.3
    return N(t,n.outputs[0])
def nmap(t,c,strength):
    n=t.t.nodes.new('ShaderNodeNormalMap');t.set(n.inputs['Color'],c);n.inputs['Strength'].default_value=strength;return N(t,n.outputs[0])
def princ(t,o,**k):
    n=t.t.nodes.new('ShaderNodeBsdfPrincipled')
    for a,v in k.items():t.set(n.inputs[a.replace('_',' ')],v)
    if o:t.t.links.new(n.outputs[0],o.inputs[0])
    return n
def scale(t,v,x,y,z=1.):
    n=t.t.nodes.new('ShaderNodeMapping');t.set(n.inputs[0],v);n.inputs['Scale'].default_value=(x,y,z);return N(t,n.outputs[0])

def sail_images(d):
    """Lona con costuras, manchas y cruz roja pate (dibujo propio)."""
    from scipy.ndimage import gaussian_filter as G, zoom
    rs=np.random.RandomState(7);S=2048
    def nz(s): 
        a=G(rs.randn(S//4,S//4),s/4,mode='wrap');a=(a-a.min())/np.ptp(a);return zoom(a,4,order=1)
    y,x=np.mgrid[0:S,0:S]/S
    stain=nz(120)*.55+nz(40)*.3+nz(10)*.15
    base=np.array([.70,.62,.48])[None,None]*(.62+.62*stain[...,None])
    seam=np.abs((x*13)%1-.5)*2;sm=np.clip((seam-.955)/.03,0,1);pan=rs.uniform(.9,1.06,14)[(x*13).astype(int)]
    base=base*pan[...,None]*(1-.42*sm[...,None])
    for hy in(.2,.36): base*=1-.35*np.clip(1-np.abs(y-hy)*S/5,0,1)[...,None]
    edge=np.minimum(np.minimum(x,1-x),np.minimum(y,1-y));base*=(.6+.4*np.clip(edge/.02,0,1))[...,None]
    base*=(1-.35*np.clip((y-.72)/.28,0,1)*nz(60))[...,None]
    def cross(size,cy):
        X=(x-.5)/size;Y=(y-cy)/size*.92;ax,ay=np.abs(X),np.abs(Y)
        w=lambda t:.105+.21*np.clip(t,0,1)**2.1
        a=np.minimum(w(ay)-ax,1-ay);b=np.minimum(w(ax)-ay,1-ax);return np.maximum(a,b)*size
    from PIL import Image
    fray=(nz(5)-.5)*.010
    for nm,sz in(('sail_cross',.30),('sail_cross2',.31),('sail_plain',None)):
        c=base.copy()
        if sz:
            k=np.clip((cross(sz,.47)+fray)/.003,0,1)*(.80+.2*nz(8))*(1-.35*sm)
            red=np.array([.42,.025,.02])*(.75+.5*nz(50))[...,None];c=c*(1-k[...,None])+red*k[...,None]
        c=np.clip(c,0,1);c=np.where(c<.0031308,c*12.92,1.055*c**(1/2.4)-.055)
        Image.fromarray((c*255).astype('uint8')).save(os.path.join(d,nm+'.png'))

def build():
    def wood(name,texn,tint,sx,sy,rough,wet=True,nstr=1.,plank=False,dark=1.):
        m,t,o=new(name);uv=t.node('ShaderNodeTexCoord');u=N(t,uv.outputs['UV']);P=N(t,uv.outputs['Object'])
        s=scale(t,u,sx,sy);c=tex(t,img(f'{texn}/{texn}_2K-JPG_Color.jpg'),s);nm=nmap(t,tex(t,img(f'{texn}/{texn}_2K-JPG_NormalGL.jpg',False),s),nstr)
        r=t.grey(tex(t,img(f'{texn}/{texn}_2K-JPG_Roughness.jpg',False),s))
        g=t.grey(c)
        n1=t.noise(P,.7,5.,.6);n2=t.noise(scale(t,P,.35,.35,2.2),3.,5.,.65)
        c=t.mul(c,(*tint,1));c=t.mul(c,t.mix(n1.ss(.3,.7),(.42,.42,.46,1),(1.15,1.1,1.0,1)));c=t.mul(c,t.mix(n2.ss(.35,.62),(.5,.48,.46,1),(1,1,1,1)))
        x,y,z=t.xyz(P)
        w=(1-(z+n1*1.6-.8).ss(.2,2.6)) if wet else (n2.ss(.5,.62)*.6)
        w=w.max(n2.ss(.52,.66)*.55)
        c=t.mul(c,t.mix(w,(1,1,1,1),(.42,.40,.40,1)))
        if wet: # verdin en la linea de agua
            c=t.mix((1-(z+n1*.8).ss(-.1,.75))*.7,c,(.018,.026,.014,1))
        rr=(r*.35+rough)*(1-w*.72)
        pr=princ(t,o,Base_Color=c,Roughness=rr.max(.13),Normal=t.bump(n2,.25,.05,nm));pr.inputs['Specular IOR Level'].default_value=.5
        return m
    wood('hull','Planks021',(.40,.25,.16),1.,1.,.42,True,1.6)
    wood('deck','Planks021',(.55,.42,.30),1.3,1.3,.40,False,1.2)
    wood('trim','Wood051',(.95,.72,.52),.8,.8,.40,True,1.2)
    wood('mast','Wood051',(1.9,1.45,1.05),.7,.7,.42,False,1.)
    m,t,o=new('rope');u=N(t,t.node('ShaderNodeTexCoord').outputs['UV']);s=scale(t,u,10,10);princ(t,o,Base_Color=t.mul(tex(t,img('Rope001/Rope001_2K-JPG_Color.jpg'),s),(.42,.34,.25,1)),Roughness=.75)
    m,t,o=new('iron');princ(t,o,Base_Color=(.018,.017,.016,1),Roughness=.42,Metallic=.6)
    m,t,o=new('dark');princ(t,o,Base_Color=(.006,.005,.004,1),Roughness=.8)
    m,t,o=new('window');princ(t,o,Base_Color=(.1,.05,.02,1),Emission_Color=(1.,.42,.10,1),Emission_Strength=3.5,Roughness=.2)
    m,t,o=new('flame');princ(t,o,Emission_Color=(1.,.50,.15,1),Emission_Strength=90.)
    m,t,o=new('glass');a=t.node('ShaderNodeBsdfTransparent',Color=(1.,.8,.55,1));e=t.node('ShaderNodeEmission',Color=(1.,.45,.12,1),Strength=5.);mx=t.node('ShaderNodeMixShader',i0=.35,i1=a.outputs[0],i2=e.outputs[0]);t.t.links.new(mx.outputs[0],o.inputs[0])
    sail_images(TEX)
    for nm in('sail_cross','sail_cross2','sail_plain'):
        m,t,o=new(nm);u=N(t,t.node('ShaderNodeTexCoord').outputs['UV']);c=tex(t,img(nm+'.png'),u)
        x,y,_=t.xyz(u)
        # arrugas que nacen en los punos y pliegues verticales
        wr=t.noise(scale(t,u,5.,1.1),2.2,3.,.55,.6);w2=t.noise(scale(t,u,1.5,7.),1.6,3.,.5,.4)
        fb=nmap(t,tex(t,img('Fabric030/Fabric030_2K-JPG_NormalGL.jpg',False),scale(t,u,14,14)),.35)
        nn=t.bump(wr*.7+w2*.35*(1-y),.55,.35,fb)
        d=princ(t,None,Base_Color=c,Roughness=.82,Normal=nn);tr=t.node('ShaderNodeBsdfTranslucent',Color=t.mul(c,(.95,.86,.70,1)),Normal=nn)
        mx=t.node('ShaderNodeMixShader',i0=.42,i1=d.outputs[0],i2=tr.outputs[0]);t.t.links.new(mx.outputs[0],o.inputs[0])
    for nm,c1,c2 in(('pennant',(.33,.02,.015,1),(.5,.42,.3,1)),('flag',(.5,.44,.33,1),(.03,.16,.05,1))):
        m,t,o=new(nm);x,y,_=t.xyz(N(t,t.node('ShaderNodeTexCoord').outputs['UV']))
        if nm=='flag': k=((x-.5).abs()*1.5).min((y-.5).abs());k=1-k.ss(.07,.09);c=t.mix(k,c1,c2)
        else: c=t.mix((y-.5).abs().ss(.2,.24)*0+x.ss(.22,.23)*0+(1-(y-.5).abs().ss(.10,.13)),c1,c2)
        d=princ(t,None,Base_Color=c,Roughness=.8);tr=t.node('ShaderNodeBsdfTranslucent',Color=c);mx=t.node('ShaderNodeMixShader',i0=.4,i1=d.outputs[0],i2=tr.outputs[0]);t.t.links.new(mx.outputs[0],o.inputs[0])
