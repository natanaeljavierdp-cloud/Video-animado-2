import sys, subprocess, time, os
from multiprocessing import Pool
from scenes import frame, T_END
from overlay import draw_ui
from core import FPS, W, H, ROOT

def job(fi):
    t = fi / FPS
    img = frame(t, fi)
    img = draw_ui(img, t, T_END)
    return img.tobytes()

if __name__ == '__main__':
    a = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    b = int(sys.argv[2]) if len(sys.argv) > 2 else int(round(T_END * FPS))
    out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, 'out', 'main_video.mp4')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-profile:v', 'high', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    t0 = time.time()
    with Pool(4) as p:
        for k, buf in enumerate(p.imap(job, range(a, b), chunksize=2)):
            ff.stdin.write(buf)
            if k % 48 == 0:
                print(f'frame {a + k}/{b}  {time.time() - t0:.0f}s', flush=True)
    ff.stdin.close(); ff.wait()
    print('done', time.time() - t0)
