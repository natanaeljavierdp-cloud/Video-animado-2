from PIL import Image, ImageDraw, ImageFont
S=1024; im=Image.new("RGBA",(S,S),(0,0,0,0)); d=ImageDraw.Draw(im)
c=S//2; r=400
d.ellipse((c-r,c-r,c+r,c+r),fill=(0x11,0x11,0x11,255))
f=ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Black.otf",560)
d.text((c,c+10),"$",font=f,fill="white",anchor="mm")
g=70; gx,gy=c+int(r*0.74),c-int(r*0.74)
d.ellipse((gx-g,gy-g,gx+g,gy+g),fill=(0x1F,0xA3,0x5B,255))
im.save("logo_dinero_sin_filtro.png")
