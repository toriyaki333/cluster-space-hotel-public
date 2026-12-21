// 見本(three.js)の椅子・ソファの座る所を書き出す(2026-12-15 [2F〜7F]、指示 20261215090800068「椅子の当たり判定・座れるように」)。
// 見本の作業場は丸ごと写す(後から読み込むモデル sofa2f.js・models/ も要る、2026-12-20 指示 00154。index.html と script.js だけだと __S が立たず止まった)
// cluster では椅子ごとに Ridable Item(座る所 Seat・降りる所 Exit・使える範囲の Collider)を置く
//   (https://docs.cluster.mu/creatorkit/en/item-components/ridable-item)。その置き場所を見本の形から決める(C# に手で写さない: CLAUDE.md)。
// 見本の中身は変えず、make_site.py が作ったコピーに window.__heights=heights を1つ足すだけ(walk_heights.js と同じ)。
// 椅子の見分け方(見本 preview/script.js の形の寸法。座る所は全部で6種類。3F〜6F の客室の階には椅子が無い):
//   食事の椅子   BoxGeometry(.46,.05,.46) を持つ組(750 行 diningTable。1F 1613 行・2F 1295〜1296 行)
//   丸い椅子(1F) CylinderGeometry(.5,.45,.42) を持つ組(758 行、1F の青いラウンジ)
//   7F の椅子    CylinderGeometry(.36,.32,.45) を持つ組(1349 行)
//   丸い椅子(7F) CylinderGeometry(.42,.38,.42) を持つ組(1358 行)
//   バーの椅子   CylinderGeometry(.24,.24,.08) の1枚(1350 行の次、7F のバー。足の柱は同じ所の下の物)
//   バーの椅子(1F) CylinderGeometry(.24,.22,.07) の1枚(1F の泡の水槽バーのまわり、2026-12-20 に足した)
//   ピアノの椅子 BoxGeometry(.9,.08,.38)(1402 行。下の箱 .8×.46×.3 も同じ所)
//   長いソファ   色 0xcfd2e2 の1本の形(1F の窓の前、652〜670 行)。1つの断面は 10 点(CS)で、座面の前の上が 2 番・後ろが 3 番。
//                席は背中のクッション(i%14===7 の断面、665 行)ごとに1つ
// 座る所: 組の真上から下へ光線を当てて最初に当たった面(座面の上)。向き: 背もたれ(組の中で一番上まである物)から座面の中心へ。
//   背もたれの無い物: 組の中ならその組の原点の方(ピアノの椅子は鍵盤の方)、それ以外は建物の真ん中の方(バーの椅子はバーの方)
// 使える範囲の箱: 椅子の形の点を座る所の向きで測った箱(+2 cm)。
// 2026-12-20 指示 20261220140400130(コーディネーター「ピアノの長椅子の降りる所を作る」): 探す遠さを 1.6 m から 3 m に。ピアノは台の上で、見本は台のまわり半径 2.3(歩きの座標、script.js の obs(sp.x,sp.z,2.3,y))を歩けない所にしていて、1.6 m の中に床が無かった
// 降りる所: 座る所から 前・後ろ・右・左 に 5 cm ずつ離し、箱の外で、見本の歩ける床(heights、歩きの座標 = 世界 ÷ HK)が椅子の床の高さ ±0.3 m にある最初の点(1.6 m まで)
// 出力(三つの座標は見本の世界の座標。Unity では z を反転する): Assets/SpaceHotel/Data/seats.json
//   {"seats":[{"f":階(1〜7),"k":種類,"s":[座る所],"fw":[向き x,z],"c":[箱の中心],"z":[箱の大きさ 右,上,前],"e":[降りる所 or 空]}…],"count":{…}}
// 使い方: python3 tools/export/make_site.py docs/handoff/SpaceHotel_handoff.zip のあと node tools/export/seats.js [出力]
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const src='/tmp/sh/site',root='/tmp/sh/site_seats',OUT=process.argv[2]||'Assets/SpaceHotel/Data/seats.json';
fs.mkdirSync(root,{recursive:true});fs.mkdirSync(path.dirname(OUT),{recursive:true});
fs.cpSync(src,root,{recursive:true});fs.copyFileSync(path.join(src,'index.html'),path.join(root,'index.html'));
let s=fs.readFileSync(path.join(src,'script.js'),'utf8');const a='window.__S={';if(!s.includes(a))throw new Error('make_site.py の印が無い');
s=s.replace(a,'window.__heights=heights;'+a);fs.writeFileSync(path.join(root,'script.js'),s);
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':({'.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.bin':'application/octet-stream','.gltf':'model/gltf+json','.ogg':'audio/ogg'})[path.extname(p)]||'text/html'});r.end(d)})}).listen(8127);
(async()=>{const t0=Date.now();
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:320,height:180}});pg.on('pageerror',e=>console.log('E:',e.message));
pg.setDefaultTimeout(180000);pg.setDefaultNavigationTimeout(180000);
await pg.addInitScript(()=>{window.__T=10});await pg.goto('http://localhost:8127/#high',{waitUntil:'domcontentloaded',timeout:180000});
await pg.waitForFunction(()=>window.__S&&window.__heights,null,{timeout:180000});
await pg.evaluate(()=>{window.requestAnimationFrame=()=>0});await pg.waitForTimeout(300);
const res=await pg.evaluate(async()=>{const {scene,THREE,HK,FL}=__S;scene.updateMatrixWorld(true);
  const n4=(a,b)=>Math.abs(a-b)<1e-4,P=g=>g&&g.parameters||{};
  const box=(g,w,h,d)=>g&&g.type==='BoxGeometry'&&n4(P(g).width,w)&&n4(P(g).height,h)&&n4(P(g).depth,d);
  const cyl=(g,t,bt,h)=>g&&g.type==='CylinderGeometry'&&n4(P(g).radiusTop,t)&&n4(P(g).radiusBottom,bt)&&n4(P(g).height,h);
  const GK=[['dining',m=>box(m.geometry,.46,.05,.46)],['tub1',m=>cyl(m.geometry,.5,.45,.42)],['chair7',m=>cyl(m.geometry,.36,.32,.45)],['tub7',m=>cyl(m.geometry,.42,.38,.42)]];
  // 2026-12-20 指示 20261220150500133「1回のバーの椅子は？」: 1F の泡の水槽バーのスツール CylinderGeometry(.24,.22,.07)(script.js の 1F バーラウンジ、PO(BR+1.05,…) に 20 度ごと)が見分けの表に無く、座れなかった
  const MK=[['stool',m=>cyl(m.geometry,.24,.24,.08)],['stool',m=>cyl(m.geometry,.24,.22,.07)],['bench',m=>box(m.geometry,.9,.08,.38)]];
  const pts=ms=>{const o=[];const v=new THREE.Vector3();for(const m of ms){const p=m.geometry.attributes.position;for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i).applyMatrix4(m.matrixWorld);o.push(v.clone())}}return o};
  const ctr=m=>new THREE.Box3().setFromObject(m).getCenter(new THREE.Vector3());
  const allM=[];scene.traverse(o=>{if(o.isMesh&&!o.isInstancedMesh&&o.geometry&&o.geometry.attributes.position)allM.push(o)});
  const ray=new THREE.Raycaster();
  const seats=[];
  const add=(k,ms,S,F,vs)=>{F=new THREE.Vector3(F.x,0,F.z).normalize();const R=new THREE.Vector3(F.z,0,-F.x);   // R = 上 × 前
    const lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];for(const v of vs){const d=v.clone().sub(S);const q=[d.dot(R),d.y,d.dot(F)];for(let i=0;i<3;i++){lo[i]=Math.min(lo[i],q[i]);hi[i]=Math.max(hi[i],q[i])}}
    for(let i=0;i<3;i++){lo[i]-=.02;hi[i]+=.02}
    const fy=S.y+lo[1]+.02;   // 椅子の床 = 形の一番下
    const c=S.clone().add(R.clone().multiplyScalar((lo[0]+hi[0])/2)).add(new THREE.Vector3(0,(lo[1]+hi[1])/2,0)).add(F.clone().multiplyScalar((lo[2]+hi[2])/2));
    let e=null;const dirs=[[F,hi[2]],[F.clone().negate(),-lo[2]],[R,hi[0]],[R.clone().negate(),-lo[0]]];
    for(let d=.05;d<=3&&!e;d+=.05)for(const[dv,ext]of dirs){if(d<ext+.15)continue;const p=S.clone().add(dv.clone().multiplyScalar(d));const H=window.__heights(p.x/HK,p.z/HK)||[];const h=H.find(h=>Math.abs(h-fy)<.3);if(h!==undefined){e=[p.x,h,p.z];break}}
    let f=0;for(let i=0;i<FL.length;i++)if(FL[i]<=fy+3)f=i;   // 7F の低い輪(FL[6]-S7.d)も 7F
    const r=x=>Math.round(x*1000)/1000;
    seats.push({f:f+1,k,s:[S.x,S.y,S.z].map(r),fw:[F.x,F.z].map(r),c:[c.x,c.y,c.z].map(r),z:[hi[0]-lo[0],hi[1]-lo[1],hi[2]-lo[2]].map(r),e:e?e.map(r):[]})};
  const inSeat=new Set();
  // 1. 組の椅子
  scene.traverse(g=>{if(!g.isGroup)return;for(const[k,t]of GK){if(!g.children.some(m=>m.isMesh&&t(m)))continue;
    const ms=g.children.filter(m=>m.isMesh);ms.forEach(m=>inSeat.add(m));
    const top=new THREE.Vector3(0,3,0).applyMatrix4(g.matrixWorld);ray.set(top,new THREE.Vector3(0,-1,0));const hit=ray.intersectObjects(ms,false)[0];if(!hit)return;
    const back=ms.reduce((a,m)=>new THREE.Box3().setFromObject(m).max.y>new THREE.Box3().setFromObject(a).max.y?m:a);
    const F=hit.point.clone().sub(ctr(back));add(k,ms,hit.point,F,pts(ms));return}});
  // 2. 1枚の椅子(バー・ピアノ)。下の同じ所の物(足の柱・台)も含める
  for(const m of allM){if(inSeat.has(m))continue;for(const[k,t]of MK){if(!t(m))continue;const c0=ctr(m);
    const ms=allM.filter(o=>{const c=ctr(o);return Math.hypot(c.x-c0.x,c.z-c0.z)<.05&&new THREE.Box3().setFromObject(o).max.y<=new THREE.Box3().setFromObject(m).max.y+.01});
    const top=c0.clone();top.y+=3;ray.set(top,new THREE.Vector3(0,-1,0));const hit=ray.intersectObject(m,false)[0];if(!hit)continue;
    const pa=m.parent;let to;if(pa&&pa.isGroup&&pa.children.length>2)to=new THREE.Vector3().setFromMatrixPosition(pa.matrixWorld);else to=new THREE.Vector3(0,0,0);
    add(k,ms,hit.point,to.sub(hit.point),pts(ms))}}
  // 3. 長いソファ(背中のクッションごとに1席)。2026-12-15 指示 20261215121400072 で見本の輪切りを 4 cm にしたので、クッション(make_site.py の i%28===14)と同じ 28 枚ごと
  for(const m of allM){const mt=m.material;if(Array.isArray(mt)||!mt.color||mt.color.getHex()!==0xcfd2e2||!m.geometry.index)continue;const p=m.geometry.attributes.position;if(p.count%10)continue;
    const NR=p.count/10,V=i=>new THREE.Vector3().fromBufferAttribute(p,i).applyMatrix4(m.matrixWorld);
    for(let i=14;i<NR;i+=28){const P2=V(i*10+2),P3=V(i*10+3);const S=P2.clone().add(P3).multiplyScalar(.5);const vs=[];
      for(let j=Math.max(0,i-14);j<Math.min(NR,i+14);j++)for(let k=0;k<10;k++)vs.push(V(j*10+k));add('sofa',[m],S,P2.clone().sub(P3),vs)}}
  // 4. 後から読み込むモデル(2F 水槽まわりの Sofa 02 は tools/export/sofa2f.js、7F の ArmChair 01 は armchair7f.js)。席の1台(seatUnit)ごとに測る。席の場所と前の向きは userData.seats([x,床,z,前x,前z])、
  //   座面は上から当てて探す。大きさと降りる所は、その1台の形だけで測る(2026-12-20 指示 20261220185500154)
  scene.traverse(o=>{if(!o.userData||!o.userData.seats)return;const all=[];o.traverse(m=>{if(m.isMesh)all.push(m)});
    for(const[x,fy,z,fx,fz]of o.userData.seats){ray.set(new THREE.Vector3(x,fy+1.5,z),new THREE.Vector3(0,-1,0));const hit=ray.intersectObjects(all,false)[0];if(!hit)continue;
      let u=hit.object;while(u&&u!==o&&!u.userData.seatUnit)u=u.parent;const ms=[];(u||o).traverse(m=>{if(m.isMesh)ms.push(m)});ms.forEach(m=>inSeat.add(m));const F=new THREE.Vector3(fx,0,fz),Rr=new THREE.Vector3(fz,0,-fx),hw=o.userData.seatHalfW;
      // 1台に席が2つある時(2F の Sofa 02)は、その席の横 ±hw m の点だけで大きさを測る(r22: 1台の幅全部を2席が使い、クリックがとなりの席に当たった)
      const vs=pts(ms).filter(v=>!hw||Math.abs(v.clone().sub(hit.point).dot(Rr))<hw);add(o.userData.seatKind||'model',ms,hit.point,F,vs)}});
  const count={};for(const q of seats){const key=q.f+'F '+q.k;count[key]=(count[key]||0)+1}
  // 2026-12-21 指示 20261221120300170 本人「机に背を向けておくなんておかしいやろ」: 全部の席を、いちばん近い机のほうを向いているかで確かめる(tables.js)。
  //   外れた席が1つでもあれば seats.json を書かずに止める(見本どおりでも机に背を向けた席は置かない)
  const {tablesOf,tableCheck}=await import('./tables.js');const TB=tablesOf(THREE,scene),bad=[];let chk=0;
  for(const q of seats){const t=tableCheck(TB,{x:q.s[0],y:q.s[1],z:q.s[2]},{x:q.fw[0],z:q.fw[1]});if(!t)continue;chk++;if(!t.ok)bad.push(`${q.f}F ${q.k} (${q.s[0]}, ${q.s[2]}) 机から ${t.deg} 度`)}
  return {seats,count,noexit:seats.filter(q=>!q.e.length).length,tables:{n:TB.length,checked:chk,bad}}});
console.log(`机 ${res.tables.n}・机の近くの席 ${res.tables.checked}・机のほうを向いていない席 ${res.tables.bad.length}`);
if(res.tables.bad.length){console.log('机のほうを向いていない席(seats.json は書かない):\n'+res.tables.bad.join('\n'));process.exit(1)}
fs.writeFileSync(OUT,JSON.stringify(res));
console.log(`席 ${res.seats.length}・降りる所なし ${res.noexit}・${((Date.now()-t0)/1000).toFixed(1)} 秒`);console.log(JSON.stringify(res.count));
await b.close();srv.close()})().catch(e=>{console.log('止まった:',e&&e.stack||e);process.exit(1)});
