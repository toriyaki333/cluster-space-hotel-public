// 見本(three.js)のブラウザ版に、無料のモデル(Poly Haven の CC0 など)を「足して」撮る。今ある物は消さない・動かさない・塗らない(2026-12-20 指示 20261220175100148)。
// 置く所は見本のボタンの場所のカメラから「前へ何 m・横へ何 m」の候補を順に試し、床に下ろして、今ある物と重ならない最初の所に置く。
// 置けたかは数で確かめる(置いた所のずれ・重なり・囲む球)。だめなら撮らずに止まる(e6b9e93 と同じ考え)。モデルの絵は1枚も外さない(数えて確かめる)。
// 使い方: make_site.py のあと、モデルを /tmp/sh/site/models/<名前>/<名前>_1k.gltf に置いて node tools/models/add_model.js 設定.json 出力フォルダ
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const CFG=JSON.parse(fs.readFileSync(process.argv[2],'utf8')),OUT=process.argv[3];fs.mkdirSync(OUT,{recursive:true});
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
  S.composer.render();return S.renderer.domElement.toDataURL('image/jpeg',.9)},[near]).then(u=>fs.writeFileSync(path.join(OUT,file),Buffer.from(u.split(',')[1],'base64')));
const lines=[];let k=0;
for(const it of CFG.add){k++;const tag=`${String(k).padStart(2,'0')}_${it.label}`;
  await go(it.button);await shot(`${tag}_前.jpg`);
  const r=await pg.evaluate(async it=>{const S=window.__S,T=S.THREE,{scene}=S,cam=S.camera;scene.updateMatrixWorld(true);
    const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');const g=await new Promise((ok,ng)=>new GLTFLoader().load(it.model,ok,undefined,ng));
    const obj=g.scene;obj.name='TRY_'+it.label;let tri=0,imgs=new Set();obj.traverse(m=>{if(!m.isMesh)return;const gg=m.geometry;tri+=(gg.index?gg.index.count:gg.attributes.position.count)/3;
      for(const mt of [].concat(m.material))for(const key of ['map','normalMap','roughnessMap','metalnessMap','aoMap','emissiveMap'])if(mt[key]&&mt[key].image)imgs.add(mt[key].image)});
    const C=new T.Vector3(),F=new T.Vector3();cam.getWorldPosition(C);cam.getWorldDirection(F);F.y=0;F.normalize();const R=new T.Vector3(-F.z,0,F.x);
    // 重なりを見る相手: 今ある形のうち、床・壁・天井のような大きな物(横か奥が 6 m 超)と、置き場所より下の物は外す
    const others=[];scene.traverse(m=>{if(!m.isMesh||!m.visible)return;let p=m;while(p){if(p===obj)return;p=p.parent}
      const bb=new T.Box3().setFromObject(m),s=bb.getSize(new T.Vector3());if(s.x>6||s.z>6)return;others.push({bb,name:m.name||m.material.name||'(名前なし)'})});
    const ray=new T.Raycaster();const tried=[];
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
const line=`足して置く試し(${CFG.name}):\n`+lines.map(l=>'- '+l).join('\n');console.log(line);fs.writeFileSync(path.join(OUT,'report.txt'),line+'\n');await b.close();srv.close()})().catch(e=>{console.log('止まった:',e&&e.stack||e);process.exit(1)});
