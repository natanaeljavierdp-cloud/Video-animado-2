#!/bin/bash
# render final, un mundo detrás del otro; cada clip se comprime al terminar
R=/root/repo/por-dentro-21-sancocho; cd /root/w; mkdir -p clip; rm -f final.done
for w in ${@:-A1 S2 B C D E A2}; do
  export ASSETS=/root/w/assets; a=$(ls fr/$w 2>/dev/null | head -1)
  blender/blender -b --python $R/render.py -- $w fr/$w --n ${N:-64} > log/$w.log 2>&1
  a=$(ls fr/$w/*.png | head -1); s=$((10#$(basename $a .png)))
  ffmpeg -y -v error -framerate 24 -start_number $s -i fr/$w/%05d.png -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le" -c:v libsvtav1 -preset 4 -crf ${Q:-22} -g 48 -svtav1-params tune=0:film-grain=0 -colorspace bt709 -color_primaries bt709 -color_trc bt709 clip/$w.mkv 2>> log/enc.log
  echo "$w $(ls fr/$w | wc -l) $(stat -c %s clip/$w.mkv) $(date +%T)" >> log/final.txt
done
echo ok > final.done
