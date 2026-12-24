// The car: a two-axle model with tire slip, weight on springs, gears and the slope of the real road.
import * as THREE from 'three';

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const GEARS = [0, 3.6, 2.15, 1.42, 1.0], FINAL = 3.78, WHEEL = .289, A = 1.16, B = 1.28, MASS = 990;

export class Car {
  constructor(route) { this.route = route; this.reset(0); }

  reset(d) {
    const p = this.route.beside(d, 1.7);
    Object.assign(this, { x: p.x, z: p.z, yaw: Math.atan2(p.tx, -p.tz), u: 0, v: 0, r: 0, steer: 0, gear: 1, rpm: 800, shift: 0, y: p.y, pitch: 0, roll: 0, hop: 0, hopV: 0, sp: 0, sr: 0, spV: 0, srV: 0, spin: 0, d, off: 1.7, surface: 'road', slip: 0, bump: 0, throttle: 0, brake: 0 });
    this.settle(1);
  }

  get kmh() { return Math.abs(this.u) * 3.6; }

  settle(k) {
    const f = Math.sin(this.yaw), g = -Math.cos(this.yaw), gr = (a, b) => this.route.ground(this.x + f * a - g * b, this.z + g * a + f * b);
    const F = (gr(1.22, -.6) + gr(1.22, .6)) / 2, R = (gr(-1.22, -.6) + gr(-1.22, .6)) / 2, l = (gr(1, -.66) + gr(-1, -.66)) / 2, r = (gr(1, .66) + gr(-1, .66)) / 2;
    this.y += ((F + R) / 2 - this.y) * k; this.pitch += (Math.atan2(F - R, 2.44) - this.pitch) * k; this.roll += (Math.atan2(l - r, 1.32) - this.roll) * k;
  }

  step(dt, input, world) {
    const { route } = this, n = route.nearest(this.x, this.z);
    let grip = .55, drag = 5;
    this.surface = 'grass';
    if (n) {
      this.d = n.d; this.off = n.off; const half = route.at(n.d, this.tmp ||= {}).w / 2;
      if (n.dist < half + .1) { this.surface = 'road'; grip = .92; drag = 0; } else if (n.dist < half + 1.4) { this.surface = 'gravel'; grip = .66; drag = 1.6; }
    }
    const speed = Math.hypot(this.u, this.v), fwd = this.u >= -.3;
    this.throttle += clamp((input.gas || 0) - this.throttle, -dt * 6, dt * 4); this.brake += clamp((input.brake || 0) - this.brake, -dt * 9, dt * 7);
    let gas = this.throttle, brake = this.brake, reverse = false;
    if (input.brake && this.u < .6 && !input.gas) { reverse = true; gas = this.brake; brake = 0; } else if (input.gas && this.u < -.6) { brake = this.throttle; gas = 0; }
    const lock = .56 / (1 + (speed / 13) ** 1.55) + .018, target = clamp(input.steer || 0, -1, 1) * lock, rate = input.analog ? 3.2 : 1.35;
    this.steer += clamp(target - this.steer, -dt * rate * (Math.abs(target) < Math.abs(this.steer) ? 1.7 : 1), dt * rate * (Math.abs(target) < Math.abs(this.steer) ? 1.7 : 1));

    // engine and gearbox
    const ratio = GEARS[this.gear] * FINAL; this.rpm += (clamp(Math.abs(this.u) / WHEEL * ratio * 9.55, 850 + gas * 1500 * (speed < 5 ? 1 : 0), 6200) - this.rpm) * Math.min(1, dt * 12);
    this.shift = Math.max(0, this.shift - dt);
    if (!this.shift && !reverse) { if (this.rpm > 4300 + gas * 1100 && this.gear < 4) { this.gear++; this.shift = .32; } else if (this.gear > 1 && Math.abs(this.u) / WHEEL * GEARS[this.gear - 1] * FINAL * 9.55 < 2500 + gas * 1500) { this.gear--; this.shift = .22; } }
    const q = this.rpm / 5200, torque = 112 * (1.05 - .55 * (q - .55) ** 2 * 2.4) * (this.rpm > 6000 ? 0 : 1);
    let drive = this.shift > .08 ? 0 : reverse ? -3200 * gas * clamp(1 + this.u / 7, 0, 1) : torque * ratio / WHEEL * .88 * gas * 1.18;
    drive -= !gas && Math.abs(this.u) > 2 ? Math.sign(this.u) * 22 * GEARS[this.gear] * 6 : 0;

    const g = 9.81, slope = Math.sin(this.pitch), NF = MASS * g * B / (A + B), NR = MASS * g * A / (A + B), moving = Math.max(Math.abs(this.u), 2.2);
    const aF = Math.atan2(this.v + A * this.r, moving) - this.steer * (fwd ? 1 : -1), aR = Math.atan2(this.v - B * this.r, moving), tire = (a, N, m) => -m * N * Math.sin(1.35 * Math.atan(9.5 * a));
    const hand = input.hand ? 1 : 0, muR = grip * (hand ? .5 : 1), FF = tire(aF, NF, grip * .97), FR = tire(aR, NR, muR * 1.03);
    const stop = Math.min(brake * 9200 + hand * 2600, grip * MASS * g) * Math.sign(this.u) * clamp(Math.abs(this.u) * 2, 0, 1);
    const Fx = clamp(drive, -grip * NF * 1.15, grip * NF * 1.15) - stop - .47 * this.u * Math.abs(this.u) - (130 + drag * 210) * clamp(this.u, -1, 1) - MASS * g * slope;
    const ax = Fx / MASS - Math.abs(FF * Math.sin(this.steer)) / MASS * Math.sign(this.u), ay = (FF * Math.cos(this.steer) + FR) / MASS;
    this.u += (ax + this.v * this.r) * dt; this.v += (ay - this.u * this.r) * dt; this.r += (A * FF * Math.cos(this.steer) - B * FR) / 1500 * dt;
    if (speed < 3) { const k = Math.min(1, dt * 9 * (1 - speed / 3) + dt * 2), r0 = this.u * Math.tan(this.steer) / 2.44; this.r += (r0 - this.r) * k; this.v += (-this.v) * k; if (!gas && !reverse && Math.abs(this.u) < .25 && (brake > .1 || Math.abs(slope) < .03)) this.u *= 1 - Math.min(1, dt * 8); }
    this.slip = Math.max(Math.abs(aR), Math.abs(aF)) * clamp(speed / 6, 0, 1);
    this.yaw += this.r * dt; const f = Math.sin(this.yaw), h = -Math.cos(this.yaw);
    this.x += (f * this.u - h * this.v) * dt; this.z += (h * this.u + f * this.v) * dt; this.spin += this.u / WHEEL * dt;
    this.settle(Math.min(1, dt * 14)); world?.(this);

    // the soft suspension of the time
    const rough = this.surface === 'road' ? .05 : this.surface === 'gravel' ? .35 : .8, shake = (Math.sin(this.d * 2.1) + Math.sin(this.d * 5.3 + 1)) * rough * clamp(speed / 14, 0, 1.3);
    this.spV += (-this.sp * 62 - this.spV * 7 - ax * .30 + shake * 1.1) * dt; this.sp += this.spV * dt;
    this.srV += (-this.sr * 58 - this.srV * 6.4 + ay * .62 + shake * .9 * Math.sin(this.d)) * dt; this.sr += this.srV * dt;
    this.hopV += (-this.hop * 190 - this.hopV * 13 + shake * 9) * dt; this.hop += this.hopV * dt;
  }
}

