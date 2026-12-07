import numpy as np, cv2, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D = sys.argv[1]
OUT = sys.argv[2]
RANGE = None
ONLY = None
if len(sys.argv) > 3:
    if sys.argv[3].startswith("range:"):
        a_, b_ = sys.argv[3][6:].split(":"); RANGE = (int(a_), int(b_))
    else:
        ONLY = [float(x) for x in sys.argv[3].split(",")]
W, H, FPS = 1080, 1920, 30
TOTAL = 62.4
FD = "/usr/share/fonts/opentype/inter/"
def F(name, size): return ImageFont.truetype(FD + name, size)

# ---------------- source images (cleaned + 2x Lanczos upscaled) ----------------
def load(name, inpaint_boxes=(), circles=()):
    im = cv2.imread(f"{D}/{name}", cv2.IMREAD_COLOR)
    if inpaint_boxes or circles:
        mask = np.zeros(im.shape[:2], np.uint8)
        for (x0, y0, x1, y1) in inpaint_boxes: mask[y0:y1, x0:x1] = 255
        for (x, y, r) in circles: cv2.circle(mask, (x, y), r, 255, -1)
        im = cv2.inpaint(im, mask, 9, cv2.INPAINT_TELEA)
    up = cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
    blur = cv2.GaussianBlur(up, (0, 0), 1.6)
    up = cv2.addWeighted(up, 1.45, blur, -0.45, 0)
    return up
P = 8
globe_boxes = [(876-P, 572-P, 986+P, 606+P), (206-P, 1558-P, 358+P, 1588+P), (1124-P, 1686-P, 1286+P, 1714+P),
               (288-P, 1820-P, 450+P, 1848+P), (1166-P, 2078-P, 1334+P, 2108+P), (530-P, 2250-P, 794+P, 2277+P),
               (166-P, 2412-P, 482+P, 2484+P)]
IMG = {
    1: load("s1.png"), 2: load("s2.png"), 3: load("s3.png"), 4: load("s4.png"), 5: load("s5.png"),
    6: load("s6.png", globe_boxes),
    7: load("s7.png", [(450, 1636, 690, 1680)]),
}
SRC_W = {k: v.shape[1] / 2 for k, v in IMG.items()}  # original-size coords used for cameras

def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def eout(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def lerp(a, b, x): return a + (b - a) * x

# scenes: (start, end, image, camera fn(u, t) -> (cx, cy, zoom) in original image coords)
CUTS = [0.0, 6.98, 15.12, 22.36, 33.32, 43.2, 55.22, TOTAL]
def cam1(u, t): return (lerp(472, 455, u), lerp(980, 900, u), lerp(1.05, 1.28, ease(u)))
def cam2(u, t): return (lerp(420, 400, u), lerp(1220, 470, ease(u)), lerp(1.55, 1.42, u))
def cam3(u, t): return (lerp(472, 472, u), lerp(760, 600, ease(u)), lerp(1.05, 1.55, ease(u)))
def cam4(u, t): return (lerp(380, 560, ease(u)), lerp(900, 780, u), lerp(1.25, 1.38, u))
def cam5(u, t): return (lerp(560, 400, ease(u)), lerp(900, 980, u), lerp(1.22, 1.30, u))
def cam6(u, t): return (lerp(768, 768, u), lerp(1500, 1050, ease(u)), lerp(1.04, 1.32, ease(u)))
def cam7(u, t):
    tt = t - 55.22
    k = eout(tt / 2.2)  # fast push then settle
    return (lerp(472, 300, k), lerp(760, 560, k), lerp(1.18, 1.95, k) + 0.04 * max(0, tt - 2.2) / 5)
SCENES = [(CUTS[i], CUTS[i + 1], i + 1, f) for i, f in enumerate([cam1, cam2, cam3, cam4, cam5, cam6, cam7])]

def cam_matrix(img_id, cx, cy, z):
    w0 = IMG[img_id].shape[1] / 2; h0 = IMG[img_id].shape[0] / 2
    s0 = max(W / w0, H / h0)
    s = s0 * z
    # clamp so frame stays covered
    hw, hh = W / (2 * s), H / (2 * s)
    cx = min(max(cx, hw), w0 - hw); cy = min(max(cy, hh), h0 - hh)
    return s, cx, cy

def to_screen(img_id, cam, x, y):
    s, cx, cy = cam
    return ((x - cx) * s + W / 2, (y - cy) * s + H / 2)

def render_bg(img_id, cam, extra_zoom=1.0):
    s, cx, cy = cam
    s = s * extra_zoom
    src = IMG[img_id]
    ss = s / 2  # source is 2x
    M = np.array([[ss, 0, W / 2 - cx * 2 * ss], [0, ss, H / 2 - cy * 2 * ss]], np.float32)
    interp = cv2.INTER_AREA if ss < 1 else cv2.INTER_CUBIC
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR if ss < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)

