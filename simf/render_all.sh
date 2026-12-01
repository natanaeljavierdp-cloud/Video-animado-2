#!/bin/bash
cd "$(dirname "$0")"
mkdir -p frames
for i in 1 2 3 4 5; do
  F0=0 F1=1739 OUT=frames/ python3 anim_test.py > /tmp/render_log.txt 2>&1
  c=$(ls frames | wc -l); echo "pass $i frames $c" >> /tmp/render_passes.txt
  [ $c -ge 1740 ] && break
done
