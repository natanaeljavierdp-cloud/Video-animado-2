# FORMATO LA CIENCIA DEL REMEDIO

Formato fijo de los videos de la página "La Ciencia del Remedio". Usarlo SIEMPRE que se pida un video de esta página, aunque no se repita. Solo cambian el audio (narración) y las escenas según el remedio del que se hable.

## Formato
- Vertical 9:16, 1080x1920, MP4, 24 fps. Duración = duración del audio + el cierre al final.
- Transcribir el audio con tiempos por palabra (faster-whisper, modelo `medium`, idioma `es`; script `video/scripts/transcribe.py`) y sincronizar cada escena, cada animación y los subtítulos con la voz.
- No buscar ni descargar imágenes. Todo se dibuja con gráficos vectoriales 2D propios. Sí se puede usar música y efectos libres de derechos (si la red no lo permite, sintetizarlos con numpy).

## Logo
- Archivo: `video/assets/Logo_La_Ciencia_del_Remedio.png`.
- Colores exactos tomados del logo: fondo `#f3f8ef`, verde `#3fa34d`, verde oscuro `#1f4d3a`, turquesa `#7fd3c4`. Rojo `#e5482f` solo para advertencias.
- El logo SOLO aparece en la escena final ("Sígueme en La Ciencia del Remedio"), con una entrada suave. Nunca como marca de agua.
- Tipografía: Montserrat (la del logo), `video/assets/fonts/`.

## Estilo (2D plano, rápido de renderizar)
- Animación 2D tipo infografía médica/científica, limpia y moderna: formas planas, íconos ilustrados, sin texturas complejas. NO Blender, NO 3D.
- Ambiente de laboratorio o consultorio: frascos, hojas, fichas de estudio, portapapeles de doctor. Movimientos suaves de cámara (zoom y paneos), sin cortes bruscos (transiciones con fundido/deslizamiento).
- Python (Pillow + numpy) para dibujar los fotogramas (supersampling para bordes suaves) y ffmpeg para unirlos. Renderizar en varios procesos en paralelo.

## Elementos interactivos (siempre)
- Medidor "MITO ↔ VERDAD" (aguja) visible todo el video en un lateral, moviéndose según lo que dice la narración.
- Sello final con el veredicto (MITO, VERDAD o VERDAD A MEDIAS) que cae con rebote + "ding".
- Cada dato importante con su gráfico animado (contadores, barras, rótulos con rebote, checklists).
- Fichas de estudio con la fuente cuando se mencione un estudio.
- Barra de progreso fina arriba que se llena a lo largo del video.
- Antes del final, una pregunta animada para que la gente comente ("COMENTA 👇" con íconos).
- Escena final: "Sígueme en La Ciencia del Remedio" con el logo animado y fundido a negro.

## Normas de las redes (siempre)
- No mostrar textos que prometan curas. Usar solo los datos que dice la narración.
- Advertencias (niños, embarazadas, alergias, cuándo ir al médico) claras y grandes en tarjeta roja.

## Subtítulos
- Arriba al centro, de 1 a 4 palabras a la vez, letra negra muy gruesa (Montserrat Black) con halo blanco; palabras clave en verde (y en rojo en las advertencias); animación corta (pop) al entrar.
- Zona reservada para subtítulos: no deben tapar gráficos ni el medidor (gráficos y medidor van por debajo de la franja de subtítulos).

## Audio
- Voz adjunta al frente.
- Música suave y positiva libre de derechos a volumen bajo; termina (fade out) antes del cierre.
- Efectos sutiles: burbujas, clic, pop al aparecer datos, "ding" en el veredicto.

## Cierre
- Después del fundido a negro, pegar `cierre_la_ciencia_del_remedio.mp4` tal cual, con su propio sonido (sin música encima).

## Trabajo
- No hacer dos trabajos pesados a la vez: uno detrás de otro.
- Antes del render final, revisar fotogramas: sincronía, ortografía, cifras exactas, que los textos no se salgan y que nada tape los subtítulos.
- Decidir todo sin hacer preguntas y terminar el video completo.

## Calidad de exportación
- 1080x1920, H.264, CRF 18, perfil High, yuv420p, `+faststart`, audio AAC 320 kbps 48 kHz. Para Metricool.

## Estructura del proyecto
- `video/assets/` logo, fuentes, narración, cierre.
- `video/scripts/transcribe.py` transcripción con tiempos por palabra.
- `video/scripts/render_<tema>.py` escenas del video (copiar el último como plantilla: medidor, subtítulos, barra de progreso, sello, escena final ya están hechos).
- `video/scripts/audio.py` música y efectos sintetizados + mezcla.
- `video/output/` videos finales.
