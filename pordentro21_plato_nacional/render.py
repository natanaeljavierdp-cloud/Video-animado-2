"""blender -b -P render.py -- mundo salida escala muestras f0,f1,f2 | a-b[:paso]"""
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,lib,sets,gpu,numpy as np
a=sys.argv[sys.argv.index('--')+1:]; w,outd,scale,smp,fr=a[0],a[1],int(a[2]),int(a[3]),a[4]
lib.reset(); t0=time.time(); r=sets.WORLDS[w](); up=r[0] if isinstance(r,tuple) else r; s=bpy.context.scene; s.render.resolution_percentage=scale; s.eevee.taa_render_samples=smp; os.makedirs(outd,exist_ok=True)
print('BUILD',round(time.time()-t0,1),flush=True)
if '-' in fr: q=fr.split(':'); x,y=q[0].split('-'); F=range(int(x),int(y)+1,int(q[1]) if len(q)>1 else 1)
else: F=[float(x) for x in fr.split(',')]
if os.environ.get('PART'): i,n=map(int,os.environ['PART'].split('/')); F=list(F)[i::n]
F=list(F); s.render.image_settings.compression=0 if os.environ.get('MB') else 15
bpy.context.preferences.system.texture_time_out=0   # que la GPU no descargue texturas entre cuadros
for i in bpy.data.images:
    if i.source=='FILE' and i.users:   # obliga a leer el archivo ahora, no a mitad del render
        if len(i.pixels): i.pixels[0]
        else: print('BUILD falta',i.name,i.filepath,i.users)
s.eevee.taa_render_samples=4   # calentamiento: recorre el tramo para compilar sombreadores y cargar todas las texturas
if w!='test':
    for x in np.linspace(F[0],F[-1],9):
        for _ in range(2): up(x/24.0); s.render.filepath='/tmp/cal%d.png'%os.getpid(); bpy.ops.render.render(write_still=True)
if w!='test':   # con todo cargado, recalcula la luz del cielo y mide que quede estable
    fo=[n for n in s.world.node_tree.nodes if n.type=='BACKGROUND']; up(F[0]/24.0); L_=[]
    for k in range(5):
        time.sleep(.8)
        for n in fo: n.inputs['Strength'].default_value*=1.0005 if k%2 else 1/1.0005
        q='/tmp/cal%d.png'%os.getpid(); s.render.filepath=q; bpy.ops.render.render(write_still=True); im=bpy.data.images.load(q); b=np.empty(len(im.pixels),np.float32); im.pixels.foreach_get(b); bpy.data.images.remove(im); L_.append(round(float(b.mean()),4))
    print('LUZ',L_,'TEX',sum(1 for i in bpy.data.images if i.source=='FILE' and not i.has_data),flush=True)
s.eevee.taa_render_samples=smp; print('CALIENTE',round(time.time()-t0,1),flush=True)
NMIN={'habana':3,'campo':3}; SH=.2 if w in('habana','campo') else .5; LUT=(np.arange(256,dtype=np.float32)/255)**2.2; MB=os.environ.get('MB')   # desenfoque de movimiento real: promedia subcuadros de medio obturador
import numpy as np,zlib,struct,math
from bpy_extras.object_utils import world_to_camera_view as w2c
def write(p,a):   # a: alto,ancho,3 en 0..255 flotante, con tramado para que el cielo no haga bandas
    a=np.clip(a+np.random.default_rng(1).random(a.shape[:2])[...,None]-.5,0,255).round().astype(np.uint8); h,w_=a.shape[:2]; raw=np.zeros((h,w_*3+1),np.uint8); raw[:,1:]=a.reshape(h,-1)
    k=lambda t,d: struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)); open(p,'wb').write(b'\x89PNG\r\n\x1a\n'+k(b'IHDR',struct.pack('>IIBBBBB',w_,h,8,2,0,0,0))+k(b'IDAT',zlib.compress(raw.tobytes(),2))+k(b'IEND',b''))
def shot(q):   # BMP leido directo: cargar y borrar imagenes en Blender a cada cuadro desordenaba las texturas de la GPU
    s.render.image_settings.file_format='BMP'; s.render.image_settings.color_mode='RGB'; s.render.filepath=q; bpy.ops.render.render(write_still=True); b=open(q,'rb').read(); o,=struct.unpack('<I',b[10:14]); w_,h=struct.unpack('<ii',b[18:26]); bpp=b[28]//8; st=(w_*bpp+3)//4*4
    return np.frombuffer(b,np.uint8,st*abs(h),o).reshape(abs(h),st)[:,:w_*bpp].reshape(abs(h),w_,bpp)[::-1 if h>0 else 1,:,2::-1].copy()
