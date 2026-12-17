import json, sys, re
W=sys.argv[1]
SCRIPT='''Un hombre encadenado escribió una frase. Dos mil años después, los campeones la llevan tatuada. Pero él no hablaba de ganar.
Filipenses 4:13. "Todo lo puedo en Cristo que me fortalece."
Mira dónde estaba Pablo cuando lo escribió. Preso. Sin saber si saldría vivo.
Y hay una pista que casi nadie lee. Un versículo antes, Pablo dice que aprendió un secreto. En griego usa una palabra que aparece una sola vez en todo el Nuevo Testamento. Era la palabra para quien era iniciado en un misterio.
¿Y cuál era ese secreto? Estar en paz con hambre o con la mesa llena. Con mucho o sin nada.
Entonces "todo lo puedo" no significa "todo lo voy a lograr". Significa "todo lo puedo atravesar".
No es un versículo para cuando ganas. Es para la noche en que no entiendes nada, y aun así sigues en pie.
¿Y tú, qué estás atravesando hoy que solo puedes con Él?
Sígueme en Versículo y Contexto. Porque un versículo sin contexto... es solo media historia.'''
toks=SCRIPT.split()
ws=json.load(open(f"{W}/words.json")); tm=json.load(open(f"{W}/tmap.json"))
def m(t):
    o,n=tm[0]
    for a,b in tm:
        if a<=t+1e-6: o,n=a,b
    return round(n+(t-o),3)
print(len(toks),len(ws))
out=[]
for t,(w,a,b) in zip(toks,ws):
    out.append([t,m(a),m(b)])
    if re.sub(r'\W','',t.lower())!=re.sub(r'\W','',w.lower()): print("diff",t,w)
json.dump(out,open(f"{W}/words_new.json","w"),ensure_ascii=False)
