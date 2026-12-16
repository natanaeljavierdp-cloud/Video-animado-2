# Capital Curioso – Crecimiento 2027 (fuente del video)

- `build_map.py`: genera el mapa satelital oscuro procedural (Natural Earth) y las máscaras de países.
- `wh.py` / `wh2.py`: transcripción con faster-whisper (marcas de tiempo por palabra).
- `words_final.json`: tiempos de cada palabra, alineados con el guion.
- `render.py`: motor de motion graphics 2D (Python + PIL + ffmpeg). Uso: `python3 render.py chunk <ini> <fin> salida.mp4`.

El MP4 final (`entregas/capital_curioso_crecimiento_2027.mp4`, ~102 MB) no se versiona porque excede el límite de GitHub.
