#!/usr/bin/env bash
# Composición 2D -> video principal, luego une audio y cierre en un solo encode final.
# Uso: assemble.sh WORKDIR NFRAMES OUT.mp4
set -euo pipefail
W="$1"; NF="$2"; OUT="$3"
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$W"
# 1) composición (fotogramas crudos) -> intermedio casi sin pérdida
python3 "$HERE/composite.py" frames 0 "$NF" raw | \
  ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 24 -i - \
    -c:v libx264 -preset slow -crf 8 -pix_fmt yuv420p main_v.mp4
# 2) encode final: principal + mezcla, luego el cierre (a 24 fps, mismo tamaño)
ffmpeg -y -v error -i main_v.mp4 -i mix.wav -i cierre.mp4 -filter_complex \
 "[0:v]setsar=1,format=yuv420p[v0];\
  [2:v]fps=24,scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p[v1];\
  [1:a]aformat=sample_rates=48000:channel_layouts=stereo[a0];\
  [2:a]aresample=48000,aformat=sample_rates=48000:channel_layouts=stereo[a1];\
  [v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]" \
 -map "[v]" -map "[a]" -c:v libx264 -profile:v high -preset slow -crf 18 -pix_fmt yuv420p -r 24 \
 -c:a aac -b:a 320k -ar 48000 -movflags +faststart "$OUT"
ffprobe -v error -show_entries stream=codec_name,profile,width,height,r_frame_rate,bit_rate,sample_rate,channels:format=duration,bit_rate "$OUT"
