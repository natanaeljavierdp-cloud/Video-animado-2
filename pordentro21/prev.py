"""Vista previa: prev.py escena fotogramas pct columnas -> /root/p/escena.jpg"""
import subprocess,sys,glob,os
from PIL import Image,ImageDraw
n,fr,pct,cols=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); out=f'/root/p/{n}'; os.makedirs(out,exist_ok=True)
for f in glob.glob(out+'/*.png'): os.remove(f)
r=subprocess.run(['/root/bl/blender','-b','--python-exit-code','1','--python',f'/root/code/s_{n}.py','--','/root/A','/root/humans.blend',out,f'f={fr}',f'pct={pct}'],capture_output=True,text=True); open(f'/root/p/{n}.log','w').write(r.stdout+r.stderr)
print('\n'.join(l for l in (r.stdout+r.stderr).split('\n') if 'FRAME' in l or 'Error' in l or 'line' in l)[-3000:])
fs=sorted(glob.glob(out+'/f*.png')); ims=[Image.open(f).convert('RGB') for f in fs]; w,h=ims[0].size; W=Image.new('RGB',(w*cols,h*((len(ims)+cols-1)//cols)))
for i,(im,f) in enumerate(zip(ims,fs)): ImageDraw.Draw(im).text((8,8),os.path.basename(f)[1:6],fill='yellow'); W.paste(im,(i%cols*w,i//cols*h))
W.save(f'/root/p/{n}.jpg',quality=82); print('LISTO',W.size,os.path.getsize(f'/root/p/{n}.jpg'))
