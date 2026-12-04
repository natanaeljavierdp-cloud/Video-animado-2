# Formato oficial: videos de "Dinero Sin Filtro"

Plantilla base para TikTok, Instagram y Facebook. Referencia: el primer video, "¿Por qué el banco te da tarjeta de crédito tan fácil?" (`render.py` + `audio.py`).

Para un video nuevo, el usuario solo envía **el audio de la narración y el tema**. El logo y el video de cierre ya están en `video/assets/`.

## Archivos fijos
- `video/assets/logo.png`: logo (aro + $ + punto verde, "DINERO SIN FILTRO").
- `video/assets/cierre_dinero_sin_filtro.mp4`: cierre de 4.5 s (1080x1920, 30 fps). Va pegado al final **sin cambios**. Solo se convierte a 24 fps al exportar.

## Técnica
- 2D con Python (Pillow + numpy) y ffmpeg. Nada de Blender ni 3D real. La profundidad sale de capas, cámara y luz.
- Render por segmentos en paralelo (4 procesos, 12 segmentos, x264 CRF 10 intermedio), unidos con concat.
- 1080x1920, 24 fps.
- El video principal dura exactamente lo que dura el audio: `frames = ceil(duración × 24)`.
- Exportación final: H.264 perfil High, CRF 18, preset slow, yuv420p, bt709, AAC 320 kbps a 48 kHz, `+faststart`.
- Nombre del archivo: `dinero_sin_filtro_<tema>.mp4`.

## Sincronización
1. Transcribir con `faster-whisper` (modelo `small`, `word_timestamps=True`, idioma `es`). Decodificar antes el audio con ffmpeg a f32 de 16 kHz, porque la versión de `av` instalada falla al abrir el mp3.
2. Guardar `words.json` y ubicar cada corte de escena, golpe y subtítulo con los tiempos de cada palabra.
3. Revisar la ortografía de lo que transcribe Whisper. Ya se equivocó con "Pocuito" (Poquito) y "Díbelo" (Dímelo).

## Paleta (del logo)
| Uso | Color |
|---|---|
| Fondo de escenas claras (blanco hueso, con rejilla sutil) | `#F7F5F0` |
| Fondo de escenas de tensión (con luz verde suave de fondo) | `#0E0F0E` |
| Negro principal | `#111111` |
| Verde de acento | `#1FA35B` |
| Gris | `#8A8A8A` |
| Rojo, **solo** para intereses, deuda y trampas (con brillo de neón) | `#D93B30` |
| Blanco del inicio del cierre (fundido final) | `#F4F3ED` |

## Tipografía
- Titulares y subtítulos: **Inter Black**, en mayúsculas.
- Cifras y datos: **JetBrains Mono** (ExtraBold/Bold), estilo terminal financiera.
- Texto secundario: Inter Bold/SemiBold.

## Elementos fijos en todo el video
- **Barra de progreso:** arriba, 9 px de alto, verde con brillo.
- **Subtítulos:** arriba al centro (y ≈ 330 px). Inter Black de 76 px, frase por frase (de 2 a 5 palabras), con entrada "pop".
  - En fondo oscuro: texto blanco hueso con sombra negra suave.
  - En fondo claro: texto negro con halo claro y sombra suave.
  - Palabras clave en verde (`*así*` en `SUBS`) y en rojo para intereses, deuda o trampa (`^así^`).
  - Se ocultan durante el sello "NO" y en la escena final.
- **Logo:** pequeño, abajo a la izquierda (ícono + "DINERO / SIN FILTRO"). La versión clara o la oscura cambia según el fondo.

## Lenguaje cinematográfico
1. **Cámara viva:** empujes lentos (dolly in), paneos y una cámara en mano muy sutil. Nunca una toma quieta.
2. **Profundidad:** fondo, objeto y partículas al frente con paralaje. Desenfoque en fondo y frente.
3. **Luz:** viñeta, haz de luz diagonal, brillos en cifras clave y sombras suaves bajo tarjetas.
4. **Textura:** grano fino y destellos de luz (light leaks) verdes en algunas transiciones.
5. **Transiciones al ritmo de la voz:**
   - barridos con desenfoque de movimiento;
   - zoom a través de un objeto hacia la escena siguiente;
   - fundido cruzado para cambios de luz;
   - flash blanco corto en los golpes.
