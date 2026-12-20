// 見本の組み立て(雛形)。ここは直さず、表と部品だけを直す(全体の書き直しをしないため。宇宙ホテルは版ごとに約 480KB を書き直した)
// 撮影の約束(tools/export/shoot_ref.js が使う): window.__S = {renderer, composer.render()}・button[data-n] の onclick で視点を移す・window.__T の時刻で止める
import * as THREE from 'three';
import { PARTS } from './parts.js';
const J = async f => (await fetch(f)).json();
const [rooms, place, views] = await Promise.all([J('./rooms.json'), J('./place.json'), J('./views.json')]);
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(innerWidth, innerHeight); document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(60, innerWidth / innerHeight, .05, 6000);
scene.add(new THREE.HemisphereLight(0xbfd4ff, 0x202030, .8));
for (const r of rooms) {   // 部屋の型: 床・壁・天井の箱(中から見る)
  const g = new THREE.Mesh(new THREE.BoxGeometry(r.w, r.h, r.d), new THREE.MeshStandardMaterial({ color: r.color, side: THREE.BackSide }));
  g.position.set(r.x, r.y + r.h / 2, r.z); g.name = 'room:' + r.name; scene.add(g);
  if (r.light) { const l = new THREE.PointLight(r.light, 30, Math.max(r.w, r.d)); l.position.set(r.x, r.y + r.h - .3, r.z); scene.add(l); }
}
const anim = [];
for (const p of place) {   // 置き場の表: 部品の名前・位置・向き・引数
  const o = PARTS[p.part](p.args || {}); o.position.set(...p.pos); o.rotation.y = (p.rot || 0) * Math.PI / 180; o.name = p.part; scene.add(o);
  if (o.userData.tick) anim.push(o);
}
const go = v => { camera.position.set(...v.pos); camera.lookAt(...v.look); };
const bar = document.getElementById('v');
for (const v of views) { const b = document.createElement('button'); b.dataset.n = v.name; b.textContent = v.name; b.onclick = () => go(v); bar.appendChild(b); }
go(views[0]);
const draw = () => { const t = window.__T ?? performance.now() / 1000; for (const o of anim) o.userData.tick(o, t); renderer.render(scene, camera); };
window.__S = { renderer, scene, camera, composer: { render: draw } };
renderer.setAnimationLoop(draw);
