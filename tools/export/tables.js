// 机と、椅子・ソファが机のほうを向いているかの確かめ(2026-12-21 指示 20261221120300170 本人「背を向けたらあかんよ　机に背を向けておくなんておかしいやろ」)。
// 見本どおりでも、机に背を向けた席は置かない。席の近くに机があれば、席の前の向きが机のほう(30 度以内、または前へ伸ばした線が机の天板に当たる)でなければだめ。
// 机の見分け方(見本 preview/script.js の天板の形。どれも丸い天板):
//   ctable      CylinderGeometry(.55,.55,.05)(647 行。1F のソファの組・7F の背がまっすぐな椅子の机)
//   diningTable CylinderGeometry(.9,.9,.04)  (746 行。1F・2F の食卓)
//   ptable      CylinderGeometry(.42,.42,.03)(762 行。1F の青いラウンジ)
//   sideT       CylinderGeometry(.42,.42,.04)(1363 行。7F の丸い背の椅子のまんなかの小さい机)
// 使う所: armchair7f.js(置く時に机へ向ける)・seats.js(全部の席を確かめ、外れた席があれば書き出さずに止める)・shoot_top7f.js(上からの画)
export const TABLE_TOPS = [[.55, .55, .05], [.9, .9, .04], [.42, .42, .03], [.42, .42, .04]];
export const NEAR = 1.6;   // 天板のふちからこの距離(m)より近い机を「その席の机」と見る(7F の丸い背の椅子は天板のふちから約 .53 m、食卓は約 .3 m)
export const MAXDEG = 30;
// 見本の場面から机を集める → [{x, y, z, r}](世界の座標、天板の真ん中と半径)
export function tablesOf(T, scene) {
  const out = [], n4 = (a, b) => Math.abs(a - b) < 1e-4; scene.updateMatrixWorld(true);
  scene.traverse(m => {
    const g = m.isMesh && m.geometry; if (!g || g.type !== 'CylinderGeometry') return; const p = g.parameters || {};
    if (!TABLE_TOPS.some(([t, b, h]) => n4(p.radiusTop, t) && n4(p.radiusBottom, b) && n4(p.height, h))) return;
    const B = new T.Box3().setFromObject(m), c = B.getCenter(new T.Vector3());
    out.push({x: c.x, y: c.y, z: c.z, r: (B.max.x - B.min.x) / 2});
  });
  return out;
}
// 席(座る所 p = {x, y, z}、前の向き fw = {x, z})の机。近くに机が無ければ null。
// ok: 机への向きとの角度が MAXDEG 以内か、前へ伸ばした線が天板の円に当たる(長いソファの端の席など)
export function tableCheck(tables, p, fw) {
  let best = null, bd = 1e9;
  for (const t of tables) { if (Math.abs(t.y - p.y) > 1) continue; const d = Math.hypot(t.x - p.x, t.z - p.z) - t.r; if (d < NEAR && d < bd) { bd = d; best = t } }
  if (!best) return null;
  const n = Math.hypot(fw.x, fw.z) || 1, fx = fw.x / n, fz = fw.z / n, dx = best.x - p.x, dz = best.z - p.z, dl = Math.hypot(dx, dz) || 1;
  const deg = Math.acos(Math.max(-1, Math.min(1, (fx * dx + fz * dz) / dl))) * 180 / Math.PI;
  const along = fx * dx + fz * dz, off = Math.abs(fx * dz - fz * dx);   // 前の線から机の真ん中までの横のずれ
  return {deg: Math.round(deg), ok: deg <= MAXDEG || (along > 0 && off < best.r), table: best, gap: Math.round(bd * 100) / 100};
}
