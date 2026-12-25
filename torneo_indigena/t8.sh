#!/bin/bash
# hojas de movimiento de varios guerreros (4 a la vez)
for n in "$@"; do while [ $(jobs -r|wc -l) -ge 4 ]; do sleep .3; done; (OUT=/tmp/w/t_$n.jpg SHM=/dev/shm/f_$n.exr ./r.sh t_co.py $n $A > /tmp/w/t_$n.txt 2>&1)& done; wait; for n in "$@"; do echo "== $n"; cat /tmp/w/t_$n.txt; done
