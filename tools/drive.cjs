// Pictures from the driver's side of the game: node tools/drive.cjs OUT.jpg km,camera,seconds ...
const { chromium } = require('playwright-core'), fs = require('fs');
(async () => {
  const [out, ...S] = process.argv.slice(2), [W, H] = (process.env.SIZE || '1280x720').split('x').map(Number), b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), shots = [];
  for (const s of S) {
    const [km, cam = 0, sec = 0] = s.split(',').map(Number), p = await b.newPage({ viewport: { width: W, height: H } }), t = Date.now(); p.on('pageerror', (e) => console.log('ERR', e.message.slice(0, 300)));
    await p.addInitScript((c) => localStorage.setItem('drum.cam', c), String(cam));
    await p.goto(`${process.env.URL_ || 'http://localhost:4179/'}?still&km=${km}&lang=ro`); await p.waitForFunction(() => window.drum?.state === 'menu', null, { timeout: 120000 });
    await p.evaluate((n) => { drum.hold = true; for (let i = 0; i < n * 120; i++) { const c = drum.car, r = drum.route, a = r.beside(c.d + 9 + Math.abs(c.u) * .75, 1.7, {}), want = Math.atan2(a.x - c.x, -(a.z - c.z)); let e = want - c.yaw; e = Math.atan2(Math.sin(e), Math.cos(e)); c.step(1 / 120, { steer: Math.max(-1, Math.min(1, e * 3.2)), gas: c.kmh < 75 ? 1 : 0, brake: 0, analog: true }); } }, sec);
    await p.evaluate(() => { drum.hold = false; document.getElementById('go').click(); drum.drive = { gas: 0, brake: 0, steer: 0 }; requestAnimationFrame(() => {}); }); await p.evaluate(() => { drum.car.step = () => {}; drum.kick?.(); });
    try { await p.waitForFunction(() => drum.ready, null, { timeout: 170000, polling: 400 }); } catch { console.log('slow', s); }
    shots.push(Buffer.from((await p.evaluate(() => { drum.hold = true; return document.getElementById('view').toDataURL('image/jpeg', .93); })).split(',')[1], 'base64')); console.log(s, ((Date.now() - t) / 1000).toFixed(0) + 's', await p.evaluate(() => JSON.stringify({ d: Math.round(drum.car.d), off: +drum.car.off.toFixed(1), kmh: Math.round(drum.car.kmh), ...drum.renderer.info.render }))); await p.close();
  }
  const q = await b.newPage({ viewport: { width: W, height: H * shots.length } }); await q.setContent(`<body style="margin:0">${shots.map((x) => `<img style="display:block;width:${W}px;height:${H}px" src="data:image/jpeg;base64,${x.toString('base64')}">`).join('')}`); await q.waitForTimeout(300); await q.screenshot({ path: out, type: 'jpeg', quality: 88 }); await b.close();
})();
