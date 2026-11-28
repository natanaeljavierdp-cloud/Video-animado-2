// usage: node render.js snap out_dir t1 t2 ...   |  node render.js video startFrame endFrame out.mp4
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
(async () => {
  const [mode, ...a] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--font-render-hinting=none', '--allow-file-access-from-files'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('pageerror', e => console.error('PAGEERR', e.message));
  await page.goto('file://' + path.resolve(__dirname, 'index.html'));
  await page.evaluate(() => window.READY);
  if (mode === 'snap') {
    const out = a[0];
    for (const t of a.slice(1)) {
      await page.evaluate(t => render(t), +t);
      await page.screenshot({ path: `${out}/f_${(+t).toFixed(2)}.png` });
    }
  } else {
    const [s, e, out] = [+a[0], +a[1], a[2]];
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', '30', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = s; f < e; f++) {
      await page.evaluate(t => render(t), f / 30);
      const buf = await page.screenshot({ type: 'jpeg', quality: 93 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (f % 150 === 0) console.log('frame', f);
    }
    ff.stdin.end();
    await new Promise(r => ff.on('close', r));
  }
  await browser.close();
})();
