# Capital Curioso — "¿Argentina es la selección más odiada?"

Video vertical 1080x1920 a 30 fps, 100 % 2D con Python + ffmpeg.

- `build_map.py`: mapa satelital oscuro (equirectangular) y máscaras de países.
- `timeline.py`: tiempos de escenas y efectos, tomados de la transcripción de Whisper (faster-whisper, local).
- `render.py`: motion graphics por fotograma (numpy/OpenCV/PIL) enviado a ffmpeg.
- `audio.py`: música de suspenso y efectos sintetizados, voz normalizada a -14 LUFS, música a -23 LUFS, efectos a -26 LUFS, ducking con sidechain.

El video final no se sube al repositorio por tamaño.
