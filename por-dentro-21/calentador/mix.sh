#!/usr/bin/env bash
# Mezcla: voz (sólo volumen, a -14 LUFS), música a -9 dB de la voz con ducking, efectos a -12 dB.
# Uso: mix.sh WORKDIR DUR
set -euo pipefail
W="$1"; DUR="$2"
cd "$W"
lufs() { ffmpeg -nostats -hide_banner -i "$1" -af ebur128=peak=true -f null - 2>&1 | awk '/Integrated loudness/{f=1} f&&/I:/{print $2; exit}'; }

VI=$(lufs voz.mp3)
TP=$(ffmpeg -nostats -hide_banner -i voz.mp3 -af ebur128=peak=true -f null - 2>&1 | awk '/True peak/{f=1} f&&/Peak:/{print $2; exit}')
# Objetivo -14 LUFS, pero sólo con volumen: si eso recortara picos (> -1 dBTP), se usa la máxima ganancia limpia.
VG=$(python3 -c "print(round(min(-14-($VI), -1-($TP)),2))")
echo "voz: $VI LUFS -> ganancia $VG dB"
# Voz natural: sólo cambio de volumen (más remuestreo a 48 kHz y duplicado a estéreo para el contenedor).
ffmpeg -y -v error -i voz.mp3 -af "volume=${VG}dB,apad=whole_dur=${DUR}" -ar 48000 -ac 2 -c:a pcm_s24le voz_lvl.wav
VL=$(lufs voz_lvl.wav)
echo "voz tras ganancia: $VL LUFS (pico verdadero original $TP dBTP)"

MI=$(lufs music.wav); MG=$(python3 -c "print(round(($VL)-9-($MI),2))")
SI=$(lufs sfx.wav);   SG=$(python3 -c "print(round(($VL)-12-($SI),2))")
echo "música $MI -> $MG dB ; efectos $SI -> $SG dB"
ffmpeg -y -v error -i music.wav -af "volume=${MG}dB" -c:a pcm_s24le music_lvl.wav
ffmpeg -y -v error -i sfx.wav -af "volume=${SG}dB" -c:a pcm_s24le sfx_lvl.wav

# Ducking: la voz controla (sidechain) el volumen de la música; la voz no pasa por el compresor.
ffmpeg -y -v error -i voz_lvl.wav -i music_lvl.wav -i sfx_lvl.wav -filter_complex \
 "[0:a]asplit=2[v][key];[1:a][key]sidechaincompress=threshold=0.02:ratio=5:attack=25:release=450:makeup=1[md];\
  [v][md][2:a]amix=inputs=3:duration=first:normalize=0[out]" \
 -map "[out]" -t "$DUR" -c:a pcm_s24le mix.wav
ffmpeg -nostats -hide_banner -i mix.wav -af ebur128=peak=true -f null - 2>&1 | grep -A12 "Summary" | grep -E "I:|Peak:" || true
