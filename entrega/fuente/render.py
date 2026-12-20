import cairo, json, math, sys, subprocess, numpy as np
from PIL import Image
from gfx import *
from timeline import *
W,H=1080,1920
WK=f'{S}/work'
# ------------------------------------------------------------------ assets
SAT=surf_from_pil(Image.open(f'{WK}/sat_graded.png'))
LON0,LAT0,RPX=-130.0,55.0,30.0
NOISE=surf_from_pil(Image.open(f'{WK}/noise_tile.png').convert('RGBA'))
GRAIN=[surf_from_pil(Image.open(f'{WK}/grain{i}.png').convert('RGBA')) for i in range(4)]
FLAG={c:surf_from_pil(Image.open(f'{WK}/flag_{c}.png')) for c in ['ve','mx','do','pr','co','cu','pe']}
FLAG_FRAC=560/680   # circle diameter / sprite width
EMOJI=surf_from_pil(Image.open(f'{WK}/emoji_down.png'))
CC=[f for f in json.load(open(f'{WK}/countries.json')) if f['polys']]
for f in CC:
    f['arr']=[[np.array(r,dtype=np.float64) for r in poly] for poly in f['polys']]
    allp=np.concatenate([r for poly in f['arr'] for r in poly])
    f['bb']=(allp[:,0].min(),allp[:,0].max(),allp[:,1].min(),allp[:,1].max())
BYID={f['id']:f for f in CC}
CLOSE_BG=(10/255,40/255,90/255)

def flag(ctx,code,cx,cy,d,scale=1.0,alpha=1.0,glow=0.0):
    if scale<=0 or alpha<=0: return
    if glow>0:
        radial(ctx,cx,cy,d*0.5*scale*1.55,(1,0.35,0.3),0.55*glow*alpha)
    draw_surface(ctx,FLAG[code],cx,cy,d*scale/FLAG_FRAC,alpha)

# ------------------------------------------------------------------ map
def to_screen(cam,lon,lat):
    clon,clat,sc,sx,sy=cam
    return sx+(lon-clon)*sc, sy+(clat-lat)*sc

def draw_map(ctx,cam,hl,t,clip=None):
    clon,clat,sc,sx,sy=cam
    ctx.save()
    if clip: ctx.rectangle(*clip); ctx.clip()
    ctx.set_source_rgb(0.02,0.05,0.10); ctx.paint()
    # satellite
    ctx.save(); x0,y0=to_screen(cam,LON0,LAT0); ctx.translate(x0,y0); k=sc/RPX; ctx.scale(k,k)
    ctx.set_source_surface(SAT,0,0); ctx.get_source().set_filter(cairo.FILTER_GOOD if k<1 else cairo.FILTER_BILINEAR); ctx.paint(); ctx.restore()
    # map-space fine texture (keeps detail when zoomed)
    ctx.save(); ctx.translate(*to_screen(cam,0,0)); kk=sc*1.2/512; ctx.scale(kk,kk)
    p=cairo.SurfacePattern(NOISE); p.set_extend(cairo.EXTEND_REPEAT); p.set_filter(cairo.FILTER_BILINEAR); ctx.set_source(p)
    ctx.set_operator(cairo.OPERATOR_SOFT_LIGHT); ctx.paint_with_alpha(0.35); ctx.restore()
    ctx.set_operator(cairo.OPERATOR_OVER)
    # graticule
    ctx.set_line_width(1.2); ctx.set_source_rgba(0.55,0.68,0.85,0.08)
    for lon in range(-130,-15,5):
        x,_=to_screen(cam,lon,0); ctx.move_to(x,0); ctx.line_to(x,H)
    for lat in range(-60,60,5):
        _,y=to_screen(cam,0,lat); ctx.move_to(0,y); ctx.line_to(W,y)
    ctx.stroke()
    # countries
    vx0=clon-(sx+60)/sc; vx1=clon+(W-sx+60)/sc; vy1=clat+(sy+60)/sc; vy0=clat-(H-sy+60)/sc
    lw=max(1.0,min(2.2,sc/40))
    def path(f):
        for poly in f['arr']:
            for r in poly:
                xs=sx+(r[:,0]-clon)*sc; ys=sy+(clat-r[:,1])*sc
                ctx.move_to(xs[0],ys[0])
                for i in range(1,len(xs)): ctx.line_to(xs[i],ys[i])
                ctx.close_path()
    vis=[f for f in CC if not (f['bb'][1]<vx0 or f['bb'][0]>vx1 or f['bb'][3]<vy0 or f['bb'][2]>vy1)]
    for f in vis:
        path(f); ctx.set_source_rgba(0.35,0.45,0.6,0.10); ctx.fill_preserve()
        ctx.set_source_rgba(0.70,0.80,0.92,0.42); ctx.set_line_width(lw); ctx.stroke()
    for cid,I in hl.items():
        if I<=0.001: continue
        f=BYID[cid]
        if f not in vis: continue
        pulse=0.85+0.15*math.sin(t*3.0)
        path(f); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for wdt,al in ((22,0.10),(12,0.18),(6,0.3)):
            ctx.set_source_rgba(1,0.25,0.22,al*I*pulse); ctx.set_line_width(wdt); ctx.stroke_preserve()
        ctx.set_source_rgba(*RED,0.62*I); ctx.fill_preserve()
        ctx.set_source_rgba(1,0.55,0.5,0.95*I); ctx.set_line_width(2.6); ctx.stroke()
    ctx.restore()

