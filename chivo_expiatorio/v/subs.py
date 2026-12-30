"Subtitulos palabra por palabra. *palabra = dorado. Texto del guion original, tiempos de Whisper"
import json,sys,re,os
C="""Me usaron de|*chivo *expiatorio|Seguro lo|has dicho…|pero ese chivo|*existió de *verdad|Y lo que|le hicieron|fue *peor de|lo que te|imaginas|Hace más de|*tres *mil *años|en el *desierto|un *pueblo entero|cargaba con|sus *culpas|*Mentiras|*Traiciones|Cosas que nadie|quería *confesar|Una vez|al año|traían *dos|*chivos|y echaban|*suertes|Uno era|*sacrificado|El otro|quedaba *vivo|Pero lo que|le tocaba|al vivo es|lo que *casi|*nadie *sabe|El *sacerdote|le ponía las|*dos *manos|en la *cabeza…|y *confesaba|en voz alta|todo lo malo|que había hecho|el *pueblo|*Todo caía|*sobre *él|Y el chivo|*no *había|*hecho *nada|Después lo|soltaban en|el *desierto|*lejos|cargando *culpas|que *no eran|*suyas|Está en|*Levítico|capítulo|*dieciséis|Y de ahí|viene la *frase|que tú|usas *hoy|Pero mira|la *diferencia|Aquel pueblo|*confesaba|lo que hizo|*Nosotros|buscamos|un *chivo…|para no tener|que *confesarlo|Y *a *ti|¿cuándo te tocó|cargar con|una *culpa que|*no era *tuya?|Sígueme en|*Versículo|y *Contexto|Porque un|*versículo|*sin *contexto…|es solo|*media *historia"""
def build(wj):
    d=json.load(open(wj)); W=[w for s in d.get('segments',[d]) for w in s.get('words',[])] if isinstance(d,dict) else d; g=lambda w:(w.get('word') or w.get('w') or w.get('text'),w.get('start',w.get('s')),w.get('end',w.get('e'))) if isinstance(w,dict) else tuple(w[:3])
    W=[g(w) for w in W]; out=[]; i=0
    toks=[]
    for w,a,b in W:
        k=re.sub(r'[^\wáéíóúñü]','',w.lower())
        if k=='3': toks+=[('tres',a,a+.18),('mil',a+.18,b)]
        elif k=='000': toks[-1]=('mil',toks[-1][1],max(b,toks[-1][2]))
        elif k=='3000': toks+=[('tres',a,(a+b)/2),('mil',(a+b)/2,b)]
        elif k=='16': toks.append(('dieciséis',a,b))
        elif k: toks.append((k,a,b))
    for c in C.split('|'):
        L=[]
        for w in c.split():
            t=w.replace('*',''); k=re.sub(r'[^\wáéíóúñü]','',t.lower()); assert toks[i][0]==k,(toks[i],k,i); L.append((t,w.startswith('*'),toks[i][1],toks[i][2])); i+=1
        out.append(L)
    assert i==len(toks),(i,len(toks)); R=[]
    for j,L in enumerate(out):
        a=L[0][2]-.04; e=L[-1][3]+.32; e=min(e,out[j+1][0][2]-.04) if j+1<len(out) else e; R.append((a,e,L))
    return R
if __name__=='__main__':
    for a,e,L in build(sys.argv[1]): print(f'{a:6.2f} {e:6.2f}',' '.join(w for w,*_ in L))
