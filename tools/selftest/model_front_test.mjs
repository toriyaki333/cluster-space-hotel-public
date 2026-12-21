// model_front.js(家具の前向きを形から求める)を、置いているモデルそのもので本当に動かす(2026-12-21 指示 20261221111600169)。
// 前向きの求め方を Python の別の計算だけで確かめて main に入れ、seats の書き出しで Sofa 02 の前向きが決まらず止まったため。
// three.js は使わず、model_front.js が使う所(Vector3・Matrix4・Box3)だけの小さな代わりで動かす。glTF の頂点は節の位置・回転・大きさを掛けて渡す。
// 使い方: node tools/selftest/model_front_test.mjs <リポジトリ>   → 3 つのモデルが +z から 30 度以内で、決まらない(null)物が無ければ 0
import fs from 'fs'; import path from 'path'; import {pathToFileURL} from 'url';
const R = process.argv[2] || '.';
class V { constructor(x = 0, y = 0, z = 0) { this.x = x; this.y = y; this.z = z } clone() { return new V(this.x, this.y, this.z) }
  fromBufferAttribute(a, i) { this.x = a.getX(i); this.y = a.getY(i); this.z = a.getZ(i); return this } applyMatrix4() { return this } }
class M { copy() { return this } invert() { return this } }
class B { setFromPoints(P) { this.min = new V(Infinity, Infinity, Infinity); this.max = new V(-Infinity, -Infinity, -Infinity);
    for (const p of P) for (const k of 'xyz') { this.min[k] = Math.min(this.min[k], p[k]); this.max[k] = Math.max(this.max[k], p[k]) } return this }
  getCenter(o) { o.x = (this.min.x + this.max.x) / 2; o.y = (this.min.y + this.max.y) / 2; o.z = (this.min.z + this.max.z) / 2; return o } }
const T = {Vector3: V, Matrix4: M, Box3: B};
function load(file) {   // glTF の頂点を、節の行列を掛けて1つの形に
  const g = JSON.parse(fs.readFileSync(file, 'utf8')), d = path.dirname(file), bufs = g.buffers.map(b => fs.readFileSync(path.join(d, b.uri)));
  const pos = []; const mul = (a, b) => { const o = new Array(16).fill(0); for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k]; return o };
  const trs = n => { if (n.matrix) return n.matrix; const [x, y, z, w] = n.rotation || [0, 0, 0, 1], [sx, sy, sz] = n.scale || [1, 1, 1], t = n.translation || [0, 0, 0];
    return [(1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0, 2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0,
      2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0, t[0], t[1], t[2], 1] };
  const walk = (i, P) => { const n = g.nodes[i], W = mul(P, trs(n));
    if (n.mesh !== undefined) for (const pr of g.meshes[n.mesh].primitives) { const a = g.accessors[pr.attributes.POSITION], bv = g.bufferViews[a.bufferView], b = bufs[bv.buffer];
      const o = (bv.byteOffset || 0) + (a.byteOffset || 0), st = bv.byteStride || 12;
      for (let j = 0; j < a.count; j++) { const x = b.readFloatLE(o + j * st), y = b.readFloatLE(o + j * st + 4), z = b.readFloatLE(o + j * st + 8);
        pos.push(W[0] * x + W[4] * y + W[8] * z + W[12], W[1] * x + W[5] * y + W[9] * z + W[13], W[2] * x + W[6] * y + W[10] * z + W[14]) } }
    for (const c of n.children || []) walk(c, W) };
  for (const r of g.scenes[g.scene || 0].nodes) walk(r, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
  const attr = {count: pos.length / 3, getX: i => pos[i * 3], getY: i => pos[i * 3 + 1], getZ: i => pos[i * 3 + 2]};
  const mesh = {isMesh: true, matrixWorld: new M(), geometry: {attributes: {position: attr}}};
  return {updateMatrixWorld() {}, matrixWorld: new M(), traverse(f) { f(mesh) }};
}
const {frontOf} = await import(pathToFileURL(path.resolve(R, 'tools/export/model_front.js')).href);
const ms = process.argv.slice(3).length ? process.argv.slice(3) : ['sofa_02/original/sofa_02_1k.gltf', 'ArmChair_01/original/ArmChair_01_1k.gltf', 'modern_arm_chair_01/original/modern_arm_chair_01_1k.gltf'];
let bad = 0;
for (const m of ms) { const f = frontOf(T, load(path.join(R, 'docs/models', m))); const deg = f ? Math.round(Math.acos(Math.max(-1, Math.min(1, f.z))) * 180 / Math.PI) : null;
  console.log(`${m}: ${f ? `前 (${f.x.toFixed(2)}, ${f.z.toFixed(2)})・+z から ${deg} 度` : '前が決まらない'}`); if (deg === null || deg > 30) bad++ }
process.exit(bad ? 1 : 0);
