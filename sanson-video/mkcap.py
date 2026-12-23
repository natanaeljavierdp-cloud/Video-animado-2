import time,os,numpy as np,cv2,OpenEXR
W,H=1080,1920
uv=np.ones((512,512,3),np.float32);uv[...,2]=(np.arange(512)[None]+.5)/512;uv[...,1]=1-(np.arange(512)[:,None]+.5)/512
os.environ["OPENCV_IO_ENABLE_OPENEXR"]="1"
hdr=OpenEXR.File({"compression":OpenEXR.ZIP_COMPRESSION,"type":OpenEXR.scanlineimage},{"RGB":uv[...,::-1].copy()});hdr.write("/home/user/w/uvcap.exr")
