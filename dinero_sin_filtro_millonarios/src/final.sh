#!/bin/bash
# Une video principal + mezcla, y pega el cierre. Exportación final H.264 High CRF 18, AAC 320 kbps.
cd "$(dirname "$0")/.."
OUT=dinero_sin_filtro_millonarios_sin_vender.mp4
ffmpeg -v error -y -i build/video_main.mp4 -i build/mezcla.wav -i assets/cierre_dinero_sin_filtro.mp4 -filter_complex \
"[0:v]fps=30,format=yuv420p,setsar=1[v0];[2:v]scale=1080:1920:flags=lanczos,fps=30,format=yuv420p,setsar=1[v1];\
[1:a]aresample=48000,aformat=channel_layouts=stereo[a0];[2:a]aresample=48000,aformat=channel_layouts=stereo[a1];\
[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a0c];[a0c]alimiter=limit=0.84:level=disabled[a]" \
-map "[v]" -map "[a]" -c:v libx264 -profile:v high -preset slow -crf 18 -pix_fmt yuv420p \
-color_primaries bt709 -color_trc bt709 -colorspace bt709 -r 30 \
-c:a aac -b:a 320k -ar 48000 -movflags +faststart $OUT
ffprobe -v error -show_entries format=duration,bit_rate:stream=codec_name,profile,width,height,r_frame_rate,bit_rate -of compact $OUT
ffmpeg -nostats -i $OUT -vn -af ebur128=peak=true -f null - 2>&1 | grep -E "I:|Peak:" | tail -2
