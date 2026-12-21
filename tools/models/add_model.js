// 見本(three.js)のブラウザ版に、無料のモデル(Poly Haven の CC0 など)を「足して」撮る。今ある物は消さない・動かさない・塗らない(2026-12-20 指示 20261220175100148)。
// 当たりを調べる時は ray.camera を入れる: 見本には板(Sprite)があり、カメラが無いと null の matrixWorld で止まる(try-model r10)
// 置く所は見本のボタンの場所のカメラから「前へ何 m・横へ何 m」の候補を順に試し、床に下ろして、今ある物と重ならない最初の所に置く。
// 置けたかは数で確かめる(置いた所のずれ・重なり・囲む球)。だめなら撮らずに止まる(e6b9e93 と同じ考え)。モデルの絵は1枚も外さない(数えて確かめる)。
// 使い方: make_site.py のあと、モデルを /tmp/sh/site/models/<名前>/<名前>_1k.gltf に置いて node tools/models/add_model.js 設定.json 出力フォルダ
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const CFG=JSON.parse(fs.readFileSync(process.argv[2],'utf8')),OUT=process.argv[3];fs.mkdirSync(OUT,{recursive:true});
for(const it of [...(CFG.swap||[]),...(CFG.add||[])])if(it.find&&it.find.box)it.find.cyl=it.find.box;   // 箱で探す設定(指示 00159)
const root='/tmp/sh/site';
const types={'.js':'text/javascript','.json':'application/json','.gltf':'model/gltf+json','.bin':'application/octet-stream','.jpg':'image/jpeg','.png':'image/png'};
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':types[path.extname(p)]||'text/html'});r.end(d)})}).listen(8127);
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:800,height:450}});pg.on('pageerror',e=>console.log('E:',e.message));
await pg.addInitScript(()=>{window.__T=10});await pg.goto('http://localhost:8127/#high',{waitUntil:'domcontentloaded',timeout:180000});
await pg.waitForFunction(()=>window.__S,null,{timeout:180000});
await pg.addStyleTag({content:'*{visibility:hidden!important} canvas{visibility:visible!important}'});
const frames=()=>pg.evaluate(()=>new Promise(r=>{let k=0;const f=()=>++k>=4?r():requestAnimationFrame(f);requestAnimationFrame(f)}));
const go=async name=>{const n=await pg.evaluate(k=>[...document.querySelectorAll('button[data-n]')].map(b=>b.dataset.n).find(x=>x.includes(k)),name);if(!n)throw new Error('ボタンが無い: '+name);
  await pg.evaluate(n=>document.querySelector(`button[data-n="${n}"]`).onclick(),n);await frames()};
// 撮る: ボタンの場所そのまま(wide)と、置いた物を見る近く(near: 置いた所からカメラの方へ dist、高さ up)
const shot=(file,near)=>pg.evaluate(([near])=>{const S=window.__S,T=S.THREE,cam=S.camera;
  if(near){const W=new T.Vector3();cam.getWorldPosition(W);const p=new T.Vector3(...near.p),d=W.clone().sub(p);d.y=0;d.normalize();const w=p.clone().addScaledVector(d,near.dist);w.y=p.y+near.up;
    cam.parent?(cam.parent.updateMatrixWorld(true),cam.position.copy(cam.parent.worldToLocal(w))):cam.position.copy(w);cam.updateMatrixWorld(true);cam.lookAt(p.x,p.y+.4,p.z)}
  const RI=S.renderer.info;RI.autoReset=false;RI.reset();S.composer.render();const inf={calls:RI.render.calls,tri:RI.render.triangles};RI.autoReset=true;
  return [S.renderer.domElement.toDataURL('image/jpeg',.9),inf]},[near]).then(([u,inf])=>{fs.writeFileSync(path.join(OUT,file),Buffer.from(u.split(',')[1],'base64'));return inf});
