import numpy as np,cv2,json,math
from shade import splat,blur
W,H=1080,1920;FPX=1920*1.3;KY=1.03
NAVY=np.array([.043,.122,.227],np.float32);RED=np.array([.84,.157,.157],np.float32)
def grade(day,night):
    d=cv2.imread(day)[...,::-1].astype(np.float32)/255;n=cv2.imread(night)[...,::-1].astype(np.float32)/255
    l=d@np.array([.35,.5,.15],np.float32);oc=np.clip((d[...,2]-d[...,0]*1.12)*9-.15,0,1)*(d[...,0]<.25)
    oc=cv2.GaussianBlur(oc.astype(np.float32),(0,0),.8);l3=np.clip(l,0,1)[...,None]
    land=NAVY*(.55)+(l3**.85)*np.array([.40,.50,.60],np.float32)*.78;land=land*.72+d*l3**.5*.18
    sea=NAVY*.33+l3*np.array([.05,.14,.27],np.float32)*1.1
    b=land*(1-oc[...,None])+sea*oc[...,None]
    ln=np.clip((n.max(2)-.24)/.6,0,1)**1.2;b=b+ln[...,None]*np.array([1.,.72,.36],np.float32)*.85
    return b.astype(np.float32)
class Tex:
    def __init__(s,img,x0,y1,ppd,feather):
        s.x0,s.y1,s.ppd=x0,y1,ppd;h,w=img.shape[:2];a=np.ones((h,w),np.float32)
        f=int(feather*ppd);r=np.clip(np.arange(w)/f,0,1);r=np.minimum(r,r[::-1]);q=np.clip(np.arange(h)/f,0,1);q=np.minimum(q,q[::-1]);a=(np.minimum.outer(q,r)).astype(np.float32);a=a*a*(3-2*a)
        t=np.dstack([img,a]).astype(np.float32);s.m=[t]
        while min(s.m[-1].shape[:2])>300:s.m.append(cv2.resize(s.m[-1],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA))
    def warp(s,M,scale):
        """M: plane(X,Y)->screen ; scale: approx screen px per degree"""
        k=max(0,min(len(s.m)-1,int(math.floor(math.log2(max(s.ppd/scale,1))+.35))));p=s.ppd/2**k
        A=np.array([[1/p,0,s.x0],[0,-KY/p,s.y1*KY],[0,0,1]],float)
        return cv2.warpPerspective(s.m[k],M@A,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
class Cam:
    def __init__(s,lon,lat,d,p,h):
        s.t=np.array([lon,lat*KY,0.]);s.d=d;p=math.radians(p);h=math.radians(h);fw=np.array([math.sin(h),math.cos(h),0]);s.pos=s.t-d*math.sin(p)*fw+np.array([0,0,d*math.cos(p)])
        f=(s.t-s.pos)/d;r=np.array([math.cos(h),-math.sin(h),0]);u=np.cross(r,f);s.R=np.stack([r,-u,f])
        K=np.array([[FPX,0,W/2],[0,FPX,H/2],[0,0,1]]);s.P=K@np.c_[s.R,-s.R@s.pos];s.H=s.P[:,[0,1,3]];s.scale=FPX/d
    def proj(s,p):
        p=np.atleast_2d(np.asarray(p,float));q=np.c_[p[:,0],p[:,1]*KY,p[:,2] if p.shape[1]>2 else np.zeros(len(p)),np.ones(len(p))]@s.P.T
        return q[:,0]/q[:,2],q[:,1]/q[:,2],q[:,2]
LATAM='MEX GTM BLZ SLV HND NIC CRI PAN COL VEN GUY SUR ECU PER BRA BOL PRY URY ARG CHL CUB HTI DOM PRI JAM TTO'.split()
FIVE=dict(co='COL',ve='VEN',mx='MEX',pr='PRI',do='DOM')
def rings(g):
    P=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']];return [np.array(p[0],np.float32) for p in P]
class Map:
    def __init__(s,seed=0):
        d='assets/map/';s.tx=[Tex(grade(d+'wide.jpg',d+'wide_n.jpg'),-170,80,24,3),Tex(grade(d+'day.jpg',d+'night.jpg'),-125,40,60,2)]
        s.hi=[Tex(grade(d+'hi/north.jpg',d+'hi/north_n.jpg'),-82,14,5000/24,1),Tex(grade(d+'hi/mex.jpg',d+'hi/mex_n.jpg'),-120,34,150,1.5),Tex(grade(d+'hi/carib.jpg',d+'hi/carib_n.jpg'),-76,23,220,.7)]
        g=json.load(open('assets/ne/c.geojson'));s.lat=[];s.other=[]
        for f in g['features']:
            a=f['properties']['ADM0_A3'];R=rings(f['geometry'])
            (s.lat if a in LATAM else s.other).extend([r for r in R if len(r)>5 and -130<r[:,0].mean()<-25])
        g=json.load(open('assets/ne/c10.geojson'));s.five={}
        for f in g['features']:
            for k,v in FIVE.items():
                if f['properties']['ADM0_A3']==v:s.five[k]=[r for r in rings(f['geometry']) if np.ptp(r[:,0])*np.ptp(r[:,1])>(.0004 if k in('pr','do') else .02)]
        # luces navidenas
        r=np.random.RandomState(5);m=np.zeros((980,950),np.uint8);cv2.fillPoly(m,[np.round(np.c_[(q[:,0]+125)*10,(40-q[:,1])*10]).astype(np.int32) for q in s.lat],1)
        n=cv2.imread(d+'night.jpg',0);n=cv2.resize(n,(950,980),interpolation=cv2.INTER_AREA).astype(np.float32);w=(m*(4+np.clip(n-30,0,140)*1.1)).ravel().astype(float);w/=w.sum()
        i=r.choice(len(w),9000,p=w);s.lp=np.c_[(i%950+r.rand(9000))/10-125,40-(i//950+r.rand(9000))/10,np.full(9000,.02)];s.lph=r.rand(9000)*6.28
        c=np.array([(1,.66,.25),(1,.75,.35),(1,.14,.10),(.18,.95,.32),(.25,.5,1.),(1.,.8,.5)],np.float32);s.lc=c[r.choice(6,9000,p=[.32,.2,.16,.12,.10,.10])];s.lb=.5+.8*r.rand(9000)**2
        q=np.random.RandomState(2).rand(512,512).astype(np.float32);s.cl=np.zeros((512,512),np.float32)
        for k in range(1,7):z=cv2.resize(q[:2**(k+1),:2**(k+1)],(512,512),interpolation=cv2.INTER_CUBIC);s.cl+=z/2**k
        s.cl=np.clip((s.cl-.5)*2.4,0,1);s.cl=np.minimum(s.cl,1)
    def poly(s,cam,rs,m,fill=True,th=1,val=255):
        P=[]
        for r in rs:
            x,y,z=cam.proj(r)
            if z.min()<.02 or x.max()<-50 or x.min()>W+50 or y.max()<-50 or y.min()>H+50:continue
            P.append(np.round(np.c_[np.clip(x,-9000,9000),np.clip(y,-9000,9000)]*16).astype(np.int32))
        if P:
            if fill:cv2.fillPoly(m,P,val,cv2.LINE_AA,4)
            else:cv2.polylines(m,P,True,val,th,cv2.LINE_AA,4)
    def render(s,cam,t,hl={},lights=0.,wave=None,gold=0.):
        """hl {cc:0..1}; lights 0..1 or wave radius deg around wave[0]"""
        im=np.empty((H,W,3),np.float32);im[:]=NAVY*.30
        for T in s.tx[:1]+([s.tx[1]] if cam.scale>14 else [])+(s.hi if cam.scale>45 else []):
            a=T.warp(cam.H,cam.scale);k=a[...,3:];im=im*(1-k)+a[...,:3]*k if k.max()>.01 else im
        # fronteras
        m=np.zeros((H,W),np.uint8);s.poly(cam,s.lat,m,False,2 if cam.scale<60 else 3);im+=(m.astype(np.float32)/255)[...,None]*np.array([.28,.38,.50],np.float32)*.42
        if gold>0 or wave:
            m=np.zeros((H//2,W//2),np.uint8);c2=cam;P=[]
            mm=np.zeros((H,W),np.uint8);s.poly(cam,s.lat,mm,True);lm=(mm.astype(np.float32)/255)
            if wave:
                (wx,wy),wr=wave;yy,xx=np.mgrid[0:H:4,0:W:4].astype(np.float32);G=np.linalg.inv(cam.H);q=G@np.stack([xx.ravel(),yy.ravel(),np.ones(xx.size,np.float32)]);dd=np.hypot(q[0]/q[2]-wx,q[1]/q[2]-wy*KY).reshape(xx.shape).astype(np.float32)
                dd=cv2.resize(dd,(W,H));ins=np.clip((wr-dd)/4,0,1);ring=np.exp(-((dd-wr)/1.6)**2)+.35*np.exp(-((dd-wr+3)/4)**2)*(dd<wr)
                fade=math.exp(-max(0,wr-20)/40);im+=ring[...,None]*np.array([1.,.72,.32],np.float32)*1.5*fade;lm=lm*ins
            im+=lm[...,None]*(np.array([.30,.17,.05],np.float32)*.42*max(gold,.0)+im*.10*gold)
        for k,a in hl.items():
            if a<=0:continue
            m=np.zeros((H,W),np.uint8);s.poly(cam,s.five[k],m,True);f=(m.astype(np.float32)/255)[...,None];lum=(im@np.array([.3,.6,.1],np.float32))[...,None]
            pu=.9+.1*math.sin(t*5);im=im*(1-f*.86*a)+f*a*.86*RED*(.62+lum*1.5)*pu
            e=np.zeros((H,W),np.uint8);s.poly(cam,s.five[k],e,False,4 if cam.scale<60 else 6);e=e.astype(np.float32)/255
            gl=blur(e,7)*1.6+blur(e,26)*2.2+blur(m.astype(np.float32)/255,60)*.35;im+=(gl[...,None]*RED*1.25+e[...,None]*np.array([1.,.62,.55],np.float32)*.95)*a
        if lights>0:
            x,y,z=cam.proj(s.lp);ok=(x>-20)&(x<W+20)&(y>-20)&(y<H+20);v=lights*s.lb*(.55+.45*np.sin(t*3.2+s.lph))
            if wave:
                d=np.hypot(s.lp[:,0]-wave[0][0],s.lp[:,1]-wave[0][1]);k=np.clip((wave[1]-d)/2.5,0,1);v=v*k*(1+2.2*np.exp(-np.maximum(wave[1]-d,0)/5))
            r=np.clip(cam.scale*.085,3.1,7)*(.75+.5*s.lb);ok&=v>.02;Q=np.c_[x,y,np.zeros(len(x)),r,s.lc*v[:,None]*(1.5+1.5*max(0,min(1,(60-cam.scale)/35)))][ok].astype(np.float32)
            im=np.ascontiguousarray(im,np.float32);splat(im,np.ones((H,W),np.float32),Q)
        # nubes finas con paralaje
        u=cam.pos;A=np.array([[90/512,0,-125+(t*.8)%5],[0,-110/512,45.],[0,0,1]]);P2=cam.P[:,[0,1,3]]+np.outer(cam.P[:,2],[0,0,cam.d*.10]);c=cv2.warpPerspective(s.cl,P2@A,(W,H),borderMode=cv2.BORDER_REFLECT)
        im+=c[...,None]*np.array([.16,.22,.32],np.float32)*.22
        # bruma hacia el horizonte
        g=np.clip(1-np.arange(H)/(H*.42),0,1)[:,None,None].astype(np.float32)**1.5;k=min(1,abs(math.degrees(math.acos(min(1,cam.pos[2]/cam.d))))/45);im=im*(1-g*.6*k)+g*.6*k*np.array([.055,.12,.25],np.float32)
        return im
from shade import vig
def finish(im,gain=1.25,bloom=.5):
    im=np.maximum(im,0)*gain;br=np.clip(im-.72,0,4);b=cv2.resize(br,(W//4,H//4),interpolation=cv2.INTER_AREA);g=.5*cv2.GaussianBlur(b,(0,0),2.5)+.5*blur(b,14)
    im=im+bloom*cv2.resize(g,(W,H));im=np.where(im>.8,.8+.2*np.tanh((im-.8)/.45),im);return np.clip(im*(.35+.65*vig(H,W)),0,1).astype(np.float32)
