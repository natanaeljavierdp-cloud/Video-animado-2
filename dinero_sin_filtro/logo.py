# Logo Dinero Sin Filtro: círculo negro, $ blanco grueso, puntito verde arriba a la derecha.
from PIL import Image, ImageDraw, ImageFont
S=2048; SS=4  # supersampling
big=S*SS
im=Image.new("RGBA",(big,big),(0,0,0,0)); d=ImageDraw.Draw(im)
pad=int(big*0.06); r=(big-2*pad)//2; cx=cy=big//2
d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(17,17,17,255))
f=ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Black.otf",int(r*1.45))
d.text((cx,cy),"$",font=f,fill=(255,255,255,255),anchor="mm")
dr=int(r*0.13); dx=cx+int(r*0.80); dy=cy-int(r*0.80)
d.ellipse([dx-dr,dy-dr,dx+dr,dy+dr],fill=(31,163,91,255))
im.resize((S,S),Image.LANCZOS).save("logo_dinero_sin_filtro.png")
