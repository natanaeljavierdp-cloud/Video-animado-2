import json
A=json.load(open('/tmp/claude-0/s/600481205792/scratchpad/nef/aligned.json'))
VOICE_DUR=92.525714
FPS=24
def find(phrase, after=0.0, end=False):
    ws=phrase.split()
    import re
    n=lambda w: re.sub(r'[^\wáéíóúñü]','',w.lower())
    for i in range(len(A)-len(ws)+1):
        if A[i][1]>=after-0.01 and all(n(A[i+k][0])==n(ws[k]) for k in range(len(ws))):
            return A[i+len(ws)-1][2] if end else A[i][1]
    raise KeyError(phrase)
def idx(phrase, after=0.0):
    import re
    ws=phrase.split(); n=lambda w: re.sub(r'[^\wáéíóúñü]','',w.lower())
    for i in range(len(A)-len(ws)+1):
        if A[i][1]>=after-0.01 and all(n(A[i+k][0])==n(ws[k]) for k in range(len(ws))): return i
    raise KeyError(phrase)
# key times
FREEZE1=find('explicar.',end=True)-0.05      # after "explicar"
FREEZE2=find('extraño.',end=True)-0.05
FZ=0.3
S2=find('«Había')-0.25
S3=find('La palabra hebrea')-0.2
S4=find('Y aquí empieza')-0.15
S5=find('Hay tres')-0.2
S6=find('Pero hay un detalle')-0.2
S6MAP=find('los espías que envió')+0.65
S7=find('«También vimos')-0.25
S8=find('¿Eran los mismos?')-0.2
S8B=find('Pero el versículo cinco')-0.1
S8ARK=find('Y por eso vino')-0.1
S9=find('Y tú,')-0.2
S10=find('Sígueme')-0.2
END=VOICE_DUR
if __name__=='__main__':
    for k,v in list(globals().items()):
        if k.isupper() and isinstance(v,float): print(k,round(v,2))