# ---------------- precomputed overlays ----------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
VIG = np.clip(1.0 - 0.55 * np.clip(r - 0.55, 0, 1) ** 1.4, 0, 1)[..., None].astype(np.float32)
SCAN = (1.0 - 0.05 * ((np.arange(H) % 4) < 2)).astype(np.float32)[:, None, None]
rng = np.random.default_rng(3)
GRAIN = [rng.normal(0, 3.0, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
# bottom gradient for subtitles readability
GRAD = np.ones((H, 1, 1), np.float32)
for y in range(1150, H):
    GRAD[y] = 1 - 0.45 * min(1, (y - 1150) / 400)

# ---------------- text helpers ----------------
def text_layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))

def draw_text(layer, xy, txt, font, fill=(255, 255, 255, 255), anchor="mm", spacing=0):
    d = ImageDraw.Draw(layer)
    if spacing:
        # manual letter spacing
        widths = [d.textlength(c, font=font) for c in txt]
        total = sum(widths) + spacing * (len(txt) - 1)
        x, y = xy
        if anchor[0] == "m": x -= total / 2
        elif anchor[0] == "r": x -= total
        for c, w_ in zip(txt, widths):
            d.text((x, y), c, font=font, fill=fill, anchor="l" + anchor[1])
            x += w_ + spacing
    else:
        d.text(xy, txt, font=font, fill=fill, anchor=anchor)

def composite(frame, layer, glow=(60, 150, 255), glow_strength=1.0, shadow=0.0):
    a = np.asarray(layer).astype(np.float32)
    rgb = a[..., :3][..., ::-1]; al = a[..., 3:4] / 255.0
    if al.max() == 0: return frame
    if shadow > 0:
        sh = cv2.GaussianBlur(al[..., 0], (0, 0), 7)[..., None]
        sh = np.roll(sh, 4, axis=0)
        frame = frame * (1 - np.clip(sh * shadow, 0, 0.85))
    if glow_strength > 0:
        g = cv2.GaussianBlur(al[..., 0], (0, 0), 14)[..., None] * glow_strength
        frame = frame + g * np.array(glow[::-1], np.float32)[None, None] * 0.9
    frame = frame * (1 - al) + rgb * al
    return frame

