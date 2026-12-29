"""Pantallas del telefono (sin marca) y material de pantalla"""
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import mats; from mats import GEN,EXTRA,base,N
F='/tmp/w/fonts/montserrat.ttf'; TXT='HONDURAS'
def extra():
    fl=Image.open(GEN+'fl_hn.png').convert('RGB')
    for i in range(10):
        W,H=750,1590; im=Image.new('RGB',(W,H),(246,247,250)); d=ImageDraw.Draw(im); f=lambda s:ImageFont.truetype(F,s)
        d.rectangle((0,0,W,150),fill=(16,24,66)); d.text((W/2,92),'COMENTARIOS',font=f(58),anchor='mm',fill=(255,214,70))
        # comentarios anteriores: barras grises con banderas
        for k,c in enumerate(('pr','pa','cu','gt','ni')):
            y=190+k*128; b=Image.open(GEN+f'fl_{c}.png').convert('RGB').resize((120,80)); im.paste(b,(36,y)); d.rounded_rectangle((180,y+6,180+[330,400,260,430,370][k],y+34),14,fill=(205,210,222)); d.rounded_rectangle((180,y+48,180+[220,180,300,160,250][k],y+72),12,fill=(224,228,236))
        # caja de texto
        n=min(i,8); y=880; d.rounded_rectangle((24,y,W-24,y+150),70,fill=(255,255,255),outline=(24,90,214),width=7)
        if i<9:
            t=TXT[:n]; 
            if t: d.text((66,y+76),t,font=f(76),anchor='lm',fill=(12,16,34)); x=66+f(76).getlength(t)+6
            else: d.text((66,y+76),'Tu país…',font=f(60),anchor='lm',fill=(150,156,170)); x=62
            d.rectangle((x,y+36,x+6,y+114),fill=(24,90,214))
        else: d.text((66,y+76),'¡Enviado!',font=f(64),anchor='lm',fill=(20,150,80))
        a=(24,90,214) if n else (180,190,210); d.ellipse((W-160,y+13,W-36,y+137),fill=a); d.polygon([(W-124,y+42),(W-124,y+108),(W-66,y+75)],fill=(255,255,255))
        # teclado
        d.rectangle((0,1070,W,H),fill=(208,212,222)); K=['QWERTYUIOP','ASDFGHJKLÑ','ZXCVBNM']; act=TXT[n-1] if 0<n and i<9 else ''
        for r,q in enumerate(K):
            w=W/10; x0=(W-len(q)*w)/2
            for j,l in enumerate(q): x=x0+j*w; o=l==act; d.rounded_rectangle((x+5,1090+r*118,x+w-5,1090+r*118+102),12,fill=(24,90,214) if o else (255,255,255)); d.text((x+w/2,1090+r*118+52),l,font=f(44),anchor='mm',fill=(255,255,255) if o else (20,24,40))
        d.rounded_rectangle((160,1452,590,1552),14,fill=(255,255,255)); im.save(GEN+f'tel{i}.png')
def _pant(name):
    m,nt,p,o=base(name,(0,0,0),.08); t=N(nt,'TexImage'); t.name='im'; import bpy; t.image=bpy.data.images.load(GEN+'tel0.png',check_existing=True); L=nt.links.new; L(t.outputs[0],p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value=1.25; p.inputs['Coat Weight'].default_value=.3; m.cycles.emission_sampling='NONE'; return m
EXTRA['pant']=_pant
