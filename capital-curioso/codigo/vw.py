import sys,OpenEXR,numpy as np,cv2
def load(fn):
    f=OpenEXR.File(fn); o={}
    for p in f.parts:
        for k,c in p.channels.items(): o[k]=c.pixels
    return o
if __name__=='__main__':
    ims=[]
    for a in sys.argv[2:]:
        o=load(a); 
        if a==sys.argv[2]: print({k:v.shape for k,v in o.items()}, [float(v.min()) for k,v in o.items() if 'epth' in k or k.endswith('Z')])
        c=o['ViewLayer.Combined'][...,:3].astype(np.float32); c=np.clip(c,0,1)**(1/2.2); ims.append(cv2.resize(c[...,::-1]*255,(540,960),interpolation=cv2.INTER_AREA))
    cv2.imwrite(sys.argv[1],np.hstack(ims))