# ---------------- subtitles ----------------
WORDS = [("En",0.0,0.3),("plena",0.3,0.64),("avenida",0.64,1.08),("Winston",1.08,1.5),("Churchill,",1.5,2.04),
("en",2.24,2.4),("Santo",2.4,2.6),("Domingo,",2.6,3.24),("se",3.44,3.58),("levanta",3.58,3.96),("una",3.96,4.2),("torre",4.2,4.48),
("que",4.48,4.84),("cambia",4.84,5.2),("el",5.2,5.38),("horizonte",5.38,5.8),("de",5.8,6.0),("la",6.0,6.14),("ciudad.",6.14,6.6),
("Es",6.98,7.12),("el",7.12,7.34),("World",7.34,7.68),("Trade",7.68,7.98),("Center",7.98,8.4),("Santo",8.4,8.72),("Domingo.",8.72,9.6),
("Su",9.72,9.88),("torre",9.88,10.16),("principal",10.16,10.62),("tiene",10.62,10.96),("veintiocho",10.96,11.68),("niveles…",11.68,12.46),
("y",12.58,12.78),("en",12.78,12.9),("lo",12.9,13.04),("más",13.04,13.32),("alto,",13.32,13.6),("un",13.92,14.1),("helipuerto.",14.1,14.9),
("Eso",15.12,15.38),("significa",15.38,15.86),("que",15.86,16.08),("un",16.08,16.38),("helicóptero",16.38,16.96),("puede",16.96,17.18),
("aterrizar",17.18,17.74),("sobre",17.74,18.0),("un",18.0,18.2),("edificio",18.2,18.7),("de",18.7,18.88),("oficinas,",18.88,19.5),
("en",19.5,20.06),("pleno",20.06,20.38),("corazón",20.38,20.74),("financiero",20.74,21.26),("del",21.26,21.46),("país.",21.46,22.0),
("Por",22.36,22.62),("dentro,",22.62,22.94),("es",23.26,23.4),("una",23.4,23.62),("estructura",23.62,24.08),("de",24.08,24.36),
("acero",24.36,24.66),("y",24.66,24.84),("cristal,",24.84,25.38),("con",25.52,25.78),("cinco",25.78,26.1),("niveles",26.1,26.46),
("de",26.46,26.66),("parqueo",26.66,26.98),("bajo",26.98,27.28),("tierra",27.28,27.62),("y",27.62,27.78),("cinco",27.78,28.24),("más",28.24,28.52),
("sobre",28.52,28.78),("la",28.78,29.0),("superficie.",29.0,29.84),("En",29.96,30.08),("total,",30.08,30.48),("unos",30.84,31.08),
("dos",31.08,31.3),("mil",31.3,31.54),("quinientos",31.54,32.16),("parqueos.",32.16,33.16),
("Todo",33.32,33.52),("el",33.52,33.82),("complejo",33.82,34.18),("abarca",34.18,34.56),("unos",34.56,34.88),
("ciento",34.88,35.12),("treinta",35.12,35.42),("y",35.42,35.56),("un",35.56,35.72),("mil",35.72,36.1),("metros",36.1,36.48),("cuadrados:",36.48,37.2),
("oficinas,",37.54,38.24),("suites",38.46,38.68),("de",38.68,38.96),("lujo,",38.96,39.44),("área",39.6,39.8),("comercial",39.8,40.36),
("y",40.36,40.68),("centro",40.68,41.02),("de",41.02,41.3),("convenciones,",41.3,41.86),("junto",41.86,42.2),("a",42.2,42.36),("BlueMall.",42.36,43.0),
("¿Y",43.2,43.42),("qué",43.42,43.62),("representa?",43.62,44.3),("Que",44.56,44.74),("la",44.74,45.0),("República",45.0,45.46),
("Dominicana",45.46,46.1),("entra",46.1,46.52),("a",46.52,46.72),("la",46.72,46.88),("red",46.88,47.02),("mundial",47.02,47.48),
("World",47.48,47.98),("Trade",47.98,48.28),("Center,",48.28,48.9),("presente",49.2,49.44),("en",49.44,49.7),("más",49.7,49.94),("de",49.94,50.18),
("noventa",50.18,50.66),("países.",50.66,51.3),("Y",51.54,51.78),("el",51.78,51.96),("proyecto",51.96,52.44),("estima",52.44,52.98),
("más",52.98,53.34),("de",53.34,53.6),("diecisiete",53.6,54.14),("mil",54.14,54.6),("empleos.",54.6,55.22),
("Un",55.22,55.9),("helipuerto",55.9,56.56),("en",56.56,56.96),("plena",56.96,57.26),("Churchill.",57.26,57.9)]
# (the closing question "¿Tú te subirías a ese helicóptero? Te leo." is shown as the big closing title instead)

