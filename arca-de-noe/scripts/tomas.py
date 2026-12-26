"""Guion tecnico: 20 tomas sincronizadas con la voz (tiempos en segundos de video)."""
import numpy as np,math
T0=.6;FIN=57.2
def ez(a,b,t):
    u=min(1,max(0,(t-a)/(b-a)));return u*u*(3-2*u)
def out(a,b,t,p=2.2):
    u=min(1,max(0,(t-a)/(b-a)));return 1-(1-u)**p
def mix(a,b,u):return np.asarray(a,float)*(1-u)+np.asarray(b,float)*u
def bez(P,u):
    P=[np.asarray(p,float) for p in P]
    while len(P)>1:P=[P[i]*(1-u)+P[i+1]*u for i in range(len(P)-1)]
    return P[0]
OUT=['arca','interior','puerta','rampa','tierra','atril','pluma']
# rayos: (t, giro en grados respecto a la camara, distancia, potencia, semilla)
RAYOS=[(.12,13,560,1.55,1),(1.32,11,640,.95,22),(2.45,-15,760,.75,2),(4.05,14,700,.6,3),(6.25,9,620,1.15,4),(7.72,-12,650,1.0,5),(8.72,15,600,1.0,6),(13.35,-14,620,.8,7),(14.9,11,700,.6,8),
 (15.62,-9,520,1.35,9),(16.28,10,560,1.2,10),(17.05,-12,540,1.2,11),(18.1,-13,600,.7,12),(21.6,5,600,.65,13),(24.2,-4,700,.45,14),(30.3,13,600,.95,15),(33.1,-8,650,.85,16),(35.0,12,560,1.1,17),
 (45.3,-13,560,1.35,18),(46.75,12,600,1.1,19),(48.05,-12,620,.9,20),(49.6,14,560,1.15,21)]
FREEZE=[(4.95,5.35),(36.08,36.55)]
def t_anim(t):
    d=0
    for a,b in FREEZE:
        if a<=t<b:return a-d
        if t>=b:d+=0      # el reloj retoma en la toma siguiente
    return t
def S(n,a,b,**k):return dict(n=n,a=a,b=b,**k)
TOMAS=[
 S('01a_vuelo',0,3.3,col=OUT,mar=1,lluvia=1.,fig='fam_quieta'),
 S('01b_afuera',3.3,5.35,col=OUT,mar=1,lluvia=1.5,pp='rocas',lente=.8),
 S('02_medidas',5.35,9.8,col=OUT,mar=1,lluvia=.9,fig='pareja'),
 S('03a_genesis',9.8,11.75,col=['mesa','BibliaG'],bib='G',lluvia=.55),
 S('03b_emerge',11.75,12.9,col=['mesa','BibliaG','hoja','arca','interior','puerta','rampa'],bib='G',lluvia=.5,mini=1),
 S('04a_animales',12.9,14.45,col=OUT,mar=1,lluvia=.9,fig='grandes',pp='rocas'),
 S('04b_animales',14.45,15.5,col=OUT,mar=1,lluvia=.9,fig='chicos',pp='rocas'),
 S('05a_cielo',15.5,16.85,col=OUT,mar=1,lluvia=1.4,pp='rocas'),
 S('05b_ola',16.85,17.95,col=OUT,mar=1,lluvia=1.4,ola=1,lente=1.),
 S('06_adentro',17.95,20.2,col=OUT,mar=1,lluvia=1.),
 S('07a_libro',20.2,23.0,col=OUT,mar=1,lluvia=1.,pp='viga'),
 S('07b_linea',23.0,25.85,col=OUT,mar=1,lluvia=1.),
 S('08a_pluma',25.85,27.6,col=OUT,mar=1,lluvia=1.),
 S('08b_punta',27.6,29.4,col=OUT,mar=1,lluvia=1.),
 S('09a_familias',29.4,32.0,col=OUT,mar=1,lluvia=1.,fig='familias',pp='rocas'),
 S('09b_manos',32.0,34.6,col=OUT,mar=1,lluvia=1.,fig='familias2'),
 S('09c_cierra',34.6,36.55,col=OUT,mar=1,lluvia=1.3,pp='rocas'),
 S('10a_calma',36.55,40.0,col=OUT,mar=1,lluvia=.10,calma=1,fig='pareja'),
 S('10b_lucas',40.0,42.75,col=['mesa','BibliaL'],bib='L',lluvia=0),
 S('10c_nombres',42.75,45.2,col=['mesa','BibliaL'],bib='L',lluvia=0),
 S('11a_orilla',45.2,47.9,col=OUT,mar=1,lluvia=1.6,pp='rocas',lente=.9),
 S('11b_borde',47.9,50.6,col=OUT,mar=1,lluvia=1.4),
 S('12a_hunde',50.6,53.0,col=['mesa','BibliaG','arca','interior','puerta','rampa'],bib='G',lluvia=0,mini=1),
 S('12b_vela',53.0,57.3,col=['mesa','BibliaG'],bib='G',lluvia=0)]
