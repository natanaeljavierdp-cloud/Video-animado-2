#!/bin/bash
# Ensambla: video principal + mezcla de audio, y pega el cierre al final.
set -e
cd "$(dirname "$0")"
O=out
# 1) mezcla de audio (voz al frente, musica baja, efectos sutiles), 72.5 s
ffmpeg -y -v error -i assets/voz.mp3 -i $O/music.wav -i $O/sfx.wav -filter_complex \
"[0:a]aresample=44100,pan=stereo|c0=c0|c1=c0,apad=whole_dur=72.5[v];\
[1:a]aresample=44100,pan=stereo|c0=c0|c1=c0,volume=-19dB[m];\
[2:a]aresample=44100,pan=stereo|c0=c0|c1=c0,volume=-5dB[s];\
[v][m][s]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.95,atrim=0:72.5[a]" \
 -map "[a]" -c:a pcm_s16le $O/mix.wav
# 2) video principal con audio
ffmpeg -y -v error -i $O/main_video.mp4 -i $O/mix.wav -map 0:v -map 1:a -c:v copy \
 -c:a aac -b:a 320k -ar 44100 -ac 2 -shortest $O/part1.mp4
# 3) cierre: mismo formato de codificacion (1080x1920, 24 fps, H.264 High, AAC 320k), con su propio sonido
ffmpeg -y -v error -i assets/cierre.mp4 -vf "scale=1080:1920,fps=24,format=yuv420p" \
 -af "pan=stereo|c0=c0|c1=c0" -c:v libx264 -preset slow -crf 18 -profile:v high -c:a aac -b:a 320k -ar 44100 $O/part2.mp4
# 4) concatenar
printf "file 'part1.mp4'\nfile 'part2.mp4'\n" > $O/list.txt
ffmpeg -y -v error -f concat -safe 0 -i $O/list.txt -c copy -movflags +faststart $O/si_el_mundo_fuera_humanos_desaparecen.mp4
ffprobe -v error -show_entries format=duration:stream=codec_name,profile,width,height,r_frame_rate,bit_rate,sample_rate,channels -of compact $O/si_el_mundo_fuera_humanos_desaparecen.mp4