def build_groups():
    groups = []; cur = []
    for w in WORDS:
        txt = " ".join(x[0] for x in cur + [w])
        brk = cur and (len(txt) > 22 or len(cur) >= 4 or cur[-1][0][-1] in ".,?:…" or w[1] - cur[-1][2] > 0.35)
        if brk:
            groups.append(cur); cur = []
        cur.append(w)
    if cur: groups.append(cur)
    out = []
    for i, g in enumerate(groups):
        s = g[0][1]; e = g[-1][2]
        nxt = groups[i + 1][0][1] if i + 1 < len(groups) else e + 0.4
        out.append((s, min(nxt, e + 0.5), g))
    return out
GROUPS = build_groups()
SUBF = F("Inter-Bold.otf", 70)
SUB_Y = 1395

def draw_subs(layer, t):
    for s, e, g in GROUPS:
        if s <= t < e:
            d = ImageDraw.Draw(layer)
            words = [w for w in g if w[1] <= t + 0.02]
            full = " ".join(w[0] for w in g)
            total = d.textlength(full, font=SUBF)
            x = W / 2 - total / 2
            for w in g:
                ww = d.textlength(w[0] + " ", font=SUBF)
                if w[1] <= t + 0.02:
                    k = min(1, (t - w[1]) / 0.12)
                    alpha = int(255 * max(0.0, min(1, k * 1.5)))
                    dy = (1 - eout(k)) * 14
                    d.text((x, SUB_Y + dy), w[0], font=SUBF, fill=(255, 255, 255, alpha), anchor="ls")
                x += ww
            return True
    return False

# ---------------- big figures ----------------
NUMF = F("Inter-Thin.otf", 210)
NUMF2 = F("Inter-ExtraLight.otf", 150)
LBLF = F("Inter-Light.otf", 46)
TAGF = F("Inter-Regular.otf", 40)
SMALLF = F("Inter-Regular.otf", 34)

def fmt(n): return f"{int(n):,}"

def fade(t, a, b, fin=0.25, fout=0.25):
    if t < a or t > b: return 0.0
    return min(1, (t - a) / fin, (b - t) / fout)

def counter(t, a, b, v0, v1):
    k = eout((t - a) / (b - a))
    return v0 + (v1 - v0) * k

def pop(t, at):  # scale pop on impact
    x = t - at
    if x < 0 or x > 0.35: return 1.0
    return 1 + 0.12 * math.sin(math.pi * x / 0.35) * (1 - x / 0.35)

def big_number(layer, t, y, value_txt, label, alpha, scale=1.0, font=NUMF, lblfont=LBLF, cx=W / 2):
    if alpha <= 0: return
    A = int(255 * alpha)
    f = font if scale == 1.0 else ImageFont.truetype(font.path, int(font.size * scale))
    draw_text(layer, (cx, y), value_txt, f, (255, 255, 255, A), "ms")
    if label:
        draw_text(layer, (cx, y + 70), label, lblfont, (255, 255, 255, A), "ms", spacing=10)

def holo_line(arr, p0, p1, color, th=2):
    cv2.line(arr, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), color, th, cv2.LINE_AA)

