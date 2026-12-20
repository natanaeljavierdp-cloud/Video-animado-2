# Drawing primitives, easing, food illustrations (all original vector art drawn with cairo)
import cairo, math, numpy as np
from PIL import Image
S='/tmp/claude-0/s/603502910514/scratchpad'
NAVY=(11/255,31/255,58/255); RED=(214/255,40/255,40/255); WHITE=(1,1,1); GREYBLUE=(0.62,0.70,0.80)
FONT='Inter Display'

def clamp(x,a=0.0,b=1.0): return max(a,min(b,x))
def lerp(a,b,t): return a+(b-a)*t
def ease_out(t): t=clamp(t); return 1-(1-t)**3
def ease_in_out(t): t=clamp(t); return t*t*(3-2*t)
def ease_out_back(t,s=1.7):
    t=clamp(t)-1; return t*t*((s+1)*t+s)+1
def pop(t,a):
    """scale 0 -> 1.10 -> 1.00 starting at a"""
    x=t-a
    if x<=0: return 0.0
    if x<0.18: return 1.10*ease_out(x/0.18)
    if x<0.32: return lerp(1.10,1.0,ease_in_out((x-0.18)/0.14))
    return 1.0
def fade(t,a,d=0.25): return ease_out((t-a)/d)
def env(t,a,b,fi=0.25,fo=0.25):
    """element visible between a and b with in/out ramps"""
    if t<a or t>b+fo: return 0.0
    return min(ease_out((t-a)/fi), 1-ease_in_out((t-b)/fo) if t>b else 1.0)

_KEEP=[]
def surf_from_pil(im):
    im=im.convert('RGBA'); a=np.asarray(im).astype(np.float32)
    al=a[...,3:4]/255.0; rgb=a[...,:3]*al
    bgra=np.dstack([rgb[...,2],rgb[...,1],rgb[...,0],a[...,3]]).astype(np.uint8)
    h,w=bgra.shape[:2]; st=cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32,w)
    buf=np.zeros((h,st//4,4),np.uint8); buf[:,:w]=bgra
    s=cairo.ImageSurface.create_for_data(memoryview(buf).cast('B'),cairo.FORMAT_ARGB32,w,h,st)
    _KEEP.append(buf); return s

def draw_surface(ctx,surf,cx,cy,w,alpha=1.0,rot=0.0):
    sw=surf.get_width(); sh=surf.get_height(); k=w/sw
    ctx.save(); ctx.translate(cx,cy); ctx.rotate(rot); ctx.scale(k,k)
    ctx.set_source_surface(surf,-sw/2,-sh/2); ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint_with_alpha(alpha) if alpha<1 else ctx.paint(); ctx.restore()

def rrect(ctx,x,y,w,h,r):
    ctx.new_sub_path(); ctx.arc(x+w-r,y+r,r,-math.pi/2,0); ctx.arc(x+w-r,y+h-r,r,0,math.pi/2)
    ctx.arc(x+r,y+h-r,r,math.pi/2,math.pi); ctx.arc(x+r,y+r,r,math.pi,1.5*math.pi); ctx.close_path()

def font(ctx,size,weight='Black'):
    ctx.select_font_face(f'{FONT} {weight}' if weight!='Bold' else FONT,cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if weight=='Bold' else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)

def text_w(ctx,s): return ctx.text_extents(s).x_advance

def text(ctx,s,x,y,size,col=WHITE,weight='Black',anchor='c',stroke=0,stroke_col=(0,0,0),alpha=1.0,shadow=True):
    font(ctx,size,weight); w=text_w(ctx,s)
    if anchor=='c': x-=w/2
    elif anchor=='r': x-=w
    if shadow:
        ctx.move_to(x+3,y+5); ctx.text_path(s); ctx.set_source_rgba(0,0,0,0.45*alpha); ctx.fill()
    ctx.move_to(x,y); ctx.text_path(s)
    if stroke:
        ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(stroke); ctx.set_source_rgba(*stroke_col,alpha); ctx.stroke_preserve()
    ctx.set_source_rgba(*col,alpha); ctx.fill()
    return w

def chip(ctx,s,cx,cy,size=34,bg=RED,fg=WHITE,alpha=1.0,scale=1.0):
    if alpha<=0 or scale<=0: return
    ctx.save(); ctx.translate(cx,cy); ctx.scale(scale,scale)
    font(ctx,size,'ExtraBold'); w=text_w(ctx,s); h=size*1.55; pw=w+size*1.1
    ctx.push_group()
    rrect(ctx,-pw/2+4,-h/2+7,pw,h,h/2); ctx.set_source_rgba(0,0,0,0.35); ctx.fill()
    rrect(ctx,-pw/2,-h/2,pw,h,h/2); ctx.set_source_rgb(*bg); ctx.fill()
    ctx.move_to(-w/2,size*0.36); ctx.text_path(s); ctx.set_source_rgb(*fg); ctx.fill()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha); ctx.restore()

def radial(ctx,cx,cy,r,col,a0,a1=0.0):
    g=cairo.RadialGradient(cx,cy,0,cx,cy,r); g.add_color_stop_rgba(0,*col,a0); g.add_color_stop_rgba(1,*col,a1)
    ctx.set_source(g); ctx.arc(cx,cy,r,0,2*math.pi); ctx.fill()

def lin(x0,y0,x1,y1,stops):
    g=cairo.LinearGradient(x0,y0,x1,y1)
    for o,c in stops: g.add_color_stop_rgba(o,*c) if len(c)==4 else g.add_color_stop_rgb(o,*c)
    return g
def rgb(h): h=h.lstrip('#'); return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))

def outline(ctx,w=0.025,col=(0.12,0.07,0.04),a=0.9):
    ctx.set_line_width(w); ctx.set_source_rgba(*col,a); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()

def shadow_ellipse(ctx,cx,cy,rx,ry,a=0.35):
    ctx.save(); ctx.translate(cx,cy); ctx.scale(rx,ry)
    g=cairo.RadialGradient(0,0,0,0,0,1); g.add_color_stop_rgba(0,0,0,0,a); g.add_color_stop_rgba(1,0,0,0,0)
    ctx.set_source(g); ctx.arc(0,0,1,0,2*math.pi); ctx.fill(); ctx.restore()

