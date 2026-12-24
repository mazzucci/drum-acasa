import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { Route } from './route.js';
import { Ground } from './ground.js';
import { Trees } from './trees.js';
import { Roadside } from './roadside.js';
import { Car, CarModel } from './car.js';
import { Traffic } from './traffic.js';
import { Sound } from './sound.js';
import { TEXT } from './text.js';

const $ = (id) => document.getElementById(id), Q = new URLSearchParams(location.search), BASE = import.meta.env.BASE_URL, ART = BASE + 'art/';
const small = Q.has('low') || matchMedia('(pointer: coarse)').matches, photo = Q.get('photo');
const save = { get: (k) => { try { return localStorage.getItem('drum.' + k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem('drum.' + k, v); } catch { /* private window */ } } };
let lang = Q.get('lang') || save.get('lang') || (navigator.language.startsWith('ro') ? 'ro' : 'en');
const T = (k, ...a) => { const v = TEXT[lang][k]; return typeof v === 'function' ? v(...a) : v ?? k; };

const renderer = new THREE.WebGLRenderer({ canvas: $('view'), antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: !!photo || Q.has('still') });
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = +(Q.get('ex') || .82);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
let loads = 1; { const m = THREE.DefaultLoadingManager; m.onStart = (u, a, b) => (loads = b - a); m.onProgress = (u, a, b) => (loads = b - a); m.onLoad = () => (loads = 0); }
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(62, 1, .12, 26000);
let scale = Math.min(devicePixelRatio, small ? 1.5 : 2);
const resize = () => { renderer.setPixelRatio(scale); renderer.setSize(innerWidth, innerHeight, false); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); };
addEventListener('resize', resize); resize();

// The July afternoon sun, from the south-west: the same one that lights the tree pictures.
const SUN = new THREE.Vector3(-.707 * Math.cos(.733), Math.sin(.733), .707 * Math.cos(.733)), haze = new THREE.Color(0xb4c8d8);
scene.fog = new THREE.FogExp2(haze, .000105);
const sun = new THREE.DirectionalLight(0xfff0d8, 4.1); sun.castShadow = !Q.has('noshadow'); sun.shadow.mapSize.setScalar(small ? 1536 : 3072); sun.shadow.bias = -.0004; sun.shadow.normalBias = .06;
const R = 85; Object.assign(sun.shadow.camera, { left: -R, right: R, top: R, bottom: -R, near: 1, far: 420 }); scene.add(sun, sun.target);
{
  // the sun sits at 60 percent of the picture's width; turn the sky until it stands in the south-west
  const turn = Math.atan2(SUN.z, SUN.x) - (.6006 - .5) * Math.PI * 2, sky = new THREE.TextureLoader().load(ART + 'sky.webp'); sky.mapping = THREE.EquirectangularReflectionMapping; sky.colorSpace = THREE.SRGBColorSpace;
  scene.background = sky; scene.backgroundRotation.y = -turn; scene.backgroundIntensity = 1.25; scene.environmentRotation.y = -turn; scene.environmentIntensity = .85;
}

const gltf = new GLTFLoader(), model = (n) => gltf.loadAsync(ART + n).catch((e) => { console.warn(n, e.message); return null; });
const G = (window.drum = { state: 'loading', cam: +(save.get('cam') || 0), start: 0, t: 0 });

const [route, trees, env, kit, houses, monastery, carFile] = await Promise.all([Route.load(BASE + 'route/'), Trees.load(ART, small), new HDRLoader().loadAsync(ART + 'sky-1k.hdr'), model('kit.glb'), model('houses.glb'), model('monastery.glb'), model('car.glb')]);
env.mapping = THREE.EquirectangularReflectionMapping; scene.environment = env;
const ground = new Ground(scene, route, ART), side = new Roadside(scene, route, kit, houses), car = new Car(route), look = new CarModel(carFile), traffic = new Traffic(scene, route), sound = new Sound();
scene.add(look.root); trees.u.fogColor.value.copy(haze); trees.u.fogDensity.value = scene.fog.density; trees.u.eye.value.copy(SUN);
if (monastery) { const p = route.at(route.length), m = monastery.scene; let h = 0; for (const [x, z] of [[-8, -72], [30, -72], [30, -38], [60, -70]]) h += route.ground(p.x + x, p.z + z) / 4; m.position.set(p.x, h + .1, p.z); m.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; } }); m.visible = false; scene.add(m); G.monastery = m; }
Object.assign(G, { route, trees, ground, side, car, look, scene, camera, renderer, traffic });

