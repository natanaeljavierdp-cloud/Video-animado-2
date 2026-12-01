const {chromium}=require('playwright');const fs=require('fs');
const N=Math.ceil(57.0776*30), W=4;fs.mkdirSync('frames',{recursive:true});
(async()=>{const b=await chromium.launch();
 await Promise.all([...Array(W).keys()].map(async w=>{const p=await b.newPage({viewport:{width:1080,height:1920}});
  p.on('pageerror',e=>console.log('ERR',e.message));
  await p.goto('file://'+process.cwd()+'/index.html');await p.evaluate(()=>window.ready);
  const a=Math.floor(N*w/W),e=Math.floor(N*(w+1)/W);
  for(let f=a;f<e;f++){await p.evaluate(t=>render(t),f/30);await p.screenshot({path:`frames/${String(f).padStart(5,'0')}.jpg`,type:'jpeg',quality:93});
   if(f%200===0)console.log(w,f);}
 }));await b.close();console.log('done',N);})();
