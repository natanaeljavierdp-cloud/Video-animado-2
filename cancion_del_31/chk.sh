#!/bin/bash
# chk.sh: construye todas las escenas en paralelo, sin renderizar
cd $(dirname $0); export ROOT=$PWD; B=${BLENDER:-/tmp/bl/blender/blender}
for g in "$@"; do timeout 115 $B -b --factory-startup -P v/chk.py -- $g 2>&1 | grep -E "^(OK|MAL|abrazo| |[A-Z][a-zA-Z]*Error)" & done; wait
