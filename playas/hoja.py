"""hoja de contactos de las vistas previas"""
import sys,glob
from PIL import Image,ImageDraw
d,l,o=sys.argv[1:4]; H=int(sys.argv[4]) if len(sys.argv)>4 else 640; I=[]
for t in l.split():
    for p in sorted(glob.glob(f'{d}/{t}/f*.png')+glob.glob(f'{d}/{t}/{t}/f*.png')):
        i=Image.open(p).convert('RGB'); i=i.resize((round(i.width*H/i.height),H),Image.LANCZOS); ImageDraw.Draw(i).text((5,5),t+' '+p[-9:-4],fill=(255,0,0)); I.append(i)
n=8; R=[I[i:i+n] for i in range(0,len(I),n)]; W=max(sum(i.width+4 for i in r) for r in R); C=Image.new('RGB',(W,(H+4)*len(R)))
for j,r in enumerate(R):
    x=0
    for i in r: C.paste(i,(x,j*(H+4))); x+=i.width+4
C.save(o,quality=88)
