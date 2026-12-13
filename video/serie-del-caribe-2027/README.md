# Capital Curioso · Serie del Caribe 2027

Video vertical 1080x1920 / 30 fps, 100% motion graphics en 2D (Python + cairo + OpenCV + ffmpeg).

- `trim_voice.py`: acorta pausas de respiración (no las de "...") para que el total quede ≤ 1:10.
- `transcribe.py`: tiempos palabra por palabra con Whisper (faster-whisper large-v3). Resultado: `words.json`.
- `geo.py`: mapa base satelital oscuro a partir de datos vectoriales de Natural Earth + relieve procedural.
- `render.py`: escenas, cámara, subtítulos, banderas vectoriales y post (viñeta, grano, congelados).
- `audio.py`: efectos de sonido sintetizados y mezcla (voz -14 LUFS, música -9 dB con ducking, SFX -12 dB).
- `final.sh`: une segmentos + cierre y exporta H.264 High CRF 18, AAC 320 kbps.

Música: "Hitman" – Kevin MacLeod (incompetech.com), CC BY 4.0.
El MP4 final no se versiona (309 MB).
