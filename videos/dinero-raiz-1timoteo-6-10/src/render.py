import sys, os, json, math, subprocess, time
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from common import *
from engine import Frame, FX, Cam
import scenes as S

NARR = 65.5
NFR = int(round(NARR * FPS))  # 1572

SC = {
    "s1": S.s1, "s2a": lambda fr, t: S.s2(fr, t, 0), "s2b": lambda fr, t: S.s2(fr, t, 1),
    "s2c": lambda fr, t: S.s2(fr, t, 2), "s3": S.s3, "s4": S.s4, "s5": S.s5, "s6": S.s6, "s7": S.s7,
    "s8a": S.s8a, "s8b": S.s8b, "s9": S.s9, "s10": S.s10, "s11": S.s11,
}
TL = [("s1", 0.0, 4.65), ("s2a", 4.3, 7.6), ("s2b", 7.35, 8.55), ("s2c", 8.3, 9.95), ("s3", 9.25, 14.95),
      ("s4", 14.35, 19.8), ("s5", 19.5, 25.1), ("s6", 24.75, 29.95), ("s7", 29.55, 34.85), ("s8a", 34.25, 38.85),
      ("s8b", 38.5, 42.05), ("s9", 41.5, 52.35), ("s10", 51.95, 56.85), ("s11", 56.25, NARR + 0.1)]
TR = {("s1", "s2a"): "dark", ("s2a", "s2b"): "dark", ("s2b", "s2c"): "dark", ("s2c", "s3"): "page",
      ("s3", "s4"): "flame", ("s4", "s5"): "dark", ("s5", "s6"): "dark", ("s6", "s7"): "fade",
      ("s7", "s8a"): "page", ("s8a", "s8b"): "dark", ("s8b", "s9"): "flame", ("s9", "s10"): "dark",
      ("s10", "s11"): "page"}

_fx = None


def fx():
    global _fx
    if _fx is None:
        _fx = FX()
    return _fx


def render_scene(name, t, fidx):
    fr = Frame()
    SC[name](fr, t)
    im = fx().post(fr, t, fidx)
    return np.asarray(im, np.float32) / 255.0


def hshift(a, dx):
    dx = int(dx)
    if dx == 0:
        return a
    out = np.zeros_like(a)
    if dx > 0:
        out[:, dx:] = a[:, :-dx]
    else:
        out[:, :dx] = a[:, -dx:]
    return out


