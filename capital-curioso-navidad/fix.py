# completa los fotogramas que falten de una escena y une las piezas (verifica el total)
import sys,subprocess as sp,os
s=sys.argv[1];t0,t1=map(float,open(f'out/{s}.rng').read().split()) if len(sys.argv)<4 else map(float,sys.argv[2:4])
F0,F1=round(t0*30),round(t1*30);n=F1-F0;cnt=lambda f:int(sp.run(['ffprobe','-v','error','-count_packets','-show_entries','stream=nb_read_packets','-of','csv=p=0',f],capture_output=True,text=True).stdout or 0) if os.path.exists(f) else 0
P=[]
for k,(a,b) in enumerate(((F0,F0+n//2),(F0+n//2,F1))):
    f=f'out/{s}.{k}.mkv';a+=cnt(f);P.append(f);j=0
    while a<b and j<4:
        o=f'out/{s}.x{k}{j}';sp.run(f'v/env/bin/python src/eng.py render {s} {a/30:.6f} {b/30:.6f} {o} 0 1 | grep -v Saved >/dev/null',shell=True);c=cnt(o+'.0.mkv');print(s,'repuestos',c,'desde',a,flush=True);a+=c;P.append(o+'.0.mkv') if c else 0;j+=1
open(f'out/{s}.txt','w').write(''.join(f"file '{os.path.basename(p)}'\n" for p in P));sp.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',f'out/{s}.txt','-c','copy',f'out/{s}.mkv'])
print(s,'TOTAL',cnt(f'out/{s}.mkv'),'de',n);assert cnt(f'out/{s}.mkv')==n;open(f'out/{s}.rng','w').write(f'{t0} {t1}\n');open(f'out/{s}.ok','w').write('ok')
