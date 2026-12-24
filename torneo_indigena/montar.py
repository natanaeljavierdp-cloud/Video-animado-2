# compone fotogramas ya renderizados: python montar.py i0 i1 ; o "python montar.py final"
import sys,os,time,subprocess,numpy as np,cv2
from multiprocessing import Pool
import guion as G
O='/tmp/w/pn'; os.makedirs(O,exist_ok=True); C=None
def g(i):
    global C
    fn=f'{O}/{i:05d}.png'
    if os.path.exists(fn): return i
    import comp2; cv2.setNumThreads(1); C=C or comp2.Todo(); im=C.total(i); q=np.random.default_rng(i).random(im.shape[:2]+(1,),dtype=np.float32)
    cv2.imwrite(fn+'.t.png',np.clip(im[...,::-1]*255+q,0,255).astype(np.uint8),[16,1]); os.replace(fn+'.t.png',fn); return i
if __name__=='__main__':
    N=int(round(G.TF*24))
    if sys.argv[1]=='final':
        f=[i for i in range(N) if not os.path.exists(f'{O}/{i:05d}.png')]; assert not f,f[:9]
        subprocess.run(['ffmpeg','-y','-v','error','-framerate','24','-i',O+'/%05d.png','-i','/tmp/w/aud/mezcla.wav','-t',str(G.TF),'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-profile:v','high','-preset','slow','-crf','18','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','320k','-movflags','+faststart',sys.argv[2]],check=True)
    else:
        a,b=int(sys.argv[1]),int(sys.argv[2]); t0=time.time()
        def ok(i): 
            t=i/24; return G.esc(t)[0]=='cuadro' or t>=G.T_LOGO+.55 or os.path.exists(f'/tmp/w/fr/{i:05d}.ok')
        L=[i for i in range(a,b) if ok(i) and not os.path.exists(f'{O}/{i:05d}.png')]
        with Pool(4) as p:
            for k,i in enumerate(p.imap(g,L,4)):
                if k%48==47: print(i,round((time.time()-t0)/(k+1),2),'s/f',flush=True)
        print('FIN',len(L),flush=True)
