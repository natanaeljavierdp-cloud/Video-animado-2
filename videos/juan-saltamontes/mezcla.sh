#!/bin/bash
# Mezcla final: voz -14 LUFS, música -34 LUFS con ducking ~6 dB, efectos -30 LUFS, amix normalize=0.
# Requiere st_voz.wav, st_musica.wav, st_efectos.wav (python3 stems.py), cierre.mov y final.mp4.
set -e
ffmpeg -y -i st_voz.wav -i st_musica.wav -i st_efectos.wav -filter_complex "[0:a]volume=12.6dB,alimiter=limit=0.89:attack=1:release=60:level=false,asplit[v][vsc];[1:a]volume=-15.3dB[m];[m][vsc]sidechaincompress=threshold=0.09:ratio=2:attack=20:release=350:makeup=1[md];[2:a]volume=-13.2dB[s];[v][md][s]amix=inputs=3:normalize=0:duration=longest[mix]" -map "[mix]" -ar 48000 -ac 2 -c:a pcm_f32le mix_main.wav
ffmpeg -y -i mix_main.wav -i cierre.mov -filter_complex "[0:a]apad=whole_dur=25.0833333,atrim=0:25.0833333[a];[1:a]aresample=48000,aformat=channel_layouts=stereo[b];[a][b]concat=n=2:v=0:a=1[o]" -map "[o]" -c:a pcm_f32le audio_final.wav
ffmpeg -y -i final.mp4 -i audio_final.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -ar 48000 -movflags +faststart -t 29.58 final_audiofix.mp4
ffmpeg -nostats -i final_audiofix.mp4 -t 25.08 -af ebur128=peak=true -f null - 2>&1 | grep -E "I:|Peak:"
