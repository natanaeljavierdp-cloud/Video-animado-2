# Capital Curioso — "¿El permiso de trabajo te protege de ICE?"

Video final: `capital_curioso_permiso_trabajo_ICE.mp4` (1080x1920, 30 fps, H.264 High CRF 18, AAC 320 kbps, 49.5 s, -14 LUFS).

Regenerar:
1. Transcribir la narración con faster-whisper (tiempos por palabra) → `words.json`.
2. `python3 audio.py voz_48k.wav mix.wav` — música de suspenso + efectos sintetizados, mezclados con la voz.
3. `python3 video.py <carpeta_fotos_y_cierre> words.json mix.wav salida.mp4`
