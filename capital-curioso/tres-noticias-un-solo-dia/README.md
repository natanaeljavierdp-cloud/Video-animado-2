# Capital Curioso — «Tres noticias, un solo día»

Video vertical 1080x1920 (30 fps), 100% motion graphics 2D hechos con Python + ffmpeg (sin Blender)
sobre mapa satelital oscuro (NASA Blue Marble + relieve, fronteras Natural Earth vía `world-atlas`).

- Voz: ElevenLabs «Jaider - Narration Spanish» (`rpqlUOplj0Q0PIilat8h`), modelo eleven_v4, 1 sola toma.
  Toma original de 81,3 s → silencios acortados (`tighten.py`) y tempo ×1,0665 con rubberband
  (tono y formantes preservados) → 69,9 s.
- Subtítulos palabra por palabra: Whisper large-v3 (faster-whisper) alineado al guion exacto (`align.py` → `tokens.json`).
- Música y efectos: sintetizados en `audio.py` (originales, libres de derechos).
- Mezcla (ver `mix_report.json`): voz −14 LUFS / −1 dBTP; música −9 dB respecto a la voz con ducking −3 dB;
  efectos a −12 dB de la voz y picos ≥ 8 dB por debajo de los de la voz.
- Cierre: `capital_curioso_cierre.mp4` de Google Drive, pegado al final sin cambios.
- Exportación: H.264 High, CRF 18, AAC 320 kbps.

Orden: `tighten.py` → rubberband → `asr.py` → `align.py` → `basemap.py` + `geo.py` → `render.py range …` (4 procesos) → `audio.py` → `assemble.sh`.
Los archivos pesados (audio, mapas, segmentos, mp4) no se versionan.

## v2 — corrección de audio (voz sin procesar)
La v1 usaba la voz acelerada con rubberband (sonaba metálica). En la v2 la voz es la toma original de ElevenLabs,
decodificada y remuestreada una sola vez a 48 kHz con soxr, con solo una ganancia lineal fija (+2,57 dB).
No lleva compresor, limitador, EQ, cambio de tono ni de velocidad. El ducking se aplica solo a la música.
Las escenas se volvieron a sincronizar con la voz a su velocidad natural (81,3 s): `v2/tokens.json`, `audio2.py`, `assemble2.sh`.
Ver `v2/mix_report.json`.
