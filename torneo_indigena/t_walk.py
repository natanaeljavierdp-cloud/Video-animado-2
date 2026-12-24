from rend import *; import guerreros as G,sys,cv2
setup('5',(300,560)); rows=[]
gs=[G.Guerrero(n).pose(0,mira=0) for n in sys.argv[1].split(',')]
for k,g in enumerate(gs):
    [h.show(h is g) for h in gs]; o=[]
    for t in (-1.6,-1.45,-1.3,-1.1,-.9,-.7,-.5,-.3,-.1,.2,.5):
        g.update(t); y=g.p.pose['pos'][1]
        M=cam((1.6,-3.0+y,1.25),(0,y,.95),42); luces(M); im,z=shot(); save(im,'/tmp/x.png'); o.append(cv2.imread('/tmp/x.png'))
    rows.append(np.hstack(o))
cv2.imwrite('/tmp/w/t.jpg',np.vstack(rows))
