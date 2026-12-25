#!/bin/bash
cd "$(dirname "$0")/.."
while [ ! -f out/s_ven2.rng ];do sleep 2;done
export NUMBA_NUM_THREADS=2 LP_NUM_THREADS=2 OMP_NUM_THREADS=2
for i in 0 1;do v/env/bin/python src/eng.py render s_rdB 47.2 53.7 out/s_rdB $i 2 2>&1|grep --line-buffered -v Saved >out/s_rdB.$i.log & done;wait
v/env/bin/python src/fix.py s_rdB 47.2 53.7
