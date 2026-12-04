from PIL import Image, ImageDraw, ImageFont
S=4096; img=Image.new("RGBA",(S,S),(0,0,0,0)); d=ImageDraw.Draw(img)
R=1700; cx=cy=S//2
d.ellipse([cx-R,cy-R,cx+R,cy+R],fill="#111111")
f=ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Black.otf",2400)
d.text((cx,cy),"$",font=f,fill="#FFFFFF",anchor="mm")
import math
a=math.radians(45); r=0.11*R; dist=R+r*0.35
px,py=cx+dist*math.cos(a), cy-dist*math.sin(a)
d.ellipse([px-r,py-r,px+r,py+r],fill="#1FA35B")
img=img.crop(img.getbbox()).resize((1024,1024),Image.LANCZOS) if False else img.crop(img.getbbox())
w,h=img.size; m=max(w,h); sq=Image.new("RGBA",(m,m),(0,0,0,0)); sq.paste(img,((m-w)//2,(m-h)//2))
sq.resize((1024,1024),Image.LANCZOS).save("logo_dinero_sin_filtro.png")