# ------------------------------------------------------------------ camera
def shot_cam(vt):
    shots=[ (0.0,     0.0,(-72.0,-1.0,16.0,540,1020),(0.010,0.15,0.20)),
            (T['venez']-0.05,0.55,(-66.3,7.2,92.0,540,1110),(0.012,0.05,0.0)),
            (T['s3'],0.7,(-101.5,22.6,44.0,520,1060),(0.012,0.06,-0.02)),
            (T['s4'],0.8,(-68.9,18.7,98.0,520,1010),(0.010,-0.04,0.0)),
            (T['s5'],0.6,(-73.8,4.5,52.0,270,1080),(0.012,0.03,0.0)),
            (T['s6'],0.7,(-75.2,-9.6,64.0,560,1060),(0.012,0.04,0.02)),
            (T['s7'],0.8,(-74.0,-6.0,17.5,500,1030),(0.010,0.0,0.15)),
            (T['s8'],0.6,(-73.0,-8.0,15.5,520,1000),(0.008,0.05,0.0)) ]
    def at(i,t):
        st,tr,(lo,la,sc,sx,sy),(zr,dlo,dla)=shots[i]; dt=max(0,t-st)
        return (lo+dlo*dt,la+dla*dt,sc*(1+zr*dt),sx,sy)
    i=max(k for k in range(len(shots)) if shots[k][0]<=vt)
    c=at(i,vt)
    st,tr=shots[i][0],shots[i][1]
    if i>0 and tr>0 and vt<st+tr:
        p=ease_in_out((vt-st)/tr); a=at(i-1,vt)
        c=(lerp(a[0],c[0],p),lerp(a[1],c[1],p),math.exp(lerp(math.log(a[2]),math.log(c[2]),p)),lerp(a[3],c[3],p),lerp(a[4],c[4],p))
    return c
CUBA_CAM=lambda vt:(-79.4+0.03*(vt-T['s5']),21.8,54.0*(1+0.012*(vt-T['s5'])),810,1080)

def highlights(vt):
    h={}
    def ramp(a,b=1e9,fi=0.35,fo=0.4): return env(vt,a,b,fi,fo)
    h['VEN']=max(ramp(T['venez'],T['s3']), ramp(T['s7']+0.2))
    h['MEX']=max(ramp(T['s3']+0.3,T['s4']), ramp(T['s7']+0.3))
    h['DOM']=max(ramp(T['republica']-0.1,T['s5']), ramp(T['s7']+0.4))
    h['PRI']=max(ramp(T['puerto1']-0.1,T['s5']), ramp(T['s7']+0.5))
    h['COL']=max(ramp(T['colombia']-0.1,T['s6']), ramp(T['s7']+0.6))
    h['CUB']=max(ramp(T['cuba']-0.1,T['s6']), ramp(T['s7']+0.7))
    h['PER']=max(ramp(T['peru']-0.1,T['s7']), ramp(T['s7']+0.8))
    return h

# ------------------------------------------------------------------ atmosphere
rng=np.random.default_rng(11)
BOKEH=[(rng.uniform(0,W),rng.uniform(0,H),rng.uniform(25,80),rng.uniform(0,6.28),rng.uniform(0.04,0.11),rng.uniform(-6,6),rng.uniform(-14,-4)) for _ in range(22)]
SPARK=[(rng.uniform(40,1040),rng.uniform(150,1800),rng.uniform(8,18),rng.uniform(0,6.28),rng.uniform(0.6,1.4)) for _ in range(16)]
def atmosphere(ctx,t):
    for (x,y,r,ph,a,vx,vy) in BOKEH:
        xx=(x+vx*t)%W; yy=(y+vy*t)%H; al=a*(0.6+0.4*math.sin(t*0.9+ph))
        radial(ctx,xx,yy,r,(1,0.72,0.38),al)
    for (x,y,r,ph,sp) in SPARK:
        al=max(0,math.sin(t*sp*2.2+ph))**6
        if al>0.02: star4(ctx,x,y,r*(0.6+0.4*al),(1,0.93,0.72),al*0.9)

