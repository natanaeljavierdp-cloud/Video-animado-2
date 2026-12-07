#!/bin/bash
cd /tmp/claude-0/s/199535344599/scratchpad/sub
. ../venv/bin/activate
for s in $(seq 0 240 1559); do
  e=$((s+240)); [ $e -gt 1560 ] && e=1560
  python src/scene.py $s $e 2>&1 | grep -E "FRAME|Error|Traceback" > work/log_$s.txt
done
echo DONE > work/render_done
