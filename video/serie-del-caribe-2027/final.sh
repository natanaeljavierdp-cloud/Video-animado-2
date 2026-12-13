#!/bin/bash
set -e
W=/tmp/claude-0/s/594307235610/scratchpad/cc
OUT=/home/user/Video-animado-2/capital_curioso_serie_del_caribe_2027.mp4
ffmpeg -v error -y -i $W/seg/s0.mp4 -i $W/seg/s1.mp4 -i $W/seg/s2.mp4 -i $W/seg/s3.mp4 -i $W/assets/cierre.mp4 -i $W/assets/mix.wav \
 -filter_complex "[0:v][1:v][2:v][3:v]concat=n=4:v=1:a=0,setsar=1,format=yuv420p[m];[4:v]scale=1080:1920:flags=lanczos,fps=30,setsar=1,format=yuv420p[c];[m][c]concat=n=2:v=1:a=0[v]" \
 -map "[v]" -map 5:a -c:v libx264 -profile:v high -level 4.2 -preset slow -crf 18 -pix_fmt yuv420p -x264-params aq-mode=3 \
 -r 30 -c:a aac -b:a 320k -ar 48000 -ac 2 -movflags +faststart -shortest $OUT
ffprobe -v error -show_entries format=duration,bit_rate:stream=codec_name,profile,width,height,r_frame_rate,pix_fmt,bit_rate,sample_rate $OUT
