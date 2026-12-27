// 1F の食卓(見本 script.js 746〜748 行の diningTable)の上を、無料のモデル(Poly Haven の CC0)に置き換えて、元と並べて撮る。
// 2026-12-23 指示 20261223…00229 本人「ケーキとかグラスにしてよ」「花も欲しいなぁ ライラックの花が」「君が1から作る！のはやめとき」。
// 総点検 回10(docs/debug/inspect/2026-12-23-4c92657-r10/inspect_all.tsv#L650): 天板の上は光る玉(ろうそくの代わり、球 r .06)と半透明のグラス 3 つ(円柱 .05/.03/.16)。
// 見本のファイルは変えない。ブラウザで開いた見本の中で、元の玉とグラスを隠し、設定(tools/models/*.json の "tableSet")の pieces を置いて撮る。
// pieces の at: "center"=天板の真ん中(元の玉の所)、"glass0"・"glass1"=元のグラスの 1 つ目・2 つ目の所。置けたか(数・ずれ・天板の上か)は数で確かめ、だめなら撮らずに止まる。
// 使い方: make_site.py のあと、モデルを /tmp/sh/site/models/<名前>/<名前>_1k.gltf に置いて node tools/models/table_set.js 設定.json 出力フォルダ
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const CFG=JSON.parse(fs.readFileSync(process.argv[2],'utf8')),OUT=process.argv[3];fs.mkdirSync(OUT,{recursive:true});
const TS=CFG.tableSet,root='/tmp/sh/site';
const types={'.js':'text/javascript','.json':'application/json','.gltf':'model/gltf+json','.glb':'model/gltf-binary','.bin':'application/octet-stream','.jpg':'image/jpeg','.png':'image/png'};
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':types[path.extname(p)]||'text/html'});r.end(d)})}).listen(8128);
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:800,height:450}});pg.on('pageerror',e=>console.log('E:',e.message));
await pg.addInitScript(()=>{window.__T=10});await pg.goto('http://localhost:8128/#high',{waitUntil:'domcontentloaded',timeout:180000});
await pg.waitForFunction(()=>window.__S,null,{timeout:180000});await pg.addScriptTag({content:fs.readFileSync(path.join(__dirname,'lilac_proc.js'),'utf8')});
await pg.addStyleTag({content:'*{visibility:hidden!important} canvas{visibility:visible!important}'});
const frames=()=>pg.evaluate(()=>new Promise(r=>{let k=0;const f=()=>++k>=4?r():requestAnimationFrame(f);requestAnimationFrame(f)}));
const go=async name=>{const n=await pg.evaluate(k=>[...document.querySelectorAll('button[data-n]')].map(b=>b.dataset.n).find(x=>x.includes(k)),name);if(!n)throw new Error('ボタンが無い: '+name);
  await pg.evaluate(n=>document.querySelector(`button[data-n="${n}"]`).onclick(),n);await frames()};