const lines=[];let k=0;
for(const it of CFG.add||[]){k++;const tag=`${String(k).padStart(2,'0')}_${it.label}`;
  await go(it.button);await shot(`${tag}_前.jpg`);
  const r=await pg.evaluate(async it=>{const S=window.__S,T=S.THREE,{scene}=S,cam=S.camera;scene.updateMatrixWorld(true);
    const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');const g=await new Promise((ok,ng)=>new GLTFLoader().load(it.model,ok,undefined,ng));
    const obj=g.scene;obj.name='TRY_'+it.label;let tri=0,imgs=new Set();obj.traverse(m=>{if(!m.isMesh)return;const gg=m.geometry;tri+=(gg.index?gg.index.count:gg.attributes.position.count)/3;
      for(const mt of [].concat(m.material))for(const key of ['map','normalMap','roughnessMap','metalnessMap','aoMap','emissiveMap'])if(mt[key]&&mt[key].image)imgs.add(mt[key].image)});
    const C=new T.Vector3(),F=new T.Vector3();cam.getWorldPosition(C);cam.getWorldDirection(F);F.y=0;F.normalize();const R=new T.Vector3(-F.z,0,F.x);
    // 重なりを見る相手: 今ある形のうち、床・壁・天井のような大きな物(横か奥が 6 m 超)と、置き場所より下の物は外す
    const others=[];scene.traverse(m=>{if(!m.isMesh||!m.visible)return;let p=m;while(p){if(p===obj)return;p=p.parent}
      const bb=new T.Box3().setFromObject(m),s=bb.getSize(new T.Vector3());if(s.x>6||s.z>6)return;others.push({bb,name:m.name||m.material.name||'(名前なし)'})});
    const ray=new T.Raycaster();ray.camera=cam;const tried=[];
    for(const a of it.ahead)for(const sd of it.side){const p=C.clone().addScaledVector(F,a).addScaledVector(R,sd);
      ray.set(new T.Vector3(p.x,C.y,p.z),new T.Vector3(0,-1,0));const hit=ray.intersectObjects(scene.children,true).find(h=>h.object.visible&&!h.object.name.startsWith('TRY_')&&h.distance<4);if(!hit){tried.push(`${a},${sd}: 床なし`);continue}
      obj.position.set(p.x,hit.point.y,p.z);obj.rotation.set(0,Math.atan2(C.x-p.x,C.z-p.z),0);   // 前(+z)をカメラの方へ
      scene.add(obj);obj.updateMatrixWorld(true);const ob=new T.Box3().setFromObject(obj);const sh=ob.clone().expandByScalar(-.02);sh.min.y=Math.max(sh.min.y,hit.point.y+.03);
      const hitBy=others.filter(o=>o.bb.intersectsBox(sh)&&o.bb.max.y>hit.point.y+.03).map(o=>o.name);
      if(hitBy.length){scene.remove(obj);tried.push(`${a},${sd}: ${hitBy.slice(0,3).join('・')} と重なる`);continue}
      const c=ob.getCenter(new T.Vector3()),sz=ob.getSize(new T.Vector3());let bs=true;obj.traverse(m=>{if(m.isMesh&&!m.geometry.boundingSphere)m.geometry.computeBoundingSphere()});
      return {ok:true,at:[p.x,hit.point.y,p.z].map(v=>+v.toFixed(2)),shift:+Math.hypot(c.x-p.x,c.z-p.z).toFixed(2),size:[sz.x,sz.y,sz.z].map(v=>+v.toFixed(2)),tri:Math.round(tri),imgs:imgs.size,src:(g.parser.json.images||[]).length,tried}}
    return {ok:false,tried,tri:Math.round(tri)}},it);
  console.log(it.label,JSON.stringify(r));
  if(!r.ok)throw new Error(`${it.label}: 空いた所が無い(${r.tried.join(' / ')})`);
  if(r.shift>Math.max(r.size[0],r.size[2]))throw new Error(`${it.label}: 置いた物が置き場所からずれている ${r.shift} m`);
  if(r.imgs<r.src)throw new Error(`${it.label}: 元の絵 ${r.src} 枚のうち ${r.imgs} 枚しか使っていない(絵を外さない、指示 20261220174500145)`);
  await frames();await shot(`${tag}_後.jpg`);await shot(`${tag}_後_近く.jpg`,{p:r.at,dist:it.near||2.6,up:1.2});
  lines.push(`${it.label}: ${it.title}・三角形 +${r.tri}(見本の数)・大きさ ${r.size.join('×')} m・絵 ${r.imgs} 枚(元 ${r.src} 枚、外していない)・置いた所 ${it.button} のカメラから見て ${r.tried.length+1} か所目の候補`);
}
// 高さは床の downTo m 下(既定 1.5)から upTo m 上(既定 4)まで数える: 7F は二段の展望フロアで、下の段(床 48.4)にも家具がある(r11・r12 で椅子 10 のうち 4 しか見つからなかった。seats.json の chair7 は y 48.8 に 6 席)
// 入れ替え(swap): 今ある家具を形(円柱の半径・高さ)で見つけ、同じ場所・同じ向き・同じ数のままモデルに替える(2026-12-20 指示 20261220175600149「7階の椅子と机は？」「あのままではあかんでしょ」)。
//   元の家具は隠すだけ(消さない)。色・柄・形・大きさはモデルのまま。数が設定の expect と違えば撮らずに止まる
// 2026-12-21 指示 20261221081600159: 見本の食卓の椅子は箱(座面 .46×.05×.46)なので、find.box も同じ並び(幅・高さ・奥行き)で照らす
const cylIs=(gm,c)=>gm&&((gm.type==='CylinderGeometry'&&['radiusTop','radiusBottom','height'].every((k,i)=>Math.abs(gm.parameters[k]-c[i])<.005))||(gm.type==='BoxGeometry'&&['width','height','depth'].every((k,i)=>Math.abs(gm.parameters[k]-c[i])<.005)));
// 置き換えの家具は、見本のその場所の物の形と同じ種類から選ぶ(00149 の直し「ソファっぽくないとだめだぞ」: 1人掛けの布張りの椅子の所に木の食卓椅子・バーの椅子を候補にした)。
//   swap の1つずつに shapeMatch(見本の形 → 候補の形)が無ければ撮らずに止まる
if(CFG.swap&&!CFG.variants){const SW=CFG.swap;for(const it of SW)if(!it.shapeMatch||!it.shapeMatch.includes('見本')||!it.shapeMatch.includes('→'))throw new Error(`${it.label}: shapeMatch(見本の形 → 候補の形)が無い`);
  for(const v of CFG.swapViews)await (async()=>{await go(v);await shot(`7F_前_${v.replace(/\s/g,'')}.jpg`)})();
  for(const [i,it] of SW.entries()){
    const at0=await pg.evaluate(([it,cylS])=>{const cylIs=eval(cylS);const S=window.__S,T=S.THREE;S.scene.updateMatrixWorld(true);let a=null;S.scene.traverse(m=>{if(a||!m.isMesh||!m.visible||!cylIs(m.geometry,it.find.cyl))return;const p=new T.Vector3();m.getWorldPosition(p);if(p.y>=it.floorY-(it.downTo||1.5)&&p.y<=it.floorY+(it.upTo||4))a=[p.x,p.y,p.z]});return a},[it,cylIs.toString()]);
    if(!at0)throw new Error(`${it.label}: 7F に元の家具が見つからない`);await go(CFG.swapViews[0]);await shot(`7F_前_近く_${it.label}.jpg`,{p:at0,dist:it.near||3,up:1.4});
    const r=await pg.evaluate(async ([it,cylS])=>{const cylIs=eval(cylS);const S=window.__S,T=S.THREE,{scene}=S;scene.updateMatrixWorld(true);
      const y0=it.floorY,units=[];scene.traverse(m=>{if(!m.isMesh||!cylIs(m.geometry,it.find.cyl))return;const p=new T.Vector3();m.getWorldPosition(p);if(p.y<y0-(it.downTo||1.5)||p.y>y0+(it.upTo||4))return;
        const g=it.find.group?m.parent:m;const q=new T.Vector3();g.getWorldPosition(q);const e=new T.Euler().setFromQuaternion(g.getWorldQuaternion(new T.Quaternion()),'YXZ');units.push({m,g,p:q,ry:e.y})});
      const hid=[];for(const u of units){if(it.find.group)u.g.traverse(o=>{if(o.isMesh){o.visible=false;hid.push(o)}});else{u.m.visible=false;hid.push(u.m)}
        if(it.find.also)scene.traverse(o=>{if(!o.isMesh||!o.visible)return;const w=new T.Vector3();o.getWorldPosition(w);if(Math.hypot(w.x-u.p.x,w.z-u.p.z)<.3&&Math.abs(w.y-u.p.y)<1&&it.find.also.some(c=>cylIs(o.geometry,c))){o.visible=false;hid.push(o)}})}
      const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');const g=await new Promise((ok,ng)=>new GLTFLoader().load(it.model,ok,undefined,ng));
      let tri=0,imgs=new Set();g.scene.traverse(m=>{if(!m.isMesh)return;const gg=m.geometry;tri+=(gg.index?gg.index.count:gg.attributes.position.count)/3;
        for(const mt of [].concat(m.material))for(const key of ['map','normalMap','roughnessMap','metalnessMap','aoMap','emissiveMap'])if(mt[key]&&mt[key].image)imgs.add(mt[key].image)});
      let oldTri=0;for(const o of hid){const gg=o.geometry;oldTri+=(gg.index?gg.index.count:gg.attributes.position.count)/3}
      const ray=new T.Raycaster(),placed=[];ray.camera=S.camera;for(const u of units){ray.set(new T.Vector3(u.p.x,u.p.y+1.5,u.p.z),new T.Vector3(0,-1,0));const h=ray.intersectObjects(scene.children,true).find(h=>h.object.visible&&h.distance<3);
        const o=g.scene.clone(true);o.name='TRY_'+it.label;o.position.set(u.p.x,h?h.point.y:u.p.y,u.p.z);o.rotation.set(0,(it.find.group?u.ry:0)+(it.turn||0)*Math.PI/180,0);scene.add(o);placed.push(o)}
      scene.updateMatrixWorld(true);let off=0;placed.forEach((o,k)=>{const c=new T.Box3().setFromObject(o).getCenter(new T.Vector3());off=Math.max(off,Math.hypot(c.x-units[k].p.x,c.z-units[k].p.z))});
      window.__SW=window.__SW||[];window.__SW.push(units[0]&&[units[0].p.x,y0,units[0].p.z]);
      return {all:units.map(u=>[u.p.x,u.p.y,u.p.z]),n:units.length,hidden:hid.length,tri:Math.round(tri),oldTri:Math.round(oldTri),imgs:imgs.size,src:(g.parser.json.images||[]).length,off:+off.toFixed(2),at:units[0]&&[units[0].p.x,y0,units[0].p.z].map(v=>+v.toFixed(2))}},[it,cylIs.toString()]);
    console.log('入れ替え',it.label,JSON.stringify({...r,all:undefined}));
    // 座る所の記録(seats.json、見本から作った物)と、見つけた家具の場所を照らす。違えば足りない席の場所と高さを出して止まる(r11・r12: 下の段を見当で探し直して2回むだにした)
    if(it.seatKind){const SJ=JSON.parse(fs.readFileSync(path.join(__dirname,'../../Assets/SpaceHotel/Data/seats.json'),'utf8')).seats.filter(x=>x.k===it.seatKind&&(!it.seatFloor||x.f===it.seatFloor));
      const miss=SJ.filter(x=>!r.all.some(p=>Math.hypot(p[0]-x.c[0],p[2]-x.c[2])<.3));if(miss.length||SJ.length!==r.n)throw new Error(`${it.label}: seats.json の ${it.seatKind} ${SJ.length} 席に対し見つけた ${r.n}・見つからない席 ${miss.slice(0,6).map(x=>x.c.map(v=>v.toFixed(1)).join(',')).join(' / ')}`)}
    if(r.n!==it.expect)throw new Error(`${it.label}: 見つけた数 ${r.n} が決めた数 ${it.expect} と違う`);
    if(r.imgs<r.src)throw new Error(`${it.label}: 元の絵 ${r.src} 枚のうち ${r.imgs} 枚しか使っていない(絵を外さない、指示 20261220174500145)`);
    if(r.off>.6)throw new Error(`${it.label}: 置いた物が元の場所から ${r.off} m ずれている`);
    lines.push(`7F ${it.label}: ${it.title} を ${r.n} 個(元の ${r.n} 個と同じ場所・同じ数)(${it.shapeMatch})・三角形 ${r.oldTri}→${r.tri*r.n}(+${r.tri*r.n-r.oldTri}、見本の数)・絵 ${r.imgs} 枚(元 ${r.src} 枚、外していない)${it.seats?`・座れる所 ${r.n} → ${r.n}(減らない)`:''}`);
    await frames();await go(CFG.swapViews[0]);await shot(`7F_後_近く_${it.label}.jpg`,{p:at0,dist:it.near||3,up:1.4})}
  for(const v of CFG.swapViews){await go(v);await shot(`7F_後_${v.replace(/\s/g,'')}.jpg`)}}
