#!/bin/bash
# enc2.sh seg inicio n salida
mkdir -p /root/e; cd /root/r/$1; for i in $(seq $2 $(($2+$3-1))); do [ -s $(printf %05d.png $i) ] || { echo falta $i; exit 1; }; done
nice -n 10 ffmpeg -y -v error -framerate 24 -start_number $2 -i %05d.png -frames:v $3 -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le -c:v libx265 -preset medium -crf 12 -x265-params log-level=none -color_primaries bt709 -color_trc bt709 -colorspace bt709 /root/e/$4.mp4 2>&1 | grep -v mempolicy
