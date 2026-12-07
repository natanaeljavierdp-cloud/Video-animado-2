import json, re
D='/tmp/claude-0/s/199535344599/scratchpad/sub'
W=json.load(open(f'{D}/words.json'))
out=[]
for w in W:
    t=w['w']
    if t.lower().startswith('zonar'): t='sonar'+t[5:]
    if t.startswith('¿Catrever'):
        out.append({'w':'¿Te','s':w['s'],'e':w['s']+0.15}); t='atreverías'; w=dict(w); w['s']+=0.16
    out.append({'w':t,'s':w['s'],'e':w['e']})
W=out
KEYS={'SUBMARINO','ACERO','HUNDE','PROPÓSITO','SUBIR','SECRETO','AGUA','ABRIRLO','CASCO','GRUESO','TRIPULACIÓN','TANQUES','AIRE','TIMONES','HÉLICE','MÁSTILES','PERISCOPIO','SONAR','VÁLVULAS','PESADO','COMPRIMIDO','FLOTA','PRESIÓN','10','ATMÓSFERA','300','TONELADAS','LUZ','ESCUCHA','OCÉANO','OXÍGENO','MESES','COMENTARIOS','DENTRO','NARIZ','EXPULSA'}
COUNTS=[2,3,2,3,2,3,3,2,3,3,3,2,2,2,2,3,2,3,4,2,2,3,3,3,2,4,3,3,2,4,3,2,3,4,3,4,2,2,3,3,3,3,3,3,3,2,2,3,2,2,1,3,2,2,2,3,1,4,4,2,2,2,1,3,2,3,1,2,2,2]
assert sum(COUNTS)==len(W), (sum(COUNTS), len(W))
chunks=[]; i=0
for c in COUNTS:
    chunks.append(W[i:i+c]); i+=c
subs=[]
for j,c in enumerate(chunks):
    s=c[0]['s']-0.05
    e=min(c[-1]['e']+0.5, chunks[j+1][0]['s']-0.04) if j+1<len(chunks) else c[-1]['e']+0.6
    words=[x['w'].upper() for x in c]
    words=[w.replace('DENTRO.','DENTRO.') for w in words]
    keys=[w for w in words if re.sub(r'[¿?¡!.,…]','',w) in KEYS]
    subs.append({'s':round(s,3),'e':round(e,3),'words':words,'keys':keys,'wt':[x['s'] for x in c]})
# final "Síguenos para ver más cosas… por dentro."
for sb in subs:
    if sb['words'][-1]=='COSAS': sb['words'][-1]='COSAS…'
json.dump({'words':W,'subs':subs},open(f'{D}/work/subs.json','w'),ensure_ascii=False,indent=0)
for sb in subs: print(sb['s'],sb['e'],' '.join(sb['words']),'|',sb['keys'])
