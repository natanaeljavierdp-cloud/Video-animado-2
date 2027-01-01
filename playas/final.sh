#!/bin/bash
# render final, una toma detrás de la otra: final.sh "TOMAS" opciones
l=$1; shift; mkdir -p /root/fin; for t in $l; do a=$(date +%s); /root/bl/blender -b --python-exit-code 1 --python /root/code/tomas.py -- /root/A /root/fin $t "$@" > /root/fin_$t.log 2>&1; echo "$t $? $(grep -c ^FRAME /root/fin_$t.log) $(( $(date +%s)-a ))s"; done; echo FIN_OK
