import sys,glob
from PIL import Image
d=sys.argv[1]
fs=sorted(glob.glob(d+'/f_*.png'),key=lambda f:float(f.split('f_')[-1][:-4]))
ims=[Image.open(f).resize((270,480)) for f in fs]
W=Image.new('RGB',(270*8,480*((len(ims)+7)//8)),'white')
for i,im in enumerate(ims): W.paste(im,((i%8)*270,(i//8)*480))
W.save(d+'/sheet.png')
