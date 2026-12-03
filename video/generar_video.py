"""
Video de prueba con movimiento leve para "Si el Mundo Fuera".
Solo efectos por código (Pillow + numpy) y ffmpeg. Sin IA de video.

Uso:  python3 generar_video.py [imagen] [salida.mp4]
"""
import os
import sys
import subprocess
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
SRC = ARGS[0] if len(ARGS) > 0 else os.path.join(HERE, "ciudad_futurista.webp")
OUT = ARGS[1] if len(ARGS) > 1 else os.path.join(HERE, "prueba_movimiento_si_el_mundo_fuera.mp4")

W, H = 1080, 1920
FPS = 24
DUR = 8
N = FPS * DUR

# ---------------------------------------------------------------- fuente
img = Image.open(SRC).convert("RGB")
# Si la imagen es pequeña, se sube con Lanczos para que el recorte no pixele.
if img.height < int(H * 1.15):
    f = H * 1.15 / img.height
    img = img.resize((round(img.width * f), round(img.height * f)), Image.LANCZOS)
SW, SH = img.size
S = SW / 2048.0  # coordenadas de referencia medidas sobre la imagen de 2048 px

SUN = (1897 * S, 578 * S)            # posición del sol en la imagen
START_CX, END_CX = 1250 * S, 1480 * S  # paneo suave hacia la derecha
START_CY, END_CY = SH / 2, 1000 * S


def ease(t):  # suave al empezar y terminar
    return t * t * (3 - 2 * t)


def camera(i):
    """Caja de recorte (x0, y0, x1, y1) en la imagen fuente para el cuadro i."""
    t = i / (N - 1)
    e = ease(t)
    zoom = 1.0 + 0.10 * e
    bh = SH / zoom
    bw = bh * W / H
    cx = START_CX + (END_CX - START_CX) * e
    cy = START_CY + (END_CY - START_CY) * e
    x0 = min(max(cx - bw / 2, 0), SW - bw)
    y0 = min(max(cy - bh / 2, 0), SH - bh)
    return x0, y0, x0 + bw, y0 + bh


def to_screen(px, py, box):
    x0, y0, x1, y1 = box
    k = W / (x1 - x0)
    return (px - x0) * k, (py - y0) * k, k


# ---------------------------------------------------------------- recursos precalculados
rng = np.random.default_rng(7)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

# viñeteado suave
nx, ny = (XX - W / 2) / (W / 2), (YY - H / 2) / (H / 2)
r2 = nx ** 2 * 0.9 + ny ** 2 * 0.75
VIGNETTE = (1.0 - 0.38 * np.clip(r2, 0, 1.6) ** 1.6 / 1.6 ** 1.6)[..., None].astype(np.float32)

