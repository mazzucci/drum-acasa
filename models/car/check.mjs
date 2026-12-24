// Optional second check with Khronos glTF Validator and the actual GLTFLoader.
// Install both packages into work, never the game runtime.
import validator from "./work/node_modules/gltf-validator/index.js";
import { GLTFLoader } from "./work/node_modules/three/examples/jsm/loaders/GLTFLoader.js";
import { Box3, Vector3 } from "./work/node_modules/three/build/three.module.js";
import fs from "node:fs/promises";
import assert from "node:assert/strict";
globalThis.self = globalThis;
// Node has no GPU texture upload. PNG payloads are decoded in validate.py.
globalThis.createImageBitmap = async (b) => {
  const view = new DataView(await b.arrayBuffer());
  return { width: view.getUint32(16), height: view.getUint32(20), close() {} };
};
for (let file of ["car.glb", "car_lod.glb"]) {
  const b = await fs.readFile(file);
  const r = await validator.validateBytes(new Uint8Array(b), { uri: file, maxIssues: 1000 });
  await fs.writeFile("work/" + file + ".json", JSON.stringify(r, null, 2));
  console.log(file, r.issues.numErrors, r.issues.numWarnings, [
    ...new Set(r.issues.messages.map((a) => a.code)),
  ]);
  console.log(r.issues.messages.filter((a) => a.severity < 2).slice(0, 4));
  const loader = new GLTFLoader();
  const { scene } = await loader.parseAsync(
    b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength),
    "",
  );
  const ext = new Box3().setFromObject(scene, true);
  console.log("overall bounds", ext.min.toArray(), ext.max.toArray());
  const materials = new Map();
  scene.traverse((o) => {
    if (o.material) materials.set(o.material.name, o.material);
  });
  assert.ok(materials.get("paint").clearcoat > 0.6);
  for (const n of "body glass chrome lights_head lights_brake wheel_fl wheel_fr wheel_rl wheel_rr steering_wheel interior rack".split(
    " ",
  ))
    assert(scene.getObjectByName(n));
  for (let n of ["wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"]) {
    let pivot = scene.getObjectByName(n);
    let pos = pivot.getWorldPosition(new Vector3());
    pivot.rotateX(Math.PI / 3);
    assert(pos.distanceTo(pivot.getWorldPosition(new Vector3())) < 1e-6);
  }
  assert.equal(r.issues.numErrors, 0);
  assert.equal(r.issues.numWarnings, 0);
}
