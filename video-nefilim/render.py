import sys,os,math,subprocess,time
sys.path.insert(0,'/tmp/claude-0/s/600481205792/scratchpad/nef')
import numpy as np
from PIL import Image
from common import *
from timing import *
import effects as E
from scenes1 import scene1,scene2,scene3,scene4
from scenes2 import scene5,scene6a,scene6b,scene7,scene8a,scene8b,scene8c,scene9,scene10
# (start, func, transition-into-this-scene, duration)
SC=[(0.0,scene1,None,0),(S2,scene2,'fade',0.5),(S3,scene3,'fade',0.5),(S4,scene4,'fade',0.45),
    (S5,scene5,'page',0.7),(S6,scene6a,'fade',0.5),(S6MAP,scene6b,'page',0.6),(S7,scene7,'fade',0.5),
    (S8,scene8a,'fade',0.5),(S8B,scene8b,'page',0.65),(S8ARK,scene8c,'fade',0.6),(S9,scene9,'fade',0.5),(S10,scene10,'page',0.7)]
CORN=[
 [["GÉNESIS 6","ANTES DEL","DILUVIO"],["SERIE","MISTERIOS","BÍBLICOS"],["TIEMPOS","ANTIGUOS","GÉN. 6:1-8"],["UN","MISTERIO","SIN RESOLVER"]],
 [["GÉNESIS 6","VERSÍCULO 4","RVR1960"],["LOS HIJOS","DE DIOS","¿QUIÉNES?"],["ANTES DEL","DILUVIO","DE NOÉ"],["VARONES","DE","RENOMBRE"]],
 [["HEBREO","NEFILIM","¿LOS CAÍDOS?"],["RAÍZ","NAFAL","«CAER»"],["TEXTO","HEBREO","GÉN. 6:4"],["SIGNIFICADO","INCIERTO","DEBATIDO"]],
 [["GÉNESIS 6","VERSÍCULOS","1 AL 5"],["EL","CONTEXTO","COMPLETO"],["LA GRAN","PREGUNTA","DEL TEXTO"],["HIJOS","DE","DIOS"]],
 [["TRES","LECTURAS","PRINCIPALES"],["ÁNGELES","LÍNEA DE SET","REYES"],["TRADICIÓN","JUDÍA Y","CRISTIANA"],["SIN","VEREDICTO","FINAL"]],
 [["NÚMEROS 13","LOS DOCE","ESPÍAS"],["LÍNEA","DEL","TIEMPO"],["DEL DILUVIO","A","MOISÉS"],["SIGLOS","DESPUÉS","DEL ARCA"]],
 [["NÚMEROS 13","LOS DOCE","ESPÍAS"],["CANAÁN","HEBRÓN","SIGLOS DESPUÉS"],["DESIERTO","DE","PARÁN"],["CUARENTA","DÍAS DE","EXPLORACIÓN"]],
 [["NÚMEROS 13","VERSÍCULO 33","RVR1960"],["HIJOS","DE","ANAC"],["LOS DOCE","ESPÍAS","DE ISRAEL"],["ESCALA","Y","PERSPECTIVA"]],
 [["PREGUNTAS","ABIERTAS","¿LOS MISMOS?"],["¿MIEDO","O","REALIDAD?"],["LA BIBLIA","NO LO","EXPLICA TODO"],["SIN","RESPUESTA","DEFINITIVA"]],
 [["GÉNESIS 6","VERSÍCULO 5","RVR1960"],["LA","MALDAD","DEL HOMBRE"],["EL","CONTEXTO","DEL DILUVIO"],["ANTES","DEL","ARCA"]],
 [["GÉNESIS 6","EL ARCA","DE NOÉ"],["LLUVIA","SOBRE LA","TIERRA"],["EL","DILUVIO","GÉN. 6-9"],["UN NUEVO","COMIENZO","GÉN. 9"]],
 [["TU","OPINIÓN","CUENTA"],["1 ÁNGELES","2 SET","3 REYES"],["DÉJALO","EN LOS","COMENTARIOS"],["SERIE","MISTERIOS","BÍBLICOS"]],
 [["VERSÍCULO","Y","CONTEXTO"],["SERIE","MISTERIOS","BÍBLICOS"],["LA BIBLIA","CON SU","CONTEXTO"],["SÍGUEME","PARA MÁS","MISTERIOS"]],
]
HIDE=[(S2-0.2,S3),(S4+ (find('¿quiénes')-S4)-0.1,S5),(S7-0.2,S8),(find('Dios vio que')-0.1,S8ARK),(S9,END+1)]
def page_turn(A_,B_,p):
    a=np.asarray(A_.convert('RGB'),np.float32); b=np.asarray(B_.convert('RGB'),np.float32)
    p=sstep(p); e=lerp(W+80,-700,p); k=0.35; fw=max(1.0,min(320,0.6*(W-e+80)))
    ys=np.arange(H)[:,None]; xs=np.arange(W)[None,:]
    xe=e+k*(ys-H/2); d=xs-xe
    out=np.where((d<0)[...,None],a,b)
    shade=1-0.5*np.exp(-np.clip(d-fw,0,None)/70); out=np.where((d>=fw)[...,None],b*shade[...,None],out)
    fl=(d>=0)&(d<fw)
    src=np.clip((xe-d).astype(np.int32),0,W-1); yy=np.broadcast_to(ys,src.shape)
    flap=a[yy,src]*0.55+np.array([247,244,236],np.float32)*0.45
    flap*= (0.82+0.18*(d/fw))[...,None]
    out=np.where(fl[...,None],flap,out)
    return Image.fromarray(np.clip(out,0,255).astype(np.uint8)).convert('RGBA')