B=np.array([0,500.,1.])
def linea(k,x,at):   # punto del pergamino (pagina derecha) en el mundo; x en 0..1
    v=(420+128*k)/2700;loc=np.array([.42*(x+.012),.60*(.5-v),0]);loc[2]=.075*(.35+.95*math.sin(min(x*2.3,math.pi/2))**.8*(1-.42*x**1.6));return at(loc)
def camara(s,t,at):
    """devuelve posicion, objetivo, fov vertical, giro, foco(None=auto), apertura"""
    n=s['n'];a,b=s['a'],s['b'];u=(t-a)/(b-a);e=u*u*(3-2*u)
    if n=='01a_vuelo':
        q=1-(1-u)**1.3;return bez([(-110,-44,4.4),(-82,-62,6),(-34,-64,7),(-7,-49,4.6)],q),bez([(-58,-12.5,9.5),(-20,-9,9),(0,-11,6.2)],q**.8),mix(68,54,q),mix(-5,0,u),None,0
    if n=='01b_afuera':return mix((6.5,-58,2.7),(5.4,-53,2.75),u),mix((-1,-12,7.6),(0,-12,7.2),u),48-3*ez(4.93,5.0,t),1.2*math.sin(t*2),45,16
    if n=='02_medidas':
        q=ez(0,1,u)*.6+u*.4;return bez([(-125,-60,17),(-112,-92,22),(-42,-108,10),(-1.5,-37,4.2)],q),bez([(-40,-10,9),(-24,-8,9),(0,-11.5,6.4)],q),mix(59,56,u),3*(1-u),None,0
    if n=='03a_genesis':return bez([(-.10,499.20,1.95),(.06,499.48,1.86),(.155,499.68,1.72)],1-(1-u)**1.8),mix((.10,499.98,1.05),(.158,500.035,1.045),e),mix(44,39.5,e),2.5*(1-u),None,18
    if n=='03b_emerge':return bez([(.10,499.20,1.72),(-.20,498.98,1.52),(-.30,499.18,1.34)],e),mix((.03,500.0,1.05),(-.035,499.99,1.085),e),mix(47,54,e),mix(0,-3,e),None,10
    if n=='04a_animales':return mix((3.3,-39.5,2.1),(2.2,-35.6,1.9),u),mix((-.1,-15,5.4),(0,-14,5.2),u),52,1.*math.sin(t),18,60
    if n=='04b_animales':return mix((7.4,-24.6,2.4),(5.9,-22.4,2.3),u),mix((-.2,-15.6,4.3),(0,-13.6,4.8),u),56,-1.5,9,40
    if n=='05a_cielo':return mix((24,-37,2.6),(20,-33,2.5),u),mix((8,-9,17),(6,-9,13.5),e),66,mix(-7,-3,u),None,0
    if n=='05b_ola':return mix((21,-46.5,3.6),(23.5,-45.2,3.4),u),mix((45,-26,6.0),(44,-26,6.6),u),58,2.*math.sin(u*3),None,0
    if n=='06_adentro':
        q=u**.85;p=bez([(.9,-22,4.0),(.7,-9,5.0),(-1.6,-1.0,4.5),(-2.2,.2,4.5),(2.2,.1,4.4)],q);k=ez(.36,1.,u);a=mix(math.pi/2,0,k);d=mix(14,30,k);return p,p+np.array([math.cos(a)*d,math.sin(a)*d,.15]),mix(58,66,k),2*math.sin(u*3.1),None,0
    if n=='07a_libro':return bez([(.7,-5.6,4.55),(-.4,-5.8,4.5),(-1.1,-6.2,4.42)],e),mix((-1.15,-9,3.95),(-1.72,-8.8,3.62),e),mix(64,60,u),mix(2,0,u),2.3,30
    if n=='07b_linea':
        L=linea(0,.45,at);C=at(np.array([0,.05,.05]));return mix((-1.42,-7.0,4.45),L+[.02,.42,.52],e),mix(C,L+[0,.03,0],e),mix(50,44,e),mix(0,-2.5,e),None,22
    if n=='08a_pluma':return mix((-1.05,-6.75,4.25),(-1.45,-6.95,4.2),e),mix((-1.95,-8.25,3.62),(-1.62,-8.25,3.52),e),mix(48,44,e),mix(-1,1,u),None,26
    if n=='08b_punta':
        L=linea(0,.14,at);return mix(L+[-.10,.56,.40],L+[.03,.40,.24],e),mix(L+[-.03,0,.09],L+[-.04,0,.045],e),mix(44,40,e),mix(-2,1.5,u),None,24
    if n=='09a_familias':return mix((-3.4,-41,2.0),(-1.6,-37,2.2),u),mix((.2,-15,5.3),(0,-14,5.3),u),52,.8*math.sin(t*1.3),17,60
    if n=='09b_manos':return mix((6.6,-25.8,2.6),(5.0,-23.2,2.9),u),mix((-.3,-16.5,4.5),(0,-14.4,4.8),u),mix(52,48,u),1,10,40
    if n=='09c_cierra':
        k=min(t,36.08);u2=(k-a)/(36.08-a);z=ez(36.08,36.15,t)*2.5+max(0,t-36.08)*1.5;return mix((-3.2,-33,2.3),(-1.6,-26.5,2.9),u2),mix((.2,-12,5.4),(0,-12,5.2),u2),50-z,-1.5*u2,None,0
    if n=='10a_calma':return bez([(-34,-88,6),(-30,-96,8),(-22,-100,11)],e),mix((-6,-10,14),(-3,-10,26),e),mix(56,60,e),0,None,0
    if n=='10b_lucas':return bez([(-.42,499.30,1.55),(-.20,499.30,1.72),(.02,499.42,1.76)],e),mix((.02,500.04,1.06),(.12,500.02,1.05),e),mix(44,43,u),mix(-3,0,e),None,20
    if n=='10c_nombres':return mix((.10,499.62,1.73),(.165,499.70,1.70),e),mix((.145,500.02,1.05),(.156,500.03,1.045),e),mix(41,39,e),mix(0,-1.2,u),None,18
    if n=='11a_orilla':return mix((9,-60,2.9),(3.5,-46,2.7),u),mix((-1.5,-12,8.4),(0,-12,7.4),u),54,1.4*math.sin(t*2.2),40,14
    if n=='11b_borde':
        q=out(47.9,49.9,t,1.7);return mix((3.2,-45,2.7),(.25,-30.6,2.55),q)+[0,0,.045*math.sin(t*7.5)*(1-q)],mix((0,-12,7.0),(0,-12,5.9),q),mix(54,60,q),1.0*math.sin(t*1.9),None,0
    if n=='12a_hunde':return bez([(-.36,499.02,1.24),(-.22,498.92,1.45),(.04,498.86,1.66)],e),mix((0,499.98,1.10),(.02,500.02,1.06),e),mix(42,46,e),mix(2,0,e),None,14
    if n=='12b_vela':
        q=1-(1-min(1,u/.92))**1.5;return bez([(.04,498.86,1.66),(.04,498.72,1.76),(.02,498.42,1.90)],q),mix((.02,500.03,1.06),(.03,500.10,1.14),q),mix(46,47,u),0,None,16
