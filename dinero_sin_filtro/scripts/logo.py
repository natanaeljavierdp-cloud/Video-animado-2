# Logo Dinero Sin Filtro: círculo negro, $ blanco grueso, puntito verde arriba a la derecha.
from PIL import Image, ImageDraw, ImageFont
import sys, math
S=1024; SS=4; N=S*SS
img=Image.new("RGBA",(N,N),(0,0,0,0)); d=ImageDraw.Draw(img)
R=N*0.42; cx=cy=N/2
d.ellipse([cx-R,cy-R,cx+R,cy+R],fill=(0x11,0x11,0x11,255))
f=ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Black.otf",int(R*1.25))
bb=d.textbbox((0,0),"$",font=f); w=bb[2]-bb[0]; h=bb[3]-bb[1]
d.text((cx-w/2-bb[0],cy-h/2-bb[1]),"$",font=f,fill=(255,255,255,255))
r=R*0.085; a=math.radians(45); dx=cx+R*0.80*math.cos(a); dy=cy-R*0.80*math.sin(a)
d.ellipse([dx-r,dy-r,dx+r,dy+r],fill=(0x1F,0xA3,0x5B,255))
img.resize((S,S),Image.LANCZOS).save(sys.argv[1])
