// Draws the land: tiles near the road, a strip that carries the verges, the asphalt with its markings, and the far mountains.
import * as THREE from 'three';

const tex = (url, srgb = true) => {
  const t = new THREE.TextureLoader().load(url);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return t;
};
const NOISE = `
float hash21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float vnoise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){return vnoise(p)*.5+vnoise(p*2.1+7.)*.27+vnoise(p*4.3+3.)*.15+vnoise(p*9.1)*.08;}`;

export function groundMaterial(art) {
  const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0, vertexColors: true });
  const u = { tGrass: { value: tex(art + 'meadow-diff.webp') }, tForest: { value: tex(art + 'forest-diff.webp') }, tGravel: { value: tex(art + 'gravel-diff.webp') }, tEarth: { value: tex(art + 'grass-diff.webp') }, tNor: { value: tex(art + 'meadow-nor.webp', false) } };
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float bare;varying float vBare;varying vec3 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvBare=bare;vW=(modelMatrix*vec4(position,1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vBare;varying vec3 vW;uniform sampler2D tGrass,tForest,tGravel,tEarth,tNor;' + NOISE)
      .replace('#include <color_fragment>', `
        vec3 sat=vColor.rgb; float far=smoothstep(25.,260.,distance(vW,cameraPosition));
        float lum=dot(sat,vec3(.3,.6,.1)), wood=1.-smoothstep(.028,.062,lum);
        vec3 g1=texture2D(tGrass,vW.xz/3.1).rgb,g2=texture2D(tGrass,vW.zx/11.7+.37).rgb;
        vec3 grass=mix(g1/vec3(.19,.17,.075),g2/vec3(.19,.17,.075),.45);
        vec3 f1=texture2D(tForest,vW.xz/3.7).rgb/vec3(.30,.27,.16);
        // satellite color carries the place, the near textures carry the blades and stones
        vec3 c=sat*mix(vec3(2.05,1.95,1.55),vec3(1.5,1.55,1.25),wood);
        float n=fbm(vW.xz*.12);
        c*=mix(mix(grass,f1,wood),vec3(1.),far*.8)*(.78+.45*n);
        float l2=dot(c,vec3(.3,.6,.1)); l2=min(l2,.10+.12*l2); c=mix(min(c,vec3(.22)),l2*vec3(.62,1.05,.20)*.78,mix(.28,.72,smoothstep(230.,420.,vW.y))*(1.-wood*.6));
        vec3 stones=mix(texture2D(tGravel,vW.xz/1.1).rgb,texture2D(tGravel,vW.zx/3.9).rgb,.45)*vec3(.62,.56,.47)*(.7+.6*fbm(vW.xz*1.7));
        vec3 earth=texture2D(tEarth,vW.xz/2.7).rgb*vec3(.95,.92,.86);
        float b=smoothstep(.25,.75,vBare+(fbm(vW.xz*.9)-.5)*.9);
        c=mix(c,mix(earth,stones,smoothstep(.35,.65,fbm(vW.xz*.45+9.))),b);
        diffuseColor.rgb=c;`);
  };
  return m;
}

const sRGB = (v) => { v /= 255; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; };

export class Ground {
  constructor(scene, route, art) {
    Object.assign(this, { scene, route, live: new Map(), strips: new Map(), mat: groundMaterial(art), asphalt: asphaltMaterial(art) });
    this.index = {};
    this.mask = new THREE.DataTexture(new Uint8Array(64 * 160), 64, 160, THREE.RedFormat); this.mask.needsUpdate = true;
    this.farMesh();
  }

