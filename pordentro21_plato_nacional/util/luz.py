import glob,sys,numpy as np
from PIL import Image
from concurrent.futures import ProcessPoolExecutor as P
def f(p):
  try: return np.asarray(Image.open(p).resize((54,96),Image.BOX),float)
  except Exception as e: return None
for s in sys.argv[1:]:
  F=sorted(x for x in glob.glob(f'/root/r/{s}/*.png') if 'tmp' not in x)
  with P(8) as e: A=list(e.map(f,F,chunksize=8))
  bad=[F[i] for i,a in enumerate(A) if a is None]
  for i in range(1,len(A)-1):
    a,b,c=A[i-1:i+2]
    n=[int(F[k][-9:-4]) for k in(i-1,i,i+1)]
    if n[2]-n[0]!=2: continue
    d=np.abs(b-(a+c)/2).mean(); g=np.abs(a-c).mean()
    m=abs(b.mean()-(a.mean()+c.mean())/2)
    if m>1.2 or d>4+g: bad.append((n[1],round(m,2),round(d,2),round(g,2)))
    j=abs(b.mean()-a.mean())
    if j>5: bad.append((n[1],'salto',round(j,1)))
  print(s,len(A),'media',round(min(a.mean() for a in A)),round(max(a.mean() for a in A)),bad)
