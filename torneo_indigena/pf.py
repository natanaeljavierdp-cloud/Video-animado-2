import sys,time; from ciclo import *
# hoja de guerreros: python pf.py nombres salida [cara]
L=sys.argv[1].split(','); cara=len(sys.argv)>3; W=(440,800) if not cara else (520,620); ims=[]
for n in L:
    setup('OFF',W); 
    for c in (bpy.data.meshes,bpy.data.materials): [c.remove(x) for x in list(c)]
    LU.mats2() if n==L[0] else None
    g=GR.Guerrero(n).pose(-9,mira=0.); g.update(2.); m=MB(); m.grid([[(-9,-9,0),(-9,30,0)],[(9,-9,0),(9,30,0)]],'monton',uvs=(12,24)); m.obj('p'); cielo(dict(hdri='MorningSkyHDRI007A',sol=(130,24),sc=(1,.8,.58),sf=4.5,cf=1.)); motor(24,W); z=GR.hc(g.p)[2]
    M=mirada((.55,-1.35,z+.02),(0,0,z-.06),24,0) if cara else mirada((1.0,-4.6,1.3),(0,0,1.0),29,0); f=24 if cara else 29; o=bpy.context.scene.camera; o.matrix_world=Matrix(M.tolist()); o.data.lens=18/np.tan(np.radians(f)/2)
    bpy.context.scene.render.filepath='/tmp/w/pf.exr'; bpy.ops.render.render(write_still=True); jpg('/tmp/w/pf.exr','/tmp/w/pf.jpg',.3); ims.append(cv2.imread('/tmp/w/pf.jpg'))
cv2.imwrite(sys.argv[2],np.hstack(ims))