def scene_at(tv):
    i=max(k for k in range(len(SC)) if SC[k][0]<=tv+1e-9)
    return i
def render(fi):
    t=fi/FPS; tv=t; dark=0.0
    for F in (FREEZE1,FREEZE2):
        if F<=t<F+FZ: tv=F; dark=0.5*ramp(t,F,F+0.06)
        elif F+FZ<=t<F+FZ+0.2: dark=0.5*(1-(t-F-FZ)/0.2)
    # which scene / transition
    img=None; cream=False; ci=0
    for k in range(1,len(SC)):
        st,fn,tr,du=SC[k]
        if tr and st-du/2<=tv<st+du/2:
            p=(tv-(st-du/2))/du
            a,ca=SC[k-1][1](tv); b,cb=fn(tv)
            img=Image.blend(a,b,sstep(p)) if tr=='fade' else page_turn(a,b,p)
            cream=cb if p>0.5 else ca; ci=k if p>0.5 else k-1; cfade=abs(p-0.5)*2
            break
    if img is None:
        ci=scene_at(tv); img,cream=SC[ci][1](tv); cfade=1.0
        if ci+1<len(SC):
            pass
    acc=np.asarray(img.convert('RGB'),np.float32)
    # big blurred word
    if cream: E.bigword(acc,tv,'NEFILIM' if tv<S6 else 'GIGANTES',NAVY,0.06)
    else: E.bigword(acc,tv,'NEFILIM' if tv<S6 else 'GIGANTES',GOLDB,0.085)
    r=E.rays(tv)
    if cream: acc+=r[...,None]*np.array([40,26,0],np.float32)*0.35
    else: acc+=r[...,None]*np.array([217,181,106],np.float32)*0.16
    E.dust(acc,tv,(154,116,50) if cream else (255,220,150),0.9 if cream else 1.0)
    if cream: acc*=(1-(1-E.VIG)*0.55)
    else: acc*=E.VIG
    if dark>0: acc*=(1-dark)
    img=Image.fromarray(np.clip(acc,0,255).astype(np.uint8)).convert('RGBA')
    # corners & subtitles
    E.corners(img,CORN[ci],min(1.0,cfade*1.0+0.0) if cfade<1 else 1.0,cream)
    E.subtitles(img,tv,cream,HIDE)
    out=np.asarray(img.convert('RGB'),np.float32)
    g=E.GRAIN[(int(tv*FPS))%len(E.GRAIN)]
    out+=g[...,None]*(0.6 if cream else 1.0)
    return np.clip(out,0,255).astype(np.uint8)
NF=int(round(VOICE_DUR*FPS))
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='frames':
        for f in sys.argv[2:]:
            fi=int(round(float(f)*FPS)); Image.fromarray(render(fi)).save(f'test/f_{f}.png')
    else:
        k,n=int(sys.argv[2]),int(sys.argv[3])
        a=NF*k//n; b=NF*(k+1)//n
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','medium','-crf','10','-pix_fmt','yuv420p',f'out/seg{k}.mp4'],stdin=subprocess.PIPE)
        t0=time.time()
        for fi in range(a,b):
            p.stdin.write(render(fi).tobytes())
            if (fi-a)%50==0: print(k,fi,b,round(time.time()-t0,1),flush=True)
        p.stdin.close(); p.wait(); print('done',k)
