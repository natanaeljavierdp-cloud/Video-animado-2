#!/bin/bash
set -e
cd "$(dirname "$0")"
W=${OUTDIR:-/tmp/claude-0/s/412239458648/scratchpad/w}
N=$(python3 render.py info | head -1)
P=4; step=$(( (N + P - 1) / P ))
pids=()
for i in $(seq 0 $((P-1))); do
  a=$((i*step)); b=$(( (i+1)*step )); [ $b -gt $N ] && b=$N
  python3 render.py seg $a $b $W/seg$i.mp4 & pids+=($!)
done
for p in "${pids[@]}"; do wait $p; done
rm -f $W/list.txt; for i in $(seq 0 $((P-1))); do echo "file '$W/seg$i.mp4'" >> $W/list.txt; done
ffmpeg -v error -y -f concat -safe 0 -i $W/list.txt -c copy $W/main_video.mp4
echo done
