// 2F の食卓の椅子 116 脚(見本 script.js 749〜751 行、箱を組んだ椅子)を、Poly Haven の Modern Arm Chair 01
// (CC0、https://polyhaven.com/a/modern_arm_chair_01)にする(2026-12-21 指示 20261221092700167 本人「モダンアートチェアーをさいよう」)。
// 色・柄・絵は配布元のまま(指示 00145)。1F の食卓の椅子は替えない。
// 向き(指示 20261221092700168 本人「椅子の向きちがうよー」): 見本の椅子は入れ物の -z が机の方。配布元のモデルは前向きの軸がまちまちなので、
//   前向きを形から求め(model_front.js)、座る面が机の方を向くように回す。置いた後に 30 度より外れていたら止める(__S が立たず、待つ道具が止まる)。
// make_site.py が見本の椅子の形を隠して入れ物(Group)を window.__DIN2 に集める。座る所は入れ物ごとに1席(種類は見本のまま dining)
import {frontOf} from './model_front.js';
export default async function({THREE, groups}) {
  if (groups.length !== 116) throw new Error(`2F の食卓の椅子の入れ物が ${groups.length} 個(116 のはず。make_site.py の置き換えを確かめる)`);
  const {GLTFLoader} = await import('three/addons/loaders/GLTFLoader.js');
  const g = await new Promise((ok, ng) => new GLTFLoader().load('models/modern_arm_chair_01/modern_arm_chair_01_1k.gltf', ok, undefined, ng));
  g.scene.updateMatrixWorld(true);
  const bb = new THREE.Box3().setFromObject(g.scene), mid = bb.getCenter(new THREE.Vector3()), mf = frontOf(THREE, g.scene);
  if (!mf) throw new Error('Modern Arm Chair 01 の前向きが形から決まらない');
  const yaw = Math.PI - Math.atan2(mf.x, mf.z);   // モデルの前 → 入れ物の -z(机の方)
  for (const G of groups) {
    for (const c of [...G.children]) if (c.isMesh) G.remove(c);
    const pv = new THREE.Group(); pv.rotation.y = yaw; const o = g.scene.clone(true); o.name = 'ModernArmChair01_2F';
    o.position.set(-mid.x, -bb.min.y, -mid.z); pv.add(o); G.add(pv); G.updateMatrixWorld(true);
    const f = frontOf(THREE, G);   // 入れ物の中の座標で、-z が机
    if (!f || -f.z < Math.cos(Math.PI / 6)) throw new Error(`2F の椅子の座る面が机から ${f ? Math.round(Math.acos(Math.max(-1, Math.min(1, -f.z))) * 180 / Math.PI) : '?'} 度ずれている`);
    const p = new THREE.Vector3(), q = new THREE.Quaternion(); G.getWorldPosition(p); G.getWorldQuaternion(q);
    const w = new THREE.Vector3(0, 0, -1).applyQuaternion(q); w.y = 0; w.normalize();
    G.userData.seats = [[p.x + w.x * .1, p.y, p.z + w.z * .1, w.x, w.z]]; G.userData.seatUnit = true;
  }
  return groups.length;
}
