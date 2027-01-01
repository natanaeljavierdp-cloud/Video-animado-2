#!/bin/bash
# preview.sh <etiqueta> <n cuadros> escena...   → out/prev_<etiqueta>.jpg
export DATA=/root/work/data ART=/root/work/art; cd /root/work; tag=$1; n=$2; shift 2; rm -rf prev_$tag; mkdir -p prev_$tag
for s in "$@"; do blender/blender -b --python repo/pasaporte-2027/render.py -- $s --n $n --scale .5 --spp 40 --out prev_$tag >> /tmp/prev_$tag.log 2>&1; done
python3 - $tag $n <<'P'
import sys,glob; from PIL import Image,ImageDraw
t,n=sys.argv[1],int(sys.argv[2]); F=sorted(glob.glob(f'/root/work/prev_{t}/*.png')); w,h=405,720; r=-(-len(F)//n); im=Image.new('RGB',(w*n,h*r))
for i,f in enumerate(F): a=Image.open(f).convert('RGB').resize((w,h),Image.LANCZOS); ImageDraw.Draw(a).text((8,700),f.split('/')[-1][:-4],fill='yellow'); im.paste(a,((i%n)*w,(i//n)*h))
im.save(f'/root/work/out/prev_{t}.jpg',quality=88)
P
echo HECHO >> /tmp/prev_$tag.log
