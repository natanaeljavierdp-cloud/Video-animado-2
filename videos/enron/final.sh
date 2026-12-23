set -e
cd /tmp/claude-0/s/393736306516/scratchpad
until grep -q "== FIN3" work/run4.log; do sleep 3; done
python3 - <<'P'
import cv2,sys
b=[]
for i in range(1302):
    q=cv2.imread('fr/%05d.png'%i)
    if q is None or q.shape!=(1920,1080,3) or q.std()<1: b.append(i)
print('fotogramas malos',b)
P
for a in 0 326 652 978; do b=$((a+326)); [ $b -gt 1302 ] && b=1302; python3 src/comp.py $a $b work/seg_$a.mkv; done
for a in 0 326 652 978; do echo "file 'seg_$a.mkv'"; done > work/seg.txt
ffmpeg -v error -y -f concat -safe 0 -i work/seg.txt -i work/mezcla.wav -i in/cierre_dinero_sin_filtro.mp4 -filter_complex "[0:v]setsar=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[a];[2:v]fps=24,setsar=1,scale=1080:1920,format=yuv420p[b];[1:a]aresample=48000,aformat=channel_layouts=stereo:sample_fmts=fltp[c];[2:a]aresample=48000,aformat=channel_layouts=stereo:sample_fmts=fltp[d];[a][c][b][d]concat=n=2:v=1:a=1[v][s]" -map "[v]" -map "[s]" -c:v libx264 -preset slow -crf 18 -profile:v high -level 4.2 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 320k -ar 48000 -movflags +faststart work/final.mp4
echo "== FINAL OK"
