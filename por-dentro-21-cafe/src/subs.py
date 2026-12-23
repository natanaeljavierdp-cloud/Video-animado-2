import json,os
R=os.path.join(os.path.dirname(__file__),'..')
TXT="""¿El café es|un grano?|No.|Es la semilla|de una fruta|roja y dulce,|parecida a|una cereza.|Y tres países|la trabajan|a su manera.|Mira por dentro.|Casi siempre trae|dos semillas,|cubiertas por|una miel pegajosa.|Y la forma|de quitar|esa miel…|cambia el sabor.|Colombia|casi siempre|la lava.|Quita la cáscara,|deja fermentar|la semilla|y la limpia|con agua.|Así sale un café|suave y limpio.|Brasil seca|mucho de su café|al sol,|con la fruta entera.|Queda más dulce|y con más cuerpo.|Y ningún país|del mundo|produce tanto café.|¿Y Honduras?|Lo cultiva|en la montaña,|lo lava|y lo seca|al sol.|Es el mayor|productor|de Centroamérica.|Pero eso|no es todo.|Hasta aquí,|el café es verde.|El color|y el aroma|que conoces|nacen cuando|se tuesta.|La misma fruta,|y tres maneras|de trabajarla.|Ahora dime|la verdad:|¿cuál es el mejor café?|¿El colombiano,|el brasileño|o el hondureño?|Te leo en|los comentarios.|Síguenos|para ver|más cosas…|por dentro."""
KEY=set("grano no semilla fruta cereza tres dentro semillas miel sabor colombia lava cáscara fermentar agua suave limpio brasil sol entera dulce cuerpo mundo honduras montaña centroamérica verde color aroma tuesta colombiano brasileño hondureño comentarios síguenos mayor".split())
norm=lambda w:''.join(c for c in w.lower() if c.isalpha())
W=json.load(open(f'{R}/words.json'))
def chunks():
    """[(inicio, fin, [(palabra, t, clave)])]"""
    i=0;o=[]
    for c in TXT.split('|'):
        q=[]
        for w in c.split():
            assert norm(w)==norm(W[i][2]),(w,W[i]);q.append((w,W[i][0],norm(w) in KEY));i+=1
        o.append([q[0][1],W[i-1][1],q])
    assert i==len(W),(i,len(W))
    for k in range(len(o)):
        n=o[k+1][0] if k+1<len(o) else o[k][1]+.35
        o[k][1]=n if n-o[k][1]<.45 else o[k][1]+.3
    return o
if __name__=='__main__':
    for a,b,q in chunks():print(f'{a:.2f}-{b:.2f}',' '.join(w for w,_,_ in q))
