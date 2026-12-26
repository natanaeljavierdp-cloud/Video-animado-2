#!/bin/bash
# cuerpo.mkv + mezcla.wav + cierre -> MP4 final (H.264 High CRF 18, AAC 320k)
W=/home/user/work; O=$1
ffmpeg -v error -y -i $W/cuerpo.mkv -i $W/cierre.mp4 -i $W/mezcla.wav -filter_complex "[0:v]scale=in_color_matrix=bt601:out_color_matrix=bt709:in_range=tv:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709,setsar=1[a];[1:v]fps=24,scale=in_color_matrix=bt601:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709,setsar=1[b];[a][b]concat=n=2:v=1[v];[2:a]apad=whole_dur=61.7083[au]" \
 -map "[v]" -map "[au]" -c:v libx264 -profile:v high -level 4.2 -preset medium -crf 18 -pix_fmt yuv420p -r 24 -g 48 -bf 2 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:a aac -b:a 320k -ar 48000 -movflags +faststart -shortest "$O"
ffprobe -v error -show_entries stream=codec_name,profile,width,height,r_frame_rate,nb_frames,duration,bit_rate:format=duration,size -of default=nw=1 "$O"