def temblor(t,k=1.):
    s=lambda f,p:math.sin(t*f+p);return np.array([s(1.7,0)+.5*s(3.9,1),.6*s(1.3,2)+.4*s(4.3,.4),.8*s(2.1,4)+.4*s(5.1,2)])*k
def figuras(tag,t,s):
    """lista (tipo,x,y,ciclo,escala) subiendo hacia +y"""
    u=t-s['a'];R=[]
    if tag=='fam_quieta':R=[('hombre',-1.2,-20+u*.8,1.1,1),('mujer',-.3,-20.2+u*.8,1.1,1),('nino',.4,-20+u*.8,.8,1),('elefante',0,-14.6+u*.7,1.9,.9)]
    if tag=='pareja':R=[('hombre',-.6,-22+u*.7,1.1,1),('mujer',.4,-22.1+u*.7,1.1,1)]
    if tag=='grandes':R=[('elefante',-1.25,-16.6+u*1.15,1.9,.92),('elefante',1.25,-17.4+u*1.15,1.9,.88),('jirafa',-.95,-22.2+u*1.2,1.7,.92),('jirafa',.95,-23.4+u*1.2,1.7,.86),('leon',-1.3,-28.0+u*1.1,1.2,1),('leon',.2,-28.8+u*1.1,1.2,1),('oveja',1.5,-30.2+u*1.,.9,1)]
    if tag=='chicos':R=[('leon',-1.1,-18.2+u*1.2,1.2,1.05),('leon',.3,-18.9+u*1.2,1.2,1.05),('oveja',-1.0,-21.1+u*1.1,.8,1.05),('oveja',.6,-21.6+u*1.1,.8,1.05),('jirafa',-.9,-14.4+u*1.2,1.7,.9),('oveja',-.6,-23.3+u*1.1,.8,1.0),('oveja',.9,-23.9+u*1.1,.8,1.0)]
    fam=lambda x,y,q:[('hombre',x-.78,y,1.15,1),('nino',x-.12,y-.05,.82,1),('mujer',x+.48,y+.05,1.1,1)][:q]
    if tag=='familias':R=fam(-.9,-15.6+u*1.0,3)+fam(1.0,-18.6+u*1.0,3)+fam(-.8,-22.0+u*1.0,3)+[('hombre',1.1,-24.2+u,1.15,1),('mujer',1.75,-24.1+u,1.1,1)]+fam(-.2,-27.4+u*1.0,3)
    if tag=='familias2':R=fam(-.6,-19.4+u*1.05,3)+fam(.7,-16.2+u*1.05,3)+fam(.3,-23.4+u*1.05,3)
    return R