// 候補をいくつも並べて比べる(variants): 元の家具を隠し、候補ごとに同じ場所・同じ数で置いて撮り、7F の三角形と描く回数(ブラウザの数)を前後で出す。
//   2026-12-20 指示 20261220185000153「もっと軽いアセットをさがしなよ」。候補ごとに置いた物は外してから次へ
if(CFG.variants){const SW=CFG.swap,Y=CFG.floorY;
  for(const it of SW)if(!it.shapeMatch||!it.shapeMatch.includes('見本')||!it.shapeMatch.includes('→'))throw new Error(`${it.label}: shapeMatch(見本の形 → 候補の形)が無い`);
  const floorTri=()=>pg.evaluate(Y=>{const S=window.__S,T=S.THREE;let t=0;S.scene.traverse(m=>{if(!m.isMesh||!m.visible)return;let v=m,ok=true;while(v){if(!v.visible)ok=false;v=v.parent}if(!ok)return;
    const c=new T.Box3().setFromObject(m).getCenter(new T.Vector3());if(c.y<Y-2||c.y>Y+8)return;const g=m.geometry;t+=((g.index?g.index.count:g.attributes.position.count)/3)*(m.isInstancedMesh?m.count:1)});return Math.round(t)},Y);
  const U=await pg.evaluate(([SW,Y,cylS])=>{const cylIs=eval(cylS);const S=window.__S,T=S.THREE;S.scene.updateMatrixWorld(true);const out=[];
    for(const it of SW){const units=[];S.scene.traverse(m=>{if(!m.isMesh||!cylIs(m.geometry,it.find.cyl))return;const p=new T.Vector3();m.getWorldPosition(p);if(p.y<Y-(it.downTo||1.5)||p.y>Y+(it.upTo||4))return;
      const g=m.parent;const q=new T.Vector3();g.getWorldPosition(q);const e=new T.Euler().setFromQuaternion(g.getWorldQuaternion(new T.Quaternion()),'YXZ');units.push({g,p:q,ry:e.y})});out.push(units)}
    window.__VU=out;return out.map(us=>us.map(u=>[u.p.x,u.p.y,u.p.z]))},[SW,Y,cylIs.toString()]);
  SW.forEach((it,i)=>{if(it.seatKind){const SJ=JSON.parse(fs.readFileSync(path.join(__dirname,'../../Assets/SpaceHotel/Data/seats.json'),'utf8')).seats.filter(x=>x.k===it.seatKind&&(!it.seatFloor||x.f===it.seatFloor));
    const miss=SJ.filter(x=>!U[i].some(p=>Math.hypot(p[0]-x.c[0],p[2]-x.c[2])<.3));if(miss.length||SJ.length!==U[i].length)throw new Error(`${it.label}: seats.json の ${SJ.length} 席に対し見つけた ${U[i].length}`)}
    if(U[i].length!==it.expect)throw new Error(`${it.label}: 見つけた数 ${U[i].length} が決めた数 ${it.expect} と違う`)});
  const view=CFG.view||'7F 展望ラウンジ';
  const shots=async tag=>{const inf=[];for(const [i,it] of SW.entries()){await go(view);inf.push(await shot(`${tag}_近く_${it.label}.jpg`,{p:U[i][0],dist:it.near||3,up:1.4}))}return inf};
  const t0=await floorTri(),i0=await shots('00_今の見本');
  await pg.evaluate(()=>{for(const us of window.__VU)for(const u of us)u.g.traverse(o=>{if(o.isMesh)o.visible=false})});
  const tHid=await floorTri();const seatN=U.reduce((a,u)=>a+u.length,0);
  lines.push(`床 ${Y} m の前後の三角形(見本の数): 今 ${t0}・椅子 ${seatN} 脚を外すと ${tHid}・座れる所 ${seatN}(seats.json と場所を照らした)`);
  lines.push(`今の見本の近くの画: 描く回数 ${i0.map(x=>x.calls).join('・')}・画に写る三角形 ${i0.map(x=>x.tri).join('・')}(ブラウザの数、${SW.map(x=>x.label).join('・')} の順)`);
  for(const [vi,va] of CFG.variants.entries()){
    // 2026-12-21 指示 20261221092700168 本人「椅子の向きちがうよー」: モデルごとに前向きの軸が違う。形から前向きを求め(tools/export/model_front.js)、
    //   座る向きの表(seats.json の fw)に合わせて回し、置いた後に 30 度より外れていたら撮らずに止まる
    const FW=(SW.flatMap(it=>it.seatKind?JSON.parse(fs.readFileSync(path.join(__dirname,'../../Assets/SpaceHotel/Data/seats.json'),'utf8')).seats.filter(x=>x.k===it.seatKind&&(!it.seatFloor||x.f===it.seatFloor)):[]));
    const FRONT=fs.readFileSync(path.join(__dirname,'../export/model_front.js'),'utf8').replace(/^export /m,'');
    const r=await pg.evaluate(async ([va,cylS,FW,FRONT])=>{const S=window.__S,T=S.THREE;const frontOf=eval('('+FRONT.slice(FRONT.indexOf('function'))+')');const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');
      const g=await new Promise((ok,ng)=>new GLTFLoader().load(va.model,ok,undefined,ng));let tri=0,imgs=new Set();
      g.scene.traverse(m=>{if(!m.isMesh)return;const gg=m.geometry;tri+=(gg.index?gg.index.count:gg.attributes.position.count)/3;for(const mt of [].concat(m.material))for(const k of ['map','normalMap','roughnessMap','metalnessMap','aoMap','emissiveMap'])if(mt[k]&&mt[k].image)imgs.add(mt[k].image)});
      const ray=new T.Raycaster();ray.camera=S.camera;const placed=[];let off=0;
      for(const us of window.__VU)for(const u of us){ray.set(new T.Vector3(u.p.x,u.p.y+1.5,u.p.z),new T.Vector3(0,-1,0));const h=ray.intersectObjects(S.scene.children,true).find(h=>h.object.visible&&h.distance<3);
        const o=g.scene.clone(true);o.name='TRY_'+va.label;o.position.set(u.p.x,h?h.point.y:u.p.y,u.p.z);
        const sw=FW.length?FW.reduce((a,b)=>Math.hypot(b.c[0]-u.p.x,b.c[2]-u.p.z)<Math.hypot(a.c[0]-u.p.x,a.c[2]-u.p.z)?b:a):null,mf=frontOf(T,g.scene);
        o.rotation.set(0,sw&&mf?Math.atan2(sw.fw[0],sw.fw[1])-Math.atan2(mf.x,mf.z):u.ry,0);S.scene.add(o);placed.push(o);o.updateMatrixWorld(true);
        if(sw){const wf=frontOf(T,o),q=o.getWorldQuaternion(new T.Quaternion()),d=new T.Vector3(wf?wf.x:0,0,wf?wf.z:0).applyQuaternion(q);if(!wf||d.x*sw.fw[0]+d.z*sw.fw[1]<Math.cos(Math.PI/6))throw new Error(`${va.label}: 座る面の向きが座る向きの表と ${wf?Math.round(Math.acos(Math.max(-1,Math.min(1,d.x*sw.fw[0]+d.z*sw.fw[1])))*180/Math.PI):'?'} 度ずれている`)}
        const c=new T.Box3().setFromObject(o).getCenter(new T.Vector3());off=Math.max(off,Math.hypot(c.x-u.p.x,c.z-u.p.z))}
      window.__VP=placed;return {tri:Math.round(tri),imgs:imgs.size,src:(g.parser.json.images||[]).length,off:+off.toFixed(2),n:placed.length}},[va,cylIs.toString(),FW,FRONT]);
    console.log('候補',va.label,JSON.stringify(r));
    if(r.imgs<r.src)throw new Error(`${va.label}: 元の絵 ${r.src} 枚のうち ${r.imgs} 枚しか使っていない`);
    if(r.off>.6)throw new Error(`${va.label}: 置いた物が元の場所から ${r.off} m ずれている`);
    await frames();const t1=await floorTri(),inf=await shots(`${String(vi+1).padStart(2,'0')}_${va.label}`);
    lines.push(`${va.title}: 1脚 三角形 ${r.tri}・${r.n} 脚・その階の三角形 ${t0}→${t1}(${t1-t0>=0?'+':''}${t1-t0})・近くの画の描く回数 ${i0.map(x=>x.calls).join('・')}→${inf.map(x=>x.calls).join('・')}・絵 ${r.imgs} 枚(元 ${r.src} 枚)`);
    await pg.evaluate(()=>{for(const o of window.__VP)window.__S.scene.remove(o)})}}
const line=`足して置く試し(${CFG.name}):\n`+lines.map(l=>'- '+l).join('\n');console.log(line);fs.writeFileSync(path.join(OUT,'report.txt'),line+'\n');await b.close();srv.close()})().catch(e=>{console.log('止まった:',e&&e.stack||e);process.exit(1)});
