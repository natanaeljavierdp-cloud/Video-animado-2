#!/bin/bash
# mux.sh : une tramos + cierre + mezcla -> MP4 final (fotogramas crudos, sin marcas de tiempo)
cd "$(dirname "$0")/.."
(for i in 0 1 2 3 4 5 6;do ffmpeg -v error -i fin/p$i.mkv -fps_mode passthrough -vf "scale=in_color_matrix=bt709:out_color_matrix=bt709:in_range=tv:out_range=tv,format=yuv420p" -f rawvideo - </dev/null;done
 ffmpeg -v error -i assets/cierre.mp4 -fps_mode passthrough -pix_fmt yuv420p -f rawvideo - </dev/null) |
ffmpeg -v error -y -f rawvideo -pix_fmt yuv420p -s 1080x1920 -framerate 30 -i - -i audio/mix.wav -map 0:v -map 1:a -vf "setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709,setsar=1" -c:v libx264 -profile:v high -level 4.2 -preset medium -crf 18 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:a aac -b:a 320k -ar 48000 -movflags +faststart CapitalCurioso_Navidad.mp4
