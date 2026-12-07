#!/usr/bin/env bash
# Cajero automático por dentro (Por Dentro 21) — 1080x1920, 24 fps, Blender Workbench (bpy 5.3) + numpy/Pillow + ffmpeg
# Requisitos: pip install bpy==5.3.0 OpenEXR scipy faster-whisper pillow numpy ; apt install libegl1 libegl-mesa0
# Uso: ./make.sh voz.mp3 cierre_por_dentro_21.mp4   (words.json ya incluido; rutas de trabajo en /home/user/work)
set -euo pipefail
VOZ="$1"; CIERRE="$2"; W=/home/user/work; mkdir -p $W/r
python3 scene.py $W/r 0 1390
python3 comp.py $W/r 0 1390 | ffmpeg -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 24 -i - \
  -c:v libx264 -preset slow -crf 14 -profile:v high -pix_fmt yuv420p $W/main_video.mp4
python3 audio.py "$VOZ" $W/mix.wav
ffmpeg -y -i $W/main_video.mp4 -i $W/mix.wav -i "$CIERRE" -filter_complex \
 "[0:v]setsar=1,fps=24,format=yuv420p[v0];[1:a]aresample=48000[a0];[2:v]scale=1080:1920,setsar=1,fps=24,format=yuv420p[v1];[2:a]aresample=48000,aformat=channel_layouts=stereo[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]" \
 -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p -c:a aac -b:a 320k $W/tmp.mp4
ffmpeg -y -i $W/tmp.mp4 -c:v copy -af "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000" -c:a aac -b:a 320k -movflags +faststart cajero_automatico.mp4
