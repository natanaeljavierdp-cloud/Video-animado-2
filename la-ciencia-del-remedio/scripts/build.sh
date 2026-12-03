#!/usr/bin/env bash
# Render completo + ensamblado final (grano, cierre, audio).
set -euo pipefail
cd "$(dirname "$0")/.."
[ "${SKIP_RENDER:-0}" = 1 ] || python3 scripts/render.py chunks "$(nproc)"
MAIN=49.75; XF=0.3; OFF=$(python3 -c "print($MAIN-$XF)")
ffmpeg -v error -stats -y \
  -f concat -safe 0 -i out/chunks/list.txt \
  -i assets/voz_miguel.mp3 \
  -i assets/cierre_la_ciencia_del_remedio.mp4 \
  -i assets/musica_fondo.mp3 \
  -filter_complex "\
[0:v]format=yuv444p,noise=c0s=3:c0f=t,format=yuv420p,settb=1/24,setsar=1[m];\
[2:v]fps=24,scale=1080:1920:flags=lanczos,format=yuv420p,settb=1/24,setsar=1[c];\
[m][c]xfade=transition=fade:duration=$XF:offset=$OFF[v];\
[1:a]aresample=48000,apad,atrim=0:$MAIN,asplit=2[va][key];\
[3:a]aresample=48000,atrim=0:$MAIN,volume=0.30,afade=t=in:d=0.8,afade=t=out:st=48.9:d=0.85[mu];\
[mu][key]sidechaincompress=threshold=0.02:ratio=5:attack=25:release=350:makeup=1[duck];\
[va][duck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[mix];\
[2:a]aresample=48000[ca];\
[mix][ca]acrossfade=d=$XF[a]" \
  -map "[v]" -map "[a]" \
  -c:v libx264 -preset slow -crf 18 -profile:v high -level 4.2 -pix_fmt yuv420p -tune film \
  -r 24 -movflags +faststart \
  -c:a aac -b:a 320k -ar 48000 \
  out/la_ciencia_del_remedio_jengibre.mp4
ffprobe -v error -show_entries format=duration,bit_rate:stream=codec_name,profile,width,height,r_frame_rate,bit_rate -of compact out/la_ciencia_del_remedio_jengibre.mp4