blk=lambda a: a[:1920:4,:1080:4].reshape(16,30,9,30,3).mean((1,3,4))/255 if a.shape[0]==1920 else a.mean((1,2),keepdims=True)/255
raro=lambda x,y: x.mean()<.985*y.mean() or (x<.62*y).sum()>=3 or y.mean()<.985*x.mean() or (y<.62*x).sum()>=3
ref=None; rep=0
def seguro(q):   # a veces un render sale con una textura cambiada: si difiere del anterior se repite, y vale el que se parece al anterior o el mas repetido
    global ref,rep
    a=shot(q); x=blk(a)
    if ref is None or raro(x,ref):
        C=[(a,x)]
        for _ in range(5):
            rep+=1; b=shot(q); y=blk(b)
            if ref is not None and not raro(y,ref): a,x=b,y; break
            C.append((b,y))
        else:
            V=[sum(np.abs(y-z).mean()<.004 for _,z in C) for _,y in C]; m=max(V); K=[c for c,v in zip(C,V) if v==m]
            a,x=K[0] if ref is None else min(K,key=lambda c: np.abs(c[1]-ref).mean()); print('DUDA',V,flush=True)
    ref=x; return a
def speed(t):   # pixeles que se mueve la imagen durante medio cuadro
    from mathutils import Vector
    c=s.camera; up(t); bpy.context.view_layer.update(); d=c.data.dof.focus_distance or 8; P=[c.matrix_world@Vector((x*d*.2,y*d*.35,-d)) for x,y in((0,0),(-1,-1),(1,1))]; pj=lambda: [w2c(s,c,p) for p in P]
    A=pj(); up(t+SH/24); bpy.context.view_layer.update(); return max(math.hypot((a.x-b.x)*1080,(a.y-b.y)*1920) for a,b in zip(A,pj()))
CTL=os.environ.get('CTL'); hechos=[]   # cuadro ya revisado a ojo: el proceso solo sigue si lo reproduce igual
def leer_png(p):
    b=open(p,'rb').read(); w_,h=struct.unpack('>II',b[16:24]); i=8; z=b''
    while i<len(b):
        n,=struct.unpack('>I',b[i:i+4]); z+=b[i+8:i+8+n] if b[i+4:i+8]==b'IDAT' else b''; i+=n+12
    return np.frombuffer(zlib.decompress(z),np.uint8).reshape(h,w_*3+1)[:,1:].reshape(h,w_,3)
def control():
    if not CTL: return True
    if CTL.endswith('.json'):
        import json
        up(int(CTL[-10:-5])/24+SH/48); x=shot('/dev/shm/c%d.bmp'%os.getpid())[:1920:4,:1080:4].reshape(16,30,9,30,3).mean((1,3))/255; d=np.abs(x-np.array(json.load(open(CTL))).reshape(16,9,3)/1000); return d.mean()<.012 and (d.max(-1)>.12).sum()<3, round(float(d.mean()),4), int((d.max(-1)>.12).sum())
    up(int(CTL[-9:-4])/24+SH/48); x=blk(shot('/dev/shm/c%d.bmp'%os.getpid())); y=blk(leer_png(CTL)); d=np.abs(x-y); return d.mean()<.012 and (d.mean(-1)>.05).sum()<2, round(float(d.mean()),4), int((d.mean(-1)>.05).sum())
def exige(n):
    global hechos
    for k in range(n):
        c=control()
        if c is True or c[0]: print('CONTROL bien',c,k,flush=True); hechos=[]; return
        for i in bpy.data.images:
            if i.source=='FILE' and k%2: i.gl_free()
    print('CONTROL mal',c,len(hechos),flush=True)
    for q in hechos: os.remove(q)
    sys.stdout.flush(); os._exit(3)
exige(8)
for f in F:
    if len(hechos)>=12: exige(2)
    p=f'{outd}/{int(f):05d}.png'
    if os.path.exists(p) and os.path.getsize(p)>1000 and not os.environ.get('FORCE'): continue
    t0=time.time(); t=f/24.0; n=1
    if MB:
        v=speed(t); n=int(min(8,max(NMIN.get(w,2),math.ceil(v/4)))); s.eevee.taa_render_samples=max(16,math.ceil(smp/n)); acc=0
        for k in range(n):
            up(t+(k+.5)/n*SH/24); dx,dy=(k*3)%5-2,(k*2)%5-2; c=s.camera.data; bx,by=c.shift_x,c.shift_y; c.shift_x=bx+dx/1920; c.shift_y=by+dy/1920
            im=seguro('/dev/shm/s%d.bmp'%os.getpid()); c.shift_x,c.shift_y=bx,by; h_,w_=im.shape[:2]; im=im[np.clip(np.arange(h_)+dy,0,h_-1)][:,np.clip(np.arange(w_)-dx,0,w_-1)]; acc=acc+LUT[im]
        write(p+'.tmp.png',(acc/n)**(1/2.2)*255)
    else: up(f if w=='test' else t); s.render.filepath=p+'.tmp.png'; bpy.ops.render.render(write_still=True)
    os.replace(p+'.tmp.png',p); hechos.append(p); print('F',int(f),n,'rep%d'%rep,round(time.time()-t0,2),flush=True)
exige(1)
print('GPU',gpu.platform.vendor_get(),gpu.platform.renderer_get(),flush=True)
