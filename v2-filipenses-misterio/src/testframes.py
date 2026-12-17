import sys, time
sys.path.insert(0,'.')
import render
from PIL import Image
ts=[float(x) for x in sys.argv[1].split(',')]
ims=[]
for t in ts:
    t0=time.time(); im=render.frame_at(int(round(t*24))); print(t, round(time.time()-t0,2),flush=True)
    ims.append(im.resize((360,640)))
cols=min(6,len(ims)); rows=(len(ims)+cols-1)//cols
sheet=Image.new('RGB',(360*cols,640*rows))
for i,im in enumerate(ims): sheet.paste(im,((i%cols)*360,(i//cols)*640))
sheet.save(sys.argv[2])
