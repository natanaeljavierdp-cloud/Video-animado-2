# Notas para Claude

## Videos de "Dinero Sin Filtro"
Cuando el usuario pida un video para su página "Dinero Sin Filtro" (TikTok/Facebook), sigue **siempre** el formato guardado en `video/FORMATO_DINERO_SIN_FILTRO.md`:
- Usa `video/render.py` y `video/audio.py` como base.
- Usa los recursos fijos de `video/assets/` (logo y video de cierre).
Si el usuario solo envía el audio y el tema, todo lo demás (estilo, paleta, sonido, exportación y cierre) sale de ese documento. Los videos generados (*.mp4) no se suben al repositorio, porque pesan más del límite de GitHub; se le envían al usuario directamente.
