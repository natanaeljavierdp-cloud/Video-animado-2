// Genera favicon, íconos y la imagen Open Graph a partir del logotipo ("S" dorada en
// cuadrado azul marino). Uso opcional (no forma parte del build):
//   node scripts/generate-images.mjs
// Requiere Playwright con Chromium instalado (npm i -D playwright && npx playwright install chromium).
import { writeFile } from 'node:fs/promises';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

// Usa Playwright del proyecto o, si no está, el global (NODE_PATH=$(npm root -g)).
let pw;
try { pw = await import('playwright'); } catch { pw = createRequire(import.meta.url)('playwright'); }
const { chromium } = pw;

const pub = join(dirname(fileURLToPath(import.meta.url)), '..', 'public');
const FONT = `<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600&family=Montserrat:wght@500;600&display=block">`;
const mark = (size, inner = true) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="${size}" height="${size}"><rect width="64" height="64" fill="#0B1F3A"/>${inner ? '<rect x="4" y="4" width="56" height="56" fill="none" stroke="#C9A45C" stroke-width="1.2"/>' : ''}<text x="32" y="47" text-anchor="middle" font-family="'Cormorant Garamond', Georgia, serif" font-size="46" font-weight="600" fill="#C9A45C">S</text></svg>`;

const browser = await chromium.launch();
const page = await browser.newPage();
const shot = async (html, w, h, type = 'png') => {
  await page.setViewportSize({ width: w, height: h });
  await page.setContent(`<!doctype html><html><head>${FONT}<style>html,body{margin:0;width:${w}px;height:${h}px;overflow:hidden}</style></head><body>${html}</body></html>`, { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  return page.screenshot({ type, ...(type === 'jpeg' ? { quality: 88 } : {}) });
};

await writeFile(join(pub, 'assets/favicon-192.png'), await shot(mark(192), 192, 192));
await writeFile(join(pub, 'assets/logo-512.png'), await shot(mark(512), 512, 512));
await writeFile(join(pub, 'assets/apple-touch-icon.png'), await shot(mark(180), 180, 180));
const png32 = await shot(mark(32, false), 32, 32);
// favicon.ico con una imagen PNG de 32×32 dentro
const ico = Buffer.alloc(22);
ico.writeUInt16LE(0, 0); ico.writeUInt16LE(1, 2); ico.writeUInt16LE(1, 4);
ico.writeUInt8(32, 6); ico.writeUInt8(32, 7); ico.writeUInt16LE(1, 10); ico.writeUInt16LE(32, 12);
ico.writeUInt32LE(png32.length, 14); ico.writeUInt32LE(22, 18);
await writeFile(join(pub, 'favicon.ico'), Buffer.concat([ico, png32]));
await writeFile(join(pub, 'favicon.svg'), mark(64).replace(/font-family="[^"]*"/, 'font-family="Georgia, serif"'));

const og = `<div style="width:1200px;height:630px;box-sizing:border-box;background:radial-gradient(ellipse at 75% 30%,#17345e,#0B1F3A 65%);display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:Montserrat,sans-serif;position:relative">
  <div style="position:absolute;inset:28px;border:1px solid rgba(201,164,92,.5)"></div>
  <div style="display:flex;align-items:center;gap:34px">${mark(150)}
    <div><div style="font-family:'Cormorant Garamond',serif;font-weight:600;font-size:86px;letter-spacing:.1em;color:#fff;line-height:1">SANDOVAL LEGAL</div>
    <div style="font-size:22px;letter-spacing:.5em;color:#C9A45C;margin-top:14px">SOLUCIÓN JURÍDICA</div></div></div>
  <div style="display:flex;align-items:center;gap:16px;margin:44px 0 30px;width:300px"><span style="flex:1;height:1px;background:#C9A45C"></span><i style="width:12px;height:12px;border:1px solid #C9A45C;transform:rotate(45deg)"></i><span style="flex:1;height:1px;background:#C9A45C"></span></div>
  <div style="font-size:24px;letter-spacing:.22em;color:rgba(255,255,255,.85)">ABOGADO EN PUERTO PLATA · CONSULTA GRATIS</div>
</div>`;
await writeFile(join(pub, 'assets/og-image.jpg'), await shot(og, 1200, 630, 'jpeg'));
await browser.close();
console.log('✔ Imágenes generadas en public/');
