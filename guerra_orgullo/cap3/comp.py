"""Acabado del capitulo 3: resplandor, rayos de las puertas, color, sacudidas, grano fino y rotulos"""
import rotulos; from rotulos import *
W_,H2=1080,1920
_y,_x=np.mgrid[0:H2,0:W_].astype(F); VIG=(1-.20*np.clip(np.hypot((_x-540)/760,(_y-960)/1180)-.45,0,1)**1.5)[...,None]
GR=[cv2.GaussianBlur(np.random.RandomState(i).normal(size=(H2,W_)).astype(F),(0,0),.8)*.011 for i in range(5)]
def sacude(t):
    o=0
    for a,g,d in ((G.w(13),16,9),(G.w(23),12,5),(G.w(45),13,7),(G.w(65),7,9),(G.w(75),7,9),(G.w(88),7,9),(G.T16+.55,12,7)):
        if 0<=t-a<.9: o+=g*exp(-(t-a)*d)
    if G.T4+.1<t<G.T5: o+=7*G.sm(t,G.T4+.1,G.T4+.6)*(1-G.sm(t,G.T4b+1.6,G.T5))
    return o
def cuadro(img,t,fr=0,texto=True):
    """img RGB uint8/uint16 1080x1920"""
    a=img.astype(F)/(65535 if img.dtype==np.uint16 else 255); s=sacude(t)
    if s>.3: z=1+.0028*s; M=np.array([[z,0,540*(1-z)+s*sin(t*71+1)],[0,z,960*(1-z)+s*sin(t*83)]],F); a=cv2.warpAffine(a,M,(W_,H2),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
    sm_=cv2.resize(a,(270,480),interpolation=cv2.INTER_AREA); hi=np.clip(sm_-.80,0,1)*2.2; b=cv2.GaussianBlur(hi,(0,0),3)*.22+cv2.GaussianBlur(hi,(0,0),14)*.24
    if t>=G.T16:
        r=np.clip(sm_-.72,0,1)*2; cy=rotulos.proy((0,G.YT+14,G.ZT+7),t)[1]/4
        for k in range(6): z=1+.03*1.75**k; r=(r+cv2.warpAffine(r,np.array([[z,0,135*(1-z)],[0,z,cy*(1-z)]],F),(270,480),borderMode=cv2.BORDER_REPLICATE)*.94)/1.94
        b+=r*.45*G.sm(t,G.T16+.1,G.T16+.8)
    a=1-(1-np.clip(a,0,1))*(1-np.clip(cv2.resize(b,(W_,H2))*np.array([1.,.90,.70],F),0,.9))
    l=(a@np.array([.25,.65,.10],F))[...,None]; a=l+(a-l)*1.06; a=np.clip(a,0,1); a=a+.10*(a*a*(3-2*a)-a); a=a+(a-cv2.GaussianBlur(a,(0,0),1.2))*.16; a*=VIG
    if t>=G.T16+.5: k=.50*G.sm(t,G.T16+.5,G.T16+.75); a*=1-k*np.exp(-(((_x-540)/640)**4+((_y-900)/470)**4))[...,None]*np.array([.45,.72,1.],F)
    a+=GR[fr%5][...,None]; a=np.clip(a,0,1).astype(F)
    if texto: a=dibuja(a,t)
    fo=G.sm(t,G.TF-.16,G.TF-.02); a=a*(1-fo)+0*fo
    return (np.clip(a,0,1)*255+.5).astype(np.uint8)
