const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
const [,,outDir,start,end,step,list]=process.argv;
(async()=>{const b=await chromium.launch();const pg=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
await pg.goto('file://'+path.resolve(__dirname,'index.html'));await pg.evaluate(()=>document.fonts.ready);await pg.waitForTimeout(300);
const frames=list?list.split(',').map(Number):[];if(!list)for(let f=+start;f<+end;f+=+(step||1))frames.push(f);
for(const f of frames){const t=list?f:f/30;await pg.evaluate(t=>render(t),t);
 await pg.screenshot({path:path.join(outDir,list?`t_${t}.png`:`f${String(f).padStart(5,'0')}.jpg`),type:list?'png':'jpeg',quality:list?undefined:94});}
await b.close();})();
