#!/bin/bash
# run.sh mundo cuadros escala muestras carpeta parte/total
export ASSETS=/root/assets __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json PART=$6
cd /root/v/pordentro21_plato_nacional; /root/blender/blender -b -t ${HILOS:-1} --factory-startup -P render.py -- $1 $5 $3 $4 $2 2>&1 | grep -E --line-buffered '^F |BUILD|CALIENTE|CONTROL|DUDA|LUZ|crash|GPU|rror|line'