# neblina: ruido suave de baja frecuencia, más ancho que el cuadro para desplazarlo
FOG_W = W + 400
noise = Image.fromarray((rng.random((60, FOG_W // 20)) * 255).astype(np.uint8))
noise = noise.resize((FOG_W, 600), Image.BICUBIC).filter(ImageFilter.GaussianBlur(40))
FOG_TEX = np.asarray(noise, np.float32) / 255.0
FOG_TEX = (FOG_TEX - FOG_TEX.min()) / (FOG_TEX.max() - FOG_TEX.min())
FOG_Y0 = 1180  # la neblina vive en la parte baja de la ciudad
fy = np.linspace(0, 1, 600, dtype=np.float32)
FOG_MASK = (np.clip(np.sin(np.pi * fy), 0, 1) ** 1.5)[:, None]
FOG_COLOR = np.array([255, 236, 210], np.float32)


def gauss_sprite(radius, sigma):
    r = int(radius)
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    return np.exp(-(x * x + y * y) / (2 * sigma * sigma))


def add_sprite(canvas, sprite, cx, cy, color, alpha):
    """Suma aditiva de un sprite (glow) con recorte a los bordes."""
    r = sprite.shape[0] // 2
    ix, iy = int(round(cx)), int(round(cy))
    xa, xb = ix - r, ix + r + 1
    ya, yb = iy - r, iy + r + 1
    if xb <= 0 or yb <= 0 or xa >= W or ya >= H:
        return
    sx0, sy0 = max(0, -xa), max(0, -ya)
    sx1 = sprite.shape[1] - max(0, xb - W)
    sy1 = sprite.shape[0] - max(0, yb - H)
    region = canvas[max(ya, 0):min(yb, H), max(xa, 0):min(xb, W)]
    region += sprite[sy0:sy1, sx0:sx1, None] * (np.asarray(color, np.float32) * alpha)


# partículas doradas/naranjas que suben despacio
NP = 80
P_X = rng.uniform(0, W, NP)
P_Y = rng.uniform(0, H, NP)
P_SPEED = rng.uniform(18, 55, NP)          # px por segundo hacia arriba
P_SWAY = rng.uniform(6, 22, NP)
P_SWAYF = rng.uniform(0.15, 0.45, NP)
P_PHASE = rng.uniform(0, 2 * np.pi, NP)
P_ALPHA = rng.uniform(0.25, 0.65, NP)
P_SIZE = rng.choice([0, 1, 2], NP, p=[0.5, 0.35, 0.15])
P_COLOR = np.where(rng.random(NP)[:, None] < 0.55,
                   np.array([[255, 205, 110]]), np.array([[255, 150, 60]])).astype(np.float32)
P_SPRITES = [gauss_sprite(6, 1.6), gauss_sprite(9, 2.6), gauss_sprite(14, 4.0)]

# luces de la ciudad: puntos brillantes reales de los edificios (zona media-baja)
lum = np.asarray(img.convert("L").resize((SW // 4, SH // 4), Image.BOX), np.float32)
cand = []
ys, xs = np.where(lum > 175)
for x, y in zip(xs * 4, ys * 4):
    if 640 * S < y < 1600 * S and 650 * S < x < 2000 * S and not (y < 900 * S and x > 1600 * S):
        cand.append((x, y))
cand = np.array(cand, np.float32)
NL = min(70, len(cand))
L_POS = cand[rng.choice(len(cand), NL, replace=False)] if NL else np.zeros((0, 2))
L_FREQ = rng.uniform(0.25, 0.9, NL)
L_PHASE = rng.uniform(0, 2 * np.pi, NL)
L_COLOR = np.where(rng.random(NL)[:, None] < 0.6,
                   np.array([[255, 225, 170]]), np.array([[170, 225, 255]])).astype(np.float32)
L_SPRITE = gauss_sprite(10, 2.4)

# sol y destello de lente
SUN_SPRITE = gauss_sprite(380, 150)
SUN_CORE = gauss_sprite(120, 40)
GHOSTS = [  # (posición a lo largo del eje sol->centro, radio, sigma, color, alpha)
    (0.45, 40, 16, (255, 190, 120), 0.10),
    (0.75, 22, 9, (190, 230, 255), 0.12),
    (1.10, 70, 30, (255, 170, 90), 0.06),
    (1.45, 30, 12, (200, 255, 210), 0.08),
    (1.80, 110, 50, (255, 200, 140), 0.045),
]
GHOST_SPRITES = [gauss_sprite(r * 2.5, s) for _, r, s, _, _ in GHOSTS]
# anillo suave para uno de los fantasmas
ry, rx = np.mgrid[-90:91, -90:91].astype(np.float32)
RING = np.exp(-((np.sqrt(rx ** 2 + ry ** 2) - 70) ** 2) / (2 * 6 ** 2))
# estría horizontal (anamórfica) muy sutil
sy_, sx_ = np.mgrid[-14:15, -420:421].astype(np.float32)
STREAK = np.exp(-(sx_ ** 2) / (2 * 200 ** 2) - (sy_ ** 2) / (2 * 3.0 ** 2))


def add_wide(canvas, sprite, cx, cy, color, alpha):
    """Igual que add_sprite pero para sprites no cuadrados."""
    hh, hw = sprite.shape[0] // 2, sprite.shape[1] // 2
    ix, iy = int(round(cx)), int(round(cy))
    xa, xb, ya, yb = ix - hw, ix + hw + 1, iy - hh, iy + hh + 1
    if xb <= 0 or yb <= 0 or xa >= W or ya >= H:
        return
    sx0, sy0 = max(0, -xa), max(0, -ya)
    sx1 = sprite.shape[1] - max(0, xb - W)
    sy1 = sprite.shape[0] - max(0, yb - H)
    canvas[max(ya, 0):min(yb, H), max(xa, 0):min(xb, W)] += \
        sprite[sy0:sy1, sx0:sx1, None] * (np.asarray(color, np.float32) * alpha)


# ---------------------------------------------------------------- render de un cuadro
def render(i):
    t = i / FPS
    box = camera(i)
    frame = np.asarray(img.resize((W, H), Image.LANCZOS, box=box), np.float32)
    glow = np.zeros_like(frame)

    # 2) brillo del sol que pulsa lentamente
    sx, sy, k = to_screen(SUN[0], SUN[1], box)
    pulse = 0.5 + 0.5 * np.sin(2 * np.pi * t / 4.0 - np.pi / 2)  # 2 ciclos en 8 s
    add_sprite(glow, SUN_SPRITE, sx, sy, (255, 190, 110), 0.16 + 0.12 * pulse)
    add_sprite(glow, SUN_CORE, sx, sy, (255, 240, 210), 0.25 + 0.20 * pulse)

    # 6) destello de lente: fantasmas sobre el eje sol -> centro (se mueve con el paneo)
    vx, vy = W / 2 - sx, H / 2 - sy
    for (pos, _, _, col, a), spr in zip(GHOSTS, GHOST_SPRITES):
        add_sprite(glow, spr, sx + vx * pos, sy + vy * pos, col, a * (0.8 + 0.3 * pulse))
    add_sprite(glow, RING, sx + vx * 1.25, sy + vy * 1.25, (255, 210, 160), 0.05 + 0.02 * pulse)
    add_wide(glow, STREAK, sx, sy, (255, 215, 170), 0.12 + 0.08 * pulse)

    # 5) luces de la ciudad que parpadean suavemente
    for (lx, ly), f, ph, col in zip(L_POS, L_FREQ, L_PHASE, L_COLOR):
        px, py, _ = to_screen(lx, ly, box)
        tw = np.clip(np.sin(2 * np.pi * f * t + ph), 0, 1) ** 2
        if tw > 0.01:
            add_sprite(glow, L_SPRITE, px, py, col, 0.55 * tw)

    # 3) partículas flotando hacia arriba
    py_all = (P_Y - P_SPEED * t) % (H + 40) - 20
    px_all = P_X + P_SWAY * np.sin(2 * np.pi * P_SWAYF * t + P_PHASE)
    flick = 0.75 + 0.25 * np.sin(2 * np.pi * 0.6 * t + P_PHASE * 3)
    for j in range(NP):
        add_sprite(glow, P_SPRITES[P_SIZE[j]], px_all[j], py_all[j], P_COLOR[j], P_ALPHA[j] * flick[j])

    # mezcla "screen" de toda la luz (suave, sin quemar)
    g = np.clip(glow, 0, 255)
    frame = 255 - (255 - frame) * (255 - g) / 255

    # 4) neblina que va de lado a lado en la parte baja
    off = int(200 + 180 * np.sin(2 * np.pi * t / 16.0))  # medio vaivén en 8 s
    fog = FOG_TEX[:, off:off + W] * FOG_MASK
    a = (0.04 + 0.14 * fog)[..., None] * FOG_MASK[..., None]
    sl = frame[FOG_Y0:FOG_Y0 + 600]
    frame[FOG_Y0:FOG_Y0 + 600] = sl * (1 - a) + FOG_COLOR * a

    # viñeteado
    frame *= VIGNETTE
    return np.clip(frame + 0.5, 0, 255).astype(np.uint8).tobytes()


# ---------------------------------------------------------------- video
def main():
    if "--preview" in sys.argv:
        for i in (0, N // 2, N - 1):
            Image.frombytes("RGB", (W, H), render(i)).save(os.path.join(HERE, f"preview_{i:03d}.png"))
        return
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-f", "lavfi", "-t", str(DUR), "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high",
        "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "320k", "-shortest",
        "-movflags", "+faststart", OUT,
    ]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(os.cpu_count()) as pool:
        for k, data in enumerate(pool.imap(render, range(N), chunksize=2)):
            ff.stdin.write(data)
            if k % 24 == 0:
                print(f"cuadro {k}/{N}", flush=True)
    ff.stdin.close()
    ff.wait()
    print("listo:", OUT)


if __name__ == "__main__":
    main()
