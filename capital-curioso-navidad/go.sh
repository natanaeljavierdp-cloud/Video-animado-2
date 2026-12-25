#!/bin/bash
# go.sh scene t0 t1 : one render job split in 2 halves
cd "$(dirname "$0")/.."
export NUMBA_NUM_THREADS=2 LP_NUM_THREADS=2 OMP_NUM_THREADS=2
for i in 0 1; do v/env/bin/python src/eng.py render $1 $2 $3 out/$1 $i 2 2>&1 | grep --line-buffered -v Saved > out/$1.$i.log & done; wait
printf "file '$1.0.mkv'\nfile '$1.1.mkv'\n" > out/$1.txt; ffmpeg -v error -y -f concat -safe 0 -i out/$1.txt -c copy out/$1.mkv; ffprobe -v error -count_packets -show_entries stream=nb_read_packets -of csv=p=0 out/$1.mkv; echo "$2 $3" > out/$1.rng
