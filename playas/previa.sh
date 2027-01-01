#!/bin/bash
# vistas previas: previa.sh NOMBRE "TOMA TOMA ..." opciones  -> /root/x/NOMBRE.jpg
n=$1; l=$2; shift 2; rm -rf /root/pv/$n; mkdir -p /root/pv/$n; rm -f /root/x/$n.ok
for t in $l; do /root/bl/blender -b --python-exit-code 1 --python /root/code/tomas.py -- /root/A /root/pv/$n/$t $t "$@" > /root/pv/$n/$t.log 2>&1; echo "$t $? $(grep -E '^FRAME' /root/pv/$n/$t.log | awk '{print $4}' | xargs)"; done
python3 /root/code/hoja.py /root/pv/$n "$l" /root/x/$n.jpg; echo HOJA_OK