  grid(n) {
    if (this.index[n]) return this.index[n];
    const a = new Uint16Array(n * n * 6); let k = 0;
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const o = j * (n + 1) + i; a.set([o, o + n + 1, o + 1, o + 1, o + n + 1, o + n + 2], k); k += 6; }
    return (this.index[n] = new THREE.BufferAttribute(a, 1));
  }

  tile(i) {
    const { route } = this, T = route.meta.tile, [x0, z0] = route.meta.tiles[i];
    let near = false;
    for (let u = -1; u <= 17 && !near; u++) for (let v = -1; v <= 17; v++) if (route.cells.has(route.cell(x0 + u * 40, z0 + v * 40))) { near = true; break; }
    const n = near ? 64 : 32, s = T / n, m = (n + 1) ** 2, pos = new Float32Array(m * 3), col = new Float32Array(m * 3), bare = new Float32Array(m), c = [0, 0, 0];
    for (let j = 0, k = 0; j <= n; j++) for (let q = 0; q <= n; q++, k++) {
      const x = x0 + q * s, z = z0 + j * s;
      let y = near ? route.ground(x, z) : route.land(x, z);
      if (near) { const h = route.nearest(x, z); if (h && h.dist < 22) y -= 4; }   // the strip covers this part
      pos.set([x, y, z], k * 3); route.color(x, z, c); col.set([sRGB(c[0]), sRGB(c[1]), sRGB(c[2])], k * 3);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.setAttribute('bare', new THREE.BufferAttribute(bare, 1)); g.setIndex(this.grid(n)); g.computeVertexNormals();
    const mesh = new THREE.Mesh(g, this.mat); mesh.receiveShadow = true;
    return mesh;
  }

  // 400 m of road: the asphalt, and on each side the verge and the slopes.
  strip(s) {
    const { route } = this, L = 400 / route.step, i0 = s * L, i1 = Math.min(i0 + L, route.n - 1), rows = i1 - i0 + 1, group = new THREE.Group(), p = {}, c = [0, 0, 0];
    if (rows < 2) return group;
    const A = 5, av = new Float32Array(rows * A * 3), au = new Float32Array(rows * A * 2), af = new Float32Array(rows * A * 4), aw = new Float32Array(rows * A);
    for (let r = 0, k = 0; r < rows; r++) {
      const i = i0 + r; route.at(i * route.step, p);
      for (let q = 0; q < A; q++, k++) {
        const o = (q / (A - 1) * 2 - 1) * (p.w / 2 + .12);
        av.set([p.x - p.tz * o, p.y - .02 * Math.abs(o), p.z + p.tx * o], k * 3); au.set([o, i * route.step], k * 2); aw[k] = p.w; af.set(route.flags.subarray(i * 8, i * 8 + 4), k * 4);
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(av, 3)); g.setAttribute('uv', new THREE.BufferAttribute(au, 2)); g.setAttribute('marks', new THREE.BufferAttribute(af, 4)); g.setAttribute('roadWidth', new THREE.BufferAttribute(aw, 1)); g.setIndex(ribbon(rows, A)); g.computeVertexNormals();
    const road = new THREE.Mesh(g, this.asphalt); road.receiveShadow = true; group.add(road);

    for (const sg of [-1, 1]) {
      const O = [-.4, .05, .45, 1, 1.35, 2, 3, 4.5, 7, 10, 14, 19, 25, 31, 37], W = O.length, pos = new Float32Array(rows * W * 3), col = new Float32Array(rows * W * 3), bare = new Float32Array(rows * W);
      for (let r = 0, k = 0; r < rows; r++) {
        const i = i0 + r; route.at(i * route.step, p);
        const half = p.w / 2, verge = route.side(p.i, p.t, sg > 0, 0), kind = route.flags[i * 8 + (sg > 0 ? 5 : 4)];
        for (let q = 0; q < W; q++, k++) {
          // the first columns follow the asphalt, the middle ones the outer edge of the verge and the foot of a wall
          const o = q < 3 ? half + O[q] : q === 3 ? half + verge : q === 4 ? half + verge + .5 : half + verge + O[q] - 1;
          const x = p.x - p.tz * o * sg, z = p.z + p.tx * o * sg;
          let y = q === 0 ? p.y - .02 * half - .12 : route.ground(x, z);
          if (kind === 4 && q === 3) y -= .35;                                       // a ditch
          pos.set([x, y, z], k * 3); route.color(x, z, c); col.set([sRGB(c[0]), sRGB(c[1]), sRGB(c[2])], k * 3);
          const g0 = [.5, .42, .95, .95, .7, .8][kind];
          bare[k] = q < 2 ? Math.max(.8, g0) : q === 2 ? Math.max(.45, g0) : q === 3 ? g0 * .8 : q === 4 ? g0 * .4 : 0;
        }
      }
      const e = new THREE.BufferGeometry();
      e.setAttribute('position', new THREE.BufferAttribute(pos, 3)); e.setAttribute('color', new THREE.BufferAttribute(col, 3)); e.setAttribute('bare', new THREE.BufferAttribute(bare, 1)); e.setIndex(ribbon(rows, W, sg < 0)); e.computeVertexNormals();
      const m = new THREE.Mesh(e, this.mat); m.receiveShadow = true; group.add(m);
    }
    return group;
  }

  farMesh() {
    const { route } = this, f = route.meta.far, pos = new Float32Array(f.w * f.h * 3), idx = new Uint32Array((f.w - 1) * (f.h - 1) * 6);
    for (let j = 0, k = 0; j < f.h; j++) for (let i = 0; i < f.w; i++, k++) pos.set([f.x0 + (i + .5) * f.res, route.far[k] / 10 - 6, f.z0 + (j + .5) * f.res], k * 3);
    for (let j = 0, k = 0; j < f.h - 1; j++) for (let i = 0; i < f.w - 1; i++, k += 6) { const o = j * f.w + i; idx.set([o, o + f.w, o + 1, o + 1, o + f.w, o + f.w + 1], k); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals();
    const m = new THREE.MeshStandardMaterial({ roughness: 1 }), T = route.meta.tile;
    const map = tex(route.base + 'far-color.jpg'); map.wrapS = map.wrapT = THREE.ClampToEdgeWrapping;
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, { tMask: { value: this.mask }, tFar: { value: map } });
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=position;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;uniform sampler2D tMask,tFar;' + NOISE).replace('#include <color_fragment>', `
        vec2 t=floor(vW.xz/${T}.)+vec2(32.,80.);
        if(texture2D(tMask,(t+.5)/vec2(64.,160.)).r>.5)discard;
        vec2 q=vec2((vW.x-(${f.x0}.))/${f.w * f.res}.,1.-(vW.z-(${f.z0}.))/${f.h * f.res}.);
        vec3 c=texture2D(tFar,q).rgb; float lum=dot(c,vec3(.3,.6,.1));
        float wood=1.-smoothstep(.055,.12,lum); c=mix(c*vec3(.75,1.,.45),c*vec3(.42,.58,.30),wood); diffuseColor.rgb=c*(.55+.9*fbm(vW.xz*mix(.03,.075,wood)));`);
    };
    const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; this.scene.add(mesh);
  }

  update(x, z, d, budget = 1) {
    const { route } = this, T = route.meta.tile, want = new Set();
    route.meta.tiles.forEach(([a, b], i) => { if (Math.hypot(a + T / 2 - x, b + T / 2 - z) < 2300) want.add(i); });
    for (const [i, m] of this.live) if (!want.has(i)) { this.scene.remove(m); m.geometry.dispose(); this.live.delete(i); this.cover(i, 0); }
    const todo = [...want].filter((i) => !this.live.has(i)).sort((a, b) => this.dist(a, x, z) - this.dist(b, x, z));
    for (const i of todo.slice(0, budget)) { const m = this.tile(i); this.scene.add(m); this.live.set(i, m); this.cover(i, 255); }
    const s0 = Math.floor(d / 400), ss = new Set();
    for (let s = s0 - 2; s <= s0 + 5; s++) if (s >= 0 && s * 400 < route.length) ss.add(s);
    for (const [s, m] of this.strips) if (!ss.has(s)) { this.scene.remove(m); m.children.forEach((c) => c.geometry.dispose()); this.strips.delete(s); }
    let left = budget;
    for (const s of ss) if (!this.strips.has(s) && left-- > 0) { const m = this.strip(s); this.scene.add(m); this.strips.set(s, m); }
    return todo.length;
  }

  dist(i, x, z) { const [a, b] = this.route.meta.tiles[i]; return Math.hypot(a + 320 - x, b + 320 - z); }
  cover(i, v) { const [a, b] = this.route.meta.tiles[i], T = this.route.meta.tile; this.mask.image.data[(Math.round(b / T) + 80) * 64 + Math.round(a / T) + 32] = v; this.mask.needsUpdate = true; }
}

export function ribbon(rows, w, flip = false) {
  const a = new Uint32Array((rows - 1) * (w - 1) * 6); let k = 0;
  for (let r = 0; r < rows - 1; r++) for (let q = 0; q < w - 1; q++, k += 6) { const o = r * w + q; a.set(flip ? [o, o + w, o + 1, o + 1, o + w, o + w + 1] : [o, o + 1, o + w, o + 1, o + w + 1, o + w], k); }
  return new THREE.BufferAttribute(a, 1);
}

// uv.x is meters from the middle, uv.y meters along the road.
export function asphaltMaterial(art) {
  const m = new THREE.MeshStandardMaterial({ roughness: .88, metalness: 0 });
  const u = { tA: { value: tex(art + 'asphalt-diff.webp') }, tN: { value: tex(art + 'asphalt-nor.webp', false) } };
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 marks;attribute float roadWidth;flat varying vec4 vMarks;varying float vRW;varying vec2 vR;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvMarks=marks;vRW=roadWidth;vR=uv;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nflat varying vec4 vMarks;varying float vRW;varying vec2 vR;uniform sampler2D tA,tN;float gRough;' + NOISE + `
      float band(float x,float w){float a=fwidth(x)*.75+.004;return 1.-smoothstep(w-a,w+a,abs(x));}
      float dash(float y,float on,float period){float p=mod(y,period),a=fwidth(y)*.75+.02;return smoothstep(0.,a,p)*(1.-smoothstep(on-a,on+a,p));}`)
      .replace('#include <color_fragment>', `
        float half_=vRW*.5, x=vR.x, y=vR.y, edge=half_-abs(x);
        float crumble=edge-.10*fbm(vec2(y*1.7,sign(x)*3.))-.12*vnoise(vec2(y*.35,5.));
        if(crumble<-.04)discard;
        vec3 a1=texture2D(tA,vR/vec2(4.3,4.3)).rgb,a2=texture2D(tA,vR.yx/9.7+.3).rgb;
        float age=vMarks.w, big=fbm(vR*vec2(.35,.06)), mid=fbm(vR*vec2(1.3,.5)+4.);
        vec3 c=mix(vec3(.052,.053,.056),vec3(.098,.098,.097),smoothstep(-.5,1.2,age))*(.72+.5*big);
        float tone=dot(mix(a1,a2,.35),vec3(.333))/.23;
        c*=.35+tone*.65;
        // two polished wheel paths in each lane, an oil line between them
        float lane=abs(abs(x)-half_*.5); float w1=(lane-.72)/.28,w2=lane/.33; c*=1.+.07*exp(-w1*w1)*mid*2.-.05*exp(-w2*w2)*big*2.;
        float seam=band(x-.16-.05*sin(y*.21),.010)*smoothstep(.55,.7,vnoise(vec2(y*.03,2.))); c*=1.-.35*seam;
        float cr=abs(fbm(vR*vec2(1.1,.42)+11.)-.5); float crack=(1.-smoothstep(.0008,.0045+fwidth(cr)*.8,cr))*smoothstep(.52,.68,fbm(vR*vec2(.5,.13)+31.))*smoothstep(.4,2.2,age+.4); c*=1.-.42*crack;
        float patchy=step(.62,vnoise(floor(vec2(x/1.75+20.,y/7.))*3.7))*step(2.5,age+vnoise(vec2(y*.02,8.))*.9)*step(abs(fract(x/1.75)-.5),.47); c*=1.-.33*patchy;
        c=mix(c,vec3(.24,.21,.165),.55*(1.-smoothstep(0.,.38,edge-.12*mid)));
        float wear=smoothstep(.30,.62,fbm(vR*vec2(9.,2.3))+.16)*(.62+.38*vnoise(vec2(y*.09,1.)));
        float cl=vMarks.x, line=0.;
        if(cl>.5&&cl<1.5)line=band(x,.065); else if(cl>1.5&&cl<2.5)line=band(x,.065)*dash(y,3.,9.); else if(cl>2.5)line=max(band(x-.13,.06),band(x+.13,.06));
        float el=x<0.?vMarks.y:vMarks.z;
        if(el>.5)line=max(line,band(edge-.26,.065)*(el>1.5?dash(y,1.,2.5):1.));
        c=mix(c,vec3(.62,.62,.6),line*wear); gRough=mix(.93-.1*big,.7,line*wear);
        diffuseColor.rgb=c;`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=gRough;')
      .replace('#include <normal_fragment_maps>', `vec3 tn=texture2D(tN,vR/vec2(4.3,4.3)).xyz*2.-1.; normal=normalize(normal+.35*(1.-smoothstep(4.,40.,length(vViewPosition)))*(tn.x*normalize(dFdx(vViewPosition)+1e-6)*-1.+tn.y*normalize(dFdy(vViewPosition)+1e-6)));`);
  };
  return m;
}
