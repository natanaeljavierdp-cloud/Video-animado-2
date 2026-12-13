import json, difflib, re, unicodedata
SCRIPT="¿Tu producto favorito cuesta lo mismo? Míralo bien... te están robando sin subirte el precio. Se llama reduflación. El precio se queda igual, el paquete se ve igual... pero adentro trae menos. Un paquete de galletas que traía 300 gramos ahora trae 270. Mismo precio, misma bolsa. Tú no notas nada... pero acabas de pagar más de un 10% más caro. Y no son solo las galletas. Pasa con el papel de baño que trae menos hojas, el detergente que rinde menos lavadas, el jugo que viene en una botella un poquito más flaca. Las empresas lo hacen porque saben que tú miras el precio... pero casi nadie mira el peso. La próxima vez que vayas al súper, mira en la etiqueta del estante el precio por onza o por unidad. Ese número no miente. ¿Qué producto te han encogido a ti? Te leo en los comentarios. Sígueme en Dinero Sin Filtro. Porque el dinero que no entiendes... termina controlándote a ti."
def norm(w):
    w=unicodedata.normalize("NFD",w.lower()); w="".join(c for c in w if c.isalnum()); return w
sw=SCRIPT.split()
W=json.load(open("words.json"))
ww=[w for w in W if norm(w[0])]
a=[norm(x) for x in sw]; b=[norm(x[0]) for x in ww]
sm=difflib.SequenceMatcher(None,a,b,autojunk=False)
T=[None]*len(sw)
for tag,i1,i2,j1,j2 in sm.get_opcodes():
    if tag=="equal":
        for k in range(i2-i1): T[i1+k]=(ww[j1+k][1],ww[j1+k][2])
    else:
        if j2>j1:
            s,e=ww[j1][1],ww[j2-1][2]
            n=i2-i1
            for k in range(n): T[i1+k]=(s+(e-s)*k/n,s+(e-s)*(k+1)/n)
for i in range(len(T)):
    assert T[i], sw[i]
# chunks
chunks=[];cur=[]
for i,w in enumerate(sw):
    if cur and (len(" ".join(sw[j] for j in cur+[i]))>19 or len(cur)>=4):
        chunks.append(cur);cur=[]
    cur.append(i)
    if w[-1] in ".?,":
        chunks.append(cur);cur=[]
if cur: chunks.append(cur)
out=[]
for c in chunks:
    words=[re.sub(r"\.\.\.$","...",sw[j]) for j in c]
    out.append({"words":words,"start":T[c[0]][0],"end":T[c[-1]][1]})
for k in range(len(out)-1):
    out[k]["end"]=min(max(out[k]["end"]+0.25,out[k]["end"]),out[k+1]["start"])
out[-1]["end"]+=0.4
json.dump(out,open("subs.json","w"),ensure_ascii=False,indent=0)
for o in out: print(round(o["start"],2),round(o["end"],2)," ".join(o["words"]))
