#!/bin/bash
# comp.sh : tramos del montaje final
cd "$(dirname "$0")/.."; export NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=2; mkdir -p fin
L=(0 306 520 835 1050 1350 1630 1963)
job(){ a=${L[$1]};b=${L[$(($1+1))]};for k in 1 2 3;do v/env/bin/python src/final.py render $a $b fin/p$1.mkv > fin/p$1.log 2>&1;n=$(ffprobe -v error -count_packets -show_entries stream=nb_read_packets -of csv=p=0 fin/p$1.mkv);[ "$n" = $((b-a)) ] && break;done;echo "p$1 $n de $((b-a))"; }
(for i in ${@:-0 2 4 6};do [ $((i%2)) = 0 ] && job $i;done)& (for i in ${@:-1 3 5};do [ $((i%2)) = 1 ] && job $i;done)& wait
