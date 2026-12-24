// Optional WebGL2 check. The page and every request are fulfilled from disk.
// The Chromium profile, unpacked runtime and captures stay under work/.
import fs from "node:fs/promises";
import path from "node:path";
import assert from "node:assert/strict";
const temp = path.resolve("work/browser");
await fs.mkdir(temp, { recursive: true });
Object.assign(process.env, { TMPDIR: temp, HOME: temp, XDG_CACHE_HOME: temp });
const { chromium } = await import("./work/node_modules/playwright-core/index.mjs");
const { default: shell } = await import(
  "./work/node_modules/@sparticuz/chromium/build/esm/index.js"
);
const browser = await chromium.launch({
  executablePath: await shell.executablePath(),
  args: [
    "--use-gl=angle",
    "--use-angle=swiftshader",
    "--enable-unsafe-swiftshader",
    "--ignore-gpu-blocklist",
    "--disable-background-networking",
  ],
});
try {
  const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
  const errors = [];
  page.on("pageerror", (error) => errors.push(String(error)));
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push(msg.text());
    if (msg.type() === "warning") console.warn(msg.text().slice(0, 240));
  });
  await page.route("**/*", async (route) => {
    const { origin, pathname } = new URL(route.request().url());
    if (origin !== "http://vehicle.test") return route.abort();
    if (pathname === "/")
      return route.fulfill({
        contentType: "text/html",
        body: '<script type="importmap">{"imports":{"three":"/build/three.module.js"}}</script>',
      });
    if (["/car.glb", "/car_lod.glb"].includes(pathname)) {
      return route.fulfill({ path: pathname.slice(1), contentType: "model/gltf-binary" });
    }
    if (/^\/(build|examples\/jsm)\/[A-Za-z0-9_./-]+\.js$/.test(pathname)) {
      return route.fulfill({
        path: "work/node_modules/three" + pathname,
        contentType: "text/javascript",
      });
    }
    return route.abort();
  });
  await page.goto("http://vehicle.test");
  const renders = await page.evaluate(async () => {
    const T = await import("three");
    const { GLTFLoader } = await import("/examples/jsm/loaders/GLTFLoader.js");
    const { RoomEnvironment } = await import("/examples/jsm/environments/RoomEnvironment.js");
    const renderer = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    const gl = renderer.getContext();
    if (!(gl instanceof WebGL2RenderingContext)) throw Error("WebGL2 missing");
    renderer.setSize(960, 540);
    renderer.toneMapping = T.ACESFilmicToneMapping;
    const world = new T.Scene();
    world.background = new T.Color(0xb0b7bf);
    const generator = new T.PMREMGenerator(renderer);
    world.environment = generator.fromScene(new RoomEnvironment(), 0.04).texture;
    const sun = new T.DirectionalLight(0xfff4df, 2.1);
    sun.position.set(-4, 5, -3);
    world.add(sun);
    const cam = new T.PerspectiveCamera(22, 16 / 9, 0.03, 150);
    const frames = [];
    for (const file of ["car", "car_lod"]) {
      const { scene } = await new GLTFLoader().loadAsync("/" + file + ".glb");
      world.add(scene);
      const images = new Set();
      scene.traverse((o) => {
        if (!o.material) return;
        for (const v of Object.values(o.material)) {
          if (!v?.isTexture) continue;
          if (!v.image?.width || !v.image?.height) throw Error("Missing texture");
          images.add(v.image);
        }
      });
      for (const direction of [-1, 1]) {
        cam.position.set(-4.75, 2.1, direction * 6.3);
        cam.lookAt(0, 0.84, 0.08);
        renderer.render(world, cam);
        const png = renderer.domElement.toDataURL().split(",")[1];
        frames.push({
          file,
          direction,
          images: images.size,
          png,
          calls: renderer.info.render.calls,
          triangles: renderer.info.render.triangles,
          webglError: gl.getError(),
          three: T.REVISION,
        });
      }
      world.remove(scene);
    }
    return frames;
  });
  for (const { png, ...data } of renders) {
    console.log(data);
    assert.equal(data.webglError, 0);
    assert.equal(data.images, data.file === "car" ? 14 : 2);
    assert.ok(data.triangles > 11000);
    const name = data.file + (data.direction < 0 ? "_front" : "_back");
    await fs.writeFile("work/webgl_" + name + ".png", Buffer.from(png, "base64"));
  }
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}
