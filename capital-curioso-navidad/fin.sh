#!/bin/bash
# fin.sh : espera escenas, las verifica y compone el video final en 4 tramos (2 a la vez)
cd "$(dirname "$0")/.."
while [ ! -f out/s_ven2.rng ] || [ ! -f out/s_mex.ok ]; do sleep 3; done
export NUMBA_NUM_THREADS=2 LP_NUM_THREADS=2 OMP_NUM_THREADS=2
for s in s_pr s_rd s_ven2 s_santa s_col s_ven1; do v/env/bin/python src/fix.py $s || exit 1; done
touch out/scenes.ok
