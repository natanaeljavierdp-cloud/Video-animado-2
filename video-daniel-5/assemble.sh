set -e
cd /tmp/claude-0/s/137629965488/scratchpad/v

ffmpeg -v error -y -f concat -safe 0 -i list2.txt -i in/cierre.mp4 -i mix_norm.wav -filter_complex "[0:v]setsar=1,format=yuv420p[a];[1:v]fps=24,scale=1080:1920,setsar=1,format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v]" -map "[v]" -map 2:a -c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p -r 24 -c:a aac -b:a 320k -ar 48000 -movflags +faststart -shortest /home/user/Video-animado-2/la-mano-que-escribio-en-la-pared-daniel-5.mp4
ffprobe -v error -show_entries format=duration,bit_rate:stream=codec_name,profile,width,height,r_frame_rate,bit_rate -of compact /home/user/Video-animado-2/la-mano-que-escribio-en-la-pared-daniel-5.mp4
