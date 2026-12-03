# Instrucciones del proyecto

## Videos de "La Ciencia del Remedio"

- **Música de fondo fija:** en TODOS los videos de La Ciencia del Remedio se usa siempre la misma
  música: `video-ciencia-remedio/musica_fondo.mp3` (instrumental, ~50 s, marimba + pizzicato + piano).
  Si el archivo no está en el repo, el usuario lo envía al empezar cada video.
- **Nunca generar música (ni ningún otro audio/imagen/video) con ElevenLabs ni otro servicio de pago**
  para estos videos: no gastar créditos del usuario. Usar solo los archivos que el usuario envía.
- Mezcla: `render.py --musica musica_fondo.mp3 --musica-db -12` (ducking bajo la voz, fundido antes
  del cierre, normalizado a -14 LUFS). Si el video dura más que la música, hacerla en bucle con
  fundido cruzado en vez de generar una nueva.
- Formato fijo: ver `video-ciencia-remedio/render.py` (2D con pycairo + ffmpeg, 1080x1920, 24 fps,
  H.264 High CRF 18, AAC 320 kbps, logo y video de cierre al final).