// ---- Where to start
const STARTS = [[60, 'Ploiești', 'ploiesti'], [22900, 'Vălenii de Munte', 'valeni'], [39900, 'Măneciu', 'maneciu'], [54900, 'Valea Cheii', 'valea']];
const words = () => {
  document.documentElement.lang = lang; document.querySelectorAll('[data-t]').forEach((e) => { const v = T(e.dataset.t); if (e.dataset.t === 'credits') e.innerHTML = v; else e.textContent = v; });
  $('lang').textContent = lang === 'ro' ? 'English' : 'Română'; $('go').textContent = T(G.state === 'loading' ? 'loading' : 'go');
  $('from').replaceChildren(...STARTS.map(([d, n], i) => { const b = document.createElement('button'), s = document.createElement('small'); b.textContent = n; s.textContent = `${((route.length - d) / 1000).toFixed(0)} km`; b.append(s); b.ariaPressed = i === G.start; b.onclick = () => { G.start = i; save.set('start', i); place(d); words(); }; return b; }));
};
$('lang').onclick = () => { lang = lang === 'ro' ? 'en' : 'ro'; save.set('lang', lang); words(); };

function place(d) { car.reset(d); G.t = 0; G.done = false; G.hits = 0; G.passed = null; traffic.clear(); snap = true; }
let snap = true;

// ---- Input
const keys = new Set(), touch = { steer: 0, gas: 0, brake: 0 };
addEventListener('keydown', (e) => { if (e.target.closest?.('button') && (e.code === 'Space' || e.code === 'Enter')) return; keys.add(e.code); if (/Arrow|Space/.test(e.code)) e.preventDefault(); if (e.code === 'KeyC') nextCam(); if (e.code === 'KeyR') recover(); if (e.code === 'Escape') menu(); });
addEventListener('keyup', (e) => keys.delete(e.code)); addEventListener('blur', () => keys.clear());
const hold = (id, k) => { const b = $(id); b.addEventListener('pointerdown', (e) => { b.setPointerCapture(e.pointerId); touch[k] = 1; }); for (const t of ['pointerup', 'pointercancel']) b.addEventListener(t, () => (touch[k] = 0)); };
hold('gas', 'gas'); hold('brake', 'brake');
{ const w = $('wheel'), n = w.firstElementChild, move = (e) => { const r = w.getBoundingClientRect(), v = Math.max(-1, Math.min(1, (e.clientX - r.left - r.width / 2) / (r.width * .4))); touch.steer = Math.sign(v) * Math.abs(v) ** 1.35; n.style.transform = `translateX(${v * r.width * .32}px)`; }; let on = false; w.addEventListener('pointerdown', (e) => { on = true; w.setPointerCapture(e.pointerId); move(e); }); w.addEventListener('pointermove', (e) => on && move(e)); for (const t of ['pointerup', 'pointercancel']) w.addEventListener(t, () => { on = false; touch.steer = 0; n.style.transform = ''; }); }
const input = () => {
  const k = (...c) => (c.some((x) => keys.has(x)) ? 1 : 0), i = { steer: k('ArrowRight', 'KeyD') - k('ArrowLeft', 'KeyA'), gas: k('ArrowUp', 'KeyW'), brake: k('ArrowDown', 'KeyS'), hand: k('Space'), analog: false };
  if (touch.steer || touch.gas || touch.brake) Object.assign(i, { steer: i.steer || touch.steer, gas: Math.max(i.gas, touch.gas), brake: Math.max(i.brake, touch.brake), analog: true });
  const p = navigator.getGamepads?.()[0]; if (p) { const s = Math.abs(p.axes[0]) > .08 ? p.axes[0] : 0; if (s || p.buttons[7]?.value || p.buttons[6]?.value) Object.assign(i, { steer: s, gas: p.buttons[7]?.value || 0, brake: p.buttons[6]?.value || 0, hand: p.buttons[0]?.pressed, analog: true }); }
  return G.drive ? { ...i, ...G.drive } : i;
};
const nextCam = () => { G.cam = (G.cam + 1) % 3; save.set('cam', G.cam); snap = true; }, recover = () => { const d = car.d; car.reset(d); snap = true; };
const menu = () => { G.state = 'menu'; $('start').hidden = false; for (const i of ['hud', 'pads', 'tools']) $(i).hidden = true; };
$('cam').onclick = nextCam; $('back').onclick = recover; $('menu').onclick = menu;
$('go').onclick = () => { sound.start(); if (G.state === 'menu' && G.done) place(STARTS[G.start][0]); G.state = 'drive'; $('start').hidden = true; $('hud').hidden = $('tools').hidden = false; $('pads').hidden = !small; $('go').blur(); };

