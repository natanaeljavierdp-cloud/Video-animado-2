import json,re
exec(open("subs.py").read().split("chunks=[]")[0])
P="""Si vas a vender tu carro,|nunca pidas 10,000 dólares.|Pide 9,850.|Y te explico por qué|eso te deja más dinero|en el bolsillo.|Esto se llama|anclaje preciso.|En una negociación,|el primer número que se dice|se convierte en el ancla.|Todo lo demás|gira alrededor de él.|Pero no todos los números|pesan igual.|Un número redondo,|como 10,000,|suena a que lo inventaste.|Y la otra persona|se siente libre|de bajarte bastante.|Te doy 8,000.|En cambio,|9,850|suena a que hiciste cuentas.|A que investigaste el mercado.|Y entonces la contraoferta|es mucho más pequeña.|Investigadores de la|Universidad de Columbia|lo comprobaron.|Cuando la primera oferta|era un número exacto,|la gente rebajaba|mucho menos el precio|que cuando era|un número redondo.|Y las tiendas lo saben.|Por eso ves precios|como 19.97|o casas a 347,900.|Ese número|no es casualidad.|Está diseñado|para que no regatees.|Así que la próxima vez|que negocies tu sueldo,|tu carro o tu renta,|no redondees.|Pon un número exacto|y defiéndelo.|Sígueme en|Dinero Sin Filtro.|Porque el dinero|que no entiendes...|termina controlándote a ti.""".split("|")
norm=lambda s:re.sub(r'[^\wáéíóúñ]','',s.lower())
i=0;out=[]
for p in P:
    ws=p.split(); seg=toks[i:i+len(ws)]
    assert [norm(x) for x in ws]==[norm(x[2]) for x in seg],(p,seg)
    out.append([seg[0][0],seg[-1][1],ws]); i+=len(ws)
assert i==len(toks)
for k,o in enumerate(out):
    nx=out[k+1][0] if k+1<len(out) else 70.19
    o[1]=round(min(o[1]+0.5,nx),2)
json.dump(out,open("subs.json","w"),ensure_ascii=False); print(len(out),"ok")
