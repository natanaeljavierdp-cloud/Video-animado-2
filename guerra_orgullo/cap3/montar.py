"""montar.py DIR_TRAMOS SALIDA_DIR: espera cada tramo limpio de 60 fotogramas, lo rotula y lo guarda sin perdida"""
import sys,os,subprocess,time; import comp,cv2,numpy as np; from multiprocessing import Pool; import guion as G
R,O=sys.argv[1:3]; os.makedirs(O,exist_ok=True); N=int(round(G.TF*24)); W,H=1080,1920
def tramo(a):
    o=f'{O}/s{a:05d}.mp4'; r=f'{R}/{a:05d}.mp4'; b=min(N,a+60)
    if os.path.exists(o): return o
    while not os.path.exists(r): time.sleep(2)
    p=subprocess.Popen(['ffmpeg','-v','error','-i',r,'-vf','scale=in_color_matrix=bt709:in_range=tv','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    q=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','ultrafast','-qp','0','-pix_fmt','yuv420p',o+'.t.mp4'],stdin=subprocess.PIPE)
    for f in range(a,b):
        d=p.stdout.read(W*H*3); assert len(d)==W*H*3,(f,len(d)); q.stdin.write(comp.cuadro(np.frombuffer(d,np.uint8).reshape(H,W,3),(f+.5)/24,f).tobytes())
    q.stdin.close(); assert q.wait()==0; p.wait(); os.rename(o+'.t.mp4',o); print(a,flush=True); return o
if __name__=='__main__':
    with Pool(int(os.environ.get('NP','4'))) as p: F=p.map(tramo,range(0,N,60),1)
    open(O+'/l.txt','w').write(''.join(f"file '{os.path.abspath(x)}'\n" for x in F)); print('FIN',len(F))
