// Guardrails, walls, fences, poles, signs, houses, side roads and water, one kilometer at a time.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { ribbon } from './ground.js';

const PITCH = { bridge_rail_yellow: 3 };
const BARRIER = { rail_yellow: .6, rail_steel: .6, parapet_stone: 1, parapet_blocks: .9, posts_white: .8, barrier_concrete: .8, bridge_rail_yellow: 1, bridge_rail_steel: .8 };
const SIGN = { chevron_right: 'sign_chevron_right', chevron_left: 'sign_chevron_left', curve_warning: 'sign_curve', speed_40: 'sign_speed_40', speed_50: 'sign_speed_50', no_overtaking: 'sign_no_overtaking', end_of_restriction: 'sign_end', village_entry: 'sign_village', village_exit: 'sign_village', km_stone: 'km_stone', bus_stop: 'bus_stop' };
const WALL = { white: 0xe4e0d4, cream: 0xe2d2a8, yellow: 0xe0b557, orange: 0xd98a4e, pink: 0xd9a08c, green: 0xa9b98a, blue: 0x9fb4c4, gray: 0xb3b0a8, brown_wood: 0x7a5236, stone: 0x9a9184, brick: 0xa8614a };
const ROOF = { red_tile: 0x9c3a2a, brown_tile: 0x6e4231, dark_metal: 0x4b4744, rusty_metal: 0x8a5a41, gray_metal: 0x9a9c9c, green_metal: 0x4b6a55, blue_metal: 0x4f6a86, asbestos_gray: 0x8e8b84 };
const pick = (l, r) => l[Math.floor(r * l.length) % l.length];
const rand = (x, z) => { const v = Math.sin(x * 12.9898 + z * 78.233) * 43758.5453; return v - Math.floor(v); };

function parts(gltf, mark) {
  const out = {};
  for (const node of gltf.scene.children) {
    node.updateWorldMatrix(true, true); const g = [];
    node.traverse((m) => {
      if (!m.isMesh) return;
      const e = m.geometry.clone().applyMatrix4(m.matrixWorld);
      for (const k of Object.keys(e.attributes)) if (!['position', 'normal', 'uv', 'color'].includes(k)) e.deleteAttribute(k);
      if (mark) { e.deleteAttribute('color'); const v = { wall: 1, roof: 2 }[m.material.name.split('.')[0]] || 0; e.setAttribute('part', new THREE.BufferAttribute(new Float32Array(e.attributes.position.count).fill(v), 1)); }
      g.push(e); out.material = m.material;
    });
    if (g.length) { out[node.name] = g.length > 1 ? mergeGeometries(g) : g[0]; out[node.name].userData.foot = node.userData.footprint_m; }
  }
  return out;
}

