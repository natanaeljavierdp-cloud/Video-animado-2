#!/bin/bash
# go.sh <spp> : render final, 3 procesos en paralelo
export DATA=/root/work/data ART=/root/work/art; cd /root/work; mkdir -p fr
for w in "s5 s2a s7c" "s1 s3 s7b s6" "s8 s4 s7a s2b"; do (for s in $w; do blender/blender -b --python repo/pasaporte-2027/render.py -- $s --spp $1 --out fr >> /tmp/go_$s.log 2>&1; done) & done; wait
echo FIN > /tmp/go.done
