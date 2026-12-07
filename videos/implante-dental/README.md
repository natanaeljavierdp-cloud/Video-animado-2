# Video "Rayos X Naranja" — Implante dental (PRUEBA)

**Archivo final:** `implante_dental_rayosx.mp4`: 1080x1920, 39 s, H.264 High CRF 18, audio AAC 320 kbps.

- `img/`: las 4 imágenes por escena.
- `audio/voz.mp3`: voz de ElevenLabs (eleven_v4, voz "Sam Adam", 1 toma) y `palabras.json` con el tiempo de cada palabra.
- `audio/musica.mp3`: música de ElevenLabs (eleven_music_v2_5).
- `sfx.py`: efectos sintetizados (zumbido de escáner, whoosh, clic metálico, beeps).
- `render.py`: cámara Ken Burns, interfaz de tomografía, títulos, etiquetas, paneles, subtítulos y destellos.

Para volver a generarlo:
```
python3 render.py && python3 sfx.py 39
# luego la mezcla de ffmpeg: voz 100 %, música 50 %, efectos 30 %, todo normalizado a -14 LUFS
```
