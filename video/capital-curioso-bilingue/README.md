# Capital Curioso: "Hablar español te puede subir el sueldo"

Generadores del video vertical (motion graphics 100 % por código).

- `words.json`: transcripción con tiempos por palabra (faster-whisper).
- `audio.py <dir>`: sintetiza música de fondo y efectos (whoosh, tick, pop, caja registradora, destello).
- `render.py <dir> sfx|stills|video`: dibuja los fotogramas con pycairo (1080x1920, 30 fps) y escribe BGRA crudo a stdout.
- `mix.py`: mezcla narración + música (~17 %) + efectos en `mix.wav` (se ejecuta dentro de `<dir>`).

El MP4 final (`capital_curioso_bilingue.mp4`, ~238 MB) no se versiona por superar el límite de GitHub.
