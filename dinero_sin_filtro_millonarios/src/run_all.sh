#!/bin/bash
# Render en 4 segmentos en paralelo y unión
cd "$(dirname "$0")/.."
N=$(python3 -c "import sys; sys.path.insert(0,'src'); import render; print(render.NFR)")
P=4; STEP=$(( (N + P - 1) / P ))
for i in $(seq 0 $((P-1))); do
  A=$((i*STEP)); B=$(( (i+1)*STEP < N ? (i+1)*STEP : N ))
  python3 src/render.py $A $B build/seg_$i.mp4 > build/log_$i.txt 2>&1 &
done
wait
rm -f build/segs.txt; for i in $(seq 0 $((P-1))); do echo "file 'seg_$i.mp4'" >> build/segs.txt; done
ffmpeg -v error -y -f concat -safe 0 -i build/segs.txt -c copy build/video_main.mp4
echo DONE
