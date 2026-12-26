import sys,os; sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
"""Compone los EXR (4 procesos) por tramos de 100 fotogramas y deja tramos casi sin perdida"""
import subprocess,time,json
import comp, guion as G
from multiprocessing import Pool
R,O=sys.argv[1],sys.argv[2]; os.makedirs(O,exist_ok=True); N=int(round(G.TF*24)); C=None
def g(f):
    global C
    if C is None: C=comp.Comp()
    return C.frame(f'{R}/f{f:05d}',f/24,fr=f).tobytes()
if __name__=='__main__':
    t0=time.time(); L=[int(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else range((N+99)//100)
    with Pool(4) as p:
        for s in L:
            o=f'{O}/s{s:02d}.mp4'
            if os.path.exists(o) and len(sys.argv)<=3: continue
            q=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','veryfast','-crf','6','-pix_fmt','yuv420p',o+'.tmp.mp4'],stdin=subprocess.PIPE)
            for b in p.imap(g,range(s*100,min(N,s*100+100)),2): q.stdin.write(b)
            q.stdin.close(); assert q.wait()==0; os.rename(o+'.tmp.mp4',o); open(O+'/log','w').write(f'{s} {time.time()-t0:.0f}s')
