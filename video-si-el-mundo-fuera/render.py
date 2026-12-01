import sys, subprocess, unicodedata
from lib import *
from shapes import icon_clock
import scenes as S

AUDIO_DUR = 72.045714
NFR = math.ceil(AUDIO_DUR * FPS)  # 1730
TEND = NFR / FPS

# ---------------- subtitles ----------------
WORDS = json.load(open(os.path.join(HERE, 'words.json')))
FIX = {0: '¿QUÉ', 10: 'TIERRA?'}
FORCE = [7.30, 9.44, 12.32, 17.72, 27.28, 38.84, 67.56]
KEY = set('''humanos desapareciéramos tierra guerras explosiones luces eléctricas apagarse oscuras nueva york metro
inundan naturaleza raíces asfalto animales chernóbil 40 lobos caballos salvajes osos 100 puentes acero caerían siglos abajo
pirámides plantas miles plástico radio espacio tú más sígueme mundo fuera imaginar entender'''.split())
WEAK = set('de la el los las en a y se un que del sin su lo o'.split())


def norm(w):
    w = w.replace('Chernobyl', 'Chernóbil')
    return w


GROUPS = []


def build_groups():
    toks = []
    for i, w in enumerate(WORDS):
        raw = norm(w['w'])
        disp = FIX.get(i, raw.upper())
        disp = disp.replace('.', '').replace(',', '')
        key = re.sub(r'[¿?¡!.,]', '', raw).lower()
        punct = raw[-1] in '.,?!'
        toks.append(dict(d=disp, k=key in KEY, s=w['s'], e=w['e'], p=punct))
    cur = []
    out = []
    for i, tk in enumerate(toks):
        if cur:
            prev = cur[-1]
            chars = sum(len(x['d']) + 1 for x in cur) + len(tk['d'])
            gap = tk['s'] - prev['e']
            brk_hard = prev['p'] or gap > 0.28 or any(abs(tk['s'] - f) < 0.015 for f in FORCE)
            brk_soft = len(cur) >= 4 or chars > 18
            if brk_hard:
                out.append(cur); cur = []
            elif brk_soft:
                if len(cur) > 1 and cur[-1]['d'].lower() in WEAK:
                    moved = cur.pop()
                    out.append(cur); cur = [moved]
                else:
                    out.append(cur); cur = []
        cur.append(tk)
    if cur:
        out.append(cur)
    for gi, g in enumerate(out):
        st = g[0]['s'] - 0.06
        en = out[gi + 1][0]['s'] - 0.06 if gi + 1 < len(out) else g[-1]['e'] + 0.4
        if en - g[-1]['e'] > 0.7:
            en = g[-1]['e'] + 0.45
        GROUPS.append(dict(st=max(0, st), en=en, words=g))


build_groups()


def draw_subs(ctx, t):
    for g in GROUPS:
        if g['st'] <= t < g['en']:
            parts = []
            for i, w in enumerate(g['words']):
                parts.append((w['d'] + (' ' if i < len(g['words']) - 1 else ''), OR if w['k'] else WH))
            surf = rich_text(parts, F_BLACK, 84, stroke=10, shadow=6)
            p = (t - g['st']) / 0.2
            sc = (0.72 + 0.28 * back(p, 2.2)) * min(1.0, 1000 / surf.get_width())
            a = clamp((t - g['st']) / 0.08) * (1 - clamp((t - (g['en'] - 0.08)) / 0.08))
            blit(ctx, surf, 540, 360 - 18 * (1 - ease_out(p)), sc, a)
            return


# ---------------- counter ----------------
CSEG = [  # t_start, t_end, v0, v1, unit_singular, unit_plural
    (8.6, 8.6, 1, 1, 'HORA', 'HORAS'),
    (17.3, 17.3, 1, 1, 'DÍA', 'DÍAS'),
    (17.85, 17.85, 2, 2, 'DÍA', 'DÍAS'),
    (24.5, 24.9, 2, 5, 'DÍA', 'DÍAS'),
    (27.35, 27.35, 5, 5, 'AÑO', 'AÑOS'),
    (27.6, 34.4, 5, 25, 'AÑO', 'AÑOS'),
    (46.0, 46.6, 25, 100, 'AÑO', 'AÑOS'),
    (50.4, 51.0, 100, 500, 'AÑO', 'AÑOS'),
    (55.4, 55.9, 500, 1000, 'AÑO', 'AÑOS'),
    (56.85, 57.5, 1000, 5000, 'AÑO', 'AÑOS'),
]
C_IN, C_OUT = 8.55, 63.7