// 近くから撮る: 天板の真ん中 p から、ボタンの場所のカメラの方へ dist、高さ up の所から p を見る
const shot=(file,near)=>pg.evaluate(([near])=>{const S=window.__S,T=S.THREE,cam=S.camera;
  if(near){const W=new T.Vector3();cam.getWorldPosition(W);const p=new T.Vector3(...near.p),d=W.clone().sub(p);d.y=0;d.normalize();const w=p.clone().addScaledVector(d,near.dist);w.y=p.y+near.up;
    cam.parent?(cam.parent.updateMatrixWorld(true),cam.position.copy(cam.parent.worldToLocal(w))):cam.position.copy(w);cam.updateMatrixWorld(true);cam.lookAt(p.x,p.y,p.z)}
  const RI=S.renderer.info;RI.autoReset=false;RI.reset();S.composer.render();const inf={calls:RI.render.calls,tri:RI.render.triangles};RI.autoReset=true;
  /* 撮ったのと同じカメラで、飲み物の液(iceDrinkM)と置いた物(TRY_)が画面のどこに写るかの箱 [x0,y0,x1,y1](800×450)。tools/models/color_check.py・lilac_check.py が箱の中だけの色を測る。
     1 回目は撮った後の別の呼び出しで求め、その間に見本の動きがカメラを戻して箱がずれた */
  if(near){const W=800,H=450,box=(m)=>{const b=new T.Box3().setFromObject(m);let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;for(let k=0;k<8;k++){const p=new T.Vector3(k&1?b.max.x:b.min.x,k&2?b.max.y:b.min.y,k&4?b.max.z:b.min.z).project(cam);
      if(p.z>1||p.z<-1)return null;x0=Math.min(x0,(p.x+1)/2*W);x1=Math.max(x1,(p.x+1)/2*W);y0=Math.min(y0,(1-p.y)/2*H);y1=Math.max(y1,(1-p.y)/2*H)}
      const c=[Math.max(0,x0),Math.max(0,y0),Math.min(W,x1),Math.min(H,y1)].map(Math.round);return c[2]-c[0]>4&&c[3]-c[1]>4?c:null};
    const P=new T.Vector3(...near.p),drink=[],put=[];S.scene.traverse(m=>{if(!m.isMesh||!m.visible)return;const mt=m.material;const w=new T.Vector3();m.getWorldPosition(w);if(w.distanceTo(P)>1.2)return;
      if(mt&&mt.isShaderMaterial&&(mt.userData.fs0||mt.fragmentShader).includes('vec3(.32,.36,.5)')){const c=box(m);if(c)drink.push(c)}});
    for(const o of S.scene.children.filter(o=>o.name.startsWith('TRY_'))){const w=new T.Box3().setFromObject(o).getCenter(new T.Vector3());if(w.distanceTo(P)<.6){const c=box(o);if(c)put.push(c)}}
    const ar=c=>(c[2]-c[0])*(c[3]-c[1]);inf.boxes={drink:drink.sort((a,b)=>ar(b)-ar(a)).slice(0,3),put}}
  return [S.renderer.domElement.toDataURL('image/jpeg',.9),inf]},[near]).then(([u,inf])=>{fs.writeFileSync(path.join(OUT,file),Buffer.from(u.split(',')[1],'base64'));if(inf.boxes)fs.writeFileSync(path.join(OUT,file.replace('_近く.jpg','_箱.json')),JSON.stringify(inf.boxes));return inf});
// 食卓を探す: 光る玉(球 r .06)の高さが床 floorY から .7〜1.0 m。グラスはその玉から 0.7 m 以内の円柱 .05/.03/.16
const tables=await pg.evaluate(TS=>{const S=window.__S,T=S.THREE;S.scene.updateMatrixWorld(true);const tops=[],balls=[],glasses=[];
  // 食卓は天板(円柱 .9/.9/.04、床から .76 m、見本 script.js 746 行)で探す。2026-12-27 r114 で光る玉とグラスがカウンターのケーキと飲み物に変わり、玉で探す形では 0 卓になった
  S.scene.traverse(m=>{if(!m.isMesh||!m.visible)return;const g=m.geometry,p=new T.Vector3();m.getWorldPosition(p);
    if(g.type==='CylinderGeometry'&&Math.abs(g.parameters.radiusTop-.9)<.003&&Math.abs(g.parameters.radiusBottom-.9)<.003&&Math.abs(g.parameters.height-.04)<.003&&Math.abs(p.y-TS.floorY-.76)<.02)tops.push({m,p});
    if(p.y<TS.floorY+.7||p.y>TS.floorY+1)return;
    if(g.type==='SphereGeometry'&&Math.abs(g.parameters.radius-.06)<.003)balls.push({m,p});
    if(g.type==='CylinderGeometry'&&Math.abs(g.parameters.radiusTop-.05)<.003&&Math.abs(g.parameters.radiusBottom-.03)<.003&&Math.abs(g.parameters.height-.16)<.003)glasses.push({m,p})});
  const TAU=Math.PI*2,out=tops.map(t=>{const c=new T.Vector3(t.p.x,t.p.y+.1,t.p.z);const near=a=>a.filter(x=>Math.hypot(x.p.x-c.x,x.p.z-c.z)<.7).map(x=>x.m);
    // グラスの所は見本と同じ式(k/3*TAU+.4、半径 .5)。元の玉・グラスがあれば隠す物に入れる
    const gp=[0,1,2].map(k=>{const a=k/3*TAU+.4;return new T.Vector3(c.x+Math.cos(a)*.5,c.y,c.z+Math.sin(a)*.5)});
    return {bl:{p:c,m:null},gl:gp.map(p=>({p,m:null})),hide:[...near(balls),...near(glasses)]}});window.__TB=out;
  return out.map(t=>({c:[t.bl.p.x,t.bl.p.y,t.bl.p.z],g:t.gl.map(x=>[x.p.x,x.p.y,x.p.z])}))},TS);
