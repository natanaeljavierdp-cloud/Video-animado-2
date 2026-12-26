import sys; from ciclo import *
import guardias as GD
# prueba de los rivales a media luz de estudio
setup('OFF',(900,900)); LU.mats2(); gs=[]
for n,x,gi in (('vikingo',-1.1,90),('samurai',1.1,-90)):
    g=GR.Guerrero(n); co=GD.guardia(n,0.,x,0.,lambda t,x=x:(np.array([-x,0,1.5]),),9.,None,gi,130); CO.arma(g,n,0.,(x,0.),0.,0,co); 
    if n=='vikingo': g.armas[1].fn=CO.rodela(.11)
    gs.append(g); [g.update(k/24) for k in range(28,34)]
m=MB(); m.grid([[(-9,-9,0),(-9,30,0)],[(9,-9,0),(9,30,0)]],'monton',uvs=(12,24)); m.obj('p'); cielo(dict(hdri='MorningSkyHDRI007A',sol=(130,34),sc=(1,.85,.68),sf=4.,cf=1.)); motor(20,(900,900))
M=mirada((.4,-5.6,1.3),(0,0,1.05),28,0); o=bpy.context.scene.camera; o.matrix_world=Matrix(M.tolist()); o.data.lens=18/np.tan(np.radians(28)/2)
bpy.context.scene.render.filepath='/tmp/w/pf.exr'; bpy.ops.render.render(write_still=True); jpg('/tmp/w/pf.exr','/tmp/w/d1.jpg',.3)
