const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
const mode=process.argv[2];const W=__dirname;
const subs=JSON.parse(fs.readFileSync(W+'/subs.json'));
(async()=>{
 const br=await chromium.launch({args:['--allow-file-access-from-files']});
 async function mk(){const p=await br.newPage({viewport:{width:1080,height:1920}});await p.goto('file://'+W+'/scene.html');await p.evaluate(s=>setSubs(s),subs);await p.evaluate(()=>document.fonts.ready);
   p.on('pageerror',e=>console.error('ERR',e.message));return p}
 if(mode==='preview'){const p=await mk();const ts=process.argv.slice(3).map(Number);
   for(const t of ts){await p.evaluate(t=>renderAt(t),t);await p.screenshot({path:`${W}/prev/p_${t}.jpg`,type:'jpeg',quality:80});}
 } else {const total=+process.argv[3];const NW=4;fs.mkdirSync(W+'/frames',{recursive:true});
   await Promise.all([...Array(NW).keys()].map(async k=>{const p=await mk();const a=Math.floor(total*k/NW),b=Math.floor(total*(k+1)/NW);
     for(let i=a;i<b;i++){await p.evaluate(t=>renderAt(t),i/30);await p.screenshot({path:`${W}/frames/f${String(i).padStart(5,'0')}.jpg`,type:'jpeg',quality:93});if(i%200==0)console.log(i)}}));}
 await br.close();})();
