#!/bin/bash
# build.sh : compone en 16 trozos (4 a la vez) y exporta
cd /tmp/claude-0/s/730813157098/scratchpad; mkdir -p comp/ch; K=${1:-all}; [ "$K" = all ] && rm -f comp/ch/*
python3 -c "
n=2055;k=16
print('\n'.join(f'{n*i//k} {n*(i+1)//k} comp/ch/{i:02d}.mkv' for i in range(k) if '$K'=='all' or str(i) in '$K'.split(',')))" | xargs -P4 -L1 python3 comp/comp.py > comp/build.log 2>&1
ls comp/ch/*.mkv | sed "s#comp/ch/\(.*\)#file '\1'#" > comp/ch/l.txt
O="$PWD/El pasaporte más fuerte de Latinoamérica 2027 - Capital Curioso.mp4"
ffmpeg -v error -y -f concat -safe 0 -i comp/ch/l.txt -i comp/mix.wav -map 0:v -map 1:a -vf "scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p" -c:v libx264 -profile:v high -level 4.2 -preset slow -crf 18 -g 60 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:a aac -b:a 320k -ar 48000 -movflags +faststart -t 68.5 "$O"
ls -la "$O"; echo LISTO