def star4(ctx,cx,cy,r,col=(1,0.93,0.75),a=1.0):
    ctx.save(); ctx.translate(cx,cy); ctx.move_to(0,-r)
    for k in range(4):
        an=k*math.pi/2; ctx.curve_to(0.12*r*math.cos(an+math.pi/4)*1.0,0,0,0,r*math.cos(an+math.pi/2)*1,r*math.sin(an+math.pi/2)) if False else None
    ctx.new_path()
    pts=[]
    for k in range(8):
        an=-math.pi/2+k*math.pi/4; rr=r if k%2==0 else r*0.22
        pts.append((rr*math.cos(an),rr*math.sin(an)))
    ctx.move_to(*pts[0]);[ctx.line_to(*p) for p in pts[1:]]; ctx.close_path()
    ctx.set_source_rgba(*col,a); ctx.fill(); radial(ctx,0,0,r*0.9,col,0.35*a); ctx.restore()

# ---------------------------------------------------------------- food icons
# every icon is drawn centred at (cx,cy); s = half-size in px (icon spans about 2s)
class Icon:
    def __init__(self,ctx,cx,cy,s,rot=0.0):
        self.ctx=ctx; ctx.save(); ctx.translate(cx,cy); ctx.rotate(rot); ctx.scale(s,s)
    def __enter__(self): return self.ctx
    def __exit__(self,*a): self.ctx.restore()

def plate(ctx,y=0.35,rx=0.95,ry=0.32):
    shadow_ellipse(ctx,0,y+0.12,rx*1.05,ry*1.1,0.45)
    ctx.save(); ctx.translate(0,y); ctx.scale(rx,ry); ctx.arc(0,0,1,0,2*math.pi); ctx.restore()
    ctx.set_source(lin(0,y-ry,0,y+ry,[(0,(0.97,0.97,1.0)),(1,(0.72,0.76,0.84))])); ctx.fill_preserve(); outline(ctx,0.02,(0.4,0.45,0.55))
    ctx.save(); ctx.translate(0,y); ctx.scale(rx*0.72,ry*0.68); ctx.arc(0,0,1,0,2*math.pi); ctx.restore()
    ctx.set_source_rgba(0.6,0.65,0.75,0.35); ctx.set_line_width(0.015); ctx.stroke()

def draw_pernil(ctx,cx,cy,s,t=0):
    with Icon(ctx,cx,cy,s):
        plate(ctx,0.42,1.0,0.34)
        # roast leg body
        ctx.move_to(-0.78,0.18); ctx.curve_to(-0.85,-0.38,-0.35,-0.62,0.12,-0.5)
        ctx.curve_to(0.42,-0.42,0.56,-0.2,0.62,0.02); ctx.curve_to(0.66,0.2,0.4,0.42,0.0,0.44)
        ctx.curve_to(-0.4,0.46,-0.74,0.4,-0.78,0.18); ctx.close_path()
        ctx.set_source(lin(0,-0.6,0,0.45,[(0,rgb('#c8692a')),(0.45,rgb('#9a3f14')),(1,rgb('#5e2208'))])); ctx.fill_preserve(); outline(ctx,0.03,(0.25,0.08,0.02))
        # crispy skin cross-hatch
        ctx.save(); ctx.move_to(-0.78,0.18); ctx.curve_to(-0.85,-0.38,-0.35,-0.62,0.12,-0.5); ctx.curve_to(0.42,-0.42,0.56,-0.2,0.62,0.02); ctx.curve_to(0.66,0.2,0.4,0.42,0.0,0.44); ctx.curve_to(-0.4,0.46,-0.74,0.4,-0.78,0.18); ctx.clip()
        ctx.set_source_rgba(0.35,0.12,0.03,0.55); ctx.set_line_width(0.018)
        for k in range(-8,9):
            ctx.move_to(k*0.16-0.6,-0.7); ctx.line_to(k*0.16+0.3,0.6); ctx.move_to(k*0.16+0.6,-0.7); ctx.line_to(k*0.16-0.3,0.6)
        ctx.stroke()
        for (x,y) in [(-0.45,-0.12),(-0.15,-0.28),(0.18,-0.18),(-0.3,0.12),(0.05,0.08),(0.32,0.05),(-0.55,0.08)]:
            ctx.arc(x,y,0.028,0,6.3); ctx.set_source_rgb(0.18,0.06,0.02); ctx.fill()
        ctx.restore()
        # glaze highlight
        ctx.move_to(-0.55,-0.22); ctx.curve_to(-0.4,-0.42,-0.05,-0.5,0.2,-0.42); ctx.set_line_width(0.07); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(1,0.85,0.55,0.55); ctx.stroke()
        # bone
        ctx.save(); ctx.translate(0.72,-0.08); ctx.rotate(-0.35)
        rrect(ctx,-0.08,-0.07,0.32,0.14,0.07); ctx.set_source_rgb(0.98,0.94,0.86); ctx.fill_preserve(); outline(ctx,0.022,(0.45,0.35,0.25))
        for yy in (-0.08,0.08): ctx.arc(0.26,yy,0.085,0,6.3); ctx.set_source_rgb(0.98,0.94,0.86); ctx.fill_preserve(); outline(ctx,0.022,(0.45,0.35,0.25))
        ctx.restore()
        # paper frill on bone
        ctx.save(); ctx.translate(0.62,-0.04); ctx.rotate(-0.35); rrect(ctx,-0.06,-0.12,0.12,0.24,0.03); ctx.set_source_rgb(*RED); ctx.fill(); ctx.restore()
        # garnish leaves + pineapple slice
        for (x,y,a) in [(-0.82,0.42,-0.4),(-0.68,0.5,0.3),(0.55,0.5,0.5)]:
            ctx.save(); ctx.translate(x,y); ctx.rotate(a); ctx.scale(0.16,0.07); ctx.arc(0,0,1,0,6.3); ctx.restore()
            ctx.set_source(lin(0,y-0.07,0,y+0.07,[(0,rgb('#5fbf4a')),(1,rgb('#2c7a2a'))])); ctx.fill()
        ctx.save(); ctx.translate(0.78,0.36); ctx.scale(0.17,0.08); ctx.arc(0,0,1,0,6.3); ctx.restore(); ctx.set_source_rgb(1,0.82,0.25); ctx.fill()

