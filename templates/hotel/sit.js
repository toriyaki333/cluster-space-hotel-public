// 宇宙ホテルのブラウザ版で、cluster と同じ「椅子をクリックすると座る・もう一度クリックか W/A/S/D で降りる」と
// 「エレベーターのボタンをクリックすると、その階の乗り場へワープ」を試す(2026-12-20 指示 20261220134100129「ブラウザでテストしたい」)。
// 席とボタンの位置は Unity と同じ表(seats.json・lift_buttons.json、Builder が cluster の Ridable Item・WarpPlayerGimmick を作る元)。
// 見本の歩きの中身は window.__W(make_pages_hotel.py が出す)から動かす。形は足さない(見た目は撮影と同じ)
(async () => {
  const wait = () => new Promise(r => { const t = setInterval(() => { if (window.__S && window.__W) { clearInterval(t); r(); } }, 200); });
  await wait();
  const { camera, renderer, THREE, HK } = window.__S, W = window.__W;
  const [S, L, C] = await Promise.all(['seats.json', 'lift_buttons.json', 'seats_on.json'].map(f => fetch(f).then(r => r.json())));
  const on = C.all ? null : new Set(C.on);   // 表は Assets/SpaceHotel/Data/seats_on.json(Unity と同じ)
  const seats = S.seats.filter(q => !on || on.has(`${q.f}F ${q.k}`));
  const REACH = 4;   // クリックが届く距離(m、見当。cluster の届く距離は資料に数が無い)
  const EYE = .65;   // 座った時の目の高さ = 座る所 + 0.65 m(見当)
  const hud = document.createElement('div');
  hud.style.cssText = 'position:fixed;left:8px;bottom:8px;padding:4px 8px;background:#0008;color:#fff;font:13px sans-serif;border-radius:4px;z-index:9';
  document.body.appendChild(hud);
  const say = t => hud.textContent = t;
  say(`座れる席 ${seats.length}・エレベーターは扉をクリック(0 番 上へ・1 番 下へ、1F と 7F の片方は直行)`);
  // 画面の点 → 歩きの座標(x・z は HK で割る)の光線
  function ray(e) {
    const r = renderer.domElement.getBoundingClientRect();
    const v = new THREE.Vector3(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1, .5).unproject(camera);
    const o = camera.position.clone(), d = v.sub(o).normalize();
    return { o: [o.x / HK, o.y, o.z / HK], d: [d.x / HK, d.y, d.z / HK] };
  }
  // 向きのある箱(中心 c・大きさ z・前 fw)と光線の当たり(当たれば距離のもと t)
  function hitBox(R, c, z, fw) {
    const a = Math.atan2(fw[0], fw[1]), cs = Math.cos(a), sn = Math.sin(a);
    const loc = p => [p[0] * cs - p[2] * sn, p[1], p[0] * sn + p[2] * cs];
    const o = loc([R.o[0] - c[0], R.o[1] - c[1], R.o[2] - c[2]]), d = loc(R.d);
    let t0 = 0, t1 = 1e9;
    for (let i = 0; i < 3; i++) {
      const h = z[i] / 2;
      if (Math.abs(d[i]) < 1e-9) { if (Math.abs(o[i]) > h) return null; continue; }
      let a1 = (-h - o[i]) / d[i], a2 = (h - o[i]) / d[i]; if (a1 > a2) [a1, a2] = [a2, a1];
      t0 = Math.max(t0, a1); t1 = Math.min(t1, a2); if (t0 > t1) return null;
    }
    return t0;
  }
  const dist = (R, t) => Math.hypot(R.d[0] * t * HK, R.d[1] * t, R.d[2] * t * HK);
  function stand(p, fw) {
    W.pos.set(p[0], p[1] + 1.7, p[2]); W.feet = p[1]; if (fw) W.yaw = Math.atan2(-fw[0], -fw[1]);
  }
  function getOff() {
    const q = window.__SIT; window.__SIT = null;
    if (q.e) stand(q.e, null); else stand([q.s[0] + q.fw[0] * .7, q.e ? q.e[1] : 0, q.s[2] + q.fw[1] * .7], null);
    say(q.e ? '降りた' : '降りた(降りる所が無い席。前に 0.7 m 出した)');
  }
  let down = null;
  renderer.domElement.addEventListener('pointerdown', e => down = [e.clientX, e.clientY]);
  renderer.domElement.addEventListener('pointerup', e => {
    if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 6) return;   // 見回しのドラッグはクリックにしない
    if (window.__SIT) { getOff(); return; }
    const R = ray(e); let best = null;
    for (const q of seats) { const t = hitBox(R, q.c, q.z, q.fw); if (t != null && (!best || t < best.t)) best = { t, q }; }
    // 小さい行き先ボタンは押さない(2026-12-20 指示 00140「押しづらいのでなしだ」)。扉の上へ・下へだけ
    // 2026-12-20 指示 20261220160300140: 扉そのものも押せる(0 番 上へ・1 番 下へ、1F は上へ・7F は下へ。Unity の Builder.DoorTo と同じ)
    for (const k of (L.blocks || [])) { const to = doorTo(k.l, k.f); if (to < 0) continue; const t = hitBox(R, [k.c[0] + k.n[0] * (k.s[2] / 2 + .03), k.c[1], k.c[2] + k.n[1] * (k.s[2] / 2 + .03)], [k.s[0], k.s[1], .06], k.n); if (t != null && (!best || t < best.t)) best = { t, d: k, to }; }
    if (!best) return;
    if (dist(R, best.t) > REACH) { say(`遠い(${dist(R, best.t).toFixed(1)} m)。近づいてクリック`); return; }
    if (best.q) sit(best.q); else if (best.d) door(best.d, best.to); else press(best.b);
  });
  function sit(q) {
    window.__SIT = { ...q, eye: EYE }; W.yaw = Math.atan2(-q.fw[0], -q.fw[1]);
    say(`座った: ${q.f}F ${q.k}(もう一度クリックか W/A/S/D で降りる)`);
  }
  const STOPS = [0, 1, 2, 6];
  function doorTo(l, f) { const i = STOPS.indexOf(f), last = STOPS.length - 1; if (i < 0) return -1; if (i === 0) return l === 0 ? STOPS[1] : STOPS[last]; if (i === last) return l === 1 ? STOPS[last - 1] : STOPS[0]; return l === 0 ? STOPS[i + 1] : STOPS[i - 1]; }   // Builder.DoorTo と同じ(1F の 1 番は 7F・7F の 0 番は 1F へ直行)
  function door(k, to) {
    const w = L.warps.find(x => x.l === k.l && x.t === to);
    if (!w) { say(`行き先が無い扉: エレベーター${k.l} ${k.f + 1}F`); return false; }
    stand(w.p, w.fw); say(`扉: エレベーター${k.l} ${to > k.f ? '上へ' : '下へ'} → ${to + 1}F`); return true;
  }
  function press(b) {
    const w = L.warps.find(x => x.l === b.l && x.t === b.t);
    if (!w) { say(`行き先が無いボタン: エレベーター${b.l} ${b.t + 1}F`); return false; }
    stand(w.p, w.fw); say(`ワープ: エレベーター${b.l} → ${b.t + 1}F`); return true;
  }
  // 自動の試し(template-shot.yml の hotel 段)が呼ぶ。人がクリックした時と同じ関数を通す
  // 自動の試し用: 目の所(歩きの座標)から的(歩きの座標)を見る向きにする。クリックそのものは試しの側が画面の点を押す(人と同じ道を通す)
  function look(eye, feet, to) {
    window.__SIT = null; W.pos.set(eye[0], feet + 1.7, eye[2]); W.feet = feet;
    const dx = (to[0] - eye[0]) * HK, dz = (to[2] - eye[2]) * HK, dy = to[1] - (feet + 1.7);
    W.yaw = Math.atan2(-dx, -dz); W.pitch = Math.atan2(dy, Math.hypot(dx, dz));
  }
  function screen(p) { const v = new THREE.Vector3(p[0] * HK, p[1], p[2] * HK).project(camera); const r = renderer.domElement.getBoundingClientRect(); return [r.left + (v.x + 1) / 2 * r.width, r.top + (1 - v.y) / 2 * r.height, v.z]; }
  window.__SITAPI = { seats, L, sit: i => sit(seats[i]), off: () => getOff(), press: i => press(L.btns[i]), where: () => [W.pos.x, W.feet, W.pos.z], look, screen, sitting: () => !!window.__SIT, doorTo };
  addEventListener('keydown', e => { if (window.__SIT && 'wasd'.includes(e.key.toLowerCase())) getOff(); });
})();
