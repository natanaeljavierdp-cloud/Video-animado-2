const { chromium } = require('playwright'); const { spawn } = require('child_process');
const [a,b,out]=[+process.argv[2],+process.argv[3],process.argv[4]]; const FPS=30;
(async()=>{
 const br=await chromium.launch(); const p=await br.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
 p.on('pageerror',e=>console.log('pageerror',e.message));
 await p.goto('http://127.0.0.1:8765/__video/',{waitUntil:'load'}); await p.evaluate(()=>window.ready);
 const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate',String(FPS),'-c:v','png','-i','-','-c:v','libx264','-preset','medium','-crf','6','-pix_fmt','yuv444p',out]);
 for(let f=a;f<b;f++){ await p.evaluate(t=>window.renderAt(t),f/FPS); const buf=await p.screenshot({type:'png'}); if(!ff.stdin.write(buf)) await new Promise(r=>ff.stdin.once('drain',r)); }
 ff.stdin.end(); await new Promise(r=>ff.on('close',r)); await br.close(); console.log('done',out);
})();