def grade(ctx,t):
    # top & bottom legibility gradients, vignette
    ctx.set_source(lin(0,0,0,600,[(0,(0.01,0.04,0.09,0.88)),(0.6,(0.01,0.04,0.09,0.55)),(1,(0.01,0.04,0.09,0.0))])); ctx.rectangle(0,0,W,600); ctx.fill()
    ctx.set_source(lin(0,1450,0,H,[(0,(0.01,0.04,0.09,0.0)),(1,(0.01,0.04,0.09,0.8))])); ctx.rectangle(0,1450,W,H-1450); ctx.fill()
    g=cairo.RadialGradient(W/2,H*0.52,H*0.28,W/2,H*0.52,H*0.75); g.add_color_stop_rgba(0,0,0,0,0); g.add_color_stop_rgba(1,0,0.02,0.06,0.7)
    ctx.set_source(g); ctx.paint()

# ------------------------------------------------------------------ subtitles
def build_chunks():
    tmp=cairo.ImageSurface(cairo.FORMAT_ARGB32,10,10); c=cairo.Context(tmp); font(c,74,'Black')
    chunks=[]; cur=[]
    for i,w in enumerate(WORDS):
        cur.append(i)
        txt=' '.join(WORDS[j]['t'].upper() for j in cur)
        brk=w['t'][-1] in ',.:?…' or len(cur)>=4
        nxt=WORDS[i+1] if i+1<len(WORDS) else None
        if nxt and len(cur)>=2 and text_w(c,txt+' '+nxt['t'].upper())>1500: brk=True
        if brk or nxt is None: chunks.append(cur); cur=[]
    out=[]
    for k,ch in enumerate(chunks):
        s=WORDS[ch[0]]['s']-0.06; e=WORDS[ch[-1]]['e']
        nxt=WORDS[chunks[k+1][0]]['s']-0.06 if k+1<len(chunks) else e+0.8
        out.append((ch,s,min(nxt,e+0.7)))
    return out
CHUNKS=build_chunks()
def subtitles(ctx,t):
    for ch,s,e in CHUNKS:
        if not (s<=t<e): continue
        k=ease_out((t-s)/0.12); size=74; font(ctx,size,'Black')
        toks=[WORDS[j]['t'].upper() for j in ch]; sp=text_w(ctx,' ')+16
        widths=[text_w(ctx,x) for x in toks]
        # wrap to lines of max 900
        lines=[[]]; lw=0
        for j,wd in enumerate(widths):
            if lines[-1] and lw+sp+wd>930: lines.append([]); lw=0
            lw+= (sp if lines[-1] else 0)+wd; lines[-1].append(j)
        base=[360] if len(lines)==1 else [318,410]
        ctx.save(); ctx.translate(540,350); ctx.scale(lerp(0.92,1,k),lerp(0.92,1,k)); ctx.translate(-540,-350)
        for li,line in enumerate(lines):
            tw=sum(widths[j] for j in line)+sp*(len(line)-1); x=540-tw/2; y=base[li]
            for j in line:
                wi=ch[j]; active=WORDS[wi]['s']-0.02<=t<WORDS[wi+1]['s']-0.02 if wi+1<len(WORDS) else WORDS[wi]['s']<=t
                active=active and t<WORDS[wi]['e']+0.35
                col=RED if active else WHITE
                ctx.save()
                if active:
                    cx=x+widths[j]/2; ctx.translate(cx,y-26); ctx.scale(1.05,1.05); ctx.translate(-cx,-(y-26))
                ctx.move_to(x+3,y+6); ctx.text_path(toks[j]); ctx.set_source_rgba(0,0,0,0.5*k); ctx.fill()
                ctx.move_to(x,y); ctx.text_path(toks[j]); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
                ctx.set_line_width(10); ctx.set_source_rgba(0.02,0.06,0.14,k); ctx.stroke_preserve()
                ctx.set_source_rgba(*col,k); ctx.fill(); ctx.restore()
                x+=widths[j]+sp
        ctx.restore()

