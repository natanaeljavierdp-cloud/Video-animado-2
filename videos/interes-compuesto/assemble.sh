#!/usr/bin/env bash
# Une las partes renderizadas + audio mezclado + cierre_dinero_sin_filtro.mp4
# Uso: assemble.sh <dir_partes> <mix.wav> <cierre.mp4> <salida.mp4>
set -euo pipefail
P="$1"; MIX="$2"; CIERRE="$3"; OUT="$4"
printf "file '%s'\n" "$P"/part0.mp4 "$P"/part1.mp4 "$P"/part2.mp4 "$P"/part3.mp4 > "$P/list.txt"
ffmpeg -v error -y -f concat -safe 0 -i "$P/list.txt" -c copy "$P/main_v.mp4"
ffmpeg -v error -y -i "$P/main_v.mp4" -i "$MIX" -i "$CIERRE" -filter_complex \
 "[0:v]fps=30,format=yuv420p,setsar=1[v0];[2:v]scale=1080:1920:flags=lanczos,fps=30,format=yuv420p,setsar=1[v1];\
  [1:a]aresample=48000,aformat=channel_layouts=stereo[a0];[2:a]aresample=48000,aformat=channel_layouts=stereo[a1];\
  [v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]" \
 -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p \
 -c:a aac -b:a 320k -ar 48000 -movflags +faststart "$OUT"