// ---- Hitting things
function collide(c) {
  const n = route.nearest(c.x, c.z); if (!n) return;
  const f = Math.sin(c.yaw), h = -Math.cos(c.yaw), wall = side.live.get(Math.floor(n.d / 1000))?.userData.wall || [];
  for (const [d0, d1, sg, off] of wall) {
    if (n.d < d0 || n.d >= d1 || Math.sign(n.off) !== sg) continue; const p = route.at(n.d, {}), turn = Math.abs(f * -p.tz + h * p.tx), reach = .82 + turn * 1.35, over = n.dist + reach - off; if (over <= 0 || over > 2.6) continue;
    const nx = -p.tz * sg, nz = p.tx * sg, vx = f * c.u - h * c.v, vz = h * c.u + f * c.v, vn = vx * nx + vz * nz; c.x -= nx * over; c.z -= nz * over; if (vn > 0) bounce(c, nx, nz, vn, .25, .012);
  }
  const round = (x, z, r) => { for (const a of [-1.2, 0, 1.2]) { const dx = x - c.x - f * a, dz = z - c.z - h * a, l = Math.hypot(dx, dz), o = r + .82 - l; if (o > 0 && l) { const nx = dx / l, nz = dz / l, vn = (f * c.u - h * c.v) * nx + (h * c.u + f * c.v) * nz; c.x -= nx * o; c.z -= nz * o; if (vn > 0) { bounce(c, nx, nz, vn, .2, .3); c.r += a * (nx * -h + nz * f) * -vn * .12; } } } };
  for (const t of trees.solid.get(Math.floor(n.d / 1000)) || []) if (Math.abs(t[0] - c.x) < 4 && Math.abs(t[1] - c.z) < 4) round(...t);
  for (const [x, z, ax, az, l, w] of side.live.get(Math.floor(n.d / 1000))?.userData.solid || []) { const dx = c.x - x, dz = c.z - z; if (dx * dx + dz * dz > (l + 4) ** 2) continue; const a = dx * ax + dz * az, b = -dx * az + dz * ax, oa = l + 1 - Math.abs(a), ob = w + 1 - Math.abs(b); if (oa > 0 && ob > 0) { const s = oa < ob ? [ax * Math.sign(a), az * Math.sign(a), oa] : [-az * Math.sign(b), ax * Math.sign(b), ob], vn = -((f * c.u - h * c.v) * s[0] + (h * c.u + f * c.v) * s[1]); c.x += s[0] * s[2]; c.z += s[1] * s[2]; if (vn > 0) bounce(c, -s[0], -s[1], vn, .15, .3); } }
  for (const v of traffic.near(c)) round(v[0], v[1], .95);
}
function bounce(c, nx, nz, vn, e, scrub) {
  const f = Math.sin(c.yaw), h = -Math.cos(c.yaw), j = -(1 + e) * vn, dx = nx * j, dz = nz * j; c.u += dx * f + dz * h; c.v += -dx * h + dz * f; c.u *= 1 - Math.min(.8, scrub * Math.min(vn, 6)); if (vn > 1.6) { sound.hit(vn); G.hits = (G.hits || 0) + 1; G.shake = Math.min(.5, vn / 22); }
}

