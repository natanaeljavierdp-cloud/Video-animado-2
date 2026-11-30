import json,re
W=json.load(open('words.json'))
W=[[0.0,W[1][1],'Es']]+W[2:]
G="""Es uno de|los versículos|más tatuados|del mundo|Aparece en|camisetas|en gimnasios|y en estadios|Pero casi nadie|sabe dónde|lo escribió Pablo|Filipenses 4|versículo 13|Todo lo puedo|en Cristo|que me fortalece|Pablo no lo escribió|después de|una victoria|Lo escribió|encadenado|preso|sin saber si|saldría vivo|Unos versículos antes|dice que aprendió|a estar contento|en cualquier|situación|Con hambre|o saciado|con mucho|o con nada|La iglesia|de Filipos|le había mandado|una ayuda|y Pablo|les da las gracias|Pero les aclara algo|Su paz|no dependía|de tener|o no tener|En griego|la palabra que usa|significa|tengo fuerza para|O sea|no es puedo|ganar todo|lo que quiera|Es puedo aguantar|lo que venga|porque Cristo|me sostiene|No es una promesa|de éxito|Es una promesa|de fuerza|cuando todo falla|Sígueme en|Versículo y Contexto|porque un versículo|sin contexto|es solo|media historia""".split('|')
words=[[s,e,re.sub(r'[.,;]$','',w)] for s,e,w in W]
out=[];i=0
for g in G:
    toks=g.split(); grp=words[i:i+len(toks)]
    assert [x[2] for x in grp]==toks,(g,[x[2] for x in grp])
    i+=len(toks); out.append(grp)
assert i==len(words)
res=[]
for k,g in enumerate(out):
    nxt=out[k+1][0][0] if k+1<len(out) else 59.05
    res.append(dict(s=round(g[0][0],3),e=round(min(nxt,g[-1][1]+0.6),3),w=[[round(x[0],3),x[2]] for x in g]))
json.dump(res,open('subs.json','w'),ensure_ascii=False)
print(len(res),'groups ok')