def draw_counter(ctx, t):
    if t < C_IN or t > C_OUT + 0.3:
        return
    seg = None
    for sg in CSEG:
        if t >= sg[0]:
            seg = sg
    if seg is None:
        return
    t0, t1, v0, v1, us, up = seg
    x = prog(t, t0, t1) if t1 > t0 else 1
    v = int(round(lerp(v0, v1, ease_io(x) if t1 - t0 < 2 else x)))
    unit = us if v == 1 else up
    label = f'+{v:,}'.replace(',', '.') + ' ' + unit
    surf = text(label, F_BLACK, 50)
    # pop on new segment start
    bump = 1 + 0.18 * math.exp(-((t - t0) / 0.12)) * (t >= t0) if (t - t0) < 0.6 else 1
    a = prog(t, C_IN, C_IN + 0.25) * (1 - prog(t, C_OUT, C_OUT + 0.3))
    sc = back(prog(t, C_IN, C_IN + 0.4)) * bump
    spin = (t - t0) * 2.5 if t1 > t0 and t < t1 else 0
    w = surf.get_width() + 120
    h = 92
    ctx.save()
    ctx.translate(36, 150)
    ctx.scale(sc, sc)
    ctx.push_group()
    rrect(ctx, 4, -h / 2 + 7, w, h, h / 2)
    ctx.set_source_rgba(0, 0, 0, 0.4)
    ctx.fill()
    rrect(ctx, 0, -h / 2, w, h, h / 2)
    rgb(ctx, hx('#100e30'), 0.92)
    ctx.fill_preserve()
    rgb(ctx, OR)
    ctx.set_line_width(4)
    ctx.stroke()
    icon_clock(ctx, 52, 0, 26, t * (8 if spin else 1), spin)
    blit(ctx, surf, 96, 2, ax=0)
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(a)
    ctx.restore()
    if t - t0 < 0.4 and t0 > C_IN + 0.1:
        burst(ctx, 36 + w * 0.5, 150, t, t0, OR, n=10, r0=w * 0.45, r1=w * 0.6, dur=0.35, width=5)


# ---------------- background, vignette ----------------
def make_bg():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    g = cairo.RadialGradient(540, 820, 50, 540, 960, 1250)
    g.add_color_stop_rgb(0, *hx('#25226a'))
    g.add_color_stop_rgb(0.45, *BG2)
    g.add_color_stop_rgb(1, *BG1)
    c.set_source(g)
    c.paint()
    return s


def make_vig():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    c.translate(540, 960)
    c.scale(1, 1.55)
    g = cairo.RadialGradient(0, 0, 330, 0, 0, 900)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(0.6, 0, 0, 0, 0.35)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.8)
    c.set_source(g)
    c.paint()
    return s


_r = random.Random(1)
STARS = [(_r.uniform(0, W), _r.uniform(0, H), _r.uniform(1.2, 3.2), _r.uniform(0, 6.28), _r.uniform(0.6, 2.2)) for _ in range(160)]

SCN = [  # start, end, func, zoom0, zoom1, panx0, panx1
    (0.0, 8.45, S.s_earth, 1.0, 1.07, 0, 0),
    (8.25, 20.85, S.s_city, 1.06, 1.0, -15, 15),
    (20.65, 26.75, S.s_subway, 1.0, 1.07, 0, 0),
    (26.55, 34.95, S.s_nature, 1.0, 1.06, 12, -12),
    (34.75, 43.75, S.s_chernobyl, 1.0, 1.04, 0, 0),
    (43.55, 50.35, S.s_bridge, 1.0, 1.06, -10, 10),
    (50.15, 53.6, S.s_crumble, 1.03, 1.0, 0, 0),
    (53.4, 64.05, S.s_remains, 1.0, 1.04, 0, 0),
    (63.85, 67.35, S.s_poll, 1.0, 1.02, 0, 0),
    (67.15, TEND + 1, S.s_logo, 1.0, 1.06, 0, 0),
]
XF = 0.4
FLICK = [9.3, 12.2, 16.3, 18.9, 21.6, 25.1, 31.2, 38.4, 45.2, 48.0, 51.6, 53.5, 59.6, 62.1]


