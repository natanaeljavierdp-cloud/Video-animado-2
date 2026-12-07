# Logo Dinero Sin Filtro: círculo abierto con $ y puntito verde arriba a la derecha.
import math
from PIL import Image, ImageDraw, ImageFont
S = 1024
def make(color, out):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, S - 1, S - 1], fill=(0x11, 0x11, 0x11, 255))  # fondo negro
    m, w = 120, 56
    # arco abierto: hueco alrededor de -45° (arriba a la derecha)
    d.arc([m, m, S - m, S - m], start=-22, end=292, fill=color, width=w)
    f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 500)
    bb = d.textbbox((0, 0), "$", font=f)
    d.text(((S - (bb[2] - bb[0])) / 2 - bb[0], (S - (bb[3] - bb[1])) / 2 - bb[1]), "$", font=f, fill=color)
    r = (S - 2 * m - w) / 2
    cx = S / 2 + r * math.cos(math.radians(-45)); cy = S / 2 + r * math.sin(math.radians(-45))
    dr = 54
    d.ellipse([cx - dr, cy - dr, cx + dr, cy + dr], fill=(0x1F, 0xA3, 0x5B, 255))
    im.save(out)
make((0xF7, 0xF5, 0xF0, 255), "logo_dinero_sin_filtro.png")