export class Roadside {
  constructor(scene, route, kit, houses, extra) {
    Object.assign(this, { scene, route, live: new Map(), kit: parts(kit), houses: parts(houses, true), extra, walls: [] });
    this.kitMat = this.kit.material; this.kitMat.side = THREE.DoubleSide; this.kitMat.envMapIntensity = 1.5;
    this.houseMat = this.houses.material.clone(); this.houseMat.vertexColors = false; this.houseMat.side = THREE.DoubleSide; this.houseMat.envMapIntensity = 1.25;
    this.houseMat.onBeforeCompile = (s) => {
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float part;attribute vec3 wallC,roofC;varying vec4 vTint;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvTint=part>1.5?vec4(roofC,2.):part>.5?vec4(wallC,1.):vec4(0.);');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vTint;').replace('#include <map_fragment>', '#include <map_fragment>\nif(vTint.w>.5){float l=dot(diffuseColor.rgb,vec3(.3,.6,.1));diffuseColor.rgb=vTint.rgb*clamp(l/(vTint.w>1.5?.16:.5),.35,1.7);}');
    };
    this.plainMat = new THREE.MeshStandardMaterial({ roughness: .9, side: THREE.DoubleSide }); this.plainMat.onBeforeCompile = (s) => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float part;attribute vec3 wallC,roofC;varying vec3 vT;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvT=part>1.5?roofC:wallC;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vT;').replace('#include <color_fragment>', 'diffuseColor.rgb=vT*.92;'); };
    const flat = (c, r = .95) => new THREE.MeshStandardMaterial({ color: c, roughness: r, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
    this.paved = flat(0x6f6d68); this.dirt = flat(0x8d8068); this.stones = flat(0x9a958a); this.wire = new THREE.LineBasicMaterial({ color: 0x2a2a2a, transparent: true, opacity: .75 });
    this.water = new THREE.MeshStandardMaterial({ color: 0x24413f, roughness: .08, metalness: 0, envMapIntensity: 1.2, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 });
    this.byKm = {}; const m = route.meta, add = (k, d, v) => ((this.byKm[Math.floor(d / 1000)] ||= {})[k] ||= []).push(v);
    m.furniture.forEach((f) => { for (let a = f[3]; a < f[4]; a = (Math.floor(a / 1000) + 1) * 1000) add('furniture', a, [f[0], f[1], f[2], a, Math.min(f[4], (Math.floor(a / 1000) + 1) * 1000), f[5] || 0]); });
    m.poles.forEach((p, i) => { const q = m.poles.find((o, j) => j > i && j < i + 3 && o[1] === p[1] && o[2] > p[2] && o[2] - p[2] < 60); add('poles', p[2], [...p, q]); });
    m.signs.forEach((g) => add('signs', g[2], g)); m.sideRoads.forEach((r) => add('roads', r[3], r)); m.water.forEach((w) => add('water', w[4], w)); (m.power || []).forEach((w) => add('power', w[4], w));
    m.buildings.forEach((b) => { if (b[5] < route.length - 130 || b[6] > 0 || b[6] < -170) add('buildings', b[5], b); });   // the monastery has its own model
    this.end = route.length;
  }

  km(s) {
    const { route, kit } = this, data = this.byKm[s] || {}, group = new THREE.Group(), sets = new Map(), a = {}, b = {}, M = new THREE.Matrix4(), X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(), S = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
    let D = 0; const put = (name) => { if (!kit[name]) return; const u = Math.floor(D % 1000 / 250), k = name + u; if (!sets.has(k)) sets.set(k, { name, mid: s * 1000 + u * 250 + 125, list: [] }); sets.get(k).list.push(M.clone()); };
    const along = (name, sg, d, off, sy = 1, foot = off) => {   // one piece that follows the road, its road side toward the road
      const L = PITCH[name] || (name.startsWith('fence') ? 3 : 4); route.beside(d, off * sg, a); route.beside(d + L, off * sg, b);
      if (sg > 0) { X.set(a.x, 0, a.z); Z.set(b.x, 0, b.z); } else { X.set(b.x, 0, b.z); Z.set(a.x, 0, a.z); }
      const x0 = Z.x, z0 = Z.z, x1 = X.x, z1 = X.z; let y0, y1;
      if (foot === off) { y0 = route.ground(x0, z0); y1 = route.ground(x1, z1); } else { const q = route.beside(d, foot * sg, {}), v = route.beside(d + L, foot * sg, {}), e = route.ground(q.x, q.z), f = route.ground(v.x, v.z); y0 = (sg > 0 ? f : e) - .1; y1 = (sg > 0 ? e : f) - .1; }   // a wall stands at the level of the road
      const len = Math.hypot(x1 - x0, z1 - z0);
      Z.set(x0 - x1, y0 - y1, z0 - z1).divideScalar(L); Y.copy(up); X.set(-(z1 - z0) / len, 0, (x1 - x0) / len);
      M.makeBasis(X, Y.multiplyScalar(sy), Z).setPosition(x0, y0 - .03, z0); D = d; put(name);
    };
    const wall = [];
    for (const [kind, name, sg, d0, d1, h] of data.furniture || []) {
      const piece = kind === 'barrier' ? name : kind === 'wall' ? (h > 1.7 ? 'retaining_wall' : 'retaining_wall_low') : name === 'masonry_wall' ? 'fence_concrete_columns' : 'fence_' + name;
      const L = PITCH[piece] || (piece.startsWith('fence') ? 3 : 4);
      for (let d = d0; d + L <= d1 + 1; d += L) {
        route.at(d, a); const half = a.w / 2, verge = route.side(a.i, a.t, sg > 0, 0), gap = rand(d, sg);
        if (kind === 'fence' && gap < .07) continue;       // gates
        if (kind === 'barrier') { along(piece === 'parapet_stone' && gap > .5 ? 'parapet_stone_b' : piece, sg, d, half + BARRIER[name]); wall.push([d, d + L, sg, half + BARRIER[name] - .25]); }
        else if (kind === 'wall') { along(piece, sg, d, half + verge - .04, (h + .15) / (piece === 'retaining_wall' ? 2.5 : 1.2), half + verge - .15); wall.push([d, d + L, sg, half + verge]); }
        else { along(piece, sg, d, half + Math.max(verge, 1.6) + .35); wall.push([d, d + L, sg, half + Math.max(verge, 1.6) + .2]); }
      }
    }
    const lines = [], top = (p, out) => { route.beside(p[2], p[1] * (3.4 + Math.max(2.2, route.side(Math.floor(p[2] / route.step), 0, p[1] > 0, 0) + .1)), out); out.y = route.ground(out.x, out.z); return out; };
    for (const p of data.poles || []) {
      D = p[2];      top(p, a); const yaw = Math.atan2(a.tx, a.tz) + Math.PI / 2; M.makeRotationY(yaw).setPosition(a.x, a.y, a.z); put(p[0] === 'wood' ? 'pole_wood' : 'pole_concrete');
      const q = p[3]; if (!q) continue;
      const ha = p[0] === 'wood' ? 7.7 : 8.7, hb = q[0] === 'wood' ? 7.7 : 8.7, x0 = a.x, y0 = a.y + ha, z0 = a.z, nx = -a.tz, nz = a.tx; top(q, b);
      for (const o of [-.7, 0, .7]) for (let i = 0; i < 6; i++) for (const t of [i / 6, (i + 1) / 6]) lines.push(x0 + (b.x - x0) * t + nx * o, y0 + (b.y + hb - y0) * t - 3.2 * t * (1 - t), z0 + (b.z - z0) * t + nz * o);
    }
    for (const [x0, z0, x1, z1, pd] of data.power || []) {
      D = pd;
      const y0 = route.ground(x0, z0), y1 = route.ground(x1, z1), l = Math.hypot(x1 - x0, z1 - z0), nx = -(z1 - z0) / l, nz = (x1 - x0) / l; M.makeRotationY(Math.atan2(nx, nz) + Math.PI / 2).setPosition(x0, y0 - .3, z0); put('lattice_pylon');
      for (const [o, h] of [[-3.6, 25], [3.6, 25], [-4.6, 21.5], [4.6, 21.5], [-3.6, 18], [3.6, 18]]) for (let i = 0; i < 14; i++) for (const t of [i / 14, (i + 1) / 14]) lines.push(x0 + (x1 - x0) * t + nx * o, y0 + h + (y1 - y0) * t - l * .11 * t * (1 - t), z0 + (z1 - z0) * t + nz * o);
    }
    if (lines.length) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(lines, 3)); group.add(new THREE.LineSegments(g, this.wire)); }
    for (const [kind, sg, d, text] of data.signs || []) {
      const name = SIGN[kind]; if (!name) continue; D = d;
      route.at(d, a); route.beside(d, sg * (a.w / 2 + (kind === 'km_stone' ? 1.5 : 1.9)), a); const y = route.ground(a.x, a.z);
      X.set(-a.tx, 0, -a.tz); Z.crossVectors(X, up); M.makeBasis(X, up, Z).setPosition(a.x, y, a.z); put(name);
      if ((kind.startsWith('village') || kind === 'km_stone') && text) { const t = label(text, kind); if (t) { t.matrixAutoUpdate = false; t.matrix.copy(M).multiply(new THREE.Matrix4().makeRotationY(Math.PI / 2).setPosition(kind === 'km_stone' ? .19 : .085, kind === 'km_stone' ? .55 : 1.895, 0)); group.add(t); } }
    }
    for (const { name, list, mid } of sets.values()) { const m = new THREE.InstancedMesh(kit[name], this.kitMat, list.length); list.forEach((q, i) => m.setMatrixAt(i, q)); m.castShadow = m.receiveShadow = true; m.computeBoundingSphere(); m.userData.show = [mid, 0, name.startsWith('fence') ? 480 : /pylon/.test(name) ? 9999 : /pole/.test(name) ? 1300 : 800]; group.add(m); }
    this.buildings(data.buildings || [], group);
    this.ribbons(data, group);
    group.userData.wall = wall;
    return group;
  }

  buildings(list, group) {
    const { route, houses } = this, sets = {}, M = new THREE.Matrix4(), X = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(), c = new THREE.Color(), solid = [], p = {};
    for (const [x, z, L, W, ang, d, off, kind, wall, roof, floors, title] of list) {
      const r = rand(x, z), r2 = rand(z, x), area = L * W, high = d > 56500;
      let k = { church: 'church_a', apartment_block: 'block_a', shed: area > 30 ? 'shed_a' : 'shed_b', shop: 'shop_a', gas_station: 'gas_station', chalet: r > .5 ? 'chalet_a' : 'chalet_b', guesthouse: floors > 2 ? 'house_new_b' : 'house_new_a', modern_villa: floors > 2 ? 'house_new_b' : 'house_new_a', old_house: r > .5 ? 'house_old_a' : 'house_old_b', two_storey_house: r > .5 ? 'house_80s_a' : 'house_80s_b', industrial: 'shed_a' }[kind];
      if (!k) k = area < 30 ? 'shed_b' : area < 58 ? 'shed_a' : area > 420 ? 'shed_a' : high ? pick(['chalet_a', 'chalet_b', 'house_new_a', 'house_80s_b'], r) : area > 150 ? pick(['house_80s_a', 'house_80s_b', 'house_new_a'], r) : pick(['house_old_a', 'house_old_b', 'house_old_a', 'house_80s_a', 'house_80s_b'], r);
      if (/Lukoil|Rompetrol|Petrom|OMV|MOL/i.test(title)) k = 'gas_station';
      const g = houses[k]; if (!g) continue;
      const foot = g.userData.foot, fw = foot?.width ?? foot?.[0] ?? 10, fd = foot?.depth ?? foot?.[1] ?? 9;
      let ax = Math.cos(ang), az = Math.sin(ang); route.at(d, p); let nx = -az, nz = ax;
      if ((p.x - x) * nx + (p.z - z) * nz < 0) { nx = -nx; nz = -nz; }     // the front looks at the road
      ax = nz; az = -nx;
      const turned = fd > fw, sx = (turned ? W : L) / fw, sz = (turned ? L : W) / fd, sy = Math.min(1.3, Math.max(.8, Math.sqrt((sx + sz) / 2))) * (k === 'shed_a' && area > 420 ? 1.1 : 1);
      if (turned) { const t = ax; ax = az; az = -t; const u = nx; nx = nz; nz = -u; }
      X.set(ax, 0, az).multiplyScalar(sx); Z.set(nx, 0, nz).multiplyScalar(sz);
      const h = Math.min(route.ground(x + ax * L * .4, z + az * L * .4), route.ground(x - ax * L * .4, z - az * L * .4), route.ground(x, z)) + .05;
      M.makeBasis(X, Y.set(0, sy, 0), Z).setPosition(x, h, z);
      const u = Math.floor(d / 250), s = (sets[`${k}|${u}`] ||= { m: [], w: [], r: [], mid: u * 250 + 125, foot: [fw, fd] }); s.m.push(M.clone());
      c.setHex(WALL[wall] ?? pick([0xe4e0d4, 0xdccfae, 0xd9c690, 0xe6dcc4, 0xcdbfa6, 0xb9c0b0, 0xd8b48c], r2)); s.w.push(c.r, c.g, c.b);
      c.setHex(ROOF[roof] ?? pick([0x9c3a2a, 0x8a4a38, 0x7a6a60, 0x8f8d88, 0x93523e, 0x5d5450], rand(x + 3, z))); s.r.push(c.r, c.g, c.b);
      solid.push([x, z, Math.cos(ang), Math.sin(ang), L / 2, W / 2]);
    }
    for (const [key, s] of Object.entries(sets)) for (const far of [false, true]) {
      const k = key.split('|')[0], g = (far ? this.simple(k) : houses[k]).clone(); g.setAttribute('wallC', new THREE.InstancedBufferAttribute(new Float32Array(s.w), 3)); g.setAttribute('roofC', new THREE.InstancedBufferAttribute(new Float32Array(s.r), 3));
      const m = new THREE.InstancedMesh(g, far ? this.plainMat : this.houseMat, s.m.length); s.m.forEach((q, i) => m.setMatrixAt(i, q)); m.castShadow = !far; m.receiveShadow = true; m.computeBoundingSphere(); m.userData = { own: true, show: far ? [s.mid, 420, 9999] : [s.mid, 0, 420] }; group.add(m);
    }
    group.userData.solid = solid;
  }

  // A house seen from far away: four walls and a roof.
  simple(k) {
    this.plain ||= {}; if (this.plain[k]) return this.plain[k];
    const b = new THREE.Box3().setFromBufferAttribute(this.houses[k].attributes.position), f = this.houses[k].userData.foot, w = (f?.width ?? f?.[0] ?? 10) / 2, d = (f?.depth ?? f?.[1] ?? 9) / 2, H = k === 'church_a' ? 9 : b.max.y * .93, e = k === 'block_a' ? H * .84 : H * .52, o = .5;
    const V = [], N = [], P = [], quad = (a, c, g, h, p) => { const u = new THREE.Vector3().subVectors(c, a), v = new THREE.Vector3().subVectors(g, a), n = u.cross(v).normalize(); for (const q of h ? [a, c, g, a, g, h] : [a, c, g]) { V.push(q.x, q.y, q.z); N.push(n.x, n.y, n.z); P.push(p); } }, v = (x, y, z) => new THREE.Vector3(x, y, z);
    quad(v(-w, 0, d), v(w, 0, d), v(w, e, d), v(-w, e, d), 1); quad(v(w, 0, -d), v(-w, 0, -d), v(-w, e, -d), v(w, e, -d), 1); quad(v(w, 0, d), v(w, 0, -d), v(w, e, -d), v(w, e, d), 1); quad(v(-w, 0, -d), v(-w, 0, d), v(-w, e, d), v(-w, e, -d), 1);
    quad(v(w, e, d), v(w, e, -d), v(w, H, 0), null, 1); quad(v(-w, e, -d), v(-w, e, d), v(-w, H, 0), null, 1);
    quad(v(-w - o, e - .2, d + o), v(w + o, e - .2, d + o), v(w + o, H, 0), v(-w - o, H, 0), 2); quad(v(w + o, e - .2, -d - o), v(-w - o, e - .2, -d - o), v(-w - o, H, 0), v(w + o, H, 0), 2);
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(V, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('part', new THREE.Float32BufferAttribute(P, 1)); return (this.plain[k] = g);
  }

  ribbons(data, group) {
    const { route } = this, batch = new Map(), add = (mat, pts, w, lift, level) => {
      const line = []; for (let i = 0; i < pts.length - 2; i += 2) { const dx = pts[i + 2] - pts[i], dz = pts[i + 3] - pts[i + 1], n = Math.max(1, Math.ceil(Math.hypot(dx, dz) / 5)); for (let q = 0; q < n; q++) line.push([pts[i] + dx * q / n, pts[i + 1] + dz * q / n]); }
      line.push([pts.at(-2), pts.at(-1)]); if (line.length < 2) return;
      const pos = []; line.forEach(([x, z], i) => { const A = line[Math.max(i - 1, 0)], B = line[Math.min(i + 1, line.length - 1)], l = Math.hypot(B[0] - A[0], B[1] - A[1]) || 1, nx = -(B[1] - A[1]) / l, nz = (B[0] - A[0]) / l; for (const o of [-1, -.33, .33, 1]) { const X = x + nx * o * w / 2, Z = z + nz * o * w / 2; pos.push(X, (level ?? route.ground(X, Z)) + lift, Z); } });
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(ribbon(line.length, 4)); if (!batch.has(mat)) batch.set(mat, []); batch.get(mat).push(g);
    };
    for (const [w, paved, pts] of data.roads || []) add(paved ? this.paved : this.dirt, pts, w, .07);
    for (const [kind, v, , pts] of data.water || []) {
      if (kind !== 'area') { if (kind === 'river') add(this.stones, pts, v * 2.6, .05); add(this.water, pts, v, .1); continue; }
      const c = []; for (let i = 0; i < pts.length - 2; i += 2) c.push(new THREE.Vector2(pts[i], pts[i + 1]));
      const f = THREE.ShapeUtils.triangulateShape(c, []), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(c.flatMap((q) => [q.x, v + .4, q.y]), 3)); g.setIndex(f.flat()); if (!batch.has(this.water)) batch.set(this.water, []);
      const u = g.toNonIndexed(); u.setIndex([...Array(u.attributes.position.count).keys()]); batch.get(this.water).push(u);
    }
    for (const [mat, l] of batch) { const g = mergeGeometries(l.map((e) => { e.setIndex(new THREE.BufferAttribute(new Uint32Array(e.index.array), 1)); return e; })); g.computeVertexNormals(); const n = g.attributes.normal; for (let i = 0; i < n.count; i++) if (n.getY(i) < 0) n.setXYZ(i, -n.getX(i), -n.getY(i), -n.getZ(i)); const m = new THREE.Mesh(g, mat); m.receiveShadow = true; m.userData.own = true; mat.side = THREE.DoubleSide; group.add(m); }
  }

  update(d) {
    for (const g of this.live.values()) for (const m of g.children) if (m.userData.show) { const [c, a, b] = m.userData.show, e = Math.abs(c - d); m.visible = e >= a && e < b; }
    const k = Math.floor(d / 1000), want = new Set([k - 1, k, k + 1, k + 2]);
    if (d % 1000 > 300) want.delete(k - 1);
    for (const [s, g] of this.live) if (!want.has(s)) { this.scene.remove(g); g.traverse((m) => { if (m.userData.own || m.isLineSegments) m.geometry.dispose(); if (m.isInstancedMesh) m.dispose(); }); this.live.delete(s); }
    for (const s of [k, k + 1, k + 2, k - 1]) if (want.has(s) && s >= 0 && !this.live.has(s)) { const g = this.km(s); this.scene.add(g); this.live.set(s, g); return; }
  }
}