# ------------------------------------------------------------------ helpers
def vtime(t):
    for (a,b),h in zip(FREEZES,(0.10,0.16)):
        if a<=t<b: return a+h
    return t
def shake(t):
    dx=dy=0
    for (a,amp) in [(FREEZES[0][1],16),(T['manda'],14),(FREEZES[1][1],18)]:
        x=t-a
        if 0<=x<0.45:
            d=amp*(1-x/0.45)**2; dx+=d*math.sin(x*90); dy+=d*math.cos(x*77)
    return dx,dy
def out(vt,b,d=0.25): return 1-ease_in_out((vt-b)/d) if vt>b else 1.0
def mv(vt,a,dur,p0,p1):
    k=ease_in_out((vt-a)/dur); return tuple(lerp(x,y,k) for x,y in zip(p0,p1))
def pulse(vt,a,amp=0.12,d=0.3):
    x=vt-a
    if 0<=x<d: return 1+amp*math.sin(math.pi*x/d)
    return 1.0
def label(ctx,s,cx,cy,vt,a,b,size=34,bg=RED):
    al=env(vt,a,b,0.2,0.25)
    if al>0: chip(ctx,s,cx,cy,size,bg=bg,alpha=al,scale=lerp(0.6,1.0,ease_out_back((vt-a)/0.3)))

