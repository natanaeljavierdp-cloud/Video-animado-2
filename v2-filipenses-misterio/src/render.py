import numpy as np, json, math, sys, subprocess, os, time
from PIL import Image, ImageDraw, ImageFilter
from common import *
import engine
from engine import Frame, finish
import scenes as S

TOTAL = 61.3
NF = int(round(TOTAL * FPS))

# ---------------- timeline ----------------
SEG = [  # (start, end, fn)
    (0.0, 8.05, 's1'), (8.05, 12.68, 's2'), (12.68, 17.75, 's3'), (17.75, 23.25, 's4'),
    (23.25, 31.3, 's5'), (31.3, 37.75, 's6'), (37.75, 44.45, 's7'), (44.45, 51.25, 's8'), (51.25, 99, 's9')]
SWEEPS = [(12.48, 12.88, 's2', 's3'), (23.08, 23.42, 's4', 's5'), (31.12, 31.48, 's5', 's6'), (37.58, 37.92, 's6', 's7'), (51.08, 51.42, 's8', 's9')]
FLAMES = [(7.8, 8.05, 8.4), (17.5, 17.75, 18.1), (44.2, 44.45, 44.8)]   # push start, switch, bloom end


def scene_at(t):
    for a, b, n in SEG:
        if a <= t < b:
            return n
    return 's9'


def render_scene(name, t):
    fr = Frame()
    tt = t
    if name == 's1':
        tc = t if t < 7.2 else (7.2 if t < 7.8 else 7.2 + (t - 7.8))
        Lm = S.scene1(tc, fr, tt)
    elif name == 's2':
        Lm = S.scene2(t, fr, tt)
    elif name == 's3':
        Lm = S.scene3(min(t, 17.75), fr, tt)
    elif name == 's4':
        Lm = S.scene4(t, fr, tt)
    elif name == 's5':
        Lm = S.scene5(t, fr, tt)
    elif name == 's6':
        Lm = S.scene6(t, fr, tt)
    elif name == 's7':
        tc = t if t < 42.0 else (42.0 if t < 42.6 else 42.0 + (t - 42.6) * 1.0)
        Lm = S.scene7(t if t < 42.0 or t >= 42.6 else t, fr, tt)
    elif name == 's8':
        Lm = S.scene8(t, fr, tt)
    else:
        Lm = S.scene9(t, fr, tt)
    return fr, Lm


def frame_at(idx):
    t = idx / FPS
    flash = 0.0
    desat = 0.0
    expo = 1.0
    zoom_punch = 1.0
    # freezes
    if 7.2 <= t < 7.8:
        f = (t - 7.2)
        flash = 0.35 * math.exp(-f / 0.07)
        desat = 0.45
        zoom_punch = 1.0 + 0.035 * (1 - math.exp(-f / 0.05))
    if 42.0 <= t < 42.6:
        f = t - 42.0
        flash = 0.25 * math.exp(-f / 0.07)
        desat = 0.4
        zoom_punch = 1.0 + 0.03 * (1 - math.exp(-f / 0.05))
    if 43.65 <= t < 44.1:
        flash += 0.18 * math.exp(-(t - 43.65) / 0.1)
    # sweeps
    sw = None
    for a, b, s1, s2 in SWEEPS:
        if a <= t < b:
            sw = (a, b, s1, s2)
    if sw:
        a, b, s1, s2 = sw
        p = (t - a) / (b - a)
        frA, LA = render_scene(s1, t)
        frB, LB = render_scene(s2, t)
        imA = finish(frA, LA, idx)
        imB = finish(frB, LB, idx)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        u = (xx / W) * 0.55 + (yy / H) * 0.45
        c = -0.25 + 1.5 * p
        dark = np.exp(-((u - c) / 0.16) ** 2)
        sel = (u < c)[..., None]
        img = np.where(sel, imB, imA) * (1 - 0.97 * dark[..., None])
    else:
        name = scene_at(t)
        fr, Lm = render_scene(name, t)
        # flame transitions (bloom)
        for (a, sw_t, b) in FLAMES:
            if a <= t < b:
                if t < sw_t:
                    q = (t - a) / (sw_t - a)
                    bl = q ** 2
                else:
                    q = (t - sw_t) / (b - sw_t)
                    bl = (1 - q) ** 1.6
                engine.add_glow(fr, W / 2, H / 2, 900, np.array([1.0, 0.72, 0.38]) * 3.0 * bl)
                expo *= 1 + 1.5 * bl
        if t > 60.9:
            expo *= max(0.0, 1 - (t - 60.9) / 0.4)
        img = finish(fr, Lm, idx, exposure=expo, desat=desat, flash=flash)
    if zoom_punch != 1.0:
        im = Image.fromarray((img * 255).astype(np.uint8))
        w2, h2 = int(W * zoom_punch), int(H * zoom_punch)
        im = im.resize((w2, h2), Image.BICUBIC).crop(((w2 - W) // 2, (h2 - H) // 2, (w2 - W) // 2 + W, (h2 - H) // 2 + H))
        img = np.asarray(im, np.float32) / 255
    out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    import subs
    subs.draw(out, t)
    return out


def worker(idx):
    im = frame_at(idx)
    return idx, im.tobytes()


if __name__ == '__main__':
    import multiprocessing as mp
    a = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    b = int(sys.argv[2]) if len(sys.argv) > 2 else NF
    outp = sys.argv[3] if len(sys.argv) > 3 else f'{ROOT}/out/video.mp4'
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-pix_fmt', 'yuv420p', outp], stdin=subprocess.PIPE)
    t0 = time.time()
    with mp.Pool(4) as pool:
        for k, (idx, data) in enumerate(pool.imap(worker, range(a, b), chunksize=2)):
            ff.stdin.write(data)
            if k % 48 == 0:
                print(f'frame {idx} t={idx / FPS:.2f} elapsed {time.time() - t0:.0f}s', flush=True)
    ff.stdin.close(); ff.wait()
    print('done', time.time() - t0)
