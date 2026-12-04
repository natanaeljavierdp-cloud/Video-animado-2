from PIL import Image, ImageDraw, ImageFont
S=2048; im=Image.new("RGBA",(S,S),(0,0,0,0)); d=ImageDraw.Draw(im)
R=860; cx=cy=S//2+40
d.ellipse([cx-R,cy-R,cx+R,cy+R],fill="#111111")
f=ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Black.otf",1250)
d.text((cx,cy),"$",font=f,fill="white",anchor="mm")
import math
r=95; a=math.radians(45); dx=cx+math.cos(a)*(R+10); dy=cy-math.sin(a)*(R+10)
d.ellipse([dx-r,dy-r,dx+r,dy+r],fill="#1FA35B")
im.save("/home/user/Video-animado-2/dinero_sin_filtro/logo_dinero_sin_filtro.png")