// ---- Camera, light and words on the screen
const eye = new THREE.Vector3(), aim = new THREE.Vector3(), p = {}, v3 = new THREE.Vector3();
function view(dt) {
  const f = Math.sin(car.yaw), h = -Math.cos(car.yaw), k = car.kmh / 130;
  if (photo) { camera.position.copy(G.shot.eye); camera.lookAt(G.shot.aim); return; }
  if (G.state !== 'drive' && !Q.has('still')) { const a = performance.now() / 9000 + car.yaw + 2.6; eye.set(car.x + Math.sin(a) * 6.2, 0, car.z - Math.cos(a) * 6.2); eye.y = Math.max(route.ground(eye.x, eye.z) + .7, car.y + 1.35); camera.position.copy(eye); camera.lookAt(car.x, car.y + .9, car.z); snap = true; camera.fov = 48; camera.updateProjectionMatrix(); return; }
  const inside = G.cam === 2; look.body.visible = G.cam !== 1; camera.near = inside ? .06 : .15;
  if (G.cam === 0) {
    const s = Math.min(1, dt * 5.5), back = 6.1 + k * 1.3; v3.set(car.x - f * back + h * car.v * .10, car.y + 2.15, car.z - h * back - f * car.v * .10); v3.y = Math.max(v3.y - Math.sin(car.pitch) * back * .75, route.ground(v3.x, v3.z) + .9);
    if (snap) eye.copy(v3); else { eye.lerp(v3, s); const dx = eye.x - car.x, dz = eye.z - car.z, l = Math.hypot(dx, dz), want = back + .6; if (l > want) { eye.x = car.x + dx / l * want; eye.z = car.z + dz / l * want; } }
    aim.set(car.x + f * 5, car.y + 1.05 + Math.sin(car.pitch) * 5, car.z + h * 5); camera.position.copy(eye); camera.up.set(0, 1, 0); camera.lookAt(aim);
  } else {
    look.root.updateMatrixWorld(); const m = look.body.matrixWorld; camera.position.set(inside ? -.36 : 0, inside ? 1.13 : 1.12, inside ? .24 : -.55).applyMatrix4(m); aim.set(inside ? -.33 + car.steer * 1.2 : 0, inside ? 1.0 : .95, -8).applyMatrix4(m); camera.up.set(0, 1, 0).applyQuaternion(look.root.quaternion).lerp(v3.set(0, 1, 0), .4).normalize(); camera.lookAt(aim);
  }
  if (G.shake) { camera.position.y += (Math.random() - .5) * G.shake; G.shake = Math.max(0, G.shake - dt * 1.6); }
  camera.fov = (inside ? 66 : 58) + k * 12 + (camera.aspect < 1 ? 14 : 0); camera.updateProjectionMatrix(); snap = false;
}

function light() {
  const c = camera.position, d = camera.getWorldDirection(v3), t = 2 * R / sun.shadow.mapSize.x * 4; aim.set(c.x + d.x * R * .62, c.y, c.z + d.z * R * .62); aim.x = Math.round(aim.x / t) * t; aim.z = Math.round(aim.z / t) * t; aim.y = Math.round((route.ground(aim.x, aim.z)) / t) * t;
  sun.target.position.copy(aim); sun.position.copy(aim).addScaledVector(SUN, 210); sun.target.updateMatrixWorld();
}