def draw_question(ctx,cx,cy,size,a=1.0,rot=0.0):
    ctx.save(); ctx.translate(cx,cy); ctx.rotate(rot)
    font(ctx,size,'Black'); e=ctx.text_extents('?')
    x=-e.x_bearing-e.width/2; y=-e.y_bearing-e.height/2
    ctx.move_to(x+10,y+16); ctx.text_path('?'); ctx.set_source_rgba(0,0,0,0.45*a); ctx.fill()
    ctx.move_to(x,y); ctx.text_path('?'); ctx.set_line_width(size*0.05); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(1,1,1,a); ctx.stroke_preserve(); ctx.set_source_rgba(*RED,a); ctx.fill()
    ctx.restore()

def banana_leaf(ctx,w=1.0,h=0.62,closed=0.0):
    rrect(ctx,-w,-h,2*w,2*h,0.1)
    ctx.set_source(lin(-w,-h,w,h,[(0,rgb('#3f9b3a')),(0.5,rgb('#2e7d32')),(1,rgb('#1d5a22'))])); ctx.fill_preserve(); outline(ctx,0.025,(0.07,0.22,0.08))
    ctx.set_source_rgba(0.6,0.9,0.5,0.35); ctx.set_line_width(0.012)
    for k in range(-9,10):
        ctx.move_to(k*0.1,-h+0.04); ctx.line_to(k*0.1+0.05,h-0.04)
    ctx.stroke()

def draw_hallaca(ctx,cx,cy,s,t_leaf,t_masa,t_guiso,t_close,t):
    """builds by layers; t_* are times when each layer lands"""
    with Icon(ctx,cx,cy,s):
        shadow_ellipse(ctx,0,0.72,1.0,0.2,0.4)
        kL=ease_out_back((t-t_leaf)/0.35)
        kC=ease_in_out((t-t_close)/0.5)
        if kL>0:
            ctx.save(); ctx.scale(kL*(1-0.25*kC),kL*(1-0.12*kC)); ctx.rotate(-0.05)
            banana_leaf(ctx,0.98,0.62); ctx.restore()
        kM=ease_out_back((t-t_masa)/0.35)
        if kM>0 and kC<1:
            ctx.save(); ctx.translate(0,-(1-kM)*0.8); ctx.scale(1,1)
            rrect(ctx,-0.66,-0.4,1.32,0.8,0.18)
            ctx.set_source(lin(0,-0.4,0,0.4,[(0,rgb('#ffe27a')),(1,rgb('#e8b53a'))])); ctx.fill_preserve(); outline(ctx,0.02,(0.55,0.38,0.08),0.8*kM)
            ctx.restore()
        kG=ease_out_back((t-t_guiso)/0.35)
        if kG>0 and kC<1:
            ctx.save(); ctx.translate(0,-(1-kG)*0.8)
            ctx.move_to(-0.42,-0.05); ctx.curve_to(-0.45,-0.3,0.4,-0.32,0.43,-0.06); ctx.curve_to(0.46,0.22,-0.4,0.26,-0.42,-0.05)
            ctx.set_source(lin(0,-0.3,0,0.25,[(0,rgb('#b8452a')),(1,rgb('#7d2614'))])); ctx.fill()
            for (x,y,c,r) in [(-0.25,-0.08,'#3d6b2a',0.05),(0.1,-0.15,'#3d6b2a',0.05),(0.25,0.05,'#2b1a12',0.04),(-0.05,0.08,'#2b1a12',0.04),(0.0,-0.05,'#f2c94c',0.035),(-0.3,0.08,'#e84a3a',0.045),(0.3,-0.1,'#e84a3a',0.045)]:
                ctx.arc(x,y,r,0,6.3); ctx.set_source_rgb(*rgb(c)); ctx.fill()
            ctx.restore()
        if kC>0:
            # folded parcel with string
            ctx.save(); ctx.scale(lerp(0.4,1.0,kC),lerp(0.4,1.0,kC))
            rrect(ctx,-0.78,-0.5,1.56,1.0,0.08)
            ctx.set_source(lin(-0.7,-0.5,0.7,0.5,[(0,rgb('#4caf50')),(0.55,rgb('#2e7d32')),(1,rgb('#1b5e20'))])); ctx.fill_preserve(); outline(ctx,0.03,(0.05,0.2,0.07))
            ctx.set_source_rgba(0.7,1,0.6,0.25); ctx.set_line_width(0.012)
            for k in range(-7,8): ctx.move_to(k*0.1,-0.48); ctx.line_to(k*0.1+0.04,0.48)
            ctx.stroke()
            ctx.move_to(-0.78,-0.15); ctx.line_to(0.78,-0.05); ctx.set_source_rgba(0,0.15,0,0.4); ctx.set_line_width(0.02); ctx.stroke()
            ctx.set_source_rgb(0.96,0.92,0.82); ctx.set_line_width(0.045)
            ctx.move_to(-0.78,0.02); ctx.line_to(0.78,0.02); ctx.move_to(-0.25,-0.5); ctx.line_to(-0.25,0.5); ctx.move_to(0.25,-0.5); ctx.line_to(0.25,0.5); ctx.stroke()
            ctx.restore()

