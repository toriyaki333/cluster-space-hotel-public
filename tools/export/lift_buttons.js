// エレベーターの階のボタンと、押した時にワープする所を書き出す(2026-12-15 [2F〜7F]、指示 20261215121400076「ボタンで階にワープできて欲しい」)。
// ボタン板の形は make_site.py が見本のコピーに足す(乗り場 1F・2F・3F・7F の扉の右。見本の呼びボタン callPanel と同じ作り)。ここではその置き場所を読むだけ。
// cluster では、ボタンごとに Item・InteractItemTrigger(押した人 = Owner へ合図)を置き、行き先ごとの WarpPlayerGimmick(Target Player)がその人をワープさせる
//   (https://docs.cluster.mu/creatorkit/en/trigger-components/interact-item-trigger・https://docs.cluster.mu/creatorkit/en/gimmick-components/warp-player-gimmick)。
// ワープする所は見本の callLift(script.js 1647 行)と同じ: その乗り場の前 PO(AR+1.6, phi)・行き先の階の床、向きは yaw=atan2(−cos phi, −sin phi)(乗り場から離れる向き)。
//   見本の歩きの座標は設計の座標なので、世界の座標は x・z を HK 倍する(カメラ 1642 行と同じ)
// 出力(見本の世界の座標。Unity では z を反転する): Assets/SpaceHotel/Data/lift_buttons.json
//   {"btns":[{"l":エレベーター 0/1,"f":ボタンのある階(0 始まり),"t":行き先(0 始まり),"c":[ボタンと文字の真ん中],"r":[右],"u":[上],"n":[前(乗り場の側)]}…],
//    "warps":[{"l","t","p":[足の所],"fw":[向き x,z]}…],"blocks":[{"l","f","c":[真ん中],"n":[外向き x,z],"s":[横,高さ,厚さ]}…]}
// 使い方: python3 tools/export/make_site.py docs/handoff/SpaceHotel_handoff.zip のあと node tools/export/lift_buttons.js [出力]
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const root='/tmp/sh/site',OUT=process.argv[2]||'Assets/SpaceHotel/Data/lift_buttons.json';
fs.mkdirSync(path.dirname(OUT),{recursive:true});
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':({'.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.bin':'application/octet-stream','.gltf':'model/gltf+json','.ogg':'audio/ogg'})[path.extname(p)]||'text/html'});r.end(d)})}).listen(8128);
(async()=>{const t0=Date.now();
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:320,height:180}});pg.on('pageerror',e=>console.log('E:',e.message));
pg.setDefaultTimeout(180000);pg.setDefaultNavigationTimeout(180000);
await pg.addInitScript(()=>{window.__T=10});await pg.goto('http://localhost:8128/#high',{waitUntil:'domcontentloaded',timeout:180000});
await pg.waitForFunction(()=>window.__S&&window.__A&&window.__A.LIFTS,null,{timeout:180000});
await pg.evaluate(()=>{window.requestAnimationFrame=()=>0});await pg.waitForTimeout(300);
const res=await pg.evaluate(()=>{const {scene,THREE,HK,FL}=__S,LIFTS=__A.LIFTS;scene.updateMatrixWorld(true);
  const r4=v=>[+v.x.toFixed(4),+v.y.toFixed(4),+v.z.toFixed(4)],AR=14;
  const btns=[],warps=[],blocks=[];
  LIFTS.forEach((L,l)=>{if(!L.btns)throw new Error('ボタン板が無い(make_site.py の足し)');
    const ts=new Set();
    for(const B of L.btns){const M=B.g.matrixWorld,R=new THREE.Vector3(),U=new THREE.Vector3(),N=new THREE.Vector3();M.extractBasis(R,U,N);R.normalize();U.normalize();N.normalize();
      for(const s of B.bs){ts.add(s.t);if(s.t===B.f)continue;const c=new THREE.Vector3(0,s.y,.02).applyMatrix4(M);btns.push({l,f:B.f,t:s.t,c:r4(c),r:r4(R),u:r4(U),n:r4(N)})}}
    // 乗り場の扉の所に見えない壁(カゴは動く物で当たり判定が無いので、扉を抜けて縦穴に落ちないように。カゴには入れなくてよい 00076)。
    //   扉(左右の曲がったガラス戸)を閉じた形にして、頂点を縦穴の中心から見た 外向き・横・高さ で囲む箱(外向きの厚さは人が抜けない .3 m 以上)
    for(const d of (L.doors||[])){const ry=[d.l.rotation.y,d.r.rotation.y];d.l.rotation.y=d.r.rotation.y=0;d.l.parent.updateMatrixWorld(true);
      const P=[],v=new THREE.Vector3();for(const m of [d.l,d.r])m.traverse(o=>{if(!o.isMesh)return;const a=o.geometry.attributes.position;for(let i=0;i<a.count;i++)P.push(v.fromBufferAttribute(a,i).applyMatrix4(o.matrixWorld).clone())});
      const O=new THREE.Vector3().setFromMatrixPosition(d.l.parent.matrixWorld),C=P.reduce((s,p)=>s.add(p),new THREE.Vector3()).multiplyScalar(1/P.length);
      const R=new THREE.Vector3(C.x-O.x,0,C.z-O.z).normalize(),T=new THREE.Vector3(-R.z,0,R.x);
      const rr=P.map(p=>p.clone().sub(O).dot(R)),tt=P.map(p=>p.clone().sub(O).dot(T)),yy=P.map(p=>p.y);
      const mn=a=>Math.min(...a),mx=a=>Math.max(...a),r0=mn(rr),r1=mx(rr),th=Math.max(.3,r1-r0),rc=(r0+r1)/2,tc=(mn(tt)+mx(tt))/2,yc=(mn(yy)+mx(yy))/2;
      const c=O.clone().addScaledVector(R,rc).addScaledVector(T,tc);c.y=yc;
      blocks.push({l,f:FL.indexOf(d.f),c:r4(c),n:[+R.x.toFixed(4),+R.z.toFixed(4)],s:[+(mx(tt)-mn(tt)).toFixed(3),+(mx(yy)-mn(yy)).toFixed(3),+th.toFixed(3)]});
      d.l.rotation.y=ry[0];d.r.rotation.y=ry[1];d.l.parent.updateMatrixWorld(true)}
    for(const t of ts){const yaw=Math.atan2(-Math.cos(L.phi),-Math.sin(L.phi));
      warps.push({l,t,p:[+(Math.cos(L.phi)*(AR+1.6)*HK).toFixed(4),FL[t],+(Math.sin(L.phi)*(AR+1.6)*HK).toFixed(4)],fw:[+(-Math.sin(yaw)).toFixed(4),+(-Math.cos(yaw)).toFixed(4)]})}});
  return {btns,warps,blocks}});
fs.writeFileSync(OUT,JSON.stringify(res));
console.log(`ボタン ${res.btns.length}・ワープする所 ${res.warps.length}・扉の見えない壁 ${res.blocks.length}・${((Date.now()-t0)/1000).toFixed(1)} 秒`);
for(const k of res.blocks.slice(0,2))console.log(`  扉の壁 エレベーター${k.l} ${k.f+1}F: 真ん中 ${k.c.join(',')} 横・高さ・厚さ ${k.s.join(',')}`);
for(const w of res.warps)console.log(`  エレベーター${w.l} ${w.t+1}F: 足 ${w.p.join(',')} 向き ${w.fw.join(',')}`);
await b.close();srv.close()})().catch(e=>{console.log('止まった:',e&&e.stack||e);process.exit(1)});
