// エレベーターの扉に、押すと行く階を表示する(2026-12-21 指示 20261221081600161「エレベーターの扉に　何階に行くのかを表示して欲しい、オシャレに表示して」
//   ・20261221092700166 本人「エレベーターはあんに」= 案2: 扉のガラスに淡く光る細い数字と FLOOR)。
// 行き先は Builder の DoorTo と同じ(指示 00140): 0 番は上へ・1 番は下へ。1F は 1 番が 7F へ直行、7F は 0 番が 1F へ直行。止まる階 1F・2F・3F・7F の扉だけ
// 字体: Poiret One(SIL Open Font License 1.1、tools/fonts/OFL-PoiretOne.txt)。建物を広げた後に置くので、世界の座標(筒の中心は ×HK、筒の半径はそのまま)
// 2026-12-23 指示 20261223070500223「エレベーターの階数表示がめり込んでる」: 板は扉のガラス(半透明・奥行きを書かない)の 6 cm 前。軽量化(Builder の DM 'L')で
//   1 機の扉のガラスは全部の階で1つの形になり、その形の真ん中は縦穴の中ほど。半透明は形の真ん中の遠さで描く順を決めるので、階によってはガラスが板の後に描かれ、
//   板がガラスの奥に見える(見当)。板の描く順を 1 つ後(renderOrder 1 → Unity の renderQueue 3001)にして、いつもガラスの後に描く
export default async function({THREE, scene, LIFTS, HK}) {
  const ff = new FontFace('PoiretOne', 'url(fonts/PoiretOne-Regular.ttf)'); await ff.load(); document.fonts.add(ff);
  const FL = [0, 12, 19.5, 27, 34.5, 42, 49.5], STOPS = [0, 1, 2, 6], RG = 1.62;
  const doorTo = (l, f) => { const i = STOPS.indexOf(f), n = STOPS.length - 1; if (i < 0) return -1; if (i === 0) return l === 0 ? STOPS[1] : STOPS[n]; if (i === n) return l === 1 ? STOPS[n - 1] : STOPS[0]; return l === 0 ? STOPS[i + 1] : STOPS[i - 1]; };
  const tex = {};
  const label = to => { if (tex[to]) return tex[to]; const c = document.createElement('canvas'); c.width = c.height = 512; const x = c.getContext('2d');
    x.fillStyle = 'rgba(225,230,255,1)'; x.strokeStyle = 'rgba(225,230,255,.9)'; x.shadowColor = 'rgba(170,180,255,.9)'; x.shadowBlur = 24; x.textAlign = 'center'; x.textBaseline = 'alphabetic';
    x.font = '300px PoiretOne'; x.fillText(String(to + 1).padStart(2, '0'), 256, 330); x.lineWidth = 4; x.beginPath(); x.moveTo(96, 372); x.lineTo(416, 372); x.stroke();
    x.font = '64px PoiretOne'; [...'FLOOR'].forEach((ch, i) => x.fillText(ch, 256 + (i - 2) * 62, 448));
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.name = 'liftlabel_' + (to + 1); return tex[to] = t; };
  let n = 0;
  LIFTS.forEach((L, l) => { for (const f of STOPS) { const to = doorTo(l, f); if (to < 0) continue;
    const d = new THREE.Vector3(Math.cos(L.phi), 0, Math.sin(L.phi)), p = new THREE.Vector3(L.E.x * HK, FL[f] + 1.55, L.E.z * HK).addScaledVector(d, RG + .13);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(.9, .9), new THREE.MeshBasicMaterial({map: label(to), transparent: true, depthWrite: false, toneMapped: false}));
    m.name = `LiftLabel_L${l}_${f + 1}F_to${to + 1}F`; m.renderOrder = 1; m.position.copy(p); m.lookAt(p.clone().add(d)); scene.add(m); n++ } });
  if (n !== 8) throw new Error(`エレベーターの扉の階表示が ${n} 枚(8 枚のはず)`);
  return n;
}