# ------------------------------------------------------------------ scenes
def scene_overlays(ctx,vt,t):
    # ---------- 1 hook
    if vt<T['venez']+0.4:
        o=out(vt,T['venez']-0.05,0.3)
        sc=pop(vt,0.15)*pulse(vt,T['pernil'],0.10)*lerp(0.6,1,o)
        if sc>0:
            ctx.save(); ctx.translate(490,1080); ctx.scale(sc,sc); ctx.translate(-490,-1080)
            radial(ctx,490,1050,330,(1,0.7,0.35),0.22*o)
            ctx.push_group(); draw_pernil(ctx,490,1060+8*math.sin(vt*2.2),235); ctx.pop_group_to_source(); ctx.paint_with_alpha(o); ctx.restore()
        q=pop(vt,0.55)*pulse(vt,T['pernil'],0.18)
        if q>0:
            ctx.save(); ctx.translate(760,760); ctx.scale(q,q); draw_question(ctx,0,0,430,o,0.12*math.sin(vt*2.5)); ctx.restore()
        label(ctx,'¿PERNIL?',490,1390,vt,T['pernil']-0.05,T['venez']-0.1,44)
    # ---------- Venezuela flag (hook -> scene 2)
    if T['venez']<=vt<T['s3']+0.3:
        p0=(540,770,270); p1=(175,640,200)
        x,y,d=mv(vt,T['s2'],0.5,p0,p1)
        sc=pop(vt,T['venez'])*pulse(vt,T['y_prep'],0.08,0.3)*pulse(vt,T['venezuela'],0.12)
        al=out(vt,T['s3'])
        flag(ctx,'ve',x,y+4*math.sin(vt*2),d,sc,al,glow=0.6)
        label(ctx,'VENEZUELA',540,945,vt,T['venez']+0.1,T['s2'],40)
        if vt>T['s2']:
            a2=env(vt,T['s2']+0.25,T['s3'],0.3,0.25)
            text(ctx,'VENEZUELA',300,640,66,WHITE,'Black','l',stroke=8,stroke_col=(0.02,0.06,0.14),alpha=a2)
            ctx.set_source_rgba(*RED,a2); ctx.rectangle(302,662,300*ease_out((vt-T['s2']-0.3)/0.4),9); ctx.fill()
            text(ctx,'NOCHEBUENA',304,712,34,GREYBLUE,'ExtraBold','l',shadow=True,alpha=a2)
    # ---------- 2 hallaca + family
    if T['hallaca']-0.1<=vt<T['s3']+0.3:
        al=out(vt,T['s3'])
        x,y,s=mv(vt,T['familia'],0.5,(490,1080,250),(275,1085,175))
        ctx.push_group(); draw_hallaca(ctx,x,y,s,T['hallaca'],T['masa'],T['guiso'],T['hoja'],vt); ctx.pop_group_to_source(); ctx.paint_with_alpha(al)
        if vt<T['familia']+0.2:
            ly=1330
            label(ctx,'LA HALLACA',490,ly,vt,T['hallaca'],T['masa']-0.05,40)
            label(ctx,'MASA DE MAÍZ',490,ly,vt,T['masa'],T['guiso']-0.05,40)
            label(ctx,'GUISO',490,ly,vt,T['guiso'],T['hoja']-0.05,40)
            label(ctx,'HOJA DE PLÁTANO',490,ly,vt,T['hoja'],T['familia']-0.1,40)
        label(ctx,'LA HALLACA',275,1300,vt,T['familia']+0.25,T['s3'],34)
        if vt>=T['familia']:
            card(ctx,690,1080,400,450,'TODA LA FAMILIA',lambda c,x_,y_,s_: draw_family_clock(c,x_,y_,s_*1.05,vt,T['trabajando'],T['hacerlas_end']),vt,T['familia'],al,38)
            if vt>T['trabajando']:
                n=1+min(2,int((vt-T['trabajando'])/((T['hacerlas_end']-T['trabajando'])/3)))
                label(ctx,f'{n} DÍA' + ('S' if n>1 else '') + ' DE TRABAJO',690,1365,vt,T['trabajando'],T['s3'],32,bg=NAVY if False else RED)
    # ---------- 3 México
    if T['s3']<=vt<T['s4']+0.3:
        al=out(vt,T['s4'])
        flag(ctx,'mx',540,700+4*math.sin(vt*2),250,pop(vt,T['mexico']),al,glow=0.6)
        label(ctx,'MÉXICO',540,872,vt,T['mexico']+0.1,T['s4'],40)
        for k,(nm,key,x) in enumerate([('TAMALES','tamales',185),('BACALAO','bacalao',480),('ROMERITOS','romeritos',775)]):
            card(ctx,x,1190,270,330,nm,FOOD[nm.lower()],vt,T[key],al,38)
    # ---------- 4 RD + PR
    if T['s4']<=vt<T['s5']+0.3:
        al=out(vt,T['s5'])
        dim=1-0.45*ease_in_out((vt-T['puerto2'])/0.3)
        dsc=1-0.12*ease_in_out((vt-T['puerto2'])/0.3)
        flag(ctx,'do',320,690+4*math.sin(vt*2),225,pop(vt,T['republica'])*dsc,al*dim,glow=0.5*dim)
        flag(ctx,'pr',650,690+4*math.sin(vt*2+1),225,pop(vt,T['puerto1'])*pulse(vt,T['puerto2'],0.14),al,glow=0.5+0.5*ease_out((vt-T['puerto2'])/0.3))
        label(ctx,'REP. DOMINICANA',320,860,vt,T['republica']+0.1,T['s5'],30)
        label(ctx,'PUERTO RICO',650,860,vt,T['puerto1']+0.1,T['s5'],30)
        # table + pig
        x,y,s=mv(vt,T['puerto2'],0.5,(490,1170,240),(250,1200,140))
        if vt>=T['mesa']:
            ka=ease_out_back((vt-T['mesa'])/0.35)
            ctx.push_group()
            ctx.save(); ctx.translate(x,y); ctx.scale(s,s); ctx.translate(0,0.05)
            ctx.scale(ka,ka)
            radial(ctx,0,0.2,1.4,(1,0.7,0.35),0.25)
            if vt<T['cerdo']:
                plate(ctx,0.38,1.0,0.3)
            ctx.restore()
            if vt>=T['cerdo']:
                dy=(1-ease_out_back((vt-T['cerdo'])/0.4,1.2))*-500
                draw_pig(ctx,x,y+dy,s,False,vt)
            ctx.pop_group_to_source(); ctx.paint_with_alpha(al)
        label(ctx,'LA MESA',490,1400,vt,T['mesa']+0.05,T['cerdo']-0.05,36)
        if vt<T['puerto2']+0.1: label(ctx,'CERDO ASADO',490,1400,vt,T['cerdo'],T['puerto2']-0.05,40)
        else: label(ctx,'CERDO ASADO',250,1335,vt,T['puerto2']+0.25,T['s5'],28)
        card(ctx,580,1150,240,300,'PASTELES',draw_pasteles,vt,T['pasteles'],al,36)
        card(ctx,810,1150,200,300,'COQUITO',lambda c,x_,y_,s_: draw_coquito(c,x_,y_,s_,vt),vt,T['coquito'],al,34)
    # ---------- 5 split
    if T['s5']<=vt<T['s6']+0.3:
        al=out(vt,T['s6'])
        flag(ctx,'co',270,690+4*math.sin(vt*2),210,pop(vt,T['colombia']),al,glow=0.5)
        label(ctx,'COLOMBIA',270,850,vt,T['colombia']+0.1,T['s6'],34)
        card(ctx,270,1050,330,280,'BUÑUELOS',draw_bunuelos,vt,T['bunuelos'],al,36)
        card(ctx,270,1345,330,280,'NATILLA',draw_natilla,vt,T['natilla'],al,36)
        flag(ctx,'cu',730,690+4*math.sin(vt*2+1),210,pop(vt,T['cuba'])*pulse(vt,T['manda'],0.12),al,glow=0.5)
        label(ctx,'CUBA',730,850,vt,T['cuba']+0.1,T['s6'],34)
        card(ctx,730,1130,360,400,'LECHÓN ASADO',lambda c,x_,y_,s_: draw_pig(c,x_,y_,s_*1.05,True,vt),vt,T['lechon'],al,36)
        if vt>=T['manda']:
            k=ease_out_back((vt-T['manda'])/0.25,2.2); a3=al*clamp((vt-T['manda'])/0.08)
            ctx.save(); ctx.translate(730,1400); ctx.rotate(-0.12); ctx.scale(lerp(2.2,1,clamp(k)) if k<1 else k,lerp(2.2,1,clamp(k)) if k<1 else k)
            font(ctx,64,'Black'); w=text_w(ctx,'¡MANDA!')
            ctx.push_group()
            rrect(ctx,-w/2-26,-52,w+52,92,14); ctx.set_source_rgb(*RED); ctx.fill_preserve(); ctx.set_source_rgb(1,1,1); ctx.set_line_width(5); ctx.stroke()
            ctx.move_to(-w/2,22); ctx.text_path('¡MANDA!'); ctx.set_source_rgb(1,1,1); ctx.fill()
            ctx.pop_group_to_source(); ctx.paint_with_alpha(a3); ctx.restore()
        # VS badge
        kv=pop(vt,T['cuba']-0.15)
        if kv>0:
            ctx.save(); ctx.translate(540,690); ctx.scale(kv,kv)
            ctx.arc(0,0,48,0,6.3); ctx.set_source_rgba(*NAVY,al); ctx.fill_preserve(); ctx.set_source_rgba(1,1,1,al); ctx.set_line_width(5); ctx.stroke()
            text(ctx,'VS',0,15,42,WHITE,'Black','c',shadow=False,alpha=al); ctx.restore()
    # ---------- 6 Perú
    if T['s6']<=vt<T['s7']+0.3:
        al=out(vt,T['s7'])
        flag(ctx,'pe',230,690+4*math.sin(vt*2),220,pop(vt,T['peru']),al,glow=0.5)
        label(ctx,'PERÚ',230,855,vt,T['peru']+0.1,T['s7'],38)
        ks=pop(vt,T['pleno'])
        if ks>0:
            ctx.save(); ctx.translate(540,700); ctx.scale(ks,ks); draw_sun(ctx,0,0,88,vt,al); ctx.restore()
        if vt>=T['verano']-0.1:
            lv=lerp(0.15,0.92,ease_in_out((vt-T['verano'])/0.9))
            kt=ease_out_back((vt-T['verano']+0.1)/0.3)
            ctx.save(); ctx.translate(800,705); ctx.scale(kt,kt); draw_thermo(ctx,0,0,270,lv,al); ctx.restore()
            temp=int(lerp(18,34,ease_in_out((vt-T['verano'])/0.9)))
            label(ctx,f'PLENO VERANO · {temp}°C',620,870,vt,T['verano'],T['s7'],32)
        card(ctx,300,1180,360,380,'PANETÓN',draw_paneton,vt,T['paneton'],al,38)
        card(ctx,690,1180,360,380,'CHOCOLATE CALIENTE',lambda c,x_,y_,s_: draw_cocoa(c,x_,y_,s_,vt),vt,T['chocolate'],al,34)
    # ---------- 7 battle
    if T['s7']<=vt<T['s8']+0.3:
        al=out(vt,T['s8'])
        cx,cy=465,1020
        pos=[(150,700),(360,700),(570,700),(780,700),(255,1340),(465,1340),(675,1340)]
        codes=['ve','mx','do','pr','co','cu','pe']
        # bracket lines
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for k,(x,y) in enumerate(pos):
            g0=T['s7']+0.3+k*0.36
            lit=ease_out((vt-g0)/0.25)
            yb=850 if y<cx else 1190
            ctx.move_to(x,y+(95 if y<cy else -95)); ctx.line_to(x,yb); ctx.line_to(cx,yb); ctx.line_to(cx,cy+(-110 if y<cy else 110))
            ctx.set_line_width(5); ctx.set_source_rgba(1,1,1,0.35*al); ctx.stroke_preserve()
            ctx.set_source_rgba(1,0.3,0.25,lit*al); ctx.set_line_width(7); ctx.stroke()
        for k,(x,y) in enumerate(pos):
            g0=T['s7']+0.3+k*0.36
            glow=max(0,1-abs(vt-g0-0.15)/0.35)
            win=0.5*clamp((vt-T['solo'])/0.3)
            sc=pop(vt,T['s7']+0.22+k*0.06)*(1+0.12*glow)
            flag(ctx,codes[k],x,y,165,sc,al,glow=max(glow,0.25,win))
        if vt>=T['solo']:
            k=pop(vt,T['solo'])
            if k>0.01: draw_trophy(ctx,cx,cy,150*k,vt,al)
        label(ctx,'¿CUÁL GANA?',cx,1185,vt,T['ganar'],T['s8'],38)
    # ---------- 8 poll
    if vt>=T['s8']:
        pa=ease_out((vt-T['s8'])/0.35)
        ctx.save(); ctx.translate(475,940); s_=lerp(0.85,1,pa); ctx.scale(s_,s_); ctx.translate(-475,-940)
        ctx.push_group()
        rrect(ctx,58,534,850,830,34); ctx.set_source_rgba(0,0,0,0.4); ctx.fill()
        rrect(ctx,50,520,850,830,34); ctx.set_source(lin(0,520,0,1350,[(0,(0.06,0.16,0.30,0.95)),(1,(0.03,0.09,0.19,0.95))])); ctx.fill_preserve()
        ctx.set_source_rgba(1,1,1,0.85); ctx.set_line_width(3); ctx.stroke()
        ctx.save(); rrect(ctx,50,520,850,830,34); ctx.clip(); ctx.rectangle(50,520,850,14); ctx.set_source_rgb(*RED); ctx.fill(); ctx.restore()
        text(ctx,'¿QUÉ PAÍS TIENE LA MEJOR',475,612,50,WHITE,'Black','c',shadow=False)
        font(ctx,50,'Black'); w1=text_w(ctx,'CENA DE '); w2=text_w(ctx,'NAVIDAD?'); x0=475-(w1+w2)/2
        text(ctx,'CENA DE ',x0,672,50,WHITE,'Black','l',shadow=False); text(ctx,'NAVIDAD?',x0+w1,672,50,RED,'Black','l',shadow=False)
        rows=[('ve','VENEZUELA'),('mx','MÉXICO'),('do','REP. DOMINICANA'),('pr','PUERTO RICO'),('co','COLOMBIA'),('cu','CUBA'),('pe','PERÚ')]
        for k,(c,nm) in enumerate(rows):
            y=742+k*88; a0=T['s8']+0.35+k*0.12
            kk=ease_out_back((vt-a0)/0.35)
            if kk<=0: continue
            ra=clamp((vt-a0)/0.2)
            ctx.save(); ctx.translate((1-kk)*-120,0)
            flag(ctx,c,118,y,72,1.0,ra)
            text(ctx,nm,170,y+13,34,WHITE,'ExtraBold','l',shadow=False,alpha=ra)
            bx,bw,bh=520,350,40
            blink=0.5+0.5*math.sin(vt*6.0+k*0.9)
            rrect(ctx,bx,y-bh/2,bw,bh,bh/2); ctx.set_source_rgba(1,1,1,0.08*ra); ctx.fill_preserve()
            ctx.set_source_rgba(1,1,1,(0.35+0.55*blink)*ra); ctx.set_line_width(3); ctx.stroke()
            # shimmer sweep
            sx=bx+((vt*0.9+k*0.13)%1.4)*bw-80
            ctx.save(); rrect(ctx,bx,y-bh/2,bw,bh,bh/2); ctx.clip()
            ctx.set_source(lin(sx,0,sx+80,0,[(0,(1,1,1,0)),(0.5,(1,1,1,0.25*ra)),(1,(1,1,1,0))])); ctx.rectangle(sx,y-bh/2,80,bh); ctx.fill(); ctx.restore()
            text(ctx,'?',bx+bw+0,y+12,30,GREYBLUE,'Black','r',shadow=False,alpha=0)
            ctx.restore()
        ctx.pop_group_to_source(); ctx.paint_with_alpha(pa); ctx.restore()
        # CTA
        if vt>=T['escribe']:
            k=ease_out_back((vt-T['escribe'])/0.4,1.8); a=clamp((vt-T['escribe'])/0.15)
            bob=1+0.03*math.sin((vt-T['escribe'])*5)
            ctx.save(); ctx.translate(475,1435); ctx.scale(k*bob,k*bob)
            s1='ESCRIBE TU PAÍS EN LOS COMENTARIOS'; font(ctx,36,'Black'); w=text_w(ctx,s1); ew=56; tot=w+14+ew
            ctx.push_group()
            rrect(ctx,-tot/2-30+5,-46+9,tot+60,92,46); ctx.set_source_rgba(0,0,0,0.45); ctx.fill()
            rrect(ctx,-tot/2-30,-46,tot+60,92,46); ctx.set_source_rgb(*RED); ctx.fill_preserve(); ctx.set_source_rgb(1,1,1); ctx.set_line_width(4); ctx.stroke()
            ctx.move_to(-tot/2,13); ctx.text_path(s1); ctx.set_source_rgb(1,1,1); ctx.fill()
            draw_surface(ctx,EMOJI,tot/2-ew/2,2+6*math.sin((vt-T['escribe'])*7),ew)
            ctx.pop_group_to_source(); ctx.paint_with_alpha(a); ctx.restore()

