#!/bin/bash
# codifica cada escena terminada a un intermedio de alta calidad (10 bits 4:4:4)
cd /root/work; declare -A A=([s1]=0 [s2a]=226 [s2b]=273 [s3]=454 [s4]=688 [s5]=872 [s6]=1208 [s7a]=1326 [s7b]=1516 [s7c]=1598 [s8]=1689)
while :; do f=0; for s in s1 s2a s2b s3 s4 s5 s6 s7a s7b s7c s8; do [ -f out/$s.ok ] && continue; f=1
 r=$(python3 -c "import sys;sys.path.insert(0,'.');print(*{'s1':(0,7.60),'s2a':(7.55,9.45),'s2b':(9.10,15.20),'s3':(15.15,23.0),'s4':(22.95,29.1),'s5':(29.05,39.44),'s6':(40.25,44.25),'s7a':(44.2,50.65),'s7b':(50.55,53.35),'s7c':(53.25,56.4),'s8':(56.3,65.1)}['$s'])"); a=$(python3 -c "print(round(${r% *}*30))"); b=$(python3 -c "print(round(${r#* }*30))")
 [ $(ls fr/${s}_?????.png 2>/dev/null | wc -l) = $((b-a+1)) ] || continue
 ffmpeg -v error -y -framerate 30 -start_number $a -i fr/${s}_%05d.png -c:v libx264 -preset medium -crf 7 -vf scale=out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv444p10le -colorspace bt709 -color_range tv -threads 2 out/$s.mkv && md5sum out/$s.mkv | cut -d' ' -f1 > out/$s.ok; done; [ $f = 0 ] && break; sleep 8; done
