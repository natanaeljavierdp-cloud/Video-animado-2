#!/bin/bash
# cola_b.sh "seg:ini-fin ..." : renderiza con control y vigilante contra cuelgues
export MB=1 RTS=2 SRC=2; D=/root/v/pordentro21_plato_nacional; cd $D
(while sleep 5; do p=$(pgrep -x blender | head -1); [ -z "$p" ] && continue; e=$(ps -o etimes= -p $p); n=$(stat -c %Y /root/r/*/ | sort -n | tail -1); d=$(( $(date +%s) - n )); [ $e -gt 100 ] && [ $d -gt 32 ] && { echo "$(date -u +%T) colgado $d s" >> /root/fin.log; pkill -KILL -x blender; sleep 40; }; done) &
for v in $(seq 12); do for x in $1; do i=${x%%:*}; r=${x#*:}; a=${r%-*}; b=${r#*-}; mkdir -p /root/r/$i
f=0; for n in $(seq $a $b); do [ -s /root/r/$i/$(printf %05d $n).png ] || f=1; done; [ $f = 0 ] && continue
rm -f /root/r/$i/*tmp.png; case $i in 4) w=habana; c=$D/ctl/00500.json;; 7) w=campo; c=/root/ctl/00800.png;; 8) w=cocina; c=/root/ctl/01010.png;; 9) w=terraza; c=$D/ctl/01298.json;; esac
CTL=$c ./run.sh $w $a-$b 100 112 /root/r/$i 0/1 < /dev/null >> /root/r/log_$i.txt 2>&1; echo "$(date -u +%T) salida $i" >> /root/fin.log; done; done; echo FIN >> /root/fin.log; kill %1