def draw_family_clock(ctx,cx,cy,s,t,t_spin0,t_spin1):
    with Icon(ctx,cx,cy,s):
        # people
        ppl=[(-0.62,0.18,0.95,rgb('#9fb3c8')),(-0.25,0.1,1.08,WHITE),(0.12,0.2,0.9,rgb('#d9e2ec')),(0.45,0.32,0.68,rgb('#9fb3c8'))]
        for (x,y,k,c) in ppl:
            ctx.save(); ctx.translate(x,y+0.2); ctx.scale(k,k)
            ctx.arc(0,-0.42,0.15,0,6.3); ctx.set_source_rgb(*c); ctx.fill()
            ctx.move_to(-0.24,0.3); ctx.curve_to(-0.24,-0.2,0.24,-0.2,0.24,0.3); ctx.close_path(); ctx.fill()
            ctx.restore()
        # clock
        ctx.save(); ctx.translate(0.52,-0.42)
        radial(ctx,0,0,0.55,RED,0.35)
        ctx.arc(0,0,0.36,0,6.3); ctx.set_source_rgb(1,1,1); ctx.fill_preserve(); ctx.set_line_width(0.06); ctx.set_source_rgb(*RED); ctx.stroke()
        for k in range(12):
            an=k*math.pi/6; ctx.move_to(0.27*math.cos(an),0.27*math.sin(an)); ctx.line_to(0.31*math.cos(an),0.31*math.sin(an))
        ctx.set_source_rgb(*NAVY); ctx.set_line_width(0.025); ctx.stroke()
        sp=clamp((t-t_spin0)/(t_spin1-t_spin0))
        ah=-math.pi/2+sp*6*math.pi+ 0.05*t; am=-math.pi/2+sp*72*math.pi*0.25*4+0.6*t
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(0,0); ctx.line_to(0.16*math.cos(ah),0.16*math.sin(ah)); ctx.set_line_width(0.05); ctx.set_source_rgb(*NAVY); ctx.stroke()
        ctx.move_to(0,0); ctx.line_to(0.26*math.cos(am),0.26*math.sin(am)); ctx.set_line_width(0.03); ctx.set_source_rgb(*RED); ctx.stroke()
        ctx.arc(0,0,0.04,0,6.3); ctx.set_source_rgb(*NAVY); ctx.fill()
        ctx.restore()

def husk(ctx,col0,col1):
    ctx.move_to(0,-0.95); ctx.curve_to(0.55,-0.6,0.5,0.5,0.32,0.9); ctx.line_to(-0.32,0.9); ctx.curve_to(-0.5,0.5,-0.55,-0.6,0,-0.95); ctx.close_path()
    ctx.set_source(lin(-0.5,0,0.5,0,[(0,col0),(0.5,col1),(1,col0)])); ctx.fill_preserve(); outline(ctx,0.03,(0.4,0.28,0.1))

def draw_tamal(ctx,cx,cy,s):
    with Icon(ctx,cx,cy,s,0.12):
        shadow_ellipse(ctx,0,0.9,0.6,0.12)
        husk(ctx,rgb('#cfa85a'),rgb('#f1d898'))
        ctx.move_to(0,-0.55); ctx.curve_to(0.3,-0.35,0.28,0.4,0.18,0.62); ctx.line_to(-0.18,0.62); ctx.curve_to(-0.28,0.4,-0.3,-0.35,0,-0.55); ctx.close_path()
        ctx.set_source(lin(-0.3,0,0.3,0,[(0,rgb('#f2c14e')),(0.5,rgb('#ffe08a')),(1,rgb('#e0a832'))])); ctx.fill()
        ctx.set_source_rgba(0.55,0.4,0.15,0.6); ctx.set_line_width(0.015)
        for k in (-0.2,0,0.2): ctx.move_to(k*0.8,-0.8); ctx.line_to(k*1.2,0.85)
        ctx.stroke()
        ctx.move_to(-0.42,0.35); ctx.line_to(0.42,0.35); ctx.set_line_width(0.06); ctx.set_source_rgb(*RED); ctx.stroke()

def bowl(ctx,fill_col,y=0.1):
    shadow_ellipse(ctx,0,0.78,0.95,0.16)
    ctx.move_to(-0.95,y); ctx.curve_to(-0.9,0.75,0.9,0.75,0.95,y); ctx.close_path()
    ctx.set_source(lin(0,y,0,0.7,[(0,rgb('#f4f1ea')),(1,rgb('#b9b3a6'))])); ctx.fill_preserve(); outline(ctx,0.025,(0.35,0.3,0.25))
    ctx.move_to(-0.95,y); ctx.line_to(0.95,y); ctx.set_source_rgb(*RED); ctx.set_line_width(0.05); ctx.stroke()
    ctx.save(); ctx.translate(0,y); ctx.scale(0.95,0.22); ctx.arc(0,0,1,0,6.3); ctx.restore(); ctx.set_source_rgb(*fill_col); ctx.fill()

def draw_bacalao(ctx,cx,cy,s):
    with Icon(ctx,cx,cy,s):
        bowl(ctx,rgb('#c0392b'),0.05)
        # cod fillet chunks + olives + peppers
        for (x,y,r) in [(-0.35,-0.05,0.0),(0.2,-0.1,0.3),(0.0,0.02,-0.2)]:
            ctx.save(); ctx.translate(x,y); ctx.rotate(r); rrect(ctx,-0.22,-0.1,0.44,0.2,0.06); ctx.restore()
            ctx.set_source(lin(0,y-0.1,0,y+0.1,[(0,rgb('#fffaf0')),(1,rgb('#e8dcc4'))])); ctx.fill_preserve(); outline(ctx,0.015,(0.5,0.4,0.3))
        for (x,y) in [(-0.62,0.02),(0.55,0.0),(0.4,0.1)]:
            ctx.arc(x,y,0.06,0,6.3); ctx.set_source_rgb(*rgb('#4b6b1f')); ctx.fill()
        # whole small fish icon on top for readability
        ctx.save(); ctx.translate(0.05,-0.45); ctx.scale(0.85,0.85)
        ctx.move_to(-0.55,0); ctx.curve_to(-0.3,-0.28,0.3,-0.25,0.45,0); ctx.curve_to(0.3,0.25,-0.3,0.28,-0.55,0); ctx.close_path()
        ctx.set_source(lin(0,-0.25,0,0.25,[(0,rgb('#dfe6ee')),(1,rgb('#9aa8b8'))])); ctx.fill_preserve(); outline(ctx,0.02,(0.2,0.25,0.35))
        ctx.move_to(0.42,0); ctx.line_to(0.7,-0.2); ctx.line_to(0.66,0); ctx.line_to(0.7,0.2); ctx.close_path(); ctx.set_source_rgb(*rgb('#9aa8b8')); ctx.fill_preserve(); outline(ctx,0.02,(0.2,0.25,0.35))
        ctx.arc(-0.36,-0.04,0.04,0,6.3); ctx.set_source_rgb(0.1,0.1,0.15); ctx.fill()
        ctx.restore()

