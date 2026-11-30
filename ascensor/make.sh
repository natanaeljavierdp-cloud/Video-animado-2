#!/usr/bin/env bash
# Genera el video "Cómo funciona un ascensor por dentro" (3D maqueta, 1080x1920, 30 fps).
# Requisitos: python3, ffmpeg, pip install bpy==5.3.0 faster-whisper pillow numpy
#             (y libegl1 libgl1-mesa-dri para el pase de contornos con Workbench)
# Uso: ./make.sh voz.mp3 cierre.mp4 [carpeta_trabajo]
set -euo pipefail
VOZ="$1"; CIERRE="$2"; W="${3:-work}"
cd "$(dirname "$0")"
mkdir -p "$W"
# 1) palabras con tiempos (words.json ya incluido; regenerar si cambia la voz)
# 2) render 3D (Cycles) y pase de IDs (contornos)
THREADS=2 python3 elev.py render "$W/render" 0 998 & THREADS=2 python3 elev.py render "$W/render" 998 1995 & wait
python3 elev.py idrender "$W/id" 0 1995
python3 elev.py anchors "$W/anchors.json"
# 3) audio: voz + música + efectos (+ audio del cierre)
python3 audio.py "$VOZ" "$CIERRE" "$W/mix.wav"
python3 audio.py "$VOZ" "$CIERRE" "$W/mix_sin_cierre.wav" --no-outro
# 4) composición + codificación
python3 comp.py "$W/render" "$W/id" "$W/anchors.json" words.json "$CIERRE" | \
  ffmpeg -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - -i "$W/mix.wav" \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart \
  ascensor_por_dentro.mp4
python3 comp.py "$W/render" "$W/id" "$W/anchors.json" words.json "$CIERRE" --no-outro | \
  ffmpeg -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - -i "$W/mix_sin_cierre.wav" \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart \
  ascensor_por_dentro_sin_cierre.mp4