const clock = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`, villages = route.meta.places;
let mapLine;
function drawMap() {
  const c = $('map'), g = c.getContext('2d'), W = c.width, H = c.height; if (!mapLine) { let a = 1e9, b = -1e9, e = 1e9, q = -1e9; const P = []; for (let d = 0; d <= route.length; d += 100) { route.at(d, p); P.push([p.x, p.z]); a = Math.min(a, p.x); b = Math.max(b, p.x); e = Math.min(e, p.z); q = Math.max(q, p.z); } const s = Math.min((W - 40) / (b - a), (H - 24) / (q - e)); mapLine = P.map(([x, z]) => [(x - (a + b) / 2) * s + W / 2, (z - (e + q) / 2) * s + H / 2]); }
  g.clearRect(0, 0, W, H); const line = (n, col, w) => { g.beginPath(); mapLine.slice(0, n).forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.strokeStyle = col; g.lineWidth = w; g.lineJoin = 'round'; g.stroke(); };
  line(1e9, '#0008', 9); line(1e9, '#fff', 4); const i = Math.min(mapLine.length - 1, Math.floor(car.d / 100)); line(i + 1, '#e8c33c', 5); g.beginPath(); g.arc(...mapLine[i], 8, 0, 7); g.fillStyle = '#e8c33c'; g.fill(); g.strokeStyle = '#111'; g.lineWidth = 3; g.stroke();
}
let toastEnd = 0;
const toast = (t) => { $('toast').textContent = t; $('toast').classList.add('on'); toastEnd = performance.now() + 2600; };
function hud() {
  $('speed').textContent = Math.round(car.kmh); $('gear').textContent = car.u < -.4 ? 'R' : car.gear; $('time').textContent = clock(G.t); $('left').textContent = T('left', ((route.length - car.d) / 1000).toFixed(1));
  let at = null; for (const v of villages) if (Math.abs(v[0] - car.d) < 1100 && (!at || Math.abs(v[0] - car.d) < Math.abs(at[0] - car.d))) at = v; $('place').textContent = at ? at[1] : 'DN1A'; if (at && at[1] !== G.passed) { G.passed = at[1]; toast(at[1]); }
  if (performance.now() > toastEnd) $('toast').classList.remove('on'); drawMap();
  if (!G.done && car.d > route.length - 30) { G.done = true; const k = 'best.' + STARTS[G.start][2], best = +save.get(k) || 0; if (!best || G.t < best) save.set(k, G.t); toastEnd = performance.now() + 9e3; $('toast').textContent = T('arrived', clock(G.t)); $('toast').classList.add('on'); toastEnd = performance.now() + 9000; }
}

// ---- The loop
let last = performance.now(), acc = 0, frames = 0, slow = 0, tick = 0;
function frame(now) {
  const dt = Math.min(.1, (now - last) / 1000); last = now;
  if (G.state === 'drive') { acc += dt; const i = input(); while (acc >= 1 / 120) { car.step(1 / 120, i, collide); acc -= 1 / 120; } if (!G.done) G.t += dt; traffic.step(dt, car); }
  const d = photo ? G.shot.d : car.d, x = photo ? G.shot.eye.x : car.x, z = photo ? G.shot.eye.z : car.z;
  look.place(car); view(dt); light(); G.pending = ground.update(x, z, d, photo ? 40 : 1); side.update(d); trees.update(scene, route, d, true); trees.u.time.value = now / 1000;
  if (G.monastery) G.monastery.visible = d > route.length - 2600;
  if (!(tick++ % 6) && G.state === 'drive') { hud(); sound.update(car, false); } else if (G.state !== 'drive') sound.update(car, true);
  if (photo && !(G.ready = G.pending === 0 && loads === 0 && ground.strips.size > 5 && [...trees.live.values()].every(Boolean) && trees.weeds.size > 4 && [0, 1, 2].every((k) => side.live.has(Math.floor(d / 1000) + k) || (Math.floor(d / 1000) + k) * 1000 > route.length))) { setTimeout(() => frame(performance.now()), 20); return; }
  renderer.render(scene, camera);
  // a slow machine gets fewer pixels, not fewer things
  if (!photo && !Q.has('still') && G.state === 'drive') { frames++; slow += dt; if (frames === 90) { const f = frames / slow; if (f < 42 && scale > .8) { scale *= .85; resize(); } frames = 0; slow = 0; } }
  if (Q.has('still') && G.pending === 0 && loads === 0 && trees.weeds.size > 4 && [...trees.live.values()].every(Boolean) && side.live.size > 2) G.ready = true;
  G.frame = (G.frame || 0) + 1; if (!G.hold) requestAnimationFrame(frame);
}

if (photo) {   // the game's camera, where a real street photo was taken: ?photo=meters,offset
  const [d, off = 1.6] = photo.split(',').map(Number), a = route.beside(d, off), b = route.beside(d + 14, off * .8, {}); G.shot = { d, eye: new THREE.Vector3(a.x, a.y + 1.42, a.z), aim: new THREE.Vector3(b.x, 0, b.z) }; G.shot.aim.y = b.y + 1.34; look.root.visible = false; $('start').hidden = true; camera.fov = 52; resize(); car.reset(d); traffic.off = true;
}
G.start = Math.min(+(save.get('start') ?? 2), STARTS.length - 1); if (!photo) place(Q.has('km') ? +Q.get('km') * 1000 : STARTS[G.start][0]);
for (let i = 0; i < 6; i++) ground.update(photo ? G.shot.eye.x : car.x, photo ? G.shot.eye.z : car.z, photo ? d0() : car.d, 2);
function d0() { return G.shot.d; }
G.kick = () => requestAnimationFrame(frame); G.state = 'menu'; $('go').disabled = false; words(); G.kick();
