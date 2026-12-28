import json,re
LEAD=0.25
INS=[(4.05,0.9),(14.05,0.3),(29.75,0.9),(31.08,0.5),(41.93,0.3),(49.46,0.4),(56.12,0.4),(61.18,0.6)]
SIL=[(4.22395,.359887),(9.27152,.320952),(12.5727,.276961),(14.2458,.344603),(15.8928,.378413),(21.1581,.342018),(22.2324,.269184),(26.6784,.300363),(29.8766,.303016),(31.2451,.348005),(42.0849,.305193),(43.0997,.295147),(47.4056,.271088),(49.6157,.303243),(56.2718,.291293),(57.7522,.301247),(61.3299,.299025),(62.4466,.304082)]
def F(t): return LEAD+t+sum(d for c,d in INS if t>=c)
import os
D=os.path.dirname(os.path.abspath(__file__))+"/"
raw=json.load(open(D+"w.json"))
W=[]
for w,a,b,p in raw:
    if w.startswith(",0"): W[-1][2]=b; continue
    W.append([w,a,b])
SUB="""¿Un país puede/bombardear a otro|por lo que/ese otro|podría hacer/mañana?|El 28 de/diciembre,|Estados Unidos/le cayó|a instalaciones/militares|en el puerto/de La Habana.|Trump dice/que Cuba|estaba desarrollando/drones y misiles.|Cuba dice que/eso es mentira.|Pero vamos a lo/que dice la norma.|El artículo 2,/numeral 4,|de la Carta/de la ONU|prohíbe usar/la fuerza|contra otro/Estado.|¿Las/excepciones?|Que lo autorice/el Consejo|de Seguridad,|o la legítima/defensa|del/artículo 51.|Y ese artículo/habla de|ataque/armado,|no de/sospecha.|Ahí es que/está el lío.|Y mira cómo/esto nos toca|a nosotros los/dominicanos.|Dos días/antes,|las autoridades/dominicanas|anunciaron/la retención|de 5/contenedores|con más de/70,000 galones|de diésel que/iban para Cuba.|¿Eso fue/legal?|Si se confirma/lo que dicen,|sellos/alterados|y sin permiso/de transporte,|sí: la Ley 17-19/lo permite.|Ahora, si fue/por complacer|a Washington,|ahí la cosa/cambia,|porque una/sanción|de Estados/Unidos|no es ley/dominicana.|Entonces,/dime tú:|¿los dominicanos/aplicamos|nuestra/ley,|o cogimos línea/de afuera?|Sandoval/Legal:|donde la ley/se entiende."""
G=[[l.split() for l in g.split("/")] for g in SUB.split("|")]
flat=[w for g in G for l in g for w in l]
assert len(flat)==len(W),(len(flat),len(W),[(a,b[0]) for a,b in zip(flat,W)])
for i,(d,w) in enumerate(zip(flat,W)):
    n=lambda s:re.sub(r"\W","",s.lower())
    if n(d)!=n(w[0]): print("dif",i,d,w[0]) if __name__=="__main__" else None
    w[0]=d
    for e,dur in SIL:           # ajustar bordes a los silencios reales
        s=e-dur
        if s-.25<w[1]<e and w[2]>e-.06: w[1]=e; w[2]=max(w[2],e+.1)
        if w[1]<s and s<w[2]<e+.05: w[2]=s
for w in W: w[2]=F(w[2]-1e-3); w[1]=F(w[1])
def T(word,n=0,end=False):
    k=[w for w in W if re.sub(r"[^\w-]","",w[0].lower())==word]
    return k[n][2 if end else 1]
VEND=W[-1][2]
END=round((VEND+0.75)*30)/30      # aquí entra el cierre
TOTAL=END+4.0
FZ=[(T("mañana",0,True)+.02,5.18),(T("sospecha",0,True)+.02,T("ahí",0)-.1)]   # congelados
S=[0,T("el",0)-.12,T("pero")-.12,T("las",0)-.12,W[104][1]-.12,T("eso",1)-.12 if W[137][0]=="¿Eso" else 0,T("ahora")-.12,T("entonces")-.12,T("sandoval")-.12,END]
if __name__=="__main__":
    print(VEND,END,TOTAL,S,FZ)
    print(" ".join(f"{i}:{w[0]}@{w[1]:.2f}" for i,w in enumerate(W)))
