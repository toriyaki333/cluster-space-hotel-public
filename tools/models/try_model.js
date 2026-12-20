// 見本(three.js)の中の物を、無料の出来上がったモデルに置き換えた時の見た目を、元と並べて撮る(2026-12-20 指示 20261220161300142「Sofa2の色をかえようね」)。
// 見本のファイルは変えず、ブラウザで開いた見本の中で、元の形を外してモデルを置き、色を塗り直して撮る。決まるまで本物(見本・Unity)は置き換えない。
// 次のワールドでも使えるように、何を外して何を置くかは設定の JSON(tools/models/*.json)だけで決める。
// 使い方: python3 tools/export/make_site.py docs/handoff/SpaceHotel_handoff.zip のあと、モデルを /tmp/sh/site/models/<名前>/ に置いて
//   node tools/models/try_model.js tools/models/sofa_02_2f.json 出力フォルダ
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const CFG=JSON.parse(fs.readFileSync(process.argv[2],'utf8')),OUT=process.argv[3];fs.mkdirSync(OUT,{recursive:true});
const root='/tmp/sh/site';
const types={'.js':'text/javascript','.json':'application/json','.gltf':'model/gltf+json','.bin':'application/octet-stream','.jpg':'image/jpeg','.png':'image/png'};
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':types[path.extname(p)]||'text/html'});r.end(d)})}).listen(8126);
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:800,height:450}});pg.on('pageerror',e=>console.log('E:',e.message));pg.on('console',m=>{if(m.type()==='error')console.log('C:',m.text())});
await pg.addInitScript(()=>{window.__T=10});await pg.goto('http://localhost:8126/#high',{waitUntil:'domcontentloaded',timeout:180000});
await pg.waitForFunction(()=>window.__S,null,{timeout:180000});
await pg.addStyleTag({content:'*{visibility:hidden!important} canvas{visibility:visible!important}'});
const frames=()=>pg.evaluate(()=>new Promise(r=>{let k=0;const f=()=>++k>=4?r():requestAnimationFrame(f);requestAnimationFrame(f)}));
// 撮る所: 見本のボタンの場所(名前の一部)か、的の真ん中からの向きと距離
async function shoot(tag){for(const [i,v] of CFG.views.entries()){
  if(v.button){const n=await pg.evaluate(k=>[...document.querySelectorAll('button[data-n]')].map(b=>b.dataset.n).find(x=>x.includes(k)),v.button);if(!n){console.log('場所が無い:',v.button);continue}
    await pg.evaluate(n=>document.querySelector(`button[data-n="${n}"]`).onclick(),n);await frames()}
  const url=await pg.evaluate(v=>{const S=window.__S,c=window.__TRY&&window.__TRY.c;const cam=S.camera,W=new S.THREE.Vector3(),set=w=>{if(cam.parent){cam.parent.updateMatrixWorld(true);cam.position.copy(cam.parent.worldToLocal(w.clone()))}else cam.position.copy(w)};if(v.from&&c)set(W.set(c.x+v.from[0],c.y+v.from[1],c.z+v.from[2]));if(v.dist&&c){if(!window.__TRY.side){cam.getWorldPosition(W);window.__TRY.side=W.clone().sub(new S.THREE.Vector3(c.x,W.y,c.z)).normalize()}const d=window.__TRY.side;set(new S.THREE.Vector3(c.x+d.x*v.dist,c.y+v.up,c.z+d.z*v.dist))}if((v.from||v.dist)&&c){cam.updateMatrixWorld(true);cam.lookAt(c.x,c.y+(v.lookY||0),c.z)}S.composer.render();return S.renderer.domElement.toDataURL('image/jpeg',.9)},v);
  fs.writeFileSync(path.join(OUT,`${String(i+1).padStart(2,'0')}_${tag}_${v.name}.jpg`),Buffer.from(url.split(',')[1],'base64'))}}
