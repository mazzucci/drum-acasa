// Plays for a moment as a person would, on a desktop and on a phone, and fails on any error.
const { chromium, devices } = require('playwright-core');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); let bad = 0;
  for (const phone of process.env.ONLY ? [process.env.ONLY === 'phone'] : [false, true]) {
    const c = await b.newContext(phone ? { ...devices['Pixel 7 landscape'], deviceScaleFactor: 1, viewport: { width: 480, height: 230 } } : { viewport: { width: 480, height: 270 } }), p = await c.newPage(); p.on('pageerror', (e) => { bad++; console.log('ERR', e.message); }); p.on('response', (r) => r.status() >= 400 && (bad++, console.log(r.status(), r.url())));
    await p.goto((process.env.URL_ || 'http://localhost:4179/') + '?lang=ro'); await p.waitForFunction(() => window.drum?.state === 'menu', null, { timeout: 170000 }); await p.waitForFunction(() => drum.frame > 2, null, { timeout: 170000 });
    await p.evaluate(() => document.getElementById('go').click());
    const at = () => p.evaluate(() => ({ state: drum.state, d: +drum.car.d.toFixed(1), kmh: +drum.car.kmh.toFixed(1), off: +drum.car.off.toFixed(2), steer: +drum.car.steer.toFixed(3), t: +drum.t.toFixed(1), hud: !document.getElementById('hud').hidden, pads: !document.getElementById('pads').hidden, place: document.getElementById('place').textContent, left: document.getElementById('left').textContent, cars: drum.traffic.cars.length, frames: drum.frame }));
    const s0 = await at(); await p.evaluate((ph) => { const fire = (id, t) => document.getElementById(id).dispatchEvent(new PointerEvent(t, { pointerId: 1, bubbles: true, clientX: 60, clientY: 200 })); HTMLElement.prototype.setPointerCapture = () => {}; if (ph) fire('gas', 'pointerdown'); else dispatchEvent(new KeyboardEvent('keydown', { code: 'ArrowUp' })); }, phone);
    await p.waitForFunction((t) => drum.t > t + 4, s0.t, { timeout: 240000 }); const s1 = await at(); console.log(phone ? 'phone' : 'desktop', JSON.stringify(s0), JSON.stringify(s1)); if (!(s1.d > s0.d + 5 && s1.hud && s1.pads === phone)) { bad++; console.log('did not drive'); } await c.close();
  }
  await b.close(); console.log(bad ? 'FAILED' : 'OK'); process.exit(bad ? 1 : 0);
})();
