// 部品の型(雛形)。1部品 = 1関数で、引数で大きさ・色を変える。新しい部品はここに1関数足すだけ、直しはその関数の差分だけ
import * as THREE from 'three';
const M = c => new THREE.MeshStandardMaterial({ color: c });
const box = (w, h, d, c, x = 0, y = 0, z = 0) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), M(c)); m.position.set(x, y, z); return m; };
export const PARTS = {
  // 椅子: 座面の高さ h(座る所の印 userData.seat は書き出しの seats.js が読む想定)
  chair: ({ c = 0x8a6a4a, h = .45 } = {}) => { const g = new THREE.Group(); g.add(box(.45, .05, .45, c, 0, h, 0), box(.45, .45, .05, c, 0, h + .25, -.2));
    for (const [x, z] of [[-.2, -.2], [.2, -.2], [-.2, .2], [.2, .2]]) g.add(box(.04, h, .04, c, x, h / 2, z)); g.userData.seat = [0, h, 0]; return g; },
  table: ({ c = 0x6b4b2b, w = 1.2, d = .8, h = .72 } = {}) => { const g = new THREE.Group(); g.add(box(w, .05, d, c, 0, h, 0), box(.08, h, .08, c, 0, h / 2, 0)); return g; },
  lamp: ({ c = 0xffd9a0, h = 1.6 } = {}) => { const g = new THREE.Group(); g.add(box(.05, h, .05, 0x333333, 0, h / 2, 0)); const s = new THREE.Mesh(new THREE.SphereGeometry(.15, 16, 8), new THREE.MeshBasicMaterial({ color: c })); s.position.y = h; g.add(s); return g; },
  sofa: ({ c = 0x3a4a7a, w = 2 } = {}) => { const g = new THREE.Group(); g.add(box(w, .4, .9, c, 0, .2, 0), box(w, .5, .2, c, 0, .65, -.35)); g.userData.seat = [0, .42, 0]; return g; },
  // 動く物の例: tick(物, 時刻) を持つ部品は毎フレーム呼ばれる(撮影は window.__T の時刻)
  spinner: ({ c = 0x88ccff } = {}) => { const g = box(.5, .5, .5, c, 0, 1, 0); const o = new THREE.Group(); o.add(g); o.userData.tick = (x, t) => { x.children[0].rotation.y = t; }; return o; },
};
