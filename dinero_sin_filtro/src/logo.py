from PIL import Image, ImageDraw, ImageFont
S=2048; SS=4
im=Image.new("RGBA",(S*SS//2,S*SS//2),(0,0,0,0)); W=im.size[0]
d=ImageDraw.Draw(im)
pad=int(W*0.06); d.ellipse([pad,pad,W-pad,W-pad],fill=(17,17,17,255))
f=ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Black.otf",int(W*0.62))
bb=d.textbbox((0,0),"$",font=f); tw,th=bb[2]-bb[0],bb[3]-bb[1]
d.text((W/2-tw/2-bb[0],W/2-th/2-bb[1]),"$",font=f,fill=(255,255,255,255))
# punto verde arriba a la derecha, sobre el borde del círculo
import math
r=(W-2*pad)/2; cx=cy=W/2; a=math.radians(-45); pr=W*0.048
px,py=cx+r*math.cos(a)*0.93,cy+r*math.sin(a)*0.93
d.ellipse([px-pr,py-pr,px+pr,py+pr],fill=(31,163,91,255))
im.resize((S,S),Image.LANCZOS).save("../logo_dinero_sin_filtro.png")
