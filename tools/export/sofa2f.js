// 2F クラゲの水槽のまわりのソファを、Poly Haven の Sofa 02(CC0、https://polyhaven.com/a/sofa_02 作者 Kirill Sannikov)にする(2026-12-20 指示 20261220185500154)。
// 本人の決め: 色は紫と金(元の絵は1枚も外さない)・長さは伸ばさない・弧 66 度の1か所に約 33 度の曲げを2台ずつ、4か所で計8台・半径 3.15 m・背は水槽側。
// make_site.py が見本(script.js)の水槽まわりの arcBox 4 組の代わりにこれを呼ぶ。読み込みは後から(非同期)なので、
//   置く所は世界の座標(見本の横 x・z を HK=1.3 倍した後)で、建物の入れ物(HOTEL)には入れない。window.__S はこれが済んでから立つ。
// 曲げ方: 横(x)を角度に、長さそのまま(角度 = x / 3.15)。前後(z)を半径に(背 = -z が水槽側)。法線も同じ向きに回す(右手系のまま、裏返さない)
// 色: 元の材質を写し、色の絵だけ「柄の明暗を残して平均が紫・金になる」ように染める(tools/models/try_model.js の dye と同じ)。凹凸・粗さ・金属の絵はそのまま
// 座る所: 1台に2席(横 ±0.45 m)。seats.js が userData.seats を読む
import {frontOf} from './model_front.js';
export default async function({THREE, scene, c, y}) {
  const {GLTFLoader} = await import('three/addons/loaders/GLTFLoader.js');
  const g = await new Promise((ok, ng) => new GLTFLoader().load('models/sofa_02/sofa_02_1k.gltf', ok, undefined, ng));
  const R = 3.15, SPAN = 33, VEL = '#4a2a9a', GOLD = '#e0b25a', LEG = .1;   // 色は見本の velvet(0x4a2a9a)・goldM(0xe0b25a)、script.js の 2F 水槽まわり
  const dyed = {};
  const dye = (tex, hex) => {
    if (!tex || !tex.image) return tex; const k = tex.uuid + hex; if (dyed[k]) return dyed[k];
    const im = tex.image, cv = document.createElement('canvas'); cv.width = im.width; cv.height = im.height; const x = cv.getContext('2d'); x.drawImage(im, 0, 0);
    const d = x.getImageData(0, 0, cv.width, cv.height), a = d.data; let sum = 0;
    for (let i = 0; i < a.length; i += 4) sum += .2126 * a[i] + .7152 * a[i + 1] + .0722 * a[i + 2];
    const mean = sum / (a.length / 4) || 1, col = new THREE.Color(hex), t = [col.r, col.g, col.b].map(v => v * 255);
    for (let i = 0; i < a.length; i += 4) { const L = (.2126 * a[i] + .7152 * a[i + 1] + .0722 * a[i + 2]) / mean; a[i] = Math.min(255, t[0] * L); a[i + 1] = Math.min(255, t[1] * L); a[i + 2] = Math.min(255, t[2] * L) }
    x.putImageData(d, 0, 0); const o = new THREE.CanvasTexture(cv);
    for (const f of ['wrapS', 'wrapT', 'flipY', 'colorSpace']) o[f] = tex[f]; o.name = (tex.name || 'diff') + '_' + hex.slice(1); o.needsUpdate = true; return dyed[k] = o };
  const recolor = (mt, hex, tag) => { const o = mt.clone(); o.map = dye(mt.map, hex); o.color.set(mt.map ? 0xffffff : hex); o.name = `${mt.name}_${tag}`; return o };
  const parts = []; g.scene.updateMatrixWorld(true);
  g.scene.traverse(m => { if (m.isMesh) parts.push(m) });
  const bb = new THREE.Box3().setFromObject(g.scene), mid = bb.getCenter(new THREE.Vector3());
  // 向き(2026-12-21 指示 20261221111600169): 下の曲げは「背 = -z」を水槽側に置く。配布元のモデルの前向きを形から求め(model_front.js)、+z から 30 度より外れていたら止める
  const mf = frontOf(THREE, g.scene);
  if (!mf || mf.z < Math.cos(Math.PI / 6)) throw new Error(`Sofa 02 の前向きが +z から ${mf ? Math.round(Math.acos(Math.max(-1, Math.min(1, mf.z))) * 180 / Math.PI) : '?'} 度ずれている(背が水槽側にならない)`);
  const mats = new Map();
  const matOf = (mt, gold) => { const k = mt.uuid + gold; if (!mats.has(k)) mats.set(k, recolor(mt, gold ? GOLD : VEL, gold ? 'gold' : 'velvet')); return mats.get(k) };
  const SG = new THREE.Group(); SG.name = 'Sofa02_2F'; const seats = [];
  const centers = []; for (let k = 0; k < 4; k++) for (const h of [-1, 1]) centers.push((k * 90 + 45 + h * SPAN / 2) * Math.PI / 180);   // 見本の弧 k*90+12〜78 度の真ん中 45 度の左右
  for (const th0 of centers) {
    const one = new THREE.Group(); one.name = 'Sofa02_2F_one'; one.userData.seatUnit = true;
    for (const m of parts) {
      const geo = m.geometry.clone(); geo.applyMatrix4(m.matrixWorld); geo.translate(-mid.x, -bb.min.y, -mid.z);
      const P = geo.attributes.position, N = geo.attributes.normal, v = new THREE.Vector3(), n = new THREE.Vector3();
      for (let i = 0; i < P.count; i++) {
        v.fromBufferAttribute(P, i); const th = th0 - v.x / R, rr = R + v.z, s = Math.sin(th), co = Math.cos(th);
        P.setXYZ(i, c.x + co * rr, y + v.y, c.z + s * rr);
        if (N) { n.fromBufferAttribute(N, i); N.setXYZ(i, n.x * s + n.z * co, n.y, -n.x * co + n.z * s) }   // 横 → (sinθ,0,-cosθ)、前 → (cosθ,0,sinθ)
      }
      P.needsUpdate = true; if (N) N.needsUpdate = true; geo.computeBoundingBox(); geo.computeBoundingSphere();
      // 脚(床から LEG m より下の三角形)を金に分ける。書き出しが1つの形に1つの材質なので、形を2つに分ける
      const I = geo.index ? geo.index.array : [...Array(P.count).keys()], up = [], lo = [];
      for (let i = 0; i < I.length; i += 3) { const t3 = [I[i], I[i + 1], I[i + 2]]; (Math.max(...t3.map(q => P.getY(q))) < y + LEG ? lo : up).push(...t3) }
      for (const [idx, gold] of [[up, false], [lo, true]]) { if (!idx.length) continue; const gg = geo.clone(); gg.setIndex(idx); gg.computeBoundingBox(); gg.computeBoundingSphere();
        const mm = new THREE.Mesh(gg, matOf(m.material, gold)); mm.name = `Sofa02_${gold ? 'gold' : 'velvet'}`; one.add(mm) }
    }
    for (const sx of [-.45, .45]) { const th = th0 - sx / R; seats.push([c.x + Math.cos(th) * (R + .1), y, c.z + Math.sin(th) * (R + .1), Math.cos(th), Math.sin(th)]) }   // 座面の真ん中あたり、前は外向き
    SG.add(one);
  }
  SG.userData.seats = seats; SG.userData.seatKind = 'sofa2f'; SG.userData.seatHalfW = .44;   // 席の幅は 0.88 m(1台 1.81 m に2席)
  scene.add(SG); return SG;
}