def draw_romeritos(ctx,cx,cy,s):
    with Icon(ctx,cx,cy,s):
        bowl(ctx,rgb('#4a2416'),0.05)
        # green sprigs
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for k in range(9):
            x=-0.6+k*0.15; ctx.move_to(x,0.05); ctx.curve_to(x-0.05,-0.2,x+0.1,-0.35,x+0.05*(k%3-1),-0.5)
            ctx.set_source_rgb(*rgb('#3c8d2f')); ctx.set_line_width(0.035); ctx.stroke()
            for j in range(4):
                yy=-0.1-j*0.1; ctx.move_to(x+0.01*j,yy); ctx.line_to(x+0.09,yy-0.05); ctx.move_to(x+0.01*j,yy); ctx.line_to(x-0.07,yy-0.05)
            ctx.set_source_rgb(*rgb('#5fbf4a')); ctx.set_line_width(0.022); ctx.stroke()
        # shrimp
        for (x,y,r) in [(-0.3,0.0,0.4),(0.3,-0.02,-0.5)]:
            ctx.save(); ctx.translate(x,y); ctx.rotate(r)
            ctx.arc(0,0,0.16,0.3,3.6); ctx.set_line_width(0.12); ctx.set_source_rgb(*rgb('#ff8a4c')); ctx.stroke()
            ctx.arc(0,0,0.16,0.3,3.6); ctx.set_line_width(0.03); ctx.set_source_rgba(1,0.85,0.7,0.7); ctx.stroke()
            ctx.restore()

def draw_pig(ctx,cx,cy,s,spit=False,t=0):
    with Icon(ctx,cx,cy,s):
        if spit:
            # fire glow + embers
            radial(ctx,0,0.75,0.9,(1,0.45,0.1),0.55)
            for k in range(7):
                ph=(t*1.3+k*0.37)%1; x=-0.6+k*0.2; ctx.arc(x+0.05*math.sin(t*3+k),0.75-ph*0.6,0.025*(1-ph),0,6.3); ctx.set_source_rgba(1,0.7,0.2,1-ph); ctx.fill()
            ctx.move_to(-1.05,0.02); ctx.line_to(1.05,0.02); ctx.set_line_width(0.05); ctx.set_source_rgb(0.45,0.45,0.5); ctx.stroke()
            for x in (-0.95,0.95):
                ctx.move_to(x,0.02); ctx.line_to(x-0.1,0.85); ctx.move_to(x,0.02); ctx.line_to(x+0.1,0.85); ctx.set_line_width(0.04); ctx.set_source_rgb(0.35,0.25,0.18); ctx.stroke()
        else:
            ctx.save(); ctx.translate(0,0.38); ctx.scale(1.0,0.3); ctx.arc(0,0,1,0,6.3); ctx.restore()
            ctx.set_source(lin(0,0.1,0,0.7,[(0,rgb('#e9eef5')),(1,rgb('#9aa6b8'))])); ctx.fill_preserve(); outline(ctx,0.02,(0.3,0.35,0.45))
            for (x,y,c) in [(-0.82,0.32,'#f39c12'),(0.85,0.34,'#f39c12'),(-0.7,0.48,'#3c8d2f'),(0.72,0.5,'#3c8d2f')]:
                ctx.arc(x,y,0.08,0,6.3); ctx.set_source_rgb(*rgb(c)); ctx.fill()
        # legs
        for x in (-0.5,-0.25,0.15,0.35):
            ctx.move_to(x,0.22); ctx.line_to(x+0.05,0.44); ctx.set_line_width(0.08); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_source_rgb(*rgb('#7a3412')); ctx.stroke()
        # body
        body=lin(0,-0.45,0,0.35,[(0,rgb('#d9803a')),(0.5,rgb('#a94e1c')),(1,rgb('#6b2b0c'))])
        ctx.save(); ctx.translate(-0.05,0.0); ctx.scale(0.72,0.36); ctx.arc(0,0,1,0,6.3); ctx.restore()
        ctx.set_source(body); ctx.fill_preserve(); outline(ctx,0.03,(0.25,0.08,0.02))
        # head
        ctx.save(); ctx.translate(0.66,-0.02); ctx.scale(0.3,0.26); ctx.arc(0,0,1,0,6.3); ctx.restore(); ctx.set_source(body); ctx.fill_preserve(); outline(ctx,0.03,(0.25,0.08,0.02))
        # ear
        ctx.move_to(0.55,-0.2); ctx.line_to(0.62,-0.42); ctx.line_to(0.72,-0.2); ctx.close_path(); ctx.set_source_rgb(*rgb('#8a3a12')); ctx.fill_preserve(); outline(ctx,0.025,(0.25,0.08,0.02))
        # snout + apple
        ctx.save(); ctx.translate(0.94,0.02); ctx.scale(0.07,0.1); ctx.arc(0,0,1,0,6.3); ctx.restore(); ctx.set_source_rgb(*rgb('#c4622d')); ctx.fill()
        if not spit:
            ctx.arc(1.02,0.12,0.1,0,6.3); ctx.set_source(lin(0,0.02,0,0.22,[(0,rgb('#ff4d4d')),(1,rgb('#a31515'))])); ctx.fill()
            ctx.move_to(1.02,0.03); ctx.line_to(1.05,-0.03); ctx.set_source_rgb(0.3,0.5,0.2); ctx.set_line_width(0.02); ctx.stroke()
        ctx.arc(0.74,-0.08,0.025,0,6.3); ctx.set_source_rgb(0.1,0.03,0.0); ctx.fill()
        # tail
        ctx.move_to(-0.76,-0.05); ctx.curve_to(-0.95,-0.15,-0.9,-0.3,-0.82,-0.25); ctx.curve_to(-0.76,-0.2,-0.85,-0.12,-0.92,-0.1)
        ctx.set_line_width(0.035); ctx.set_source_rgb(*rgb('#8a3a12')); ctx.stroke()
        # gloss + crackling
        ctx.move_to(-0.5,-0.2); ctx.curve_to(-0.3,-0.32,0.1,-0.33,0.3,-0.25); ctx.set_line_width(0.06); ctx.set_source_rgba(1,0.85,0.55,0.5); ctx.stroke()
        ctx.set_source_rgba(0.35,0.12,0.03,0.5); ctx.set_line_width(0.015)
        for k in range(6): ctx.move_to(-0.55+k*0.18,-0.15); ctx.curve_to(-0.5+k*0.18,0,-0.55+k*0.18,0.1,-0.52+k*0.18,0.22)
        ctx.stroke()

