#!/bin/bash
# go.sh salida escala muestras partes escena[:cuadros] ... : cola de render en varios procesos sobre la misma GPU
cd $(dirname $0); export ROOT=$PWD; O=$1 SC=$2 SM=$3 N=$4; shift 4; mkdir -p $O
for i in $(seq 0 $((N-1))); do
 ( for j in "$@"; do s=${j%%:*}; f=${j#*:}; PART=$i/$N ./blender/blender -b -t 4 --factory-startup -P v/render.py -- $s $O $SC $SM $f 2>&1 | grep -E --line-buffered '^F |BUILD|GPU|rror|line ' | sed -u "s/^/$s /"; done ) &
done; wait; echo RENDER LISTO
