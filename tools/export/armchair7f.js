// 7F の1人掛けの椅子 64 脚(背がまっすぐな椅子 10 と、丸い背が座面を囲む椅子 54)を、Poly Haven の ArmChair 01
// (CC0、https://polyhaven.com/a/ArmChair_01 作者 Kirill Sannikov)にする(2026-12-20 指示 20261220191600155 本人「見た目を変えずにやろう」)。
// 三角形は減らさない・色・柄・絵は元のまま(材質は写さずそのまま使う)。机は替えない。
// make_site.py が見本(script.js)の chair()・tub() の形を隠して入れ物(Group)を window.__ARM7 に集める(形を消すと、建物を組む所 visit が
//   入れ物の大きさ 0 で真ん中を原点と見なし、場所が 1.3 倍されずにずれるので、組み終わるまで隠して残す)。
//   入れ物は見本の場所・向き(+z が前: chair は机の方、tub は外向き)のまま、建物の入れ物(HOTEL)の中で縮まない所に置かれている。
//   ここでモデルを後から入れ物の中に足す(読み込みは非同期。window.__S はこれが済んでから立つ)。
// 減らす椅子(2026-12-20 指示 20261220200900156「7階のいすをへらせばよくない？」「通路に近いところにおかない」): chairs7f_skip.json の
//   世界の座標 [x, z] に立つ入れ物を、モデルを入れずに建物から外す(座る所も出ない)。一覧の数と外した数が違えば止める
// 座る所: 入れ物ごとに1席。seats.js が userData.seats([x,床,z,前x,前z]、世界の座標)を読み、種類は見本のまま chair7・tub7
// 向き(2026-12-21 指示 20261221111600169 本人「7階の椅子も大丈夫？むき」): 2F(dining2f.js)と同じく、置いた後にモデルの前向きを形から求め(model_front.js)、
//   入れ物の +z(chair は机の方・tub は見本どおり小さい机から外向き、script.js の chair()・tub())から 30 度より外れていたら止める
import {frontOf} from './model_front.js';
export default async function({THREE, groups}) {
  if (!groups.length) throw new Error('7F の椅子の入れ物が無い(make_site.py の chair・tub の置き換えが当たっていない)');
  const {GLTFLoader} = await import('three/addons/loaders/GLTFLoader.js');
  const g = await new Promise((ok, ng) => new GLTFLoader().load('models/ArmChair_01/ArmChair_01_1k.gltf', ok, undefined, ng));
  const skip = (await (await fetch('chairs7f_skip.json')).json()).remove; let out = 0;
  g.scene.updateMatrixWorld(true);
  const bb = new THREE.Box3().setFromObject(g.scene), mid = bb.getCenter(new THREE.Vector3());
  for (const G of groups) {
    G.updateMatrixWorld(true); const w = new THREE.Vector3(); G.getWorldPosition(w);
    if (skip.some(([x, z]) => Math.hypot(w.x - x, w.z - z) < .3)) { G.parent.remove(G); out++; continue; }
    for (const c of [...G.children]) if (c.isMesh) G.remove(c);   // 見本の形(建物を組む時の大きさの目安に隠して残した物)を外す
    const o = g.scene.clone(true); o.name = 'ArmChair01_7F'; o.position.set(-mid.x, -bb.min.y, -mid.z);   // 真ん中を入れ物の位置に、脚を床に
    G.add(o); G.updateMatrixWorld(true);
    const fm = frontOf(THREE, G);   // 入れ物の中の座標で、+z が前
    if (!fm || fm.z < Math.cos(Math.PI / 6)) throw new Error(`7F の椅子(${G.userData.seatKind})の座る面が入れ物の前から ${fm ? Math.round(Math.acos(Math.max(-1, Math.min(1, fm.z))) * 180 / Math.PI) : '?'} 度ずれている`);
    const p = new THREE.Vector3(), q = new THREE.Quaternion(); G.getWorldPosition(p); G.getWorldQuaternion(q);
    const f = new THREE.Vector3(0, 0, 1).applyQuaternion(q); f.y = 0; f.normalize();
    G.userData.seats = [[p.x + f.x * .1, p.y, p.z + f.z * .1, f.x, f.z]]; G.userData.seatUnit = true;
  }
  if (out !== skip.length) throw new Error(`7F の減らす椅子: 一覧 ${skip.length} 脚のうち ${out} 脚しか見つからない(chairs7f_skip.json の座標)`);
  return groups.length - out;
}
