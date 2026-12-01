import json
w=json.load(open('words.json'))
W=[]
for i,(t,s,e) in enumerate(w):
    if i==32: W.append(["2:8",s,w[33][2]]); continue
    if i==33: continue
    t={"parece":"aparece","anunciación":"Anunciación"}.get(t,t)
    W.append([t,s,e])
groups=[];cur=[]
for i,x in enumerate(W):
    cur.append(x)
    nxt=W[i+1] if i+1<len(W) else None
    chars=sum(len(y[0])+1 for y in cur)
    brk = nxt is None or x[0][-1] in '.,?!' or len(cur)>=4 or (nxt and nxt[1]-x[2]>0.3) or (nxt and chars+len(nxt[0])>19)
    if brk: groups.append(cur);cur=[]
out=[]
for gi,g in enumerate(groups):
    # line wrap at ~13 chars
    tot=sum(len(x[0]) for x in g)+len(g)-1
    if tot<=17 or len(g)==1: lines=[g]
    else:
        best=min(range(1,len(g)),key=lambda k:abs(sum(len(x[0])+1 for x in g[:k])-sum(len(x[0])+1 for x in g[k:])))
        lines=[g[:best],g[best:]]
    start=g[0][1]; end=min(57.2,g[-1][2]+0.35)
    if gi+1<len(groups): end=min(end if groups[gi+1][0][1]-g[-1][2]>0.6 else groups[gi+1][0][1], groups[gi+1][0][1])
    out.append({"s":start,"e":end,"lines":[[{"w":x[0],"s":x[1],"e":x[2]} for x in l] for l in lines]})
json.dump(out,open('subs.json','w'),ensure_ascii=False)
for o in out: print(round(o['s'],2),round(o['e'],2),' / '.join(' '.join(x['w'] for x in l) for l in o['lines']))
