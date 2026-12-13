cd /tmp/claude-0/s/480709221597/scratchpad/remesas
N=1229; P=4; S=$(( (N+P-1)/P ))
for i in 0 1 2 3; do a=$((i*S)); b=$(( (i+1)*S )); [ $b -gt $N ] && b=$N; python3 render.py $a $b part$i.mp4 > log$i.txt 2>&1 & done
wait; echo DONE
