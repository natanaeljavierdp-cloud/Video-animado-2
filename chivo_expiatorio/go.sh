#!/bin/bash
# go.sh salida escala muestras carpeta_web toma[:cuadros]... : una toma detras de otra; al terminar cada una, video casi sin perdida + datos
cd $(dirname $0); export ROOT=$PWD; O=$1 SC=$2 SM=$3 WEB=$4; shift 4; mkdir -p $O
for j in "$@"; do s=${j%%:*}; f=${j#*:}; [ "$f" = "$j" ] && f=$(python3 v/plan.py 2>/dev/null | awk -v s=$s '$1==s{print $2}')
 ./blender/blender -b --factory-startup -P v/render.py -- $s $O/$s $SC $SM $f 2>&1 | grep -E --line-buffered '^F |BUILD|GPU|rror|line ' | sed -u "s/^/$s /"
 a=$(ls $O/$s/*.png | head -1 | xargs basename); a=$((10#${a%.png})); n=$(ls $O/$s/*.png | wc -l)
 case "$f" in *,*) tar cf $WEB/$s.tmp -C $O $s;; *) ffmpeg -v error -y -framerate 24 -start_number $a -i $O/$s/%05d.png -c:v libx264 -preset veryfast -crf 6 -pix_fmt yuv444p10le -color_range pc $O/$s/v_$a.mkv </dev/null; tar cf $WEB/$s.tmp -C $O/$s v_$a.mkv $(cd $O/$s; ls *.json 2>/dev/null);; esac; mv $WEB/$s.tmp $WEB/$s.tar; echo "LISTA $s $n"
done; echo RENDER LISTO