def flicker(t):
    a = 0.04 * noise1(t * 2.3, 3)
    for f in FLICK:
        if f <= t < f + 0.3:
            p = (t - f) / 0.3
            a += 0.22 * (1 - p) * (0.5 + 0.5 * math.sin((t - f) * 90))
    return a


class Renderer:
    def __init__(self):
        self.bg = make_bg()
        self.vig = make_vig()
        self.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)

    def frame(self, t):
        ctx = cairo.Context(self.surf)
        ctx.set_antialias(cairo.ANTIALIAS_BEST)
        ctx.set_source_surface(self.bg)
        ctx.paint()
        for x, y, r, ph, sp in STARS:
            a = 0.25 + 0.35 * (0.5 + 0.5 * math.sin(t * sp + ph))
            circle(ctx, x, y, r)
            rgb(ctx, hx('#c8d2ff'), a)
            ctx.fill()
        for (st, en, fn, z0, z1, p0, p1) in SCN:
            if not (st <= t < en):
                continue
            a = 1.0
            if st > 0:
                a *= smooth((t - st) / XF)
            if en < TEND:
                a *= smooth((en - t) / XF)
            u = prog(t, st, min(en, TEND))
            z = lerp(z0, z1, ease_io(u))
            px = lerp(p0, p1, ease_io(u))
            ctx.save()
            ctx.translate(540 + px, 1100)
            ctx.scale(z, z)
            ctx.translate(-540, -1100)
            if a < 0.999:
                ctx.push_group()
                fn(ctx, t)
                ctx.pop_group_to_source()
                ctx.paint_with_alpha(a)
            else:
                fn(ctx, t)
            ctx.restore()
        fl = flicker(t)
        if fl > 0:
            ctx.set_source_rgba(0, 0, 0, min(fl, 0.5))
            ctx.paint()
        ctx.set_source_surface(self.vig)
        ctx.paint()
        # progress bar
        ctx.rectangle(0, 0, W, 10)
        ctx.set_source_rgba(1, 1, 1, 0.15)
        ctx.fill()
        g = cairo.LinearGradient(0, 0, W, 0)
        g.add_color_stop_rgb(0, *hx('#ffb35a'))
        g.add_color_stop_rgb(1, *OR)
        ctx.set_source(g)
        ctx.rectangle(0, 0, W * clamp(t / TEND), 10)
        ctx.fill()
        circle(ctx, W * clamp(t / TEND), 5, 7)
        rgb(ctx, WH)
        ctx.fill()
        draw_counter(ctx, t)
        draw_subs(ctx, t)
        # fade to black
        fb = smooth(prog(t, 71.55, TEND - 0.02))
        if t < 0.25:
            fb = max(fb, 1 - t / 0.25)
        if fb > 0:
            ctx.set_source_rgba(0, 0, 0, fb)
            ctx.paint()
        self.surf.flush()
        return self.surf


def render_png(t, path):
    r = Renderer()
    s = r.frame(t)
    s.write_to_png(path)


def worker(idx, f0, f1, out):
    r = Renderer()
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '8', '-pix_fmt', 'yuv420p', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(f0, f1):
        s = r.frame(f / FPS)
        p.stdin.write(bytes(s.get_data()))
        if f % 48 == 0:
            print(f'[w{idx}] {f}/{f1}', flush=True)
    p.stdin.close()
    p.wait()


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'png':
        os.makedirs('check', exist_ok=True)
        import traceback
        for tt in sys.argv[2:]:
            try:
                render_png(float(tt), f'check/f_{float(tt):06.2f}.png')
            except Exception:
                print('ERR', tt); traceback.print_exc(limit=-2)
    elif mode == 'seg':
        idx, f0, f1 = map(int, sys.argv[2:5])
        worker(idx, f0, f1, sys.argv[5])
    elif mode == 'subs':
        for g in GROUPS:
            print(f"{g['st']:.2f}-{g['en']:.2f} " + ' '.join(('*' if w['k'] else '') + w['d'] for w in g['words']))
