import json, re, difflib
SCRIPT = """Si vives en Estados Unidos, o tienes familia aquí, hoy pasaron tres cosas que afectan directamente a tu casa… y una de ellas ya tiene fecha límite.
¿Entraste legal a Estados Unidos para reunirte con tu familia? Ese permiso ya no te protege.
El gobierno de Trump acaba de cancelar la reunificación familiar para siete países: Colombia, Cuba, Ecuador, El Salvador, Guatemala, Haití y Honduras.
Va a llegar una carta. Y desde ese día, el reloj corre: 60 días. Se va el permiso… y se va el trabajo.
Más de 25.000 personas entraron por esa puerta. Más de la mitad, desde 2023. En enero, un juez frenó el primer intento. Hoy lo vuelven a intentar.
Pero eso no es todo. Mientras tanto, en México, el peso se hundió hasta los 20 por dólar, algo que no pasaba en más de un año. ¿Y sabes qué significa eso? Que si tú mandas dólares esta Navidad, a tu familia le llegan más pesos.
Y hay algo más. El petróleo se desplomó más de un 5%. ¿La razón? Se habla del fin de la guerra en Irán. Si se confirma, tu gasolina podría bajar.
Una puerta que se cierra. Un dólar que rinde más. Un tanque que podría salir más barato. Todo… en un solo día.
Ahora dime tú: ¿cuál te pega más, la familia, la remesa o la gasolina? Te leo en los comentarios."""
def norm(s): return re.sub(r"[^\wáéíóúñü%]","",s.lower().replace(".000","000"))
def run(wpath, out):
    W=json.load(open(wpath))
    # merge "25" + ".000"
    M=[]
    for w,s,e in W:
        if w.startswith(".000") and M: M[-1]=[M[-1][0]+w,M[-1][1],e]
        else: M.append([w,s,e])
    toks=SCRIPT.split()
    a=[norm(t) for t in toks]; b=[norm(w) for w,_,_ in M]
    sm=difflib.SequenceMatcher(a=a,b=b,autojunk=False)
    T=[None]*len(toks)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size): T[blk.a+k]=(M[blk.b+k][1],M[blk.b+k][2])
    miss=[toks[i] for i,x in enumerate(T) if x is None]
    # interpolate missing
    for i in range(len(T)):
        if T[i] is None:
            p=max([j for j in range(i) if T[j]] or [None]) if any(T[:i]) else None
            n=next((j for j in range(i+1,len(T)) if T[j]),None)
            s=T[p][1] if p is not None else 0; e=T[n][0] if n is not None else s+0.3
            T[i]=(s,max(s+0.05,e))
    res=[{"w":t,"s":round(x[0],3),"e":round(x[1],3),"para":0} for t,x in zip(toks,T)]
    # paragraph index
    pi=0;k=0
    for li,line in enumerate(SCRIPT.split("\n")):
        for t in line.split(): res[k]["para"]=li; k+=1
    json.dump(res,open(out,"w"),ensure_ascii=False,indent=0)
    print("missing:",miss, len(res))
if __name__=="__main__":
    import sys; run(sys.argv[1],sys.argv[2])
