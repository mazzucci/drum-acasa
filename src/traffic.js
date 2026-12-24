// Other people on the road, in both directions, at the speed the bends allow.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const KINDS = [['traffic_sedan', 5, 22, 2.2], ['traffic_suv', 3, 23, 2.2], ['traffic_hatch', 3, 24, 2.1], ['traffic_van', 2, 21, 2.8], ['traffic_estate', 1, 17, 2.2], ['traffic_pickup', 1, 17, 2.2], ['traffic_truck', 2, 18, 9], ['traffic_logs', 1, 16, 8]];
const HUES = [0xb8bcc0, 0xe6e6e2, 0x23262b, 0x7b1f22, 0x2a4468, 0x5c6166, 0x31503c, 0xa9a08c];

export class Traffic {
  constructor(scene, route) { Object.assign(this, { scene, route, cars: [], models: {}, wait: 2 }); const l = new GLTFLoader(); for (const [n] of KINDS) l.loadAsync(`${import.meta.env.BASE_URL}art/${n}.glb`).then((g) => (this.models[n] = g.scene)).catch(() => {}); }
  clear() { this.cars.forEach((c) => this.scene.remove(c.m)); this.cars = []; this.wait = 3; }

  spawn(car, near) {
    const pool = KINDS.filter(([n]) => this.models[n]); if (!pool.length) return;
    let r = Math.random() * pool.reduce((s, k) => s + k[1], 0), k = pool[0]; for (k of pool) if ((r -= k[1]) < 0) break;
    const dir = Math.random() < .62 ? -1 : 1, d = car.d + (dir < 0 ? 480 : 330) + Math.random() * (near ? 100 : 160); if (d > this.route.length - 40 || this.cars.some((c) => Math.abs(c.d - d) < 45)) return;
    const m = this.models[k[0]].clone(), hue = HUES[Math.floor(Math.random() * HUES.length)], wheels = [];
    m.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; if (/^paint/.test(o.material.name)) { o.material = o.material.clone(); o.material.color.setHex(k[0] === 'traffic_van' ? 0xe9e9e6 : hue); } } if (/^wheel/.test(o.name)) wheels.push(o); });
    this.scene.add(m); this.cars.push({ m, d, dir, v: k[2] * (.85 + Math.random() * .25), max: k[2], len: k[3], wheels, spin: 0 });
  }

  step(dt, car) {
    if (this.off) return; this.wait -= dt; if (this.wait < 0 && this.cars.length < 7) { this.spawn(car); this.wait = 2.5 + Math.random() * 7; }
    const p = (this.p ||= {}), q = (this.q ||= {}), { route } = this;
    for (const c of this.cars) {
      route.at(c.d, p); route.at(c.d + c.dir * 26, q); const bend = Math.abs(p.tx * q.tz - p.tz * q.tx) / 26, goal = Math.min(c.max, Math.sqrt(2.6 / Math.max(bend, .002))); let a = (goal - c.v) * .8;
      const gap = (car.d - c.d) * c.dir - c.len - 2.2, inLane = Math.sign(car.off || 1) === c.dir || Math.abs(car.off) < .9; if (inLane && gap > -2 && gap < 45) a = Math.min(a, (Math.max(0, car.u * c.dir) - c.v) * 1.4 - 60 / Math.max(gap, 2) ** 1.5);
      for (const o of this.cars) if (o !== c && o.dir === c.dir) { const g = (o.d - c.d) * c.dir - c.len - o.len; if (g > -3 && g < 30) a = Math.min(a, (o.v - c.v) * 1.2 - 12 / Math.max(g, 1.5)); }
      c.v = Math.max(0, c.v + Math.max(-8, Math.min(2, a)) * dt); c.d += c.v * c.dir * dt; route.beside(c.d, 1.72 * c.dir, p); const s = c.dir; c.x = p.x; c.z = p.z; c.fx = p.tx * s; c.fz = p.tz * s;
      c.m.position.set(p.x, p.y - .034, p.z); c.m.rotation.set(Math.atan(p.grade) * s, -Math.atan2(p.tx * s, -p.tz * s), 0, 'YXZ'); c.spin -= c.v / .32 * dt; for (const w of c.wheels) w.rotation.x = c.spin;
    }
    this.cars = this.cars.filter((c) => { const keep = c.d > car.d - 160 && c.d < car.d + 800 && c.d > 5 && c.d < route.length - 5; if (!keep) this.scene.remove(c.m); return keep; });
  }

  near(car) { const out = []; for (const c of this.cars) if (c.x !== undefined && Math.hypot(c.x - car.x, c.z - car.z) < c.len + 12) for (let a = -c.len * (c.len > 5 ? 1.45 : .75); a <= 1.6; a += 1.5) out.push([c.x + c.fx * a, c.z + c.fz * a]); return out; }
}