def mblur(a, amt):
    """horizontal motion blur via down/up resize"""
    if amt < 2:
        return a
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    f = max(2, int(amt))
    im = im.resize((max(8, W // f), H), Image.BILINEAR).resize((W, H), Image.BILINEAR)
    return np.asarray(im, np.float32) / 255


_paper_back = None


def paper_back():
    global _paper_back
    if _paper_back is None:
        rgb, a, _ = parchment(W, H, 77, tone="bible", margin=1, rough=0.02, creases=0)
        _paper_back = rgb * 0.8
    return _paper_back


def transition(kind, A, B, p):
    xx = np.arange(W, dtype=np.float32)[None, :, None]
    if kind == "fade":
        k = sm(p)
        return A * (1 - k) + B * k
    if kind == "dark":
        e = ease(p)
        Ap = mblur(hshift(A, -e * 320), 30 * math.sin(math.pi * p))
        Bp = mblur(hshift(B, (1 - e) * 320), 30 * math.sin(math.pi * p))
        edge = W * 1.25 - e * W * 1.5
        m = smooth(edge - 160, edge + 160, xx)
        out = Ap * m + Bp * (1 - m)
        band = 1 - 0.97 * np.exp(-((xx - edge) / 260) ** 2)
        out = out * band * (1 - 0.45 * math.sin(math.pi * p))
        return out
    if kind == "page":
        th = ease(p) * math.pi
        c = math.cos(th)
        out = B.copy()
        pw = int(abs(c) * W)
        if pw > 2:
            if c > 0:
                src = A
                shade = 0.65 + 0.35 * c
            else:
                src = paper_back()
                shade = 0.55 + 0.4 * (-c)
            im = Image.fromarray((np.clip(src, 0, 1) * 255).astype(np.uint8)).resize((pw, H), Image.BILINEAR)
            sq = np.asarray(im, np.float32) / 255 * shade
            # curl highlight near the free edge
            gx = np.linspace(0, 1, pw, dtype=np.float32)[None, :, None]
            sq = sq * (1 - 0.25 * smooth(0.75, 1.0, gx)) + 0.12 * np.exp(-((gx - 0.97) / 0.02) ** 2)
            out[:, :pw] = sq
            # shadow cast on B
            sh = 1 - 0.7 * np.exp(-np.clip(xx - pw, 0, None) / 90.0) * (xx >= pw)
            out = out * np.where(xx >= pw, sh, 1)
        return out
    if kind == "flame":
        z = 1 + 1.8 * ease(min(1, p / 0.6))
        im = Image.fromarray((np.clip(A, 0, 1) * 255).astype(np.uint8))
        cw, ch = W / z, H / z
        Az = np.asarray(im.crop((int((W - cw) / 2), int((H - ch) / 2 + 80 * (z - 1) / z), int((W + cw) / 2), int((H + ch) / 2 + 80 * (z - 1) / z))).resize((W, H), Image.BILINEAR), np.float32) / 255
        k = smooth(0.4, 0.8, p)
        out = Az * (1 - k) + B * k
        # pass-through flame: giant flame glow
        fl, anc = flame_img(p * 3.0, 1, 4.0)
        fa = np.asarray(fl.resize((int(fl.width * 2.2), int(fl.height * 2.2)), Image.BILINEAR), np.float32) / 255
        fh, fw = fa.shape[:2]
        sc = 0.4 + 2.5 * p
        fim = Image.fromarray((fa * 255).astype(np.uint8), "RGBA").resize((int(fw * sc), int(fh * sc)), Image.BILINEAR)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        lay.paste(fim, (int(W / 2 - fim.width / 2), int(H / 2 - fim.height * 0.6)))
        la = np.asarray(lay.filter(ImageFilter.GaussianBlur(6 + 20 * p)), np.float32) / 255
        inten = math.sin(math.pi * p) * 0.85
        out = out + la[..., :3] * la[..., 3:4] * inten
        yy = np.arange(H, dtype=np.float32)[:, None, None]
        r = np.sqrt((xx - W / 2) ** 2 + (yy - H / 2) ** 2) / H
        out = out + (math.sin(math.pi * p) ** 2) * 0.4 * np.exp(-r * 3) * np.array([1.0, 0.75, 0.45], np.float32)
        return out
    return B


# ------------------------------------------------------------------ SUBTITLES
SUBS = json.load(open(f"{ROOT}/subs.json"))
GOLD_IDX = set()


def _mark_gold():
    ws = [w["w"].lower().strip("¿?.,…") for w in SUBS]
    for i in range(len(ws) - 2):
        if ws[i] == "amor" and ws[i + 1] == "al" and ws[i + 2].startswith("dinero"):
            GOLD_IDX.update({i, i + 1, i + 2})
    for i, w in enumerate(ws):
        if w.startswith("corazón"):
            GOLD_IDX.add(i)
        if w == "quién" and ws[i + 1] == "manda":
            GOLD_IDX.update({i, i + 1})


_mark_gold()


def disp_word(i):
    w = SUBS[i]["w"]
    if i in GOLD_IDX and SUBS[i]["w"].lower().strip(".,").startswith(("amor", "al", "dinero")):
        return w.upper()
    return w


SUB_F = None


def chunks():
    out = []
    cur = []
    ln = 0
    for i, w in enumerate(SUBS):
        txt = disp_word(i)
        if cur and (ln + len(txt) + 1 > 26) and not (i in GOLD_IDX and cur[-1] in GOLD_IDX):
            out.append(cur)
            cur, ln = [], 0
        cur.append(i)
        ln += len(txt) + 1
        if txt[-1] in ".?…" or (txt[-1] == "," and ln > 14):
            out.append(cur)
            cur, ln = [], 0
    if cur:
        out.append(cur)
    return out


CH = chunks()
FS = 70
MAXW = 940


def layout_chunk(ch):
    f = font("black", FS)
    d = ImageDraw.Draw(Image.new("L", (10, 10)))
    sp = d.textlength(" ", font=f)
    lines = [[]]
    wsum = 0
    for i in ch:
        tw = d.textlength(disp_word(i), font=f)
        if lines[-1] and wsum + sp + tw > MAXW:
            lines.append([])
            wsum = 0
        lines[-1].append((i, tw))
        wsum += (sp if wsum else 0) + tw
    pos = []
    y = 250
    for ln in lines:
        tot = sum(tw for _, tw in ln) + sp * (len(ln) - 1)
        x = (W - tot) / 2
        for i, tw in ln:
            pos.append((i, x, y, tw))
            x += tw + sp
        y += FS * 1.22
    return pos


LAY = [layout_chunk(c) for c in CH]


def sub_overlay(t):
    # find active chunk
    act = None
    for k, ch in enumerate(CH):
        st = SUBS[ch[0]]["s"] - 0.08
        nxt = SUBS[CH[k + 1][0]]["s"] - 0.08 if k + 1 < len(CH) else NARR
        en = min(nxt, SUBS[ch[-1]]["e"] + 0.9)
        if st <= t < en:
            act = k
            fade_out = 1 - seg(t, en - 0.12, en) if en < nxt - 0.05 else 1
            break
    if act is None:
        return None
    img = Image.new("RGBA", (W, 560), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, 560), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ds = ImageDraw.Draw(sh)
    f = font("black", FS)
    any_ = False
    for (i, x, y, tw) in LAY[act]:
        ws = SUBS[i]["s"] - 0.05
        if t < ws:
            continue
        a = seg(t, ws, ws + 0.1) * fade_out
        pop = 1 - seg(t, ws, ws + 0.16)
        gold = i in GOLD_IDX
        col = (214, 168, 80) if gold else CREAM
        al = int(255 * a)
        yy = y - 10 * pop
        ds.text((x + 4, yy + 7), disp_word(i), font=f, fill=(0, 0, 0, int(150 * a)), stroke_width=11, stroke_fill=(0, 0, 0, int(150 * a)))
        d.text((x, yy), disp_word(i), font=f, fill=col + (al,), stroke_width=10, stroke_fill=NAVY + (al,))
        any_ = True
    if not any_:
        return None
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    sh.alpha_composite(img)
    full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    full.paste(sh, (0, 0))
    return full


# ------------------------------------------------------------------ FRAME

def frame(fidx):
    t = fidx / FPS
    act = [(n, a, b) for (n, a, b) in TL if a <= t < b]
    if len(act) == 1:
        img = render_scene(act[0][0], t, fidx)
    else:
        (na, a0, a1), (nb, b0, b1) = act[0], act[1]
        A = render_scene(na, t, fidx)
        B = render_scene(nb, t, fidx)
        p = (t - b0) / (a1 - b0)
        img = transition(TR.get((na, nb), "fade"), A, B, p)
    # fade from black at very start
    if t < 0.25:
        img = img * sm(t / 0.25)
    out = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
    so = sub_overlay(t)
    if so is not None:
        out.paste(so, (0, 0), so)
    return out


def frame_bytes(fidx):
    return frame(fidx).tobytes()


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "test":
        os.makedirs(f"{ROOT}/test/frames", exist_ok=True)
        for tt in sys.argv[2:]:
            t0 = time.time()
            fi = int(round(float(tt) * FPS))
            frame(fi).save(f"{ROOT}/test/frames/f_{float(tt):06.2f}.png")
            print(tt, "%.2fs" % (time.time() - t0), flush=True)
    elif mode == "prebuild":
        # render one frame of each scene so disk caches exist
        for (n, a, b) in TL:
            t0 = time.time()
            render_scene(n, (a + b) / 2, 0)
            print(n, "%.1fs" % (time.time() - t0), flush=True)
    elif mode == "full":
        from multiprocessing import Pool
        out = sys.argv[2]
        nproc = int(sys.argv[3]) if len(sys.argv) > 3 else 4
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
               "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high", "-pix_fmt", "yuv420p",
               "-tune", "film", "-movflags", "+faststart", out]
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        t0 = time.time()
        with Pool(nproc) as pool:
            for k, b in enumerate(pool.imap(frame_bytes, range(NFR), chunksize=2)):
                ff.stdin.write(b)
                if k % 48 == 0:
                    print(f"frame {k}/{NFR} {time.time() - t0:.0f}s", flush=True)
        # append cierre frames (unchanged content, 24 fps)
        dec = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{ROOT}/cierre.mp4", "-vf", "fps=24", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True).stdout
        fsz = W * H * 3
        n = len(dec) // fsz
        ff.stdin.write(dec[:n * fsz])
        print("cierre frames", n)
        ff.stdin.close()
        ff.wait()
        print("done", time.time() - t0)
