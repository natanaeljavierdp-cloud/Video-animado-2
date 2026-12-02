// uso: node render.js preview t1 t2 ...  |  node render.js seg <idx> <start_frame> <end_frame> <out.mp4>
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const FPS = 30;
(async () => {
  const [mode, ...args] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--allow-file-access-from-files', '--force-color-profile=srgb', '--disable-lcd-text'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.resolve(__dirname, 'index.html'));
  await page.evaluate(() => window.init());
  if (mode === 'preview') {
    const outDir = process.env.OUT || '.';
    for (const t of args) { await page.evaluate(t => render(t), +t); await page.evaluate(() => new Promise(r => requestAnimationFrame(() => r())));
      await page.screenshot({ path: `${outDir}/p_${t}.png` }); }
  } else {
    const [, f0, f1, out] = args;
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'png', '-i', '-',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '6', '-pix_fmt', 'yuv444p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = +f0; f < +f1; f++) {
      await page.evaluate(t => render(t), f / FPS);
      const buf = await page.screenshot({ type: 'png' });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (f % 100 === 0) console.error(`seg ${args[0]} frame ${f}`);
    }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
  }
  await browser.close();
})();
