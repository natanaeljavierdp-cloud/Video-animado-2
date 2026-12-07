# Capital Curioso — prueba de estilo (10 s)

Vertical 1080x1920, 30 fps, 10 s. Todo es motion graphics generado por código
(mapa, relieve, animaciones, música y efectos). No se usan imágenes de stock.

## Pasos

```bash
# 1) Datos de países (Natural Earth vía world-atlas)
mkdir geo && cd geo && npm i world-atlas@2 topojson-client
node -e "const t=require('./node_modules/world-atlas/countries-50m.json'),tc=require('topojson-client'),fs=require('fs');
fs.writeFileSync('countries.json',JSON.stringify(tc.feature(t,t.objects.countries)));
fs.writeFileSync('usmx.json',JSON.stringify(tc.mesh(t,t.objects.countries,(a,b)=>(a.id=='840'&&b.id=='484')||(a.id=='484'&&b.id=='840'))));"
cd ..
pip install numpy scipy opencv-python-headless pillow
# 2) Texturas del mapa oscuro con relieve
python3 build_textures.py geo tex
# 3) Cuadros (se puede paralelizar: inicio fin paso)
python3 render.py tex geo frames 0 300 1
# 4) Música de suspenso + efectos
python3 audio.py audio.wav
# 5) Video final
ffmpeg -framerate 30 -i frames/f%04d.png -i audio.wav -af volume=-1.6dB -c:v libx264 -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k -t 10 capital_curioso_prueba.mp4
```

## Estilo fijo
- Mapa: océano azul petróleo casi negro, tierra gris/marrón con relieve, viñeta y grano.
- Rojo de marca `#D62828`; EE. UU. azul apagado; etiquetas blancas tipo pin.
- Título fijo arriba a la izquierda: barra roja + "EL DINERO QUE CRUZA LA FRONTERA" + "INVESTIGACIÓN GLOBAL".
- Subtítulos palabra por palabra, palabra actual en rojo, centrados a la izquierda del margen derecho.
- Márgenes libres arriba, abajo y a la derecha para los botones de las apps.

Sin audio de narración en esta prueba: la voz va como subtítulos animados con tiempos
estimados (en `render.py`, lista `SUBS`). Con audio, se reemplazan por tiempos de Whisper.
