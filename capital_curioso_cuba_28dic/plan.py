# linea de tiempo (s). Voz original + pausas insertadas en silencios naturales
CUTS=[(5.36,.60),(18.27,.50),(34.24,.60)]; TAIL=.75; VOZ=45.40; CIERRE=3.5
def T(x): return x+sum(d for c,d in CUTS if x>c)
S=dict(s1=0,s2a=6.04,s2b=8.42,s2c=10.36,s3=12.72,s4=19.52,s5=22.62,s6=26.44,s7=36.16,s8=42.66,fin=T(45.40)+TAIL)
FREEZE=[(5.06,5.98,'s1'),(18.42,19.44,'s3'),(35.02,36.08,'s6')]   # tramos congelados (se renderiza un solo cuadro)
END=S['fin']
ORDER=['s1','s2a','s2b','s2c','s3','s4','s5','s6','s7','s8']
def frames(n):
    i=ORDER.index(n); a=round(S[n]*30); b=round((S[ORDER[i+1]] if i<9 else END)*30)-1; F=list(range(a,b+1))
    for x,y,k in FREEZE:
        if k==n: F=[f for f in F if not (round(x*30)<f<=round(y*30))]
    return F