# ---------------- helicopter hologram ----------------
def draw_heli(ov, cx, cy, sc, t, a):
    col = tuple(int(c * a) for c in (255, 230, 140))  # BGR cyan-ish
    def P(x, y): return (int(cx + x * sc), int(cy + y * sc))
    # body (top view)
    cv2.ellipse(ov, P(0, 0), (int(38 * sc), int(70 * sc)), 0, 0, 360, col, 2, cv2.LINE_AA)
    cv2.ellipse(ov, P(0, -30), (int(24 * sc), int(30 * sc)), 0, 180, 360, col, 2, cv2.LINE_AA)
    cv2.line(ov, P(0, 70), P(0, 190), col, 2, cv2.LINE_AA)
    cv2.line(ov, P(-28, 190), P(28, 190), col, 2, cv2.LINE_AA)
    for sx in (-1, 1):
        cv2.line(ov, P(sx * 48, -50), P(sx * 48, 55), col, 2, cv2.LINE_AA)
    # rotor
    ang = t * 22
    for k in range(2):
        aa = ang + k * math.pi / 2
        dx, dy = math.cos(aa) * 150, math.sin(aa) * 150
        cv2.line(ov, P(-dx, -dy), P(dx, dy), col, 3, cv2.LINE_AA)
    cv2.circle(ov, P(0, 0), int(150 * sc), tuple(int(c * 0.35) for c in col), 1, cv2.LINE_AA)
    # tail rotor
    ta = ang * 1.7
    cv2.line(ov, P(math.cos(ta) * 22, 190 + math.sin(ta) * 22), P(-math.cos(ta) * 22, 190 - math.sin(ta) * 22), col, 2, cv2.LINE_AA)
    # red nav lights
    blink = 1 if int(t * 3) % 2 == 0 else 0.3
    cv2.circle(ov, P(-48, -50), max(2, int(5 * sc)), (60, 60, 255 * blink * a), -1, cv2.LINE_AA)
    cv2.circle(ov, P(48, -50), max(2, int(5 * sc)), (60, 60, 255 * blink * a), -1, cv2.LINE_AA)

# ---------------- flash transitions ----------------
def flash_amount(t):
    best = 0.0
    for c in CUTS[1:-1]:
        x = t - c
        if -0.08 <= x < 0: best = max(best, (x + 0.08) / 0.08)
        elif 0 <= x < 0.4: best = max(best, (1 - x / 0.4) ** 2)
    return best

def punch(t):
    for c in CUTS[1:-1]:
        x = t - c
        if 0 <= x < 0.45: return 1 + 0.07 * (1 - eout(x / 0.45))
    return 1.0

# ---------------- frame ----------------
def scene_at(t):
    for s, e, img, f in SCENES:
        if s <= t < e: return s, e, img, f
    return SCENES[-1]

ffmpeg = None
if not ONLY:
    ffmpeg = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                               "-i", "-",
                               "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high", "-pix_fmt", "yuv420p",
                               "-tune", "film", "-x264-params", "aq-mode=3",
                               OUT], stdin=subprocess.PIPE)

