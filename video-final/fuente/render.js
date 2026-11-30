const {chromium}=require('playwright');const fs=require('fs');const {spawn}=require('child_process');
const N=1773, K=4, [w]=process.argv.slice(2).map(Number);
(async()=>{
 const a=Math.floor(N*w/K), b=Math.floor(N*(w+1)/K);
 const br=await chromium.launch();const p=await br.newPage({viewport:{width:1080,height:1920}});
 await p.goto('file://'+process.cwd()+'/anim.html');
 await p.evaluate(s=>setSubs(s),JSON.parse(fs.readFileSync('subs.json')));
 const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate','30','-c:v','mjpeg','-i','-','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-r','30',`part${w}.mp4`],{stdio:['pipe','inherit','inherit']});
 for(let f=a;f<b;f++){await p.evaluate(t=>render(t),f/30);const buf=await p.screenshot({type:'jpeg',quality:94});
   if(!ff.stdin.write(buf)) await new Promise(r=>ff.stdin.once('drain',r));
   if(f%100==0) console.log(`w${w} ${f}/${b}`);}
 ff.stdin.end(); await new Promise(r=>ff.on('close',r)); await br.close(); console.log(`w${w} done`);
})();
