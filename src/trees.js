// Every tree is a picture taken from eight sides, turned to the camera. The sunlight is already in the pictures.
import * as THREE from 'three';

const KINDS = { spruce: ['fir_a', 'fir_b', 'fir_a', 'spruce_open_a'], spruce_open: ['spruce_open_a', 'spruce_open_b'], beech: ['beech_a', 'beech_b'], birch: ['birch_a'], alder: ['alder_a', 'alder_b'], walnut: ['walnut_a'], plum: ['plum_a'], bush: ['bush_a', 'bush_b'] };
const WEEDS = ['weeds_a', 'weeds_b', 'weeds_c'], pickWeed = (r) => WEEDS[Math.floor(r * 3) % 3];
const VERT = `
precision highp sampler2DArray;
attribute vec4 place; attribute vec4 kind; varying vec2 vUv; varying vec4 vKind; varying float vLight; varying vec3 vWorld; flat varying float vLayer;
uniform vec3 eye; uniform float isShadow; uniform float time;
void main(){
  vec3 p=place.xyz; vec3 dir=isShadow>.5?eye:cameraPosition-p; vec2 h=normalize(dir.xz); vec3 right=vec3(h.y,0.,-h.x);
  // compass direction from the tree to the viewer: north is -z, east is +x
  float az=atan(h.x,-h.y)/6.2831853; float view=mod(floor(fract(az+1.)*8.+.5+(kind.w-.5)*.25),8.);
  float hgt=place.w, wid=hgt*kind.y; vec3 w=p+right*position.x*wid+vec3(0.,(position.y-kind.z)*hgt,0.);
  w.xz+=vec2(.7,.4)*sin(time*1.3+p.x*.2+p.z*.13)*.012*hgt*position.y*position.y;
  vUv=vec2(position.x+.5,position.y*(kind.y>.75?.5:1.)); vLayer=kind.x+view; vKind=kind; vWorld=w; vLight=.86+.28*fract(kind.w*7.7);
  gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);
}`;
const FRAG = `
precision highp sampler2DArray;
uniform sampler2DArray map; uniform vec3 fogColor; uniform float fogDensity; uniform float bright; varying vec2 vUv; varying vec4 vKind; varying float vLight; varying vec3 vWorld; flat varying float vLayer;
void main(){
  vec4 c=texture(map,vec3(vUv,vLayer));
  float a=clamp((c.a-.38)/max(fwidth(c.a),.0001)+.5,0.,1.); if(a<.05)discard;
  vec3 col=c.rgb*vLight*bright*mix(vec3(1.),vec3(1.1,1.02,.82),fract(vKind.w*3.3)*.55);
  float d=distance(vWorld,cameraPosition); col=mix(col,fogColor,1.-exp(-pow(d*fogDensity,1.4)));
  gl_FragColor=vec4(col,a);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
const SHADOW = `
precision highp sampler2DArray;
#include <packing>
uniform sampler2DArray map; varying vec2 vUv; flat varying float vLayer; varying vec4 vKind; varying float vLight; varying vec3 vWorld;
void main(){ if(texture(map,vec3(vUv,vLayer)).a<.42)discard; gl_FragColor=packDepthToRGBA(gl_FragCoord.z); }`;

export class Trees {
  static async load(art, small) {
    const info = await (await fetch(art + 'trees.json')).json(), names = Object.keys(info), W = small ? 128 : 256, H = W * 2;
    const data = new Uint8Array(W * H * 4 * 8 * names.length), c = document.createElement('canvas'); c.width = W * 8; c.height = H;
    const g = c.getContext('2d', { willReadFrequently: true });
    await Promise.all(names.map(async (n) => [n, await createImageBitmap(await (await fetch(`${art}tree-${n}.webp`)).blob(), { premultiplyAlpha: 'none' })])).then((all) => all.forEach(([n, img], k) => {
      const square = info[n].w === info[n].h, h = square ? W : H; g.clearRect(0, 0, c.width, H); g.drawImage(img, 0, H - h, W * 8, h);
      for (let v = 0; v < 8; v++) { const px = g.getImageData(v * W, 0, W, H).data, o = (k * 8 + v) * W * H * 4; for (let y = 0; y < H; y++) data.set(px.subarray((H - 1 - y) * W * 4, (H - y) * W * 4), o + y * W * 4); }
      info[n].layer = k * 8; info[n].square = square;
    }));
    const map = new THREE.DataArrayTexture(data, W, H, names.length * 8);
    Object.assign(map, { colorSpace: THREE.SRGBColorSpace, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, anisotropy: 4, needsUpdate: true });
    return new Trees(info, map);
  }

  constructor(info, map) {
    this.info = info; this.live = new Map(); this.weeds = new Map(); this.solid = new Map();
    this.quad = new THREE.PlaneGeometry(1, 1).translate(0, .5, 0);
    const u = { map: { value: map }, eye: { value: new THREE.Vector3() }, isShadow: { value: 0 }, time: { value: 0 }, bright: { value: 1.05 }, fogColor: { value: new THREE.Color() }, fogDensity: { value: 0 } };
    this.mat = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: u, side: THREE.DoubleSide, alphaToCoverage: true });
    this.shade = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: SHADOW, uniforms: { ...u, isShadow: { value: 1 } }, side: THREE.DoubleSide });
    this.u = u;
  }

  mesh(list, shadow) {
    const g = new THREE.InstancedBufferGeometry(); g.index = this.quad.index; g.setAttribute('position', this.quad.attributes.position);
    const place = new Float32Array(list.length * 4), kind = new Float32Array(list.length * 4);
    list.forEach(([x, y, z, h, name, r], i) => { const t = this.info[name]; const H = h * t.frame / t.height; place.set([x, y, z, H], i * 4); kind.set([t.layer, t.square ? Math.max(1, 1.45 / H) : .5, .012, r], i * 4); });
    g.setAttribute('place', new THREE.InstancedBufferAttribute(place, 4)); g.setAttribute('kind', new THREE.InstancedBufferAttribute(kind, 4)); g.instanceCount = list.length;
    let x = 0, y = 0, z = 0; for (const t of list) { x += t[0]; y += t[1]; z += t[2]; } const n = list.length || 1; x /= n; y /= n; z /= n;
    let r = 0; for (const t of list) r = Math.max(r, Math.hypot(t[0] - x, t[2] - z) + 40); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(x, y + 10, z), r + 60);
    const m = new THREE.Mesh(g, this.mat); m.castShadow = shadow; m.customDepthMaterial = this.shade;
    return m;
  }

  async section(scene, route, s) {
    const at = route.meta.trees[s]; if (!at) return;
    const v = new DataView(await (await fetch(`${route.base}trees-${String(s).padStart(2, '0')}.bin`)).arrayBuffer()), near = [[], []], far = [], solid = [];
    for (let i = 0; i < at[2]; i++) {
      const x = at[0] + v.getInt16(i * 6, true) / 10, z = at[1] + v.getInt16(i * 6 + 2, true) / 10, h = v.getUint8(i * 6 + 4) / 5, k = KINDS[route.meta.species[v.getUint8(i * 6 + 5)]], r = (Math.sin(x * 12.9 + z * 78.2) * 43758.5) % 1, q = Math.abs(r), n = route.nearest(x, z);
      const t = [x, route.ground(x, z), z, h, k[Math.floor(q * k.length) % k.length], (q * 13) % 1];
      if (n && n.dist < 60) { near[n.d % 1000 < 500 ? 0 : 1].push(t); if (n.dist < 25 && h > 4) solid.push([x, z, .16 + h * .009]); } else far.push(t);
    }
    if (!this.live.has(s)) return;
    const g = new THREE.Group(); near.forEach((l) => l.length && g.add(this.mesh(l, true))); if (far.length) g.add(this.mesh(far, false));
    scene.add(g); this.live.set(s, g); this.solid.set(s, solid);
  }

  // Tall grass and flowers on the verges, only near the camera.
  grass(scene, route, s) {
    const list = [], p = {}; let seed = s * 7919 + 13; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    for (const sg of [-1, 1]) for (let d = s * 50; d < s * 50 + 50; d += .42) {
      if (d >= route.length) break;
      route.at(d, p); const verge = route.side(p.i, p.t, sg > 0, 0), kind = route.flags[p.i * 8 + (sg > 0 ? 5 : 4)], wall = route.side(p.i, p.t, sg > 0, 2);
      const from = [.5, .25, 1.3, 1.6, .7, 2.2][kind], thick = [.45, 1, .55, .3, .9, .25][kind];
      for (let q = 0; q < 8; q++) {
        if (rnd() > thick) continue;
        const o = from + (rnd() ** 1.35) * 12, x = p.x - p.tz * sg * (p.w / 2 + o), z = p.z + p.tx * sg * (p.w / 2 + o);
        if (wall > .4 && o < verge + 1.2) continue;
        const h = kind === 0 && o < verge ? .1 + rnd() * .16 : .24 + rnd() * rnd() * .6; list.push([x, route.ground(x, z) - .04, z, h, rnd() < .1 ? pickWeed(rnd()) : 'grass', rnd()]);
      }
    }
    return this.mesh(list, false);
  }

  update(scene, route, d, detail) {
    const s0 = Math.floor(d / 1000), want = new Set(); for (let s = s0 - 1; s <= s0 + 3; s++) want.add(s);
    for (const [s, g] of this.live) if (!want.has(s)) { if (g) { scene.remove(g); g.children.forEach((m) => m.geometry.dispose()); } this.live.delete(s); this.solid.delete(s); }
    for (const s of want) if (!this.live.has(s) && route.meta.trees[s]) { this.live.set(s, null); this.section(scene, route, s); }
    if (!detail) return;
    const w0 = Math.floor(d / 50), ws = new Set(); for (let s = w0 - 1; s <= w0 + 3; s++) if (s >= 0) ws.add(s);
    for (const [s, m] of this.weeds) if (!ws.has(s)) { scene.remove(m); m.geometry.dispose(); this.weeds.delete(s); }
    for (const s of ws) if (!this.weeds.has(s)) { const m = this.grass(scene, route, s); scene.add(m); this.weeds.set(s, m); break; }
  }
}
