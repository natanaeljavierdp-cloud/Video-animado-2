"""subtitulos: guion exacto partido en grupos de 1 a 4 palabras; * = palabra clave (amarillo); tiempos de Whisper"""
import json
T="""¿La ropa vieja|es *cubana?|Pues no nació|en *Cuba.|Y no te rías,|*boricua,|que el *gandul|tampoco es|de *Puerto *Rico.|¿Y tú,|*dominicano?|Tu *bandera|tiene un *color|que nadie encuentra|en el plato.|Vamos a ver|los *tres *platos…|por *dentro.|La *ropa *vieja|viene de las|*Islas *Canarias,|y se hacía|con las *sobras|del *puchero.|Llegó a *Cuba|con los canarios,|y el cubano|le metió *tomate,|*ají y *sazón,|hasta volverla|*plato *nacional.|¡Con *sobras,|mi hermano!|Pero el *boricua|viene con|su *caldero.|El *gandul salió|de la *India,|pasó por *África|y llegó|al *Caribe.|Cayó en|el *sofrito,|con *arroz|y *cerdo,|y ya no hay|*Navidad sin él.|¿Y el *pegao?|¡Por ese *pegao|se pelean|hasta los *primos!|Y hay|algo más:|el *dominicano|se come|su *bandera.|El *blanco|es el *arroz.|El *rojo,|la *habichuela.|¿Y el *azul?|Dicen que es|la *carne.|*¡Azul!|Ahí hay que|tener *fe…|y mucha *hambre.|Si solo pudieras|comerte *uno|por el resto|de tu vida,|¿cuál sería:|*ropa *vieja,|*arroz con *gandules|o la *bandera?"""
def groups(raw):
    w=[[a.strip(),float(b),float(c)] for a,b,c in raw]; i=next(k for k in range(len(w)) if w[k][0]=='volver'); w[i:i+2]=[['volverla',w[i][1],w[i+1][2]]]
    G=[[(x.lstrip('*'),x.startswith('*')) for x in g.split()] for g in T.split('|')]; assert sum(map(len,G))==len(w),(sum(map(len,G)),len(w)); out=[];k=0
    nrm=lambda s:''.join(c for c in s.lower().replace('ú','u') if c.isalpha())
    for g in G:
        r=[]
        for t,key in g:
            if nrm(t)!=nrm(w[k][0]): print('corregida',w[k][0],'->',t)
            r.append((t,key,w[k][1],w[k][2])); k+=1
        out.append(r)
    R=[]
    for i,g in enumerate(out):
        a=g[0][2]; e=g[-1][3]; nx=out[i+1][0][2] if i+1<len(out) else e+.35; R.append((a,min(nx,e+.35),g))
    return R