def draw_pasteles(ctx,cx,cy,s):
    with Icon(ctx,cx,cy,s):
        shadow_ellipse(ctx,0,0.72,0.95,0.16)
        for (x,y,r) in [(-0.3,0.15,-0.12),(0.3,-0.05,0.1)]:
            ctx.save(); ctx.translate(x,y); ctx.rotate(r)
            rrect(ctx,-0.5,-0.32,1.0,0.64,0.06); ctx.set_source(lin(-0.5,-0.3,0.5,0.3,[(0,rgb('#5aa64a')),(1,rgb('#2a6e2a'))])); ctx.fill_preserve(); outline(ctx,0.025,(0.05,0.2,0.07))
            ctx.set_source_rgb(0.96,0.92,0.82); ctx.set_line_width(0.04); ctx.move_to(-0.5,0); ctx.line_to(0.5,0); ctx.move_to(0,-0.32); ctx.line_to(0,0.32); ctx.stroke()
            ctx.restore()

def draw_coquito(ctx,cx,cy,s,t=0):
    with Icon(ctx,cx,cy,s):
        shadow_ellipse(ctx,0,0.9,0.7,0.12)
        # bottle
        ctx.move_to(-0.25,0.85); ctx.line_to(-0.25,-0.1); ctx.curve_to(-0.25,-0.3,-0.12,-0.35,-0.1,-0.55); ctx.line_to(-0.1,-0.78); ctx.line_to(0.1,-0.78); ctx.line_to(0.1,-0.55)
        ctx.curve_to(0.12,-0.35,0.25,-0.3,0.25,-0.1); ctx.line_to(0.25,0.85); ctx.close_path()
        ctx.set_source(lin(-0.25,0,0.25,0,[(0,rgb('#e9dcc2')),(0.4,rgb('#fffaf0')),(1,rgb('#cdbb98'))])); ctx.fill_preserve(); outline(ctx,0.025,(0.4,0.35,0.3))
        rrect(ctx,-0.12,-0.92,0.24,0.16,0.03); ctx.set_source_rgb(*RED); ctx.fill()
        rrect(ctx,-0.25,0.15,0.5,0.32,0.03); ctx.set_source_rgb(*NAVY); ctx.fill()
        ctx.arc(0,0.31,0.09,0,6.3); ctx.set_source_rgb(0.55,0.35,0.2); ctx.fill()
        # glass with cinnamon
        ctx.save(); ctx.translate(0.55,0.35)
        ctx.move_to(-0.2,-0.3); ctx.line_to(-0.16,0.48); ctx.line_to(0.16,0.48); ctx.line_to(0.2,-0.3); ctx.close_path()
        ctx.set_source_rgba(0.85,0.9,0.95,0.5); ctx.fill_preserve(); outline(ctx,0.02,(0.5,0.55,0.65))
        ctx.move_to(-0.18,-0.12); ctx.line_to(-0.16,0.46); ctx.line_to(0.16,0.46); ctx.line_to(0.18,-0.12); ctx.close_path(); ctx.set_source_rgb(*rgb('#f6ecd6')); ctx.fill()
        ctx.move_to(0.02,-0.12); ctx.line_to(0.18,-0.5); ctx.set_line_width(0.06); ctx.set_source_rgb(*rgb('#8b4a22')); ctx.stroke()
        for k in range(5): ctx.arc(-0.1+k*0.05,-0.1,0.012,0,6.3)
        ctx.set_source_rgb(0.5,0.3,0.15); ctx.fill()
        ctx.restore()

def draw_bunuelos(ctx,cx,cy,s):
    with Icon(ctx,cx,cy,s):
        plate(ctx,0.5,0.95,0.28)
        for (x,y,r) in [(-0.42,0.22,0.34),(0.42,0.22,0.34),(0.0,0.25,0.36),(-0.2,-0.22,0.33),(0.22,-0.22,0.33)]:
            g=cairo.RadialGradient(x-r*0.35,y-r*0.4,r*0.1,x,y,r); g.add_color_stop_rgb(0,*rgb('#ffe9a8')); g.add_color_stop_rgb(0.55,*rgb('#e2a23c')); g.add_color_stop_rgb(1,*rgb('#a8621c'))
            ctx.arc(x,y,r,0,6.3); ctx.set_source(g); ctx.fill_preserve(); outline(ctx,0.02,(0.4,0.22,0.06),0.7)
            for k in range(7):
                an=k*2.39+x*7+y*3; rr=r*(0.25+0.5*((k*37)%10)/10); ctx.new_sub_path(); ctx.arc(x+rr*math.cos(an),y+rr*math.sin(an),0.014,0,6.3)
            ctx.set_source_rgba(0.55,0.32,0.1,0.6); ctx.fill()

def draw_natilla(ctx,cx,cy,s):
    with Icon(ctx,cx,cy,s):
        plate(ctx,0.45,0.95,0.3)
        for (x,y) in [(-0.4,0.1),(0.12,0.12),(-0.14,-0.25),(0.4,-0.2)]:
            ctx.save(); ctx.translate(x,y)
            ctx.move_to(-0.24,-0.12); ctx.line_to(0.24,-0.12); ctx.line_to(0.24,0.16); ctx.line_to(-0.24,0.16); ctx.close_path()
            ctx.set_source(lin(0,-0.12,0,0.16,[(0,rgb('#d9a36a')),(1,rgb('#9b5e2b'))])); ctx.fill_preserve(); outline(ctx,0.02,(0.35,0.18,0.05))
            ctx.move_to(-0.24,-0.12); ctx.line_to(-0.14,-0.22); ctx.line_to(0.34,-0.22); ctx.line_to(0.24,-0.12); ctx.close_path()
            ctx.set_source_rgb(*rgb('#e8bb85')); ctx.fill_preserve(); outline(ctx,0.02,(0.35,0.18,0.05))
            for k in range(6): ctx.arc(-0.1+k*0.07,-0.17+0.02*(k%2),0.012,0,6.3)
            ctx.set_source_rgb(0.45,0.22,0.08); ctx.fill()
            ctx.restore()

