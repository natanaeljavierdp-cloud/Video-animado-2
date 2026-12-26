"""recorta el disco solar de los HDRI (lo pone la lampara) y cambia lo de debajo del horizonte por bruma"""
import OpenEXR,glob,numpy as np,cv2,os
os.makedirs('/tmp/w/hdri_c',exist_ok=True)
for d in sorted(glob.glob('/tmp/w/hdri/*')):
    n=os.path.basename(d); o=f'/tmp/w/hdri_c/{n}.exr'
    if os.path.exists(o): continue
    p=OpenEXR.File(glob.glob(d+'/*4K_HDR.exr')[0]).parts[0].channels; im=list(p.values())[0].pixels[...,:3] if len(p)==1 else np.stack([p[c].pixels for c in 'RGB'],-1); im=np.nan_to_num(im.astype(np.float32),posinf=1e3); H,W=im.shape[:2]
    g=im.mean(-1); md=float(np.median(g[H//10:H//2])); q=cv2.GaussianBlur(np.minimum(g[:H//2],md*40),(0,0),12); saz=(int(np.argmax(q))%W)/W; el=90-(int(np.argmax(q))//W)/H*180
    im=im/md; m=im.max(-1,keepdims=True); im=im/np.maximum(m,1e-6)*np.where(m>8,8+(1-np.exp(-(m-8)/40))*14,m)
    h=int(H*(.5-.028)); b=cv2.GaussianBlur(im[h-30:h].mean(0,keepdims=True),(0,0),60,borderType=cv2.BORDER_WRAP if 0 else cv2.BORDER_REFLECT); y=np.arange(H)[:,None,None]; k=np.clip((y-(h-40))/40.,0,1); k=k*k*(3-2*k); im=im*(1-k)+b*k*np.where(y>H*.5+20,np.maximum(.45,1-(y-H*.5-20)/300.),1)
    OpenEXR.File({'type':OpenEXR.scanlineimage,'compression':OpenEXR.ZIP_COMPRESSION},{'RGB':im.astype(np.float16)}).write(o); np.save(o[:-4]+'.npy',[saz,el]); print(n,round(saz,3),round(el,1),flush=True)
