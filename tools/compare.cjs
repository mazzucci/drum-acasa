// Puts the game's camera where real street photos were taken, and lays the two side by side.
// node tools/compare.cjs OUT.jpg km km km ...   (needs `npx vite preview --port 4179` and playwright-core)
const { chromium } = require('playwright-core'), fs = require('fs'), path = require('path');
const LAB = process.env.LAB || '/mnt/data/projects/drum-acasa/work/lab/full/', URL_ = process.env.URL_ || 'http://localhost:4179/';
(async () => {
  const [out, ...kms] = process.argv.slice(2), P = JSON.parse(fs.readFileSync(LAB + 'photos.json')).filter((p) => p.seq === '8795' && fs.existsSync(`${LAB}ph/8795/${String(p.i).padStart(5, '0')}.jpg`));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), rows = [];
  const p = await b.newPage({ viewport: { width: 960, height: 717 } }); p.on('pageerror', (e) => console.log('ERR', e.message.slice(0, 300))); p.on('console', (m) => /error|warn/i.test(m.type()) && !/GPU stall|GL Driver|useProgram/.test(m.text()) && console.log(m.text().slice(0, 900)));
  for (const k of kms) {
    const f = P.reduce((a, q) => (Math.abs(q.d - k * 1000) < Math.abs(a.d - k * 1000) ? q : a)), t = Date.now();
    await p.goto(`${URL_}?photo=${(f.d / 1.0007).toFixed(1)},1.6${process.env.EXTRA || ''}`); 
    try { await p.waitForFunction(() => window.drum?.ready && drum.frame > 1, null, { timeout: 150000, polling: 500 }); } catch (e) { console.log('slow', k, await p.evaluate(() => [window.drum?.frame, window.drum?.pending, window.drum?.state])); }
    const s = Buffer.from((await p.evaluate(() => { drum.hold = true; return document.getElementById('view').toDataURL('image/jpeg', .93); })).split(',')[1], 'base64'); rows.push([f, s]); console.log(k, f.d, ((Date.now() - t) / 1000).toFixed(0) + 's', JSON.stringify(await p.evaluate(() => ({ calls: window.drum?.renderer?.info.render.calls, tris: window.drum?.renderer?.info.render.triangles }))));
  }
  const q = await b.newPage({ viewport: { width: 1600, height: 598 * rows.length } }), u = (x) => 'data:image/jpeg;base64,' + x.toString('base64');
  await q.setContent(`<body style="margin:0;background:#111;font:16px sans-serif;color:#fff">${rows.map(([f, s]) => `<div style="display:flex;gap:4px;height:598px;position:relative"><img src="${u(fs.readFileSync(`${LAB}ph/8795/${String(f.i).padStart(5, '0')}.jpg`))}" style="width:798px;height:596px;object-fit:cover"><img src="${u(s)}" style="width:798px;height:596px"><b style="position:absolute;background:#000;padding:3px 7px">km ${(f.d / 1000).toFixed(2)}</b></div>`).join('')}</body>`);
  await q.waitForTimeout(500); await q.screenshot({ path: out, type: 'jpeg', quality: 86 }); await b.close();
})();