// 1. 元の形を探す(材質の色・高さ・的のまわりの範囲で)
const found=await pg.evaluate(C=>{const {scene,THREE}=window.__S;scene.updateMatrixWorld(true);const hits=[];
  scene.traverse(m=>{if(!m.isMesh||!m.material||Array.isArray(m.material))return;const hx=m.material.color&&m.material.color.getHex();if(!C.remove.colors.includes(hx))return;
    const bb=new THREE.Box3().setFromObject(m),ct=bb.getCenter(new THREE.Vector3());if(ct.y<C.remove.y[0]||ct.y>C.remove.y[1])return;
    if(Math.hypot(m.position.x-C.remove.near[0],m.position.z-C.remove.near[1])>C.remove.r)return;hits.push(m)});
  if(!hits.length)return {n:0};const ub=new THREE.Box3();for(const m of hits)ub.expandByObject(m);const c=ub.getCenter(new THREE.Vector3());c.y=C.remove.y[0];   // 的の真ん中=外した形をまとめた箱の真ん中(r3: 形の position は真ん中ではなく、4台が水槽の手前に輪になった)
  const seats=hits.filter(m=>{const s=new THREE.Box3().setFromObject(m).getSize(new THREE.Vector3());return Math.abs(s.y-C.seatH)<.05});
  const dirs=seats.map(m=>{const o=new THREE.Box3().setFromObject(m).getCenter(new THREE.Vector3()).sub(c);o.y=0;return o.normalize()});
  let tri=0;for(const m of hits){const g=m.geometry;tri+=(g.index?g.index.count:g.attributes.position.count)/3}
  const ang=C.angles?C.angles.map(a=>a*Math.PI/180):null;const dirs2=ang?ang.map(a=>new THREE.Vector3(Math.cos(a),0,Math.sin(a))):dirs;window.__TRY={c,hits,dirs:dirs2,dirsSeen:dirs.map(d=>Math.round(Math.atan2(d.z,d.x)*180/Math.PI))};return {seen:window.__TRY.dirsSeen,used:window.__TRY.dirs.map(d=>Math.round(Math.atan2(d.z,d.x)*180/Math.PI)),n:hits.length,seats:seats.length,tri:Math.round(tri),c:[c.x,c.y,c.z]}},CFG);
