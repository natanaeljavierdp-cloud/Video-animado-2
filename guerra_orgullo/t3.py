from rend import *; from paises import *; import texgen, cv2, sys
texgen.make(); s=setup('5',(720,1280)); out=[]; import time
L=sys.argv[1].split(','); tt=[float(x) for x in sys.argv[2].split(',')]
for c in L:
    t0=time.time(); p=Pais(c); t1=time.time()
    for t in tt:
        p.update(t,99); cam((0,-7.6,1.55),(0,0,1.75),41); im,z=shot(); save(im,'/tmp/w/p.png'); q=cv2.imread('/tmp/w/p.png'); cv2.putText(q,c,(8,30),0,1,(255,255,255),2); out.append(q[250:])
    print(c,round(t1-t0,2),len(p.people))
    for o in p.objs: bpy.data.objects.remove(o)
n=int(sys.argv[3]) if len(sys.argv)>3 else 4
while len(out)%n: out.append(out[0]*0)
cv2.imwrite('/tmp/w/s.jpg',np.vstack([np.hstack(out[i:i+n]) for i in range(0,len(out),n)]))
