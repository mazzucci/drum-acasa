// The road and the ground around it. x is east, y is up, z is south, all in meters.
const N = 12; // numbers per road point: x, y, z, width, then verge, slope, wall, known for the left and the right side
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
export const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

export class Route {
  static async load(base) {
    const bin = async (f, T) => new T(await (await fetch(base + f)).arrayBuffer());
    const [meta, pts, flags, terrain, far] = await Promise.all([fetch(base + 'route.json').then((r) => r.json()), bin('road.bin', Float32Array), bin('road-flags.bin', Uint8Array), bin('terrain.bin', Uint16Array), bin('far.bin', Uint16Array)]);
    const pages = await Promise.all(Array.from({ length: meta.pages }, (_, i) => pixels(`${base}ground-${i}.jpg`)));
    return new Route(base, meta, pts, flags, terrain, far, pages);
  }

  constructor(base, meta, pts, flags, terrain, far, pages) {
    Object.assign(this, { base, meta, pts, flags, terrain, far, pages, step: meta.step, n: meta.points, length: (meta.points - 1) * meta.step });
    this.tiles = new Map(meta.tiles.map(([x, z], i) => [`${Math.round(x / meta.tile)},${Math.round(z / meta.tile)}`, i]));
    this.cells = new Map();
    for (let i = 0; i < this.n; i++) {
      const k = this.cell(pts[i * N], pts[i * N + 2]);
      if (!this.cells.has(k)) this.cells.set(k, []);
      this.cells.get(k).push(i);
    }
    this.hit = { i: 0, t: 0, d: 0, off: 0, dist: 0 };
  }

  cell(x, z) { return Math.floor(x / 40) * 100003 + Math.floor(z / 40); }

  // The road at a distance along it: position, unit tangent and slope.
  at(d, out = {}) {
    const f = clamp(d / this.step, 0, this.n - 1.001), i = Math.floor(f), t = f - i, a = i * N, b = a + N, p = this.pts;
    out.x = p[a] + (p[b] - p[a]) * t; out.y = p[a + 1] + (p[b + 1] - p[a + 1]) * t; out.z = p[a + 2] + (p[b + 2] - p[a + 2]) * t;
    out.w = p[a + 3] + (p[b + 3] - p[a + 3]) * t;
    // the direction is blended between points, so that nothing on the road turns in steps
    const i0 = Math.max(i - 1, 0) * N, i3 = Math.min(i + 2, this.n - 1) * N;
    const ax = p[b] - p[i0], az = p[b + 2] - p[i0 + 2], bx = p[i3] - p[a], bz = p[i3 + 2] - p[a + 2];
    let tx = ax * (1 - t) + bx * t, tz = az * (1 - t) + bz * t;
    const l = Math.hypot(tx, tz) || 1;
    out.tx = tx / l; out.tz = tz / l; out.grade = (p[b + 1] - p[a + 1]) / this.step; out.i = i; out.t = t;
    return out;
  }

  // A point beside the road. A positive offset is to the right of the direction of travel.
  beside(d, off, out = {}) { this.at(d, out); out.x -= out.tz * off; out.z += out.tx * off; return out; }

  side(i, t, right, k) { const o = (right ? 8 : 4) + k, a = i * N + o; return this.pts[a] + (this.pts[Math.min(a + N, this.pts.length - N + o)] - this.pts[a]) * t; }

  // The nearest place on the road, or null beyond about 40 m.
  nearest(x, z) {
    const p = this.pts, cx = Math.floor(x / 40), cz = Math.floor(z / 40);
    let best = 1e9, bi = -1;
    for (let u = -1; u <= 1; u++) for (let v = -1; v <= 1; v++) {
      const c = this.cells.get((cx + u) * 100003 + cz + v);
      if (c) for (const i of c) { const q = (p[i * N] - x) ** 2 + (p[i * N + 2] - z) ** 2; if (q < best) { best = q; bi = i; } }
    }
    if (bi < 0) return null;
    const h = this.hit; best = 1e9;
    for (let i = Math.max(bi - 1, 0); i <= Math.min(bi, this.n - 2); i++) {
      const a = i * N, ax = p[a], az = p[a + 2], dx = p[a + N] - ax, dz = p[a + N + 2] - az, l = dx * dx + dz * dz;
      const t = clamp(((x - ax) * dx + (z - az) * dz) / l, 0, 1), ex = x - ax - dx * t, ez = z - az - dz * t, q = ex * ex + ez * ez;
      if (q < best) { best = q; h.i = i; h.t = t; h.dist = Math.sqrt(q); h.off = Math.sign(dx * ez - dz * ex) * h.dist; h.d = (i + t) * this.step; }
    }
    return h;
  }

