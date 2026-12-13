#!/bin/bash
# Mezcla: voz -14 LUFS, música -9 dB (≈ -23 LUFS) con ducking, efectos -12 dB (≈ -26 LUFS máx. momentáneo)
set -e
cd /tmp/claude-0/s/480709221597/scratchpad/remesas
D=51.208
# 1) voz: loudnorm dos pasadas
J=$(ffmpeg -hide_banner -i assets/audio_remesas.mp3 -af "aresample=48000,pan=stereo|c0=c0|c1=c0,loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json" -f null - 2>&1 | sed -n '/^{/,/^}/p')
#I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
mi=$(echo "$J" | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['input_i'],d['input_tp'],d['input_lra'],d['input_thresh'],d['target_offset'])")
read II TP LRA TH OFF <<< "$mi"
ffmpeg -y -v error -i assets/audio_remesas.mp3 -af "aresample=48000,pan=stereo|c0=c0|c1=c0,loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=$II:measured_TP=$TP:measured_LRA=$LRA:measured_thresh=$TH:offset=$OFF:linear=true,aresample=48000,apad=whole_dur=$D" -t $D -c:a pcm_s24le voice.wav
# 2) música: -23 LUFS integrado, fundidos
J=$(ffmpeg -hide_banner -t $D -i assets/musica_dinero_sin_filtro.mp3 -af loudnorm=I=-23:TP=-3:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
read II TP LRA TH OFF <<< "$(echo "$J" | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['input_i'],d['input_tp'],d['input_lra'],d['input_thresh'],d['target_offset'])")"
ffmpeg -y -v error -t $D -i assets/musica_dinero_sin_filtro.mp3 -af "loudnorm=I=-23:TP=-3:LRA=11:measured_I=$II:measured_TP=$TP:measured_LRA=$LRA:measured_thresh=$TH:offset=$OFF:linear=true,aresample=48000,afade=t=in:d=0.4,afade=t=out:st=49.9:d=1.3,apad=whole_dur=$D" -t $D -c:a pcm_s24le music.wav
# 3) efectos: máximo momentáneo a -26 LUFS
python3 sfx.py
MM=$(ffmpeg -hide_banner -i sfx.wav -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s*\[Parsed_ebur128.*M:" | sed -E 's/.*M: *(-?[0-9.]+).*/\1/' | sort -g | tail -1)
G=$(python3 -c "print(-26-($MM))")
echo "sfx momentary max $MM -> gain $G dB"
ffmpeg -y -v error -i sfx.wav -af "volume=${G}dB" -t $D -c:a pcm_s24le sfx_n.wav
# 4) ducking de la música con la voz y mezcla final
ffmpeg -y -v error -i voice.wav -i music.wav -i sfx_n.wav -filter_complex \
 "[0:a]asplit=2[v][key];[1:a][key]sidechaincompress=threshold=0.02:ratio=6:attack=25:release=400:makeup=1[mus];[v][mus][2:a]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.891:level=false[out]" \
 -map "[out]" -c:a pcm_s24le mix.wav
echo "--- loudness voz / música / efectos / mezcla"
for f in voice.wav music.wav sfx_n.wav mix.wav; do echo -n "$f: "; ffmpeg -hide_banner -i $f -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+I:|Peak:" | tr -s ' ' | tr '\n' ' '; echo; done
