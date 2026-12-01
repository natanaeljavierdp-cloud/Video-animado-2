import sys,glob
from PIL import Image
fs=sorted(glob.glob(sys.argv[1]+'/*.png'))
W,H=270,480;C=8
sheet=Image.new('RGB',(W*C,H*((len(fs)+C-1)//C)),(0,0,0))
for i,f in enumerate(fs):
    im=Image.open(f).convert('RGBA');bg=Image.new('RGBA',im.size,(29,26,82,255));bg.alpha_composite(im)
    sheet.paste(bg.convert('RGB').resize((W,H)),((i%C)*W,(i//C)*H))
sheet.save(sys.argv[2],quality=85)
