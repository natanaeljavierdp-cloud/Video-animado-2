#!/bin/bash
# r.sh escena salida escala muestras cuadros [parte]
D=$(cd $(dirname $0)/..; pwd); export ROOT=$D PART=$6; $D/blender/blender -b -t ${HILOS:-2} --factory-startup -P $D/v/render.py -- $1 $2 $3 $4 $5 2>&1 | grep -E --line-buffered '^F |BUILD|GPU|rror|line |File'
