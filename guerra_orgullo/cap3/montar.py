"""montar.py VIDEO_LIMPIO SALIDA_DIR [paso]: rotula cada fotograma y une con la mezcla"""
import sys,os,subprocess; import comp,cv2,numpy as np; from multiprocessing import Pool; import guion as G
R,O=sys.argv[1:3]; st=int(sys.argv[3]) if len(sys.argv)>3 else 1; os.makedirs(O,exist_ok=True); N=int(round(G.TF*24)); W,H=1080,1920
def tramo(k):
    a,b=k; o=f'{O}/s{a:05d}.mp4'
    if os.path.exists(o): return o
    w,h=map(int,subprocess.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height','-of','csv=p=0',R]).decode().split(',')[:2])
    p=subprocess.Popen(['ffmpeg','-v','error','-i',R,'-vf',f"select=between(n\\,{a//st}\\,{(b-1)//st})",'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    q=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(24/st),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','ultrafast','-qp','0','-pix_fmt','yuv420p',o+'.t.mp4'],stdin=subprocess.PIPE)
    for f in range(a,b,st):
        d=p.stdout.read(w*h*3); assert len(d)==w*h*3,(f,len(d)); im=np.frombuffer(d,np.uint8).reshape(h,w,3)
        if w!=W: im=cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC)
        q.stdin.write(comp.cuadro(im,(f+.5)/24,f).tobytes())
    q.stdin.close(); assert q.wait()==0; p.wait(); os.rename(o+'.t.mp4',o); return o
if __name__=='__main__':
    T=60; L=[(a,min(N,a+T)) for a in range(0,N,T)]
    with Pool(int(os.environ.get('NP','4'))) as p: F=p.map(tramo,L,1)
    open(O+'/l.txt','w').write(''.join(f"file '{os.path.abspath(x)}'\n" for x in F)); print('tramos',len(F))
