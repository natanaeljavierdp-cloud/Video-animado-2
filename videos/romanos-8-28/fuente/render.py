import sys, os, subprocess, math, numpy as np
from multiprocessing import Pool
from PIL import Image
from core import *
from scenes import SCENES
from subs import draw_subs, draw_corners

AUDIO_DUR = 77.244082
NF = int(round(AUDIO_DUR * FPS))   # cuadros del cuerpo principal

SPANS = [('s1', 0, 6.15), ('s2', 5.95, 14.6), ('s3', 14.15, 29.55), ('s4a', 29.2, 36.1), ('s4b', 35.75, 41.9),
         ('s5', 41.55, 50.2), ('s6', 49.85, 56.75), ('s7a', 56.45, 61.95), ('s7b', 61.45, 66.55),
         ('s8', 66.25, 72.2), ('s9', 71.75, 99)]
TRANS = {('s2', 's3'): 'page', ('s8', 's9'): 'page'}
FREEZES = [(5.12, 0.30), (43.45, 0.30)]
RAYS = {'s1': 0.32, 's2': 0.38, 's3': 0.25, 's4a': 0.30, 's4b': 0.22, 's5': 0.38, 's6': 0.30, 's7a': 0.34,
        's7b': 0.55, 's8': 0.34, 's9': 0.28}

def te(t):
    for f0, d in FREEZES:
        if f0 <= t < f0 + d: return f0
    return t

def page_turn(a, b, p):
    """a sale, b entra; el borde de página barre de derecha a izquierda"""
    A = np.asarray(a, np.float32); B = np.asarray(b, np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    e = lerp(W + 380, -380, ss(p)) + (yy - H / 2) * 0.22
    d = xx - e
    out = np.where((d > 0)[..., None], B, A)
    # sombra sobre la página nueva
    sh = np.clip(1 - d / 160, 0, 1) * (d > 0) * 0.45
    out = out * (1 - sh[..., None])
    # pliegue (dorso de la hoja)
    fold = (d > -110) & (d <= 0)
    k = np.clip((d + 110) / 110, 0, 1)
    fc = np.array(CREAM, np.float32) * (0.82 + 0.18 * k)[..., None]
    out = np.where(fold[..., None], fc, out)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

def active(t):
    return [(n, s, e) for n, s, e in SPANS if s <= t < e]

def render_frame(i):
    t = i / FPS
    tv = te(t)
    act = active(t)
    if len(act) == 1:
        n = act[0][0]
        img, L = SCENES[n](tv)
        weights = [(n, 1.0)]
    else:
        (na, sa, ea), (nb, sb, eb) = act[0], act[1]
        p = clamp((t - sb) / (ea - sb))
        ia, La = SCENES[na](tv)
        ib, Lb = SCENES[nb](tv)
        if TRANS.get((na, nb)) == 'page':
            img = page_turn(ia, ib, p)
            q = ss(clamp((p - 0.35) / 0.3))
        else:
            q = ss(p)
            img = Image.blend(ia, ib, q)
        L = lerp(La, Lb, q)
        weights = [(na, 1 - q), (nb, q)]
    z, dx, dy = cam(tv, 0)
    rays = sum(RAYS[n] * w for n, w in weights)
    arr = np.asarray(img, np.float32).copy()
    arr = apply_fx(arr, tv, L, rays=rays, dust=1.0, camdx=dx, camdy=dy)
    # luz dorada desde arriba tras el primer freeze
    tl = ramp(t, 5.42, 0.25) * (1 - ramp(t, 6.0, 0.5))
    if tl > 0:
        m = fx()['toplight'] * (0.95 * tl)
        col = np.array((255, 222, 150), np.float32)
        arr[:] = 255 - (255 - arr) * (1 - m * col / 255)
    # oscurecer en los freeze
    for f0, d in FREEZES:
        if f0 <= t < f0 + d + 0.15:
            k = 0.36 * clamp((t - f0) / 0.06) * (1 - clamp((t - f0 - d) / 0.15))
            arr *= (1 - k)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    endf = 1 - ramp(t, 76.95, 0.25)
    draw_corners(img, weights, L, alpha=endf)
    draw_subs(img, t, L, endfade=endf)
    return finish(img, t).tobytes()

def preview(times, out):
    ims = []
    for t in times:
        b = render_frame(int(round(t * FPS)))
        ims.append(Image.frombytes('RGB', (W, H), b).resize((360, 640)))
    cols = 6
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 360, rows * 640))
    for k, im in enumerate(ims):
        sheet.paste(im, ((k % cols) * 360, (k // cols) * 640))
    sheet.save(out)

if __name__ == '__main__':
    if sys.argv[1] == 'preview':
        times = [float(x) for x in sys.argv[3].split(',')]
        preview(times, sys.argv[2])
    elif sys.argv[1] == 'frame':
        t = float(sys.argv[2])
        Image.frombytes('RGB', (W, H), render_frame(int(round(t * FPS)))).save(sys.argv[3])
    elif sys.argv[1] == 'full':
        out = sys.argv[2]
        cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
               '-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-pix_fmt', 'yuv420p', out]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for k, b in enumerate(pool.imap(render_frame, range(NF), chunksize=4)):
                p.stdin.write(b)
                if k % 120 == 0: print('frame', k, '/', NF, flush=True)
        p.stdin.close(); p.wait()
        print('done')
