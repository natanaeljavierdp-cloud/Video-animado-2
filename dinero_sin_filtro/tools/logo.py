from PIL import Image, ImageDraw, ImageFont
S=1024; im=Image.new("RGBA",(S*4,S*4),(0,0,0,0)); d=ImageDraw.Draw(im)
c=S*2; r=int(S*1.7)
d.ellipse([c-r,c-r,c+r,c+r],fill="#111111")
f=ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf",int(S*2.4))
d.text((c,c+40),"$",font=f,fill="white",anchor="mm")
gr=int(S*0.26); gx,gy=c+int(r*0.72),c-int(r*0.72)
d.ellipse([gx-gr,gy-gr,gx+gr,gy+gr],fill="#1FA35B")
im.resize((S,S),Image.LANCZOS).save("logo_dinero_sin_filtro.png")
