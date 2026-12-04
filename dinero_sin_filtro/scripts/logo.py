from PIL import Image, ImageDraw, ImageFont
S=2048; im=Image.new("RGBA",(S,S),(0,0,0,0)); d=ImageDraw.Draw(im)
m=120; d.ellipse([m,m,S-m,S-m],fill="#111111")
f=ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Black.otf",1250)
d.text((S/2,S/2+20),"$",font=f,fill="white",anchor="mm")
r=150; cx,cy=S-m-250,m+250
d.ellipse([cx-r,cy-r,cx+r,cy+r],fill="#1FA35B")
im.resize((1024,1024),Image.LANCZOS).save("logo_dinero_sin_filtro.png")