console.log('元の形:',JSON.stringify(found));if(!found.n)throw new Error('元の形が見つからない');
await shoot('前');
// 置いた物が本当に的のまわりにあるか(世界の位置で)
const where=()=>pg.evaluate(C=>{const {THREE}=window.__S,T=window.__TRY,bb=new THREE.Box3();for(const o of T.placed)bb.expandByObject(o);const c=bb.getCenter(new THREE.Vector3()),z=bb.getSize(new THREE.Vector3());if(T.placed.length>1&&(Math.hypot(c.x-T.c.x,c.z-T.c.z)>.5||Math.min(z.x,z.z)<C.place.r*1.5))throw new Error(`置いた物が的のまわりの輪になっていない: 真ん中のずれ ${Math.hypot(c.x-T.c.x,c.z-T.c.z).toFixed(2)} m・広さ ${z.x.toFixed(1)}×${z.z.toFixed(1)}`);if(!T.placed.every(o=>o.children.every(m=>m.geometry.boundingSphere)))throw new Error('囲む球の無い形がある(画面の外と見なされて写らない)');return `真ん中 ${[c.x,c.y,c.z].map(v=>v.toFixed(1))}・広さ ${[z.x,z.y,z.z].map(v=>v.toFixed(1))}`},CFG);
// 2. 元を隠してモデルを置き、塗り直す。mode: straight = そのまま並べる、bend = 的のまわりの弧に沿って曲げ、弧の長さまで伸ばす(2026-12-20 指示 20261220161700143「Sofa02をひん曲げてみてよ」)
// one=true: 1台だけ、原点(水槽の真ん中にあたる所)のまわりに作り、glb にして返す(Blender で開くため、2026-12-20 指示 20261220171800144)
async function place(mode,one){return pg.evaluate(async ([C,mode,one])=>{const {scene,THREE}=window.__S;const T=window.__TRY;
  if(!T.gltf){const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');T.gltf=await new Promise((ok,ng)=>new GLTFLoader().load(C.model,ok,undefined,ng))}
  if(!one){for(const m of T.hits)m.visible=false;if(T.placed)for(const o of T.placed)scene.remove(o);T.placed=[]}const mats=new Set();let tri=0;
  const CEN=one?new THREE.Vector3():T.c,DY=one?0:C.place.dy,DIRS=one?[new THREE.Vector3(0,0,1)]:T.dirs,OUTG=new THREE.Group();OUTG.name=`${C.export||'model'}_${mode}`;
  // 色を変える時は元の材質を写し(絵・両面などは全部そのまま)、色の絵だけを「柄の明るさを残して色を掛けた絵」に差し替える。
  // 元の絵は外さない(2026-12-20 指示 20261220174500145「困るよ勝手にはがさないで」: 前は新しい材質を作って色の絵・ほかの絵・両面を落としていた)
  T.dyed=T.dyed||{};const dye=(tex,hex)=>{if(!tex||!tex.image)return tex;const k=tex.uuid+hex;if(T.dyed[k])return T.dyed[k];const im=tex.image,w=im.width,h=im.height,cv=document.createElement('canvas');cv.width=w;cv.height=h;
    const x=cv.getContext('2d');x.drawImage(im,0,0);const d=x.getImageData(0,0,w,h),a=d.data;let sum=0;for(let i=0;i<a.length;i+=4)sum+=.2126*a[i]+.7152*a[i+1]+.0722*a[i+2];const mean=sum/(a.length/4)||1;
    const c=new THREE.Color(hex),t=[c.r,c.g,c.b].map(v=>v*255);for(let i=0;i<a.length;i+=4){const L=(.2126*a[i]+.7152*a[i+1]+.0722*a[i+2])/mean;a[i]=Math.min(255,t[0]*L);a[i+1]=Math.min(255,t[1]*L);a[i+2]=Math.min(255,t[2]*L)}   // 柄の明暗(平均との比)を残し、平均が指定の色になるよう染める
    x.putImageData(d,0,0);const o=new THREE.CanvasTexture(cv);for(const f of ['wrapS','wrapT','flipY','colorSpace','channel','repeat','offset','minFilter','magFilter'])if(f in tex)o[f]=tex[f]&&tex[f].clone?tex[f].clone():tex[f];o.name=(tex.name||'diff')+'_'+hex.replace('#','');o.needsUpdate=true;return T.dyed[k]=o};
  const recolor=(mt,rule,label)=>{const o=mt.clone();o.map=dye(mt.map,rule.color);o.color.set(mt.map?0xffffff:rule.color);o.name=`${mt.name}_${label}`;mats.add(`${mt.name}→${rule.name}(元の絵 ${['map','normalMap','roughnessMap','metalnessMap','aoMap','emissiveMap'].filter(k=>mt[k]).length} 枚を残し、色の絵だけ染めた)`);return o};
  const paint=mt=>{const n=(mt.name||'').toLowerCase();const rule=C.paint.find(p=>new RegExp(p.match,'i').test(n))||C.paint[C.paint.length-1];return recolor(mt,rule,'dyed')};
  const paintRule=(rule,mt)=>recolor(mt,rule,`below${rule.y}`);
  // 高さで塗り分ける(モデルの材質が1つしか無く、脚を名前で分けられない時): 三角形の一番高い点が線より下なら 2 つ目の材質
  const split=(g,Y)=>{const P=g.attributes.position,I=g.index?g.index.array:[...Array(P.count).keys()],a=[],b=[];for(let i=0;i<I.length;i+=3){const t=[I[i],I[i+1],I[i+2]];(Math.max(...t.map(k=>P.getY(k)))<Y?b:a).push(...t)}
    g.setIndex([...a,...b]);g.clearGroups();g.addGroup(0,a.length,0);g.addGroup(a.length,b.length,1);return b.length/3};
  const src=T.gltf.scene;src.updateMatrixWorld(true);const bb=new THREE.Box3().setFromObject(src),size=bb.getSize(new THREE.Vector3()),mid=bb.getCenter(new THREE.Vector3());
  for(const d of DIRS){const root=new THREE.Group();const a0=Math.atan2(d.z,d.x);
    src.traverse(m=>{if(!m.isMesh)return;const g=m.geometry.clone();g.applyMatrix4(m.matrixWorld);   // モデルの root から見た位置にする
      g.translate(-mid.x,-bb.min.y,-mid.z);const P=g.attributes.position,v=new THREE.Vector3(),fr=C.place.front||1;
      for(let i=0;i<P.count;i++){v.fromBufferAttribute(P,i);v.x*=fr;v.z*=fr;let x,z;
        if(mode==='bend'){const span=C.bend.span*Math.PI/180,th=a0+v.x/size.x*span,R=C.place.r+v.z;x=Math.cos(th)*R;z=Math.sin(th)*R}   // 横(x)を角度に、前後(z)を半径に
        else{const th=a0,R=C.place.r+v.z;x=Math.cos(th)*R-Math.sin(th)*v.x;z=Math.sin(th)*R+Math.cos(th)*v.x}
        P.setXYZ(i,CEN.x+x,CEN.y+DY+v.y,CEN.z+z)}
      if(mode==='bend')g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();const gs=C.paintBelow?split(g,C.paintBelow.y+CEN.y+DY):null;const mm=new THREE.Mesh(g,gs?[paint(m.material),paintRule(C.paintBelow,m.material)]:(Array.isArray(m.material)?m.material.map(paint):paint(m.material)));tri+=(g.index?g.index.count:P.count)/3;root.add(mm)});
    if(one)OUTG.add(root);else{scene.add(root);T.placed.push(root)}}
  if(one){const {GLTFExporter}=await import('three/addons/exporters/GLTFExporter.js');const ab=await new Promise((ok,ng)=>new GLTFExporter().parse(OUTG,ok,ng,{binary:true}));let b='';const u=new Uint8Array(ab);for(let i=0;i<u.length;i+=32768)b+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return {glb:btoa(b),bytes:u.length}}
  return {mats:[...mats],tri:Math.round(tri/T.dirs.length),copies:T.dirs.length,size:[size.x,size.y,size.z].map(v=>+v.toFixed(2))}},[CFG,mode,!!one])}
const put=await place('straight');console.log('並べた:',JSON.stringify(put),await where());await frames();await shoot('後_並べた');
if(CFG.bend){const pb=await place('bend');console.log('曲げた:',JSON.stringify(pb),await where());await frames();await shoot('後_曲げた')}
// 3. Blender で開くための glb(1台、塗り直した物)。元のモデルは workflow が配布元の形のまま置く
const EX=[];if(CFG.export){for(const mode of ['straight',...(CFG.bend?['bend']:[])]){const r=await place(mode,true);const f=`${CFG.export}_${mode==='bend'?'bent':'purple_gold'}.glb`;const buf=Buffer.from(r.glb,'base64');fs.writeFileSync(path.join(OUT,f),buf);const js=JSON.parse(buf.slice(20,20+buf.readUInt32LE(12)).toString());EX.push(`${f} ${Math.round(r.bytes/1024)} KB 絵 ${(js.images||[]).length} 枚`)}console.log('書き出した:',EX.join('・'))}
const line=`置き換えの試し(${CFG.name}): 元の形 ${found.n} 個(三角形 ${found.tri})・座る所 ${found.seats} → モデル ${put.copies} 個(1 個 三角形 ${put.tri}、合計 ${put.tri*put.copies})・大きさ ${put.size.join('×')} m・塗り直し ${put.mats.join(' / ')}${CFG.bend?`・曲げ: 弧 ${CFG.bend.span} 度(半径 ${CFG.place.r} m の所で長さ ${(CFG.bend.span*Math.PI/180*CFG.place.r).toFixed(2)} m、元の幅の ${(CFG.bend.span*Math.PI/180*CFG.place.r/put.size[0]).toFixed(2)} 倍)`:''}`;
console.log(line);if(EX.length)fs.writeFileSync(path.join(OUT,'export.txt'),EX.join('\n')+'\n');fs.writeFileSync(path.join(OUT,'report.txt'),line+'\n');await b.close();srv.close()})().catch(e=>{console.log('止まった:',e&&e.stack||e);process.exit(1)});
