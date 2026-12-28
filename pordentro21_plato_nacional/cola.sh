#!/bin/bash
# render final: 7 procesos a la vez en la misma RTX 4090; cada tramo en su carpeta. Se puede relanzar: salta lo ya hecho
cd /root/v/pordentro21_plato_nacional; mkdir -p /root/r; export MB=1 RTS=2 SRC=2 __GL_YIELD=USLEEP
printf '%s\n' '0 terraza 0-350 0/2' '0 terraza 0-350 1/2' '8 cocina 988-1303 0/2' '8 cocina 988-1303 1/2' '7 campo 795-993 0/1' '9 terraza 1298-1475 0/1' '4 habana 496-660 0/1' '6 mapa 700-800 0/1' '1 mapa 345-410 0/1' '2 puchero 405-460 0/1' '5 campo 655-705 0/1' '3 mapa 455-501 0/1' | xargs -P ${NP:-3} -L 1 bash -c './run.sh $1 $2 100 160 /root/r/$0 $3 > /root/r/log_$0_${3%/*}.txt 2>&1'
echo FIN > /root/r/FIN
