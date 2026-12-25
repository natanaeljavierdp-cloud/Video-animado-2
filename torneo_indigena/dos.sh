#!/bin/bash
# prueba dos lugares a la vez y compone: dos.sh n1 l1 n2 l2
(./r.sh prueba.py $1 $2 > /tmp/w/p1.txt 2>&1)& (./r.sh prueba.py $3 $4 > /tmp/w/p2.txt 2>&1)& wait
for i in 1 2; do tail -n 1 /tmp/w/p$i.txt; done; ./r.sh ver.py $1 $2 /tmp/w/v_$1.jpg .37 4 2>&1 | tail -n 3; ./r.sh ver.py $3 $4 /tmp/w/v_$3.jpg .37 4 2>&1 | tail -n 3; exit 0