def draw_sun(ctx,cx,cy,r,t,a=1.0):
    ctx.save(); ctx.translate(cx,cy)
    radial(ctx,0,0,r*2.4,(1,0.75,0.2),0.45*a)
    ctx.rotate(t*0.6)
    for k in range(12):
        ctx.save(); ctx.rotate(k*math.pi/6); ctx.move_to(r*1.15,-r*0.12); ctx.line_to(r*1.65+0.08*r*math.sin(t*5+k),0); ctx.line_to(r*1.15,r*0.12); ctx.close_path(); ctx.restore()
    ctx.set_source_rgba(1,0.8,0.2,a); ctx.fill()
    ctx.rotate(-t*0.6)
    g=cairo.RadialGradient(-r*0.3,-r*0.3,r*0.1,0,0,r); g.add_color_stop_rgba(0,1,0.98,0.75,a); g.add_color_stop_rgba(1,1,0.62,0.1,a)
    ctx.arc(0,0,r,0,6.3); ctx.set_source(g); ctx.fill()
    ctx.restore()

def draw_thermo(ctx,cx,cy,h,level,a=1.0,label=''):
    ctx.save(); ctx.translate(cx,cy); w=h*0.16
    ctx.push_group()
    rrect(ctx,-w/2,-h/2,w,h*0.85,w/2); ctx.set_source_rgb(1,1,1); ctx.fill()
    ctx.arc(0,h/2-w*0.6,w*0.85,0,6.3); ctx.fill()
    rrect(ctx,-w/2+w*0.25,-h/2+w*0.25,w*0.5,h*0.85-w*0.5,w*0.25); ctx.set_source_rgb(0.85,0.88,0.93); ctx.fill()
    top=lerp(h/2-w*0.6,-h/2+w*0.3,level)
    rrect(ctx,-w*0.25,top,w*0.5,(h/2-w*0.6)-top,w*0.25); ctx.set_source_rgb(*RED); ctx.fill()
    ctx.arc(0,h/2-w*0.6,w*0.62,0,6.3); ctx.fill()
    for k in range(6):
        yy=-h/2+w*0.6+k*(h*0.13); ctx.move_to(w*0.5+4,yy); ctx.line_to(w*0.5+18,yy)
    ctx.set_source_rgb(1,1,1); ctx.set_line_width(4); ctx.stroke()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(a)
    if label: text(ctx,label,w*0.5+30,top+18,52,WHITE,'Black','l',stroke=6,stroke_col=NAVY,alpha=a)
    ctx.restore()

def draw_paneton(ctx,cx,cy,s):
    with Icon(ctx,cx,cy,s):
        shadow_ellipse(ctx,0,0.8,0.8,0.14)
        # dome
        ctx.move_to(-0.62,-0.05); ctx.curve_to(-0.7,-0.75,0.7,-0.75,0.62,-0.05); ctx.close_path()
        ctx.set_source(lin(0,-0.7,0,0,[(0,rgb('#8a4515')),(1,rgb('#c47a32'))])); ctx.fill_preserve(); outline(ctx,0.025,(0.3,0.12,0.02))
        ctx.move_to(-0.35,-0.45); ctx.curve_to(-0.15,-0.6,0.15,-0.6,0.35,-0.45); ctx.set_line_width(0.05); ctx.set_source_rgba(1,0.85,0.6,0.4); ctx.stroke()
        # paper wrap
        ctx.move_to(-0.6,-0.08); ctx.line_to(0.6,-0.08); ctx.line_to(0.56,0.75); ctx.line_to(-0.56,0.75); ctx.close_path()
        ctx.set_source(lin(-0.6,0,0.6,0,[(0,rgb('#b71c1c')),(0.5,rgb('#e53935')),(1,rgb('#9a1515'))])); ctx.fill_preserve(); outline(ctx,0.025,(0.3,0.05,0.05))
        ctx.set_source_rgba(1,0.85,0.4,0.9); ctx.set_line_width(0.035)
        for yy in (0.05,0.62): ctx.move_to(-0.59,yy); ctx.line_to(0.59,yy)
        ctx.stroke()
        for k in range(7): ctx.move_to(-0.48+k*0.16,0.1); ctx.line_to(-0.48+k*0.16,0.58)
        ctx.set_source_rgba(1,1,1,0.15); ctx.set_line_width(0.02); ctx.stroke()
        for (x,y,c) in [(-0.3,-0.25,'#3b1c0c'),(0.1,-0.4,'#2e7d32'),(0.32,-0.2,'#c62828'),(-0.05,-0.18,'#3b1c0c'),(0.45,-0.35,'#f9a825')]:
            ctx.arc(x,y,0.04,0,6.3); ctx.set_source_rgb(*rgb(c)); ctx.fill()

def draw_cocoa(ctx,cx,cy,s,t=0):
    with Icon(ctx,cx,cy,s):
        shadow_ellipse(ctx,0,0.82,0.7,0.12)
        # steam
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for k in range(3):
            x0=-0.25+k*0.25
            for j in range(2):
                ph=(t*0.7+k*0.33+j*0.5)%1
                y0=-0.2-ph*0.8; a=math.sin(ph*math.pi)*0.85
                ctx.move_to(x0+0.06*math.sin(t*3+k),y0); ctx.curve_to(x0+0.12,y0-0.12,x0-0.12,y0-0.2,x0+0.04,y0-0.32)
                ctx.set_line_width(0.06); ctx.set_source_rgba(1,1,1,a); ctx.stroke()
        # mug
        ctx.move_to(-0.48,-0.15); ctx.line_to(-0.42,0.72); ctx.curve_to(-0.4,0.8,0.4,0.8,0.42,0.72); ctx.line_to(0.48,-0.15); ctx.close_path()
        ctx.set_source(lin(-0.48,0,0.48,0,[(0,rgb('#a01818')),(0.45,rgb('#e53935')),(1,rgb('#8a1010'))])); ctx.fill_preserve(); outline(ctx,0.025,(0.25,0.03,0.03))
        ctx.arc(0.5,0.28,0.2,-1.3,1.3); ctx.set_line_width(0.08); ctx.set_source_rgb(*rgb('#b71c1c')); ctx.stroke()
        ctx.save(); ctx.translate(0,-0.15); ctx.scale(0.48,0.1); ctx.arc(0,0,1,0,6.3); ctx.restore(); ctx.set_source_rgb(*rgb('#4e2a14')); ctx.fill()
        rrect(ctx,-0.44,0.22,0.88,0.12,0.02); ctx.set_source_rgb(1,1,1); ctx.fill()
        for k in range(5): star4(ctx,-0.32+k*0.16,0.28,0.05,(0.86,0.12,0.12))