  // The natural land, before the road was cut into it.
  land(x, z) {
    const T = this.meta.tile, tx = Math.floor(x / T), tz = Math.floor(z / T), i = this.tiles.get(`${tx},${tz}`);
    if (i === undefined) return this.farLand(x, z);
    const fx = (x - tx * T) / 20, fz = (z - tz * T) / 20, ix = Math.min(fx | 0, 31), iz = Math.min(fz | 0, 31), u = fx - ix, v = fz - iz, o = i * 1089 + iz * 33 + ix, h = this.terrain;
    return ((h[o] * (1 - u) + h[o + 1] * u) * (1 - v) + (h[o + 33] * (1 - u) + h[o + 34] * u) * v) / 10;
  }

  farLand(x, z) {
    const f = this.meta.far, fx = clamp((x - f.x0) / f.res - .5, 0, f.w - 1.01), fz = clamp((z - f.z0) / f.res - .5, 0, f.h - 1.01), ix = fx | 0, iz = fz | 0, u = fx - ix, v = fz - iz, o = iz * f.w + ix, h = this.far;
    return ((h[o] * (1 - u) + h[o + 1] * u) * (1 - v) + (h[o + f.w] * (1 - u) + h[o + f.w + 1] * u) * v) / 10;
  }

  // The finished ground: a flat road and verge, then cut and fill slopes that meet the land, as the photos show them.
  ground(x, z) {
    const land = this.land(x, z), n = this.nearest(x, z);
    if (!n || n.dist > 34) return land;
    const a = n.i * N, y = this.pts[a + 1] + (this.pts[a + N + 1] - this.pts[a + 1]) * n.t, half = (this.pts[a + 3] + (this.pts[a + N + 3] - this.pts[a + 3]) * n.t) / 2, right = n.off > 0;
    if (n.dist <= half) return y - .02 * n.dist;
    const verge = this.side(n.i, n.t, right, 0), slope = this.side(n.i, n.t, right, 1), wall = this.side(n.i, n.t, right, 2), known = this.side(n.i, n.t, right, 3), k = n.dist - half - verge, base = y - .02 * half - .05;
    if (k <= 0) return base - .06 * (n.dist - half);
    let t = land;
    if (known > .5) {
      if (slope > .1) t = Math.max(t, base + k * slope * .7);
      else if (slope < -.1) t = Math.min(t, base + k * slope * .7);
      else t = clamp(t, base - k * .3, base + k * .3);
    }
    let up = k * .95;
    if (wall > .4) { const w = wall * clamp(k / .5, 0, 1); t = Math.max(t, base + w); up += w; }
    const g = base - .06 * verge + clamp(t - base, -k * .75, up), f = smooth(20, 34, n.dist);
    return g * (1 - f) + land * f;
  }

  // The satellite's color of the ground, as sRGB bytes.
  color(x, z, out) {
    const m = this.meta, T = m.tile, tx = Math.floor(x / T), tz = Math.floor(z / T), i = this.tiles.get(`${tx},${tz}`);
    if (i === undefined) { out[0] = 58; out[1] = 84; out[2] = 50; return out; }
    const j = i % (m.page * m.page), g = this.pages[Math.floor(i / (m.page * m.page))];
    const u = (j % m.page) * m.px + (x - tx * T) / 10 + .5, v = Math.floor(j / m.page) * m.px + (z - tz * T) / 10 + .5, ix = u | 0, iz = v | 0, fu = u - ix, fv = v - iz, o = (iz * g.width + ix) * 4, w = g.width * 4;
    for (let c = 0; c < 3; c++) out[c] = (g.data[o + c] * (1 - fu) + g.data[o + 4 + c] * fu) * (1 - fv) + (g.data[o + w + c] * (1 - fu) + g.data[o + w + 4 + c] * fu) * fv;
    return out;
  }
}

async function pixels(url) {
  const img = await createImageBitmap(await (await fetch(url)).blob(), { colorSpaceConversion: 'none' }), c = document.createElement('canvas');
  c.width = img.width; c.height = img.height;
  const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0);
  return g.getImageData(0, 0, c.width, c.height);
}
