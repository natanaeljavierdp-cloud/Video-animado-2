#!/bin/bash
# mux.sh : une tramos + cierre + mezcla -> MP4 final
cd "$(dirname "$0")/.."
rm -f fin/l.txt; for i in 0 1 2 3 4 5 6;do echo "file 'p$i.mkv'">>fin/l.txt;done
ffmpeg -v error -y -f concat -safe 0 -i fin/l.txt -c copy fin/all.mkv
ffmpeg -v error -y -r 30 -i fin/all.mkv -i assets/cierre.mp4 -i audio/mix.wav -filter_complex "[0:v]setpts=N/30/TB,scale=in_color_matrix=bt709:out_color_matrix=bt709,format=yuv420p,setsar=1[a];[1:v]setpts=N/30/TB,format=yuv420p,setsar=1[b];[a][b]concat=n=2:v=1:a=0,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709[v]" -map "[v]" -map 2:a -r 30 -c:v libx264 -profile:v high -level 4.2 -preset medium -crf 18 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:a aac -b:a 320k -ar 48000 -t 68.9333 -movflags +faststart CapitalCurioso_Navidad.mp4
ffprobe -v error -count_packets -show_entries stream=codec_name,profile,width,height,r_frame_rate,nb_read_packets,bit_rate,pix_fmt:format=duration,size -of default=nw=1 CapitalCurioso_Navidad.mp4
