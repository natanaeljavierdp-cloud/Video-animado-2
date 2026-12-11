#!/bin/bash
set -e
cd "$(dirname "$0")/../work"
OUT=${1:-final.mp4}
printf "file 'seg/seg0.mp4'\nfile 'seg/seg1.mp4'\nfile 'seg/seg2.mp4'\nfile 'seg/seg3.mp4'\n" > seg/list.txt
ffmpeg -v error -y -f concat -safe 0 -i seg/list.txt -c copy main_raw.mp4
ffmpeg -v error -y -i main_raw.mp4 -i ../cierre/cierre.mp4 -i mix.wav \
  -filter_complex "[0:v]setsar=1,fps=30,format=yuv420p[a];[1:v]scale=1080:1920:flags=lanczos,setsar=1,fps=30,format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v]" \
  -map "[v]" -map 2:a -c:v libx264 -profile:v high -level 4.2 -preset slow -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 320k -ar 48000 -ac 2 -movflags +faststart -shortest "$OUT"
ffprobe -v error -show_entries stream=codec_name,profile,width,height,r_frame_rate,bit_rate,sample_rate:format=duration,size -of compact "$OUT"
