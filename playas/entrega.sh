#!/bin/bash
# postproducción + cierre pegado + audio: entrega.sh (en el servidor, después del render)
set -e; cd /root/x; W=/root/pw; mkdir -p $W; export CIERRE0=/root/x/cierre0.png
[ "$1" = solo ] || python3 /root/code/post.py /root/fin words2.json $W/main.mkv
ffmpeg -y -v error -i cierre.mp4 -t 4 -an -vf "fps=24,scale=1080:1920,setsar=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset veryfast -crf 6 -colorspace bt709 -color_primaries bt709 -color_trc bt709 $W/cierre.mkv
printf "file '$W/main.mkv'\nfile '$W/cierre.mkv'\n" > $W/l.txt
ffmpeg -y -v error -f concat -safe 0 -i $W/l.txt -i mezcla.wav -map 0:v -map 1:a -c:v libx264 -profile:v high -preset slow -crf 18 -pix_fmt yuv420p -r 24 -g 48 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 320k -ar 48000 -movflags +faststart -t 68.5 $W/final.mp4
mv $W/final.mp4 /root/x/final.mp4; ffprobe -v error -show_entries stream=codec_name,profile,width,height,r_frame_rate,nb_frames,bit_rate,duration -of compact /root/x/final.mp4; echo ENTREGA_OK