if(tables.length!==TS.expect)throw new Error(`食卓(天板) ${tables.length} 卓(決めた数 ${TS.expect})`);
const top=t=>{if(TS.nearAt&&TS.nearAt!=='center'){const c=t.c,gl=t.g.slice().sort((p,q)=>Math.atan2(p[2]-c[2],p[0]-c[0])-Math.atan2(q[2]-c[2],q[0]-c[0]));if(TS.nearAt.startsWith('mid')){const p=gl[+TS.nearAt[3]],q=gl[+TS.nearAt[4]];let a1=Math.atan2(p[2]-c[2],p[0]-c[0]),a2=Math.atan2(q[2]-c[2],q[0]-c[0]);if(a2<a1)a2+=Math.PI*2;const m=(a1+a2)/2;return [c[0]+Math.cos(m)*.45,c[1]+.05,c[2]+Math.sin(m)*.45]}const g=gl[+TS.nearAt.slice(5)];return [g[0],c[1]+.05,g[2]]}return [t.c[0],t.c[1]-.1,t.c[2]]};   // nearAt: 近くの画を置いた物の所に向ける(r9 は真ん中を見て花瓶が端に写った)   // 天板の上の面: 玉の真ん中(.86)から .1 下(.76)
await go(TS.view);const before=await shot('00_前_近く.jpg',{p:top(tables[0]),dist:TS.near||1.6,up:TS.up||.7});await go(TS.view);await shot('00_前_場所.jpg');
const oldTri=await pg.evaluate(()=>{let t=0;for(const x of window.__TB)for(const m of x.hide){const g=m.geometry;t+=(g.index?g.index.count:g.attributes.position.count)/3}return Math.round(t)});
const lines=[`1F の食卓 ${tables.length} 卓(総点検 回10 tsv#L650 の天板)・元の玉とグラスの三角形 ${oldTri}(見本の数、${tables.length} 卓分)・前の近くの画 描く回数 ${before.calls}・三角形 ${before.tri}`];
let k=0;
for(const v of TS.variants){k++;
  const r=await pg.evaluate(async ([v,TS])=>{const S=window.__S,T=S.THREE,{scene}=S;
    for(const o of scene.children.filter(o=>o.name.startsWith('TRY_')))scene.remove(o);
    /* drink: 食卓とカウンターの星の飲み物(見本 script.js の iceDrinkM、液の下 .32,.36,.5・上 .06,.14,.42)の色を [下,上] に変える(2026-12-27 本人「飲み物が黄色いのはなぜ」「青にすべきでは」「これが青？」)。glass: グラス(fluteM 0xcfe4ff)の色 */
    scene.traverse(m=>{if(!m.isMesh)return;const mt=m.material;if(mt&&mt.isShaderMaterial&&(mt.userData.fs0||mt.fragmentShader).includes('vec3(.32,.36,.5)')){mt.userData.fs0=mt.userData.fs0||mt.fragmentShader;
      const f=a=>`vec3(${a.map(x=>(+x).toFixed(3)).join(',')})`;mt.fragmentShader=v.drink?mt.userData.fs0.replace('vec3(.32,.36,.5)',f(v.drink[0])).replace('vec3(.06,.14,.42)',f(v.drink[1])):mt.userData.fs0;mt.needsUpdate=true;m.userData.drink=1}
      if(mt&&mt.isMeshPhysicalMaterial&&mt.opacity===.22&&(mt.userData.c0!=null||mt.color.getHex()===0xcfe4ff)){if(mt.userData.c0==null)mt.userData.c0=mt.color.getHex();mt.color.setHex(v.glass!=null?v.glass:mt.userData.c0)}});
    for(const x of window.__TB)x.hide.forEach(m=>m.visible=false)
    const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');const out=[];
    for(const pc of v.pieces){/* proc: 手続きで組む形(tools/models/lilac_proc.js、2026-12-27 指示 20261227163700260「ガビガビのモデル」)。色は部品ごとなので、下の unlit の置き換えは使わず形の側で光を受けない版にする */const g=pc.proc==='lilac'?{scene:window.__lilac.lilacMesh(T,{height:pc.height||.35,unlit:pc.unlit,seed:pc.seed,hue:pc.hue}),parser:{json:{}}}:await new Promise((ok,ng)=>new GLTFLoader().load(pc.model,ok,undefined,ng));let tri=0,imgs=new Set(),hue=0;
      // 塗り直し(hue): 絵の中のピンクの所(色相 300〜360・0〜20 度、彩度 .2 以上)だけを色相 hue 度にする。葉の緑は変えない(配布物を改造してライラック色にする、本人「アセットの植物を改造してライラックにするとかもありよ」)
      g.scene.traverse(m=>{if(!m.isMesh)return;const gg=m.geometry;tri+=(gg.index?gg.index.count:gg.attributes.position.count)/3;
        if(pc.vcolHue!=null&&m.geometry.attributes.color){const C=m.geometry.attributes.color,c3=new T.Color();for(let i=0;i<C.count;i++){c3.setRGB(C.getX(i),C.getY(i),C.getZ(i));const h={};c3.getHSL(h);const hd=h.h*360;
    if(h.s>.08&&(hd>=290||hd<=10)){c3.setHSL(pc.vcolHue/360,Math.min(h.s,pc.vcolSat??h.s),h.l);C.setXYZ(i,c3.r,c3.g,c3.b);hue++}}C.needsUpdate=true}/* vcolHue: 頂点の色のうちピンク寄り(色相 290〜360・0〜10 度、花瓶の琥珀色 20〜40 度は外す)をライラックの薄紫の色相・彩度に寄せる(2026-12-27 本人「色がピンク色？で浮いてる」) */if(pc.unlit&&!pc.proc){const old=[].concat(m.material)[0];m.material=new T.MeshBasicMaterial({vertexColors:!!m.geometry.attributes.color,map:old.map||null,color:new T.Color(pc.unlit,pc.unlit,pc.unlit),side:T.DoubleSide})}/* unlit: 光を受けない(写真の色そのまま) */for(const mt of [].concat(m.material)){if(pc.doubleSide)mt.side=T.DoubleSide;/* doubleSide: AI で作った形は面の向きがそろわないことがあるので両面で描く */for(const key of ['map','normalMap','roughnessMap','metalnessMap','aoMap','emissiveMap'])if(mt[key]&&mt[key].image)imgs.add(mt[key].image);
          if(pc.hue!=null&&mt.map&&mt.map.image){const im=mt.map.image,c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d');x.drawImage(im,0,0);const d=x.getImageData(0,0,c.width,c.height),a=d.data;
            for(let i=0;i<a.length;i+=4){const R=a[i]/255,G=a[i+1]/255,B=a[i+2]/255,mx=Math.max(R,G,B),mn=Math.min(R,G,B),l=(mx+mn)/2,dd=mx-mn;if(dd<1e-3)continue;const s=dd/(1-Math.abs(2*l-1));
              let h=mx===R?((G-B)/dd)%6:mx===G?(B-R)/dd+2:(R-G)/dd+4;h*=60;if(h<0)h+=360;if(s<.2||!(h>=300||h<=20))continue;hue++;
              const H=pc.hue/60,C=dd/ (1)*1,X=C*(1-Math.abs(H%2-1)),m0=mn;let r=0,gg2=0,bb=0;if(H<1){r=C;gg2=X}else if(H<2){r=X;gg2=C}else if(H<3){gg2=C;bb=X}else if(H<4){gg2=X;bb=C}else if(H<5){r=X;bb=C}else{r=C;bb=X}
              a[i]=(r+m0)*255;a[i+1]=(gg2+m0)*255;a[i+2]=(bb+m0)*255}
            x.putImageData(d,0,0);const t=new T.CanvasTexture(c);t.colorSpace=mt.map.colorSpace;t.flipY=mt.map.flipY;t.wrapS=mt.map.wrapS;t.wrapT=mt.map.wrapT;mt.map=t;mt.needsUpdate=true}}});
      let n=0,off=0,above=1e9;const ck=[];
      for(const x of window.__TB){const c=x.bl.p,gl=x.gl.map(q=>q.p).sort((p,q)=>Math.atan2(p.z-c.z,p.x-c.x)-Math.atan2(q.z-c.z,q.x-c.x));
        const at=pc.at==='center'?c:pc.at.startsWith('mid')?(()=>{const p=gl[+pc.at[3]],q=gl[+pc.at[4]];let a1=Math.atan2(p.z-c.z,p.x-c.x),a2=Math.atan2(q.z-c.z,q.x-c.x);if(a2<a1)a2+=Math.PI*2;const m=(a1+a2)/2;return new T.Vector3(c.x+Math.cos(m)*.45,c.y,c.z+Math.sin(m)*.45)})():gl[+pc.at.slice(5)];/* midNM: グラス N と M の間(半径 .45)。r12 はライラックを飲み物と同じ所に置いて重なった */const o=g.scene.clone(true);o.name='TRY_'+pc.label;if(pc.height){const b0=new T.Box3().setFromObject(o),h0=b0.max.y-b0.min.y;if(h0>0)o.scale.setScalar(pc.height/h0)}/* height: AI で作った形(大きさが決まっていない)を高さ m に合わせる */const y=c.y-.1+(pc.lift||0);
        o.position.set(at.x,y,at.z);o.rotation.set(0,Math.atan2(c.x-at.x,c.z-at.z)+(pc.turn||0)*Math.PI/180,0);scene.add(o);o.updateMatrixWorld(true);if(pc.height){const b1=new T.Box3().setFromObject(o);o.position.y+=y-b1.min.y;const cc1=b1.getCenter(new T.Vector3());o.position.x+=at.x-cc1.x;o.position.z+=at.z-cc1.z;o.updateMatrixWorld(true)}
        const bb=new T.Box3().setFromObject(o),cc=bb.getCenter(new T.Vector3());off=Math.max(off,Math.hypot(cc.x-at.x,cc.z-at.z));above=Math.min(above,bb.min.y-y);/* 向きと縦横の比: proc の形は lilacCheckMesh(花瓶が下・花が上・花瓶の軸が真上から 10 度以内・比 1.2〜2.6)、ほかは aspect [下,上](高さ÷横の広い方)。2026-12-27 AI の形が 90 度倒れたまま撮って出した(本人「90度傾いててへん」) */if(pc.proc==='lilac'){const r=window.__lilac.lilacCheckMesh(T,o);if(!r.ok)ck.push(r.bad.join(' / '));else ck.ok=(ck.ok||[]).concat([r.ratio])}else if(pc.aspect){const sz=bb.getSize(new T.Vector3()),ra=sz.y/Math.max(sz.x,sz.z);if(ra<pc.aspect[0]||ra>pc.aspect[1])ck.push(`縦横の比 ${ra.toFixed(2)}(${pc.aspect.join('〜')} の外)`)}/* 置いた高さ(天板 + lift)からの浮き・沈み(r2: 花瓶に挿す花を天板からの高さで見て止まった) */n++}
      out.push({ck:ck.slice(0,3),ckOk:ck.ok||[],label:pc.label,n,tri:Math.round(tri),imgs:imgs.size,src:(g.parser.json.images||[]).length,off:+off.toFixed(3),above:+above.toFixed(3),hue})}
    return out},[v,TS]);
  for(const p of r){if(p.n!==tables.length)throw new Error(`${v.label} ${p.label}: 置いた数 ${p.n}`);if(p.ck.length)throw new Error(`${v.label} ${p.label}: 向きか縦横の比が外れた(撮らずに止める): ${p.ck.join(' | ')}`);if(p.off>.15)throw new Error(`${v.label} ${p.label}: 置いた所から ${p.off} m ずれた`);
    if(p.above<-.02||p.above>.05)throw new Error(`${v.label} ${p.label}: 置いた高さから ${p.above} m(浮き・沈み)`);if(p.imgs<p.src)throw new Error(`${v.label} ${p.label}: 絵を外した ${p.imgs}/${p.src}`)}
  await frames();const tag=String(k).padStart(2,'0')+'_'+v.label;await go(TS.view);const af=await shot(`${tag}_近く.jpg`,{p:top(tables[0]),dist:TS.near||1.6,up:TS.up||.7});await go(TS.view);await shot(`${tag}_場所.jpg`);
  const add=r.reduce((s,p)=>s+p.tri*p.n,0);
  lines.push(`${v.label}: `+r.map(p=>`${p.label} 1つ 三角形 ${p.tri}・${p.n} 卓・絵 ${p.imgs} 枚${p.hue?`・ピンクを塗り直した点 ${p.hue}`:''}${p.ckOk.length?`・向きの確かめ ${p.ckOk.length} 卓とも通った(縦横の比 ${Math.min(...p.ckOk)}〜${Math.max(...p.ckOk)}・花瓶の軸は真上から 10 度以内)`:''}・置いた高さから ${p.above} m`).join(' / ')+`・食卓の三角形 ${oldTri}→${add}(+${add-oldTri}、見本の数)・近くの画 描く回数 ${before.calls}→${af.calls}`)}
fs.writeFileSync(path.join(OUT,'report.txt'),`食卓の上の置き換えの試し(${CFG.name}):\n`+lines.map(s=>'- '+s).join('\n')+'\n');console.log(lines.join('\n'));
await b.close();srv.close()})().catch(e=>{console.log('止まった:',e.message);process.exit(1)});