// Turns the loaded model into something that can roll, steer and brake.
export class CarModel {
  constructor(gltf, hue = null) {
    this.root = new THREE.Group(); this.body = new THREE.Group(); this.root.add(this.body); this.wheels = {}; this.node = {};
    for (const c of [...gltf.scene.children]) { this.node[c.name] = c; if (c.name.startsWith('wheel')) { const hub = new THREE.Group(); hub.position.copy(c.position); c.position.set(0, 0, 0); hub.add(c); this.root.add(hub); this.wheels[c.name.slice(6)] = [hub, c]; } else this.body.add(c); }
    this.root.traverse((m) => { if (!m.isMesh) return; m.castShadow = true; m.receiveShadow = true; if (m.material.name.startsWith('paint')) { if (hue !== null) m.material.color.setHex(hue); m.material.envMapIntensity = .9; } if (/glass/i.test(m.material.name) || m.parent?.name === 'glass' || m.name.startsWith('glass')) { m.castShadow = false; m.material.transparent = true; m.material.depthWrite = false; if (m.material.opacity > .5) m.material.opacity = .32; } });
    this.lamp = []; this.node.lights_brake?.traverse((m) => { if (m.isMesh && /brake|red/i.test(m.material.name + m.name)) { m.material = m.material.clone(); this.lamp.push(m.material); } });
    this.wheelRest = this.node.steering_wheel?.quaternion.clone();
  }

  place(c) {
    const e = new THREE.Euler(c.pitch, -c.yaw, -c.roll, 'YXZ'); this.root.position.set(c.x, c.y, c.z); this.root.quaternion.setFromEuler(e);
    this.body.rotation.set(c.sp, 0, c.sr); this.body.position.y = c.hop * .25;
    for (const [k, [hub, w]] of Object.entries(this.wheels)) { hub.rotation.y = k[0] === 'f' ? -c.steer : 0; w.rotation.x = -c.spin; }
    this.lamp.forEach((m) => { m.emissive?.setRGB(1, .05, .02); m.emissiveIntensity = c.brake > .05 && c.u > -.3 ? 2.2 : .08; });
    if (this.wheelRest) this.node.steering_wheel.quaternion.copy(this.wheelRest).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -c.steer * 9));
  }
}
