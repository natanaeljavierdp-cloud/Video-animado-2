#!/bin/bash
cd "$(dirname "$0")/.."
while [ ! -f out/scenes.ok ] || [ ! -f out/s_rdB.ok ];do sleep 2;done
rm -f out/s_ven2.*; src/go.sh s_ven2 23.6 28.2; export NUMBA_NUM_THREADS=2 LP_NUM_THREADS=2 OMP_NUM_THREADS=2;v/env/bin/python src/fix.py s_ven2 || exit 1
while [ ! -f fin/45.ok ];do sleep 2;done
src/comp.sh 2 3 && src/mux.sh
