import json, re, unicodedata
S='/tmp/claude-0/s/603502910514/scratchpad'
OFF=0.30          # lead-in before the voice starts
FPS=30
SCRIPT="""¿El plato de Navidad más latino es el pernil? Dile eso a un venezolano… y prepárate.
En Venezuela, la Navidad es la hallaca: masa de maíz, guiso, hoja de plátano… y la familia entera trabajando días para hacerlas.
En México responden con tamales, bacalao y romeritos.
Pero eso no es todo. En República Dominicana y Puerto Rico, la mesa no está completa sin cerdo asado. Y en Puerto Rico, además, pasteles y coquito.
Y hay algo más: en Colombia la noche no arranca sin buñuelos y natilla, y en Cuba, el lechón asado manda.
Y en Perú, en pleno verano, muchos cenan con panetón y chocolate caliente.
Cada país jura que su Nochebuena es la mejor… pero solo una puede ganar.
Entonces dime: ¿qué país latino tiene la mejor cena de Navidad? Escribe tu país en los comentarios… y vamos a ver cuál gana."""
def norm(s):
    s=unicodedata.normalize('NFD',s.lower()); s=''.join(c for c in s if unicodedata.category(c)!='Mn')
    return re.sub(r'[^a-z0-9]','',s)
_w=json.load(open(f'{S}/work/words.json'))
TOK=SCRIPT.split()
assert len(TOK)==len(_w),(len(TOK),len(_w))
WORDS=[]
for tok,w in zip(TOK,_w):
    assert norm(tok)==norm(w['w']),(tok,w['w'])
    WORDS.append({'t':tok,'s':w['s']+OFF,'e':w['e']+OFF})
def W(word,occ=1,end=False):
    n=0
    for x in WORDS:
        if norm(x['t'])==norm(word):
            n+=1
            if n==occ: return x['e'] if end else x['s']
    raise KeyError(word)
VOICE_END=WORDS[-1]['e']
T=dict(
 pernil=W('pernil'), venez=W('venezolano'), y_prep=W('y',1), prep=W('prepárate'),
 s2=W('en',1)-0.15, venezuela=W('venezuela'), hallaca=W('hallaca'), masa=W('masa'), guiso=W('guiso'), hoja=W('hoja'),
 familia=W('familia'), trabajando=W('trabajando'), dias=W('días'), hacerlas_end=W('hacerlas',end=True),
 s3=W('en',2)-0.25, mexico=W('méxico'), tamales=W('tamales'), bacalao=W('bacalao'), romeritos=W('romeritos'),
 s4=W('pero',1)-0.05, republica=W('república'), puerto1=W('puerto',1), mesa=W('mesa'), cerdo=W('cerdo'),
 puerto2=W('puerto',2), pasteles=W('pasteles'), coquito=W('coquito'),
 s5=W('hay')-0.35, colombia=W('colombia'), bunuelos=W('buñuelos'), natilla=W('natilla'), cuba=W('cuba'),
 lechon=W('lechón'), manda=W('manda'),
 s6=W('perú')-0.45, peru=W('perú'), pleno=W('pleno'), verano=W('verano'), paneton=W('panetón'), chocolate=W('chocolate'),
 s7=W('cada')-0.1, solo=W('solo'), ganar=W('ganar'),
 s8=W('entonces')-0.05, escribe=W('escribe'), end=VOICE_END,
)
FREEZES=[(T['y_prep'],T['y_prep']+0.30),(T['solo'],T['solo']+0.40)]
MAIN_DUR=round(VOICE_END+0.9,2)
CLOSE_DUR=3.5
if __name__=='__main__':
    for k,v in T.items(): print(f'{k:14s}{v:7.2f}')
    print('MAIN',MAIN_DUR)
