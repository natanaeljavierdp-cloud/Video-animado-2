import subprocess,numpy as np,sys
for f in sys.argv[1:]:
    b=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf','scale=90:160','-pix_fmt','gray','-fps_mode','passthrough','-f','rawvideo','-'],capture_output=True).stdout
    a=np.frombuffer(b,np.uint8).reshape(-1,160,90).astype(float);d=np.abs(np.diff(a,axis=0)).mean((1,2));print(f,len(a),'identicos:',np.where(d<.02)[0].tolist()[:40],'saltos>25:',np.where(d>25)[0].tolist())