function label(text, kind) {
  const c = document.createElement('canvas'), stone = kind === 'km_stone'; c.width = stone ? 128 : 512; c.height = 128 + (stone ? 64 : 0); const g = c.getContext('2d');
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#111';
  const t = stone ? (text.match(/\d+/) || [])[0] : text.replace(/^(village_name:|.*?:)\s*/i, '').split(/[\n,(]/)[0].trim().toUpperCase(); if (!t || t.length > 24) return null;
  let s = stone ? 60 : 78; do g.font = `700 ${s--}px "Overpass","Arial Narrow",Arial,sans-serif`; while (g.measureText(t).width > c.width * .88 && s > 16);
  g.fillText(t, c.width / 2, c.height / 2 + 4); if (kind === 'village_exit') { g.strokeStyle = '#c22'; g.lineWidth = 14; g.beginPath(); g.moveTo(8, 120); g.lineTo(504, 8); g.stroke(); }
  const x = new THREE.CanvasTexture(c); x.colorSpace = THREE.SRGBColorSpace; x.anisotropy = 8;
  return new THREE.Mesh(new THREE.PlaneGeometry(stone ? .3 : 1.7, stone ? .42 : .43), new THREE.MeshStandardMaterial({ map: x, transparent: true, roughness: .8 }));
}
