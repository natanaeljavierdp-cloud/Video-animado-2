import json,re,unicodedata,difflib
TEXT="""En medio de una fiesta, apareció una mano... y escribió cuatro palabras en la pared. Esa misma noche, un imperio cayó.
Babilonia. El rey Belsasar da un banquete a mil de sus príncipes, y manda traer los vasos de oro que se habían llevado del templo de Jerusalén. Beben en ellos... y alaban a sus dioses.
«En aquella misma hora aparecieron los dedos de una mano de hombre, que escribía delante del candelero.»
El rey se pone pálido. Sus rodillas daban la una contra la otra. Ninguno de sus sabios lo puede leer. Entonces llaman a un anciano: Daniel.
«Y la escritura que trazó es: MENE, MENE, TEKEL, UPARSIN.» Daniel cinco, veinticinco.
Son palabras arameas de pesos y monedas. Mene: contado. Contó Dios tu reino, y le ha puesto fin. Tekel: pesado. Pesado has sido en balanza, y fuiste hallado falto. Y Peres: dividido. Tu reino ha sido roto, y dado a los medos y a los persas. Y fíjate: peres suena casi igual que Persia.
Esa misma noche, el reino cambió de manos. Era el año quinientos treinta y nueve antes de Cristo.
Belsasar lo tenía todo... pero en la balanza de Dios, le faltó peso.
Y tú, si Dios pusiera tu vida en la balanza hoy... ¿qué pesaría más? Te leo en los comentarios.
Sígueme en Versículo y Contexto. Porque un versículo sin contexto... es solo media historia."""
def n(w):
    w=unicodedata.normalize('NFD',w.lower()); w=''.join(c for c in w if c.isalnum()); 
    return {'perez':'peres','5':'cinco','25':'veinticinco','has':'ha'}.get(w,w)
toks=TEXT.split()
W=json.load(open('words.json'))
# expand 539
WW=[]
for w,a,b in W:
    if w.startswith('539'):
        parts=['quinientos','treinta','y','nueve']; d=(b-a)/4
        for i,p in enumerate(parts): WW.append([p,a+i*d,a+(i+1)*d])
    else: WW.append([w,a,b])
A=[n(t) for t in toks]; B=[n(w[0]) for w in WW]
sm=difflib.SequenceMatcher(None,A,B,autojunk=False)
out=[None]*len(toks)
for tag,i1,i2,j1,j2 in sm.get_opcodes():
    if tag=='equal' or (tag=='replace' and i2-i1==j2-j1):
        for k in range(i2-i1): out[i1+k]=[toks[i1+k],WW[j1+k][1],WW[j1+k][2]]
    else: print('MISMATCH',tag,toks[i1:i2],[w[0] for w in WW[j1:j2]])
for i,o in enumerate(out):
    if o is None: print('none',toks[i])
json.dump(out,open('aligned.json','w'),ensure_ascii=False)
print(len(out))