def flashes(ctx,vt):
    for (a,col,amp,d) in [(T['y_prep'],(0.85,0.1,0.1),0.30,0.55),(T['manda'],(1,1,1),0.28,0.3),(T['solo'],(1,0.85,0.4),0.30,0.6),(T['venez'],(1,1,1),0.18,0.25)]:
        x=vt-a
        if 0<=x<d:
            al=amp*(1-x/d)**1.5
            if col==(0.85,0.1,0.1):
                g=cairo.RadialGradient(W/2,H/2,H*0.2,W/2,H/2,H*0.7); g.add_color_stop_rgba(0,*col,0); g.add_color_stop_rgba(1,*col,al*1.6)
                ctx.set_source(g); ctx.paint()
            else:
                ctx.set_source_rgba(*col,al); ctx.paint()

def frame(fi):
    t=fi/FPS; vt=vtime(t)
    surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); ctx=cairo.Context(surf)
    dx,dy=shake(t)
    ctx.save(); ctx.translate(dx,dy); ctx.translate(-30,-30); ctx.scale((W+60)/W,(H+60)/H); ctx.translate(30*W/(W+60)*0,0)
    ctx.restore()
    ctx.save(); ctx.translate(dx,dy)
    hl=highlights(vt)
    cam=shot_cam(vt)
    draw_map(ctx,cam,hl,vt)
    # split screen (Cuba panel)
    if T['s5']<=vt<T['s6']+0.6:
        kin=ease_in_out((vt-T['s5'])/0.55); kout=ease_in_out((vt-T['s6'])/0.55)
        x0=lerp(W,540,kin); x0=lerp(x0,W+40,kout)
        if x0<W:
            draw_map(ctx,CUBA_CAM(vt),hl,vt,clip=(x0,-50,W-x0+60,H+100))
            ctx.set_source_rgba(1,0.3,0.25,0.25); ctx.rectangle(x0-9,-50,18,H+100); ctx.fill()
            ctx.set_source_rgb(*RED); ctx.rectangle(x0-3,-50,6,H+100); ctx.fill()
    atmosphere(ctx,vt)
    grade(ctx,vt)
    scene_overlays(ctx,vt,t)
    ctx.restore()
    flashes(ctx,vt)
    subtitles(ctx,t)
    # film grain
    ctx.set_source_surface(GRAIN[fi%4],0,0); ctx.set_operator(cairo.OPERATOR_OVERLAY); ctx.paint_with_alpha(0.10); ctx.set_operator(cairo.OPERATOR_OVER)
    # fade to closing background colour
    fo=(t-(MAIN_DUR-0.35))/0.35
    if fo>0: ctx.set_source_rgba(*CLOSE_BG,clamp(fo)); ctx.paint()
    surf.flush()
    return surf

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='still':
        for tt_ in map(float,sys.argv[2].split(',')):
            frame(int(round(tt_*FPS))).write_to_png(f'{WK}/still_{tt_:05.2f}.png')
    else:
        a,b,outp=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgra','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
                            '-c:v','libx264','-qp','0','-preset','ultrafast','-pix_fmt','yuv444p',outp],stdin=subprocess.PIPE)
        for fi in range(a,b):
            s=frame(fi); p.stdin.write(bytes(s.get_data()))
        p.stdin.close(); p.wait()