6. **Golpes en las frases fuertes:** congelado o cámara lenta, más contraste, temblor de cámara y sonido de impacto.
7. **Final:** frase de cierre palabra por palabra con brillo verde, fundido a `#F4F3ED` y empalme con el cierre.

## Diseño de sonido (generado con numpy/scipy en `audio.py`)
- **Fondo tipo tráiler:**
  - dron grave, pad oscuro y latidos;
  - trémolo agudo en las escenas de tensión;
  - pad cálido con arpegio en las buenas noticias;
  - silencio de unos 0.5 s antes del golpe principal.
- **Efectos:**
  - whoosh en cada transición;
  - impacto en los golpes;
  - riser antes del silencio;
  - tic-tac en las "trampas";
  - ding en la buena noticia;
  - pop en la llamada a comentar.
- **Mezcla:**
  - la voz queda intacta (sin cambiar volumen, velocidad ni recortar);
  - la música va a 0.30 y baja sola cuando hay voz (sidechaincompress: threshold 0.025, ratio 5);
  - los efectos van a 0.9, con alimiter a 0.97.
  - Resultado: voz a unos −18 LUFS, fondo unos 10 dB por debajo y mezcla total cerca de −15 LUFS.

## Estructura narrativa típica
1. Gancho con pregunta y objeto protagonista.
2. Golpe "sin filtro" (NO / la verdad).
3. Explicación con infografías al estilo Bloomberg.
4. La trampa (en rojo).
5. La buena noticia (luz cálida, verde).
6. Pregunta: "Dímelo en los comentarios".
7. Cierre: "Sígueme en Dinero Sin Filtro…" y el video de cierre.

## Reglas de contenido
- Todo el texto en español y sin faltas de ortografía.
- Contenido educativo: sin prometer ganancias ni dar asesoría financiera.
- Los ejemplos con números llevan la nota "Ejemplo ilustrativo".
- Cumplir las normas de TikTok, Instagram y Facebook.

## Flujo para un video nuevo
1. Copiar `render.py`.
2. Mantener el motor (cámara, `place`, posproducción, subtítulos, partículas, fondos) y reescribir solo la sección `ESCENAS`, `SCENES`, `WHIPS`, `IMPACTS`, `FLASHES`, `LEAKS`, `ZOOMS` y `SUBS`.
3. Ajustar en `audio.py` los tiempos de whooshes, impactos y secciones de música.
4. Probar cuadros sueltos: `python3 render.py <assets> <out> 1 12.5 30.0 ...`.
5. Render completo: `python3 render.py <assets> <out> 4` (unos 6–7 minutos con 4 núcleos).
6. Mezclar el audio y exportar con los comandos de abajo.

```bash
# mezcla
ffmpeg -i narr.mp3 -i music.wav -i sfx.wav -filter_complex "[0:a]aresample=48000,pan=stereo|c0=c0|c1=c0,apad=whole_dur=DUR,asplit=2[v][key];[1:a]volume=0.30[m];[m][key]sidechaincompress=threshold=0.025:ratio=5:attack=15:release=450[md];[2:a]volume=0.9[s];[v][md][s]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.97:level=false,atrim=0:DUR[out]" -map "[out]" -c:a pcm_s24le main_audio.wav
# exportación final con el cierre
ffmpeg -i main_video.mp4 -i main_audio.wav -i assets/cierre_dinero_sin_filtro.mp4 -filter_complex "[0:v]setsar=1,format=yuv420p[v0];[2:v]fps=24,scale=1080:1920,setsar=1,format=yuv420p[v1];[1:a]aformat=sample_rates=48000:channel_layouts=stereo[a0];[2:a]aformat=sample_rates=48000:channel_layouts=stereo[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]" -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -r 24 -c:a aac -b:a 320k -ar 48000 -movflags +faststart dinero_sin_filtro_<tema>.mp4
```
