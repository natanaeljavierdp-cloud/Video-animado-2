import json,re,difflib,unicodedata
def norm(w):
    w=unicodedata.normalize('NFD',w.lower()); w=''.join(c for c in w if unicodedata.category(c)!='Mn')
    return re.sub(r'[^a-z0-9]','',w)
wh=json.load(open('words.json'))
sc=open('script.txt').read().split()
a=[norm(w) for w in sc]; b=[norm(w[0]) for w in wh]
sm=difflib.SequenceMatcher(None,a,b,autojunk=False)
T=[None]*len(sc)
for tag,i1,i2,j1,j2 in sm.get_opcodes():
    if tag=='equal':
        for k in range(i2-i1): T[i1+k]=(wh[j1+k][1],wh[j1+k][2])
    elif j2>j1:  # distribute replaced span
        s,e=wh[j1][1],wh[j2-1][2]; n=i2-i1
        for k in range(n): T[i1+k]=(s+(e-s)*k/n, s+(e-s)*(k+1)/n)
        print('REPL',sc[i1:i2],[w[0] for w in wh[j1:j2]])
    else: print('UNMATCHED',sc[i1:i2])
# fill gaps
for i in range(len(T)):
    if T[i] is None:
        p=T[i-1][1]; j=i
        while T[j] is None: j+=1
        T[i]=(p,T[j][0])
out=[[w,round(s,3),round(e,3)] for w,(s,e) in zip(sc,T)]
json.dump(out,open('aligned.json','w'),ensure_ascii=False,indent=0)
print(len(out))