NF = int(round(TOTAL * FPS))
frames = (range(*RANGE) if RANGE else range(NF)) if not ONLY else [int(x * FPS) for x in ONLY]
for fi in frames:
    t = fi / FPS
    s, e, img, camf = scene_at(t)
    u = (t - s) / (e - s)
    cx, cy, z = camf(u, t)
    cam = cam_matrix(img, cx, cy, z * punch(t))
    fr = render_bg(img, cam).astype(np.float32)

    # speed streaks for closing shot (zoom blur)
    if img == 7:
        tt = t - 55.22
        strength = max(0.0, 1 - tt / 2.4)
        if strength > 0:
            acc = fr.copy(); n = 5
            for k in range(1, n):
                sc = 1 + 0.035 * k * strength
                M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, sc)
                acc += cv2.warpAffine(fr, M, (W, H), borderMode=cv2.BORDER_REFLECT)
            fr = acc / n

    # subtle hologram tint/contrast
    fr = fr * 1.04 - 4
    ov = np.zeros((H, W, 3), np.float32)  # additive glow overlay (BGR)
    layer = text_layer()
    glowL = text_layer()

    # ---- scene graphics ----
    if img == 1:
        a = fade(t, 1.0, 6.7, 0.4, 0.3)
        if a > 0:
            px, py = to_screen(1, cam, 300, 760)  # pin on the tower area
            A = int(255 * a)
            draw_text(layer, (W / 2, 300), "AV. WINSTON CHURCHILL · SANTO DOMINGO", SMALLF, (255, 255, 255, A), "mm", spacing=4)
            d = ImageDraw.Draw(layer)
            d.line([(W / 2 - 300 * a, 340), (W / 2 + 300 * a, 340)], fill=(120, 190, 255, A), width=2)
    if img == 2:
        # floor counter 1 -> 28
        a = fade(t, 9.8, 14.9, 0.3, 0.3)
        if a > 0:
            n = int(round(counter(t, 9.9, 11.68, 1, 28)))
            sc = pop(t, 11.68)
            big_number(layer, t, 600, f"{n}", "NIVELES" if t >= 11.0 else "PISO", a, scale=sc, cx=800)
        # helipad flash at "helipuerto"
        x = t - 14.1
        if 0 <= x < 1.0:
            hx, hy = to_screen(2, cam, 305, 385)
            k = (1 - x) ** 1.5
            rr = int(60 + 380 * x)
            cv2.circle(ov, (int(hx), int(hy)), rr, (255 * k, 200 * k, 120 * k), 6, cv2.LINE_AA)
            g = np.exp(-(((xx - hx) ** 2 + (yy - hy) ** 2) / (2 * (90 + 200 * x) ** 2)))[..., None]
            ov += g * np.array([255, 210, 160], np.float32) * k * 0.55
    if img == 3:
        hx, hy = to_screen(3, cam, 472, 560)
        s_ = cam[0]
        for k in range(3):
            ph = ((t * 0.9 + k / 3) % 1.0)
            rx = int((150 + 140 * ph) * s_); ry = int((60 + 56 * ph) * s_)
            al = (1 - ph) * 0.9
            cv2.ellipse(ov, (int(hx), int(hy)), (rx, ry), 0, 0, 360, (120 * al, 255 * al, 140 * al), 3, cv2.LINE_AA)
        # helicopter hologram descending
        x = (t - 15.6) / 5.6
        if x > -0.1:
            k = eout(min(1, max(0, x)))
            a = min(1, (t - 15.5) / 0.6)
            heli_y = lerp(260, hy - 30 * s_, k)
            sc = lerp(1.25, 0.55 * s_ / 1.3, k)
            draw_heli(ov, hx, heli_y, sc, t, a)
            # down-light beam
            cv2.line(ov, (int(hx), int(heli_y)), (int(hx), int(hy)), (255 * 0.25 * a, 220 * 0.25 * a, 120 * 0.25 * a), 2, cv2.LINE_AA)
    if img == 4:
        # dark band to help text
        band = np.clip(1 - np.abs(yy[:, :1] - 640) / 420, 0, 1)[..., None] * 0.55
        fr = fr * (1 - band)
        a1 = fade(t, 24.36, 25.7, 0.25, 0.3)
        if a1 > 0:
            draw_text(layer, (W / 2, 640), "ACERO + CRISTAL", F("Inter-ExtraLight.otf", 104), (255, 255, 255, int(255 * a1)), "mm", spacing=6)
        a2 = fade(t, 25.78, 30.7, 0.25, 0.3)
        if a2 > 0:
            draw_text(layer, (W / 2, 720), "5 NIVELES BAJO TIERRA", F("Inter-Light.otf", 68), (255, 255, 255, int(255 * a2)), "mm", spacing=3)
            ImageDraw.Draw(layer).polygon([(W/2-18,800),(W/2+18,800),(W/2,830)], fill=(255, 90, 90, int(255 * a2)))
        a3 = fade(t, 27.78, 30.7, 0.25, 0.3)
        if a3 > 0:
            draw_text(layer, (W / 2, 560), "5 NIVELES ARRIBA", F("Inter-Light.otf", 68), (255, 255, 255, int(255 * a3)), "mm", spacing=3)
            ImageDraw.Draw(layer).polygon([(W/2-18,500),(W/2+18,500),(W/2,470)], fill=(120, 200, 255, int(255 * a3)))
        a4 = fade(t, 30.84, 33.1, 0.2, 0.25)
        if a4 > 0:
            n = counter(t, 30.84, 32.16, 0, 2500)
            n = int(round(n / 10) * 10)
            big_number(layer, t, 700, f"≈ {fmt(n)}", "PARQUEOS", a4, scale=0.82 * pop(t, 32.16))
    if img == 5:
        top = np.clip(1 - yy[:, :1] / 700, 0, 1)[..., None] * 0.35
        fr = fr * (1 - top)
        a = fade(t, 34.5, 43.0, 0.25, 0.3)
        if a > 0:
            n = int(round(counter(t, 34.6, 36.1, 0, 131000) / 100) * 100)
            big_number(layer, t, 420, f"≈ {fmt(n)} m²", "SUPERFICIE TOTAL", a, scale=0.62 * pop(t, 36.1))
        tags = [("Oficinas", 37.54, (560, 760), -1), ("Suites", 38.46, (220, 640), -1), ("Comercio", 39.6, (760, 1250), 1), ("Convenciones", 41.3, (420, 1180), -1)]
        tag_y = [700, 820, 940, 1060]
        for (name, at, pt, side), ty in zip(tags, tag_y):
            ta = fade(t, at, 43.0, 0.3, 0.3)
            if ta <= 0: continue
            px, py = to_screen(5, cam, *pt)
            A = int(255 * ta)
            tx = 120 if side < 0 else W - 120
            d = ImageDraw.Draw(layer)
            draw_text(layer, (tx, ty), name.upper(), TAGF, (255, 255, 255, A), "lm" if side < 0 else "rm", spacing=4)
            tw = d.textlength(name.upper(), font=TAGF) + 4 * len(name)
            ex = tx + tw + 20 if side < 0 else tx - tw - 20
            k = eout((t - at) / 0.5)
            lx = lerp(ex, px, k); ly = lerp(ty, py, k)
            holo_line(ov, (ex, ty), (lx, ly), (255 * 0.9 * ta, 190 * 0.9 * ta, 90 * 0.9 * ta), 2)
            cv2.circle(ov, (int(lx), int(ly)), 7, (60 * ta, 60 * ta, 255 * ta), -1, cv2.LINE_AA)
    if img == 6:
        sx, sy = to_screen(6, cam, 769, 1370)
        targets = [(449, 327), (864, 327), (1235, 422), (548, 626), (854, 596), (1155, 822), (330, 700), (1000, 450), (700, 260), (1300, 600)]
        for i, (gx, gy) in enumerate(targets):
            st = 44.0 + i * 0.35
            k = eout((t - st) / 1.1)
            if k <= 0: continue
            ex, ey = to_screen(6, cam, gx, gy)
            pts = []
            for j in range(41):
                q = j / 40 * k
                mx = lerp(sx, ex, q); my = lerp(sy, ey, q) - math.sin(math.pi * q) * 140
                pts.append((int(mx), int(my)))
            col = (255, 160, 80) if i % 2 == 0 else (110, 90, 255)
            cv2.polylines(ov, [np.array(pts, np.int32)], False, col, 3, cv2.LINE_AA)
            hx_, hy_ = pts[-1]
            pul = 0.6 + 0.4 * math.sin(t * 6 + i)
            cv2.circle(ov, (hx_, hy_), int(9 * pul) + 3, (255, 255, 255), -1, cv2.LINE_AA)
        # pulse at Santo Domingo
        ph = (t * 1.2) % 1.0
        cv2.circle(ov, (int(sx), int(sy)), int(20 + 120 * ph), (80 * (1 - ph), 80 * (1 - ph), 255 * (1 - ph)), 3, cv2.LINE_AA)
        a = fade(t, 44.2, 50.0, 0.4, 0.3)
        if a > 0:
            draw_text(layer, (W / 2, 1230), "SANTO DOMINGO · REPÚBLICA DOMINICANA", SMALLF, (255, 255, 255, int(255 * a)), "mm", spacing=3)
        band = (np.clip(1 - np.abs(yy[:, :1] - 1050) / 200, 0, 1) * np.clip(1 - xx[:1, :] / 700, 0, 1))[..., None] * 0.6
        a1 = fade(t, 50.18, 53.4, 0.2, 0.3)
        a2 = fade(t, 53.5, 55.15, 0.2, 0.2)
        if a1 > 0 or a2 > 0:
            fr = fr * (1 - band * max(a1, a2))
        if a1 > 0:
            big_number(layer, t, 1090, "+90", "PAÍSES", a1, scale=0.8 * pop(t, 50.3), cx=275)
        if a2 > 0:
            n = int(round(counter(t, 53.5, 54.6, 0, 17000) / 100) * 100)
            big_number(layer, t, 1090, f"+{fmt(n)}", "EMPLEOS", a2, scale=0.56 * pop(t, 54.6), cx=255)
    if img == 7:
        aq = fade(t, 58.2, 70, 0.3, 0.3)
        if aq > 0:
            band = np.clip(1 - np.abs(yy[:, :1] - 860) / 380, 0, 1)[..., None] * 0.55 * aq
            fr = fr * (1 - band)
            QF = F("Inter-SemiBold.otf", 92)
            k = eout((t - 58.2) / 0.45)
            dy = (1 - k) * 30
            A = int(255 * aq)
            draw_text(layer, (W / 2, 800 + dy), "¿Te subirías a ese", QF, (255, 255, 255, A), "ms")
            draw_text(layer, (W / 2, 910 + dy), "helicóptero?", QF, (255, 255, 255, A), "ms")
        al = fade(t, 60.4, 70, 0.3, 0.3)
        if al > 0:
            draw_text(layer, (W / 2, 1040), "Te leo", F("Inter-Light.otf", 64), (255, 255, 255, int(255 * al)), "ms", spacing=4)
            d = ImageDraw.Draw(layer)
            d.line([(W / 2 - 90 * al, 1075), (W / 2 + 90 * al, 1075)], fill=(255, 80, 80, int(255 * al)), width=3)

    # ---- global look ----
    if ov.any():
        fr = fr + ov + cv2.GaussianBlur(ov, (0, 0), 9) * 1.2
    fr = fr * GRAD
    fr = composite(fr, layer, glow_strength=0.9, shadow=0.6)
    if t < 58.1:
        sl = text_layer()
        if draw_subs(sl, t):
            fr = composite(fr, sl, glow_strength=0.0, shadow=1.0)
    # hologram scan bar
    sb = ((t * 0.35) % 1.4) * H - 100
    g = np.exp(-((yy[:, :1] - sb) / 30) ** 2)[..., None] * 18
    fr = fr + g * np.array([255, 180, 80], np.float32) / 255
    fr = fr * VIG * SCAN
    gr = cv2.resize(GRAIN[fi % 6], (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    fr = fr + gr
    # flash
    fa = flash_amount(t)
    if fa > 0:
        fr = fr * (1 - 0.6 * fa) + np.array([255, 235, 215], np.float32) * 0.6 * fa
    # intro fade-in and final fade to black
    if t < 0.4: fr *= t / 0.4
    if t > TOTAL - 1.0: fr *= max(0, (TOTAL - t) / 1.0)
    out = np.clip(fr, 0, 255).astype(np.uint8)
    if ONLY:
        cv2.imwrite(f"{OUT}_{t:05.2f}.png", out)
    else:
        ffmpeg.stdin.write(out.tobytes())
        if fi % 150 == 0: print(f"{t:.1f}s", flush=True)
if ffmpeg:
    ffmpeg.stdin.close(); ffmpeg.wait()
