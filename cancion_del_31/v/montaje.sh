#!/bin/bash
# montaje.sh carpeta_cuadros carpeta_audio cierre.mp4 salida.mp4 : compone en 2 tramos, une el cierre completo y codifica
set -e; V=$(dirname $(readlink -f $0)); FR=$1; AU=$2; CI=$3; OUT=$4; PY=${PY:-python3}; W=$(dirname $OUT)/tmp_montaje; mkdir -p $W
$PY $V/comp.py $FR $W/cuerpo.mp4
ffmpeg -y -v error -i $W/cuerpo.mp4 -i $CI -i $AU/mix_raw.wav -filter_complex "[1:v]fps=24,scale=1080:1920:flags=lanczos,format=yuv420p,setsar=1[c];[0:v]setsar=1,format=yuv420p[b];[b][c]concat=n=2:v=1[v]" -map "[v]" -map 2:a -c:v libx264 -profile:v high -level 4.2 -crf 18 -preset slow -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 320k -ar 48000 -movflags +faststart $OUT
ffprobe -v error -show_entries stream=codec_name,profile,width,height,r_frame_rate,nb_frames,duration,bit_rate -show_entries format=duration,size -of default=nw=1 $OUT
