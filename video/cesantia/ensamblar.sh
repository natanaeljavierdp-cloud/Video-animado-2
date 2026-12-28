#!/bin/bash
# une los 4 tramos sin pérdida + el cierre completo, y codifica una sola vez
set -e; W=${WORK:-/tmp/claude-0/s/886543919834/scratchpad/work}; OUT=${1:-$W/SandovalLegal_Cesantia.mp4}
ffmpeg -v error -y -i $W/seg0.mkv -i $W/seg1.mkv -i $W/seg2.mkv -i $W/seg3.mkv -i $W/cierre.mp4 -i $W/mix.wav -filter_complex \
"[0:v][1:v][2:v][3:v]concat=n=4:v=1:a=0,scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,setsar=1,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709[a];\
[4:v]fps=30,format=yuv420p,setsar=1,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709[b];[a][b]concat=n=2:v=1:a=0[v]" \
-map "[v]" -map 5:a -c:v libx264 -preset medium -crf 18 -profile:v high -level 4.2 -g 60 -x264-params aq-mode=3 \
-color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -c:a aac -b:a 320k -ar 48000 -movflags +faststart $OUT
