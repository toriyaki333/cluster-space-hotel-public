// モデルの前向き(座る面が向く向き)を形から求める(2026-12-21 指示 20261221092700168 本人「椅子の向きちがうよー」)。
// 配布元のモデルは前向きの軸がまちまち(Modern Arm Chair 01 は +z が前で、見本の食卓の椅子は -z が前)なので、回し方を写すと机に背を向けた。
// 求め方: モデル自身の座標で、高さの上 25% の点(背もたれ)の真ん中から、高さの下半分の点(座面・脚)の真ん中へ向かう向き(水平)が前。
// 2026-12-21 指示 20261221111600169: 前は「全体の箱の真ん中」へ向けていたが、背が後ろに大きく倒れた Sofa 02 では箱の真ん中が後ろへずれ、前後が逆に出た
//   (Python で頂点から確かめ: 箱の真ん中で -z、下半分の真ん中で +z。ArmChair 01・Modern Arm Chair 01 はどちらでも +z)
// frontOf(THREE, obj) → {x, z}(obj の中の座標、長さ 1)。背もたれの無い物は前が決まらないので null
export function frontOf(T, obj) {
  obj.updateMatrixWorld(true); const inv = new T.Matrix4().copy(obj.matrixWorld).invert(), P = [], v = new T.Vector3();
  obj.traverse(m => { if (!m.isMesh) return; const a = m.geometry.attributes.position; for (let i = 0; i < a.count; i += Math.max(1, Math.floor(a.count / 4000))) { v.fromBufferAttribute(a, i).applyMatrix4(m.matrixWorld).applyMatrix4(inv); P.push(v.clone()) } });
  const b = new T.Box3().setFromPoints(P), top = b.min.y + .75 * (b.max.y - b.min.y), half = b.min.y + .5 * (b.max.y - b.min.y);
  const back = P.filter(p => p.y >= top), low = P.filter(p => p.y < half); if (!back.length || !low.length) return null;
  const c = { x: low.reduce((s, p) => s + p.x, 0) / low.length, z: low.reduce((s, p) => s + p.z, 0) / low.length };
  const bx = back.reduce((s, p) => s + p.x, 0) / back.length, bz = back.reduce((s, p) => s + p.z, 0) / back.length;
  const fx = c.x - bx, fz = c.z - bz, n = Math.hypot(fx, fz); return n < .05 ? null : { x: fx / n, z: fz / n };
}
