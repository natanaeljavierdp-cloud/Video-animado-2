import json,re
W=json.load(open("words.json"))
toks=[]
for s,e,w in W:
    if re.match(r'^\.\d',w) and toks: toks[-1]=[toks[-1][0],e,toks[-1][2]+w]
    else: toks.append([s,e,w])
for t in toks:
    w=re.sub(r'(\d+)\.(\d{3})',r'\1,\2',t[2])
    w={"regates.":"regatees.","redondes.":"redondees.","entiendes,":"entiendes..."}.get(w,w)
    t[2]=w
for i,t in enumerate(toks):
    if t[2]=="Sígueme":
        toks[i+2][2]="Dinero";toks[i+3][2]="Sin";toks[i+4][2]="Filtro."
chunks=[];cur=[]
for i,t in enumerate(toks):
    if cur and (t[0]-cur[-1][1]>0.35): chunks.append(cur);cur=[]
    cur.append(t)
    if len(cur)>=4 or (re.search(r'[.,?]$',t[2]) and len(cur)>=2) or re.search(r'\.$',t[2]):
        chunks.append(cur);cur=[]
if cur: chunks.append(cur)
out=[]
for i,c in enumerate(chunks):
    st=c[0][0]; en=c[-1][1]+0.35
    if i+1<len(chunks): en=min(en+0.3,chunks[i+1][0][0])
    out.append([round(st,2),round(en,2),[x[2] for x in c]])
json.dump(out,open("subs.json","w"),ensure_ascii=False)
for o in out: print(o[0],o[1]," ".join(o[2]))