def draw_trophy(ctx,cx,cy,s,t=0,a=1.0):
    ctx.save(); ctx.translate(cx,cy)
    ctx.push_group()
    # rays
    ctx.save(); ctx.rotate(t*0.4)
    for k in range(16):
        ctx.save(); ctx.rotate(k*math.pi/8); ctx.move_to(0,0); ctx.line_to(s*2.1,-s*0.12); ctx.line_to(s*2.1,s*0.12); ctx.close_path(); ctx.restore()
    g=cairo.RadialGradient(0,0,0,0,0,s*2.1); g.add_color_stop_rgba(0,1,0.85,0.4,0.45); g.add_color_stop_rgba(1,1,0.85,0.4,0)
    ctx.set_source(g); ctx.fill(); ctx.restore()
    radial(ctx,0,0,s*1.3,(1,0.8,0.3),0.5)
    ctx.scale(s,s)
    gold=lin(-0.6,0,0.6,0,[(0,rgb('#b8860b')),(0.35,rgb('#ffe680')),(0.6,rgb('#f5c400')),(1,rgb('#9c6f00'))])
    # handles
    for sx in (-1,1):
        ctx.save(); ctx.scale(sx,1); ctx.arc(0.62,-0.38,0.24,-1.7,1.5); ctx.set_line_width(0.1); ctx.set_source(gold); ctx.stroke(); ctx.restore()
    ctx.move_to(-0.62,-0.72); ctx.line_to(0.62,-0.72); ctx.curve_to(0.62,-0.05,0.3,0.15,0.1,0.2); ctx.line_to(0.1,0.42); ctx.line_to(-0.1,0.42); ctx.line_to(-0.1,0.2); ctx.curve_to(-0.3,0.15,-0.62,-0.05,-0.62,-0.72); ctx.close_path()
    ctx.set_source(gold); ctx.fill_preserve(); outline(ctx,0.03,(0.4,0.25,0.0))
    rrect(ctx,-0.38,0.42,0.76,0.14,0.03); ctx.set_source(gold); ctx.fill_preserve(); outline(ctx,0.025,(0.4,0.25,0.0))
    rrect(ctx,-0.5,0.56,1.0,0.22,0.04); ctx.set_source_rgb(*NAVY); ctx.fill_preserve(); outline(ctx,0.03,(0.9,0.75,0.3))
    star4(ctx,0,-0.36,0.0,(1,1,1))
    # star emblem
    pts=[]
    for k in range(10):
        an=-math.pi/2+k*math.pi/5; rr=0.2 if k%2==0 else 0.08; pts.append((rr*math.cos(an),-0.38+rr*math.sin(an)))
    ctx.move_to(*pts[0]); [ctx.line_to(*p) for p in pts[1:]]; ctx.close_path(); ctx.set_source_rgb(*RED); ctx.fill()
    ctx.move_to(-0.4,-0.62); ctx.curve_to(-0.42,-0.3,-0.3,-0.1,-0.18,0.0); ctx.set_line_width(0.06); ctx.set_source_rgba(1,1,1,0.55); ctx.stroke()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(a); ctx.restore()

FOOD={'tamales':draw_tamal,'bacalao':draw_bacalao,'romeritos':draw_romeritos,'pasteles':draw_pasteles,
      'buñuelos':draw_bunuelos,'natilla':draw_natilla,'panetón':draw_paneton}

def card(ctx,cx,cy,w,h,label,icon_fn,t,a_t,alpha_out=1.0,label_size=40,icon_kw=None,from_dy=260):
    """card entering with slide+overshoot at a_t"""
    k=t-a_t
    if k<0 or alpha_out<=0: return
    p=ease_out_back(k/0.42,1.4); al=clamp(k/0.2)*alpha_out
    ctx.save(); ctx.translate(cx,cy+(1-p)*from_dy); sc=lerp(0.7,1.0,clamp(p)); ctx.scale(sc,sc)
    ctx.push_group()
    rrect(ctx,-w/2+6,-h/2+12,w,h,26); ctx.set_source_rgba(0,0,0,0.45); ctx.fill()
    rrect(ctx,-w/2,-h/2,w,h,26); ctx.set_source(lin(0,-h/2,0,h/2,[(0,(0.07,0.17,0.31,0.96)),(1,(0.035,0.10,0.20,0.96))])); ctx.fill_preserve()
    ctx.set_source_rgba(1,1,1,0.85); ctx.set_line_width(3); ctx.stroke()
    ctx.save(); rrect(ctx,-w/2,-h/2,w,h,26); ctx.clip(); ctx.rectangle(-w/2,-h/2,w,12); ctx.set_source_rgb(*RED); ctx.fill(); ctx.restore()
    # warm glow behind icon
    radial(ctx,0,-h*0.1,w*0.45,(1,0.75,0.4),0.18)
    icon_fn(ctx,0,-h*0.1,w*0.36,**(icon_kw or {}))
    font(ctx,label_size,'Black'); tw=text_w(ctx,label)
    if tw>w-30: font(ctx,label_size*(w-30)/tw,'Black')
    text(ctx,label,0,h/2-34,ctx.get_font_matrix().xx,WHITE,'Black','c',shadow=False)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(al); ctx.restore()
