from PIL import Image, ImageDraw, ImageFont
S=2048
im=Image.new("RGBA",(S,S),(0,0,0,0)); d=ImageDraw.Draw(im)
m=int(S*0.06); d.ellipse([m,m,S-m,S-m],fill="#111111")
f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",int(S*0.62))
d.text((S/2,S/2+S*0.01),"$",font=f,fill="white",anchor="mm",stroke_width=int(S*0.012),stroke_fill="white")
r=int(S*0.058); cx,cy=int(S*0.79),int(S*0.21)
d.ellipse([cx-r,cy-r,cx+r,cy+r],fill="#1FA35B")
im.save("logo_dinero_sin_filtro.png")
