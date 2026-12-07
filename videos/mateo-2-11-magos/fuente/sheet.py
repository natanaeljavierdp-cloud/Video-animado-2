import sys
from PIL import Image
fs=sys.argv[2:]; ims=[Image.open(f).resize((432,768)) for f in fs]
n=len(ims); W_=Image.new('RGB',(432*min(n,4),768*((n+3)//4)))
for i,im in enumerate(ims): W_.paste(im,((i%4)*432,(i//4)*768))
W_.save(sys.argv[1])
