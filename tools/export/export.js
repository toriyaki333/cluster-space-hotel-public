// 見本(three.js)のシーンを丸ごと書き出す: 形(重複なし)・置き場所の行列・材質・模様・光
// 2026-12-14 [2F〜7F]: ページの待ちは 180 秒まで(r39 で Unity の Docker(約5GB)を裏で取りながら書き出したら、読み込みが既定の 30 秒を超えて止まった)
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path'),zlib=require('zlib');
const root='/tmp/sh/site',OUT='/tmp/sh/out';
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':({'.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.bin':'application/octet-stream','.gltf':'model/gltf+json','.ogg':'audio/ogg'})[path.extname(p)]||'text/html'});r.end(d)})}).listen(8123);
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:1280,height:720}});pg.setDefaultTimeout(180000);pg.setDefaultNavigationTimeout(180000);pg.on('pageerror',e=>console.log('E:',e.message));pg.on('console',m=>{const t=m.text();if(t.startsWith('X:'))console.log(t)});
await pg.addInitScript(()=>{window.__T=10});await pg.goto('http://localhost:8123/#high',{waitUntil:'domcontentloaded',timeout:180000});
await pg.waitForFunction(()=>window.__S,null,{timeout:180000});await pg.waitForTimeout(1500);
// 2026-12-13: 見本の毎コマの動きを止めてから書き出す(この後の動きの記録が、書き出した瞬間とつながるため)
const tm={};let tt=Date.now();const lap=n=>{tm[n]=((Date.now()-tt)/1000).toFixed(1)+'秒';tt=Date.now()};lap('読み込み');
await pg.evaluate(()=>{window.requestAnimationFrame=()=>0});await pg.waitForTimeout(300);
// 2026-12-15 [色] 指示 20261215121400073「流れ星はどこ行った」: 流れ星(script.js 1266〜1279 行)は板4枚の頂点を毎コマ書き換える作りで、
//   止めた形(時刻 10)では頂点が全部 0。Unity では 1×1 の板を動かすので、書き出す形だけ 1×1 の板(長さ x・幅 y)にしておく(動きの記録 ⑥ で毎コマの頂点を取る)
const nMet=await pg.evaluate(()=>{const {scene,THREE}=__S;window.__MET=[];scene.traverse(o=>{if(o.isMesh&&o.renderOrder===-5&&o.frustumCulled===false&&o.material&&o.material.blending===THREE.AdditiveBlending&&o.material.fog===false&&o.geometry.attributes.position.count===4)__MET.push(o)});
 for(const o of __MET){const P=o.geometry.attributes.position;P.setXYZ(0,-.5,-.5,0);P.setXYZ(1,.5,-.5,0);P.setXYZ(2,.5,.5,0);P.setXYZ(3,-.5,.5,0);P.needsUpdate=true}return __MET.length});
// 2026-12-27 指示 20261227161100260: 流れ星は宇宙ホテルの見本だけ(動きの入れ物 __A がある見本)。雛形の見本は 0 枚でよい
if(nMet!==4&&(nMet!==0||await pg.evaluate(()=>!!window.__A)))throw new Error('流れ星の板が 4 枚でない: '+nMet+'(script.js 1268 行の作りが変わった?)');
const res=await pg.evaluate(()=>{const {scene,THREE}=__S;scene.updateMatrixWorld(true);
 window.__NID=new Map();scene.traverse(o=>__NID.set(o,__NID.size));   // 物の番号(動きの記録と結ぶ)
 const geos=[],gid=new Map(),mats=[],mid=new Map(),texs=[],tid=new Map(),draws=[],lights=[],progs=[],pid=new Map();const bufs=[];let off=0;
 const warn=new Set();
 const push=(ta)=>{const u8=new Uint8Array(ta.buffer,ta.byteOffset,ta.byteLength);const o=off;bufs.push(u8);off+=u8.byteLength;return [o,ta.length]};
 const b64=u8=>{let s='';for(let i=0;i<u8.length;i+=32768)s+=String.fromCharCode.apply(null,u8.subarray(i,i+32768));return btoa(s)};
 const T=t=>{if(!t)return -1;if(tid.has(t.uuid))return tid.get(t.uuid);let url=null;const im=t.image;
   try{if(im&&(im instanceof HTMLCanvasElement))url=im.toDataURL('image/png');else if(im&&im.width&&!im.data){const c=document.createElement('canvas');c.width=im.width;c.height=im.height;c.getContext('2d').drawImage(im,0,0);url=c.toDataURL('image/png')}
     else if(im&&im.data){const c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d');const d=x.createImageData(im.width,im.height);const s=im.data;for(let i=0;i<im.width*im.height;i++){const k=s.length===im.width*im.height*4?4:(s.length===im.width*im.height*3?3:1);d.data[i*4]=s[i*k];d.data[i*4+1]=s[i*k+(k>1?1:0)];d.data[i*4+2]=s[i*k+(k>1?2:0)];d.data[i*4+3]=k===4?s[i*4+3]:255}x.putImageData(d,0,0);url=c.toDataURL('image/png');if(t.flipY===false)warn.add('datatex-noflip')}}catch(e){warn.add('tex:'+e.message)}
   // 2026-12-20 指示 20261220185500154: glTF の絵(Poly Haven のモデル)は flipY=false で、画像の上が uv の 0。Unity は画像の上が uv の 1 なので、上下を返して書き出す
   //   (見本の絵は flipY を変えていない=true なので変わらない。データの絵は前のまま datatex-noflip で知らせる)
   if(url&&t.flipY===false&&!(im&&im.data)){const f=document.createElement('canvas');f.width=im.width;f.height=im.height;const g=f.getContext('2d');
     g.translate(0,im.height);g.scale(1,-1);g.drawImage(im instanceof HTMLCanvasElement?im:(()=>{const c=document.createElement('canvas');c.width=im.width;c.height=im.height;c.getContext('2d').drawImage(im,0,0);return c})(),0,0);url=f.toDataURL('image/png');warn.add('flipY-false-flipped')}
   if(!url){warn.add('tex-missing:'+t.type);tid.set(t.uuid,-1);return -1}
   const id=texs.length;tid.set(t.uuid,id);(window.__TEXU||(window.__TEXU=[]))[id]=t;texs.push({id,png:url.split(',')[1],w:im.width,h:im.height,wrapS:t.wrapS===THREE.RepeatWrapping?'repeat':(t.wrapS===THREE.MirroredRepeatWrapping?'mirror':'clamp'),wrapT:t.wrapT===THREE.RepeatWrapping?'repeat':(t.wrapT===THREE.MirroredRepeatWrapping?'mirror':'clamp'),
     rep:[t.repeat.x,t.repeat.y],ofs:[t.offset.x,t.offset.y],rot:t.rotation,flipY:t.flipY,srgb:t.colorSpace==='srgb',mip:t.generateMipmaps});return id};
 const C=c=>c?[c.r,c.g,c.b]:null;
 const G=(g,o)=>{if(gid.has(g.uuid))return gid.get(g.uuid);const A=g.attributes,e={attrs:{}};
   for(const k in A){const a=A[k];if(a.isInterleavedBufferAttribute){warn.add('interleaved:'+k);continue}let arr=a.array;if(!(arr instanceof Float32Array)){const f=new Float32Array(a.count*a.itemSize);for(let i=0;i<a.count;i++)for(let j=0;j<a.itemSize;j++)f[i*a.itemSize+j]=a.getComponent?a.getComponent(i,j):arr[i*a.itemSize+j];arr=f}
     if(a.normalized&&!(a.array instanceof Float32Array))warn.add('normalized:'+k);e.attrs[k]={o:push(arr.slice(0,a.count*a.itemSize))[0],n:a.count,s:a.itemSize}}
   if(g.index){const ix=new Uint32Array(g.index.count);for(let i=0;i<ix.length;i++)ix[i]=g.index.getX(i);e.idx={o:push(ix)[0],n:ix.length}}
   e.groups=g.groups.map(x=>[x.start,x.count,x.materialIndex]);e.dr=[g.drawRange.start,g.drawRange.count];
   const id=geos.length;gid.set(g.uuid,id);geos.push(e);return id};
 const P=m=>{const k=m.vertexShader+'\u0000'+m.fragmentShader;if(pid.has(k))return pid.get(k);const id=progs.length;pid.set(k,id);progs.push({vs:m.vertexShader,fs:m.fragmentShader,defines:m.defines||{}});return id};
 const M=m=>{if(mid.has(m.uuid))return mid.get(m.uuid);const e={type:m.type,name:m.name,color:C(m.color),opacity:m.opacity,transparent:m.transparent,blending:m.blending,side:m.side,depthWrite:m.depthWrite,depthTest:m.depthTest,alphaTest:m.alphaTest,vertexColors:m.vertexColors,fog:!!m.fog,toneMapped:m.toneMapped,colorWrite:m.colorWrite,
   premult:m.premultipliedAlpha,polyOfs:m.polygonOffset?[m.polygonOffsetFactor,m.polygonOffsetUnits]:null};
   if(m.isMeshStandardMaterial){Object.assign(e,{rough:m.roughness,metal:m.metalness,emissive:C(m.emissive),ei:m.emissiveIntensity,envI:m.envMapIntensity,map:T(m.map),emap:T(m.emissiveMap),amap:T(m.alphaMap),flat:m.flatShading,
       nmap:T(m.normalMap),ns:m.normalMap?[m.normalScale.x,m.normalScale.y]:null,rmap:T(m.roughnessMap),mmap:T(m.metalnessMap)});   // 2026-12-20 指示 00154: 凹凸の絵・粗さの絵(緑)・金属の絵(青)も書き出す(前は名前を知らせるだけで、Unity で絵が落ちていた)
     let ck='';try{ck=m.customProgramCacheKey()}catch(_){}e.ext=ck.includes('extLit');e.nosun=ck.includes('nosun');
     // v59: 見本の差し替え(onBeforeCompile)のうち、瓶・グラスのふち(frs)と液体の発光(色×係数)を写す。式は preview/script.js 710・712・1336・1338 行
     //   見本は後で nosun の差し替えで包み直す(script.js 1732 行、前の差し替えは閉じた中)ので、関数の文字ではなく、差し替えを試しの文に掛けた結果を読む
     let ob='';try{const sh={fragmentShader:'#include <emissivemap_fragment>\n#include <lights_fragment_begin>\n#include <opaque_fragment>',vertexShader:'',uniforms:{}};m.onBeforeCompile(sh,null);ob=sh.fragmentShader}catch(_){}e.frs=ob.includes('float frs=pow(');const lq=ob.match(/totalEmissiveRadiance\+=diffuseColor\.rgb\*([\d.]+);/);e.liq=lq?+lq[1]:0;
     for(const s of['aoMap','lightMap','bumpMap','displacementMap','envMap'])if(m[s])warn.add('std-'+s);
     if(m.isMeshPhysicalMaterial){e.phys={transmission:m.transmission,ior:m.ior,clearcoat:m.clearcoat,thickness:m.thickness,sheen:m.sheen,iridescence:m.iridescence}}}
   else if(m.isMeshBasicMaterial||m.isLineBasicMaterial){e.map=T(m.map);e.amap=T(m.alphaMap);if(m.envMap)warn.add('basic-env')}
   else if(m.isPointsMaterial){e.map=T(m.map);e.amap=T(m.alphaMap);e.size=m.size;e.att=m.sizeAttenuation}
   else if(m.isSpriteMaterial){e.map=T(m.map);e.rot=m.rotation;e.att=m.sizeAttenuation}
   else if(m.isShaderMaterial){e.prog=P(m);e.u={};for(const k in m.uniforms){const v=m.uniforms[k].value;if(k==='time')continue;
       if(v===null||v===undefined)e.u[k]=null;else if(typeof v==='number')e.u[k]=v;else if(v.isColor)e.u[k]=[v.r,v.g,v.b];else if(v.isVector2)e.u[k]=[v.x,v.y];else if(v.isVector3)e.u[k]=[v.x,v.y,v.z];else if(v.isVector4)e.u[k]=[v.x,v.y,v.z,v.w];else if(v.isTexture)e.u[k]={tex:T(v)};else if(v.isMatrix4||v.isMatrix3)e.u[k]={mat:[...v.elements]};else if(typeof v==='boolean')e.u[k]=v?1:0;else {warn.add('uniform:'+k);e.u[k]=null}}
     e.extensions=m.extensions;e.lights=m.lights}
   else warn.add('mat:'+m.type);
   e.fog=m.fog===false?0:1;   // 2026-12-15 [色]: 見本の fog:false(流れ星だけ、script.js 1269 行)
   const id=mats.length;mid.set(m.uuid,id);mats.push(e);return id};
 const vis=o=>{for(let p=o;p;p=p.parent)if(p.visible===false)return false;return true};
 const isExt=o=>{for(let p=o;p;p=p.parent)if(p.userData&&p.userData.ext)return true;return false};
 const mw=new THREE.Matrix4();
 scene.traverse(o=>{if(!vis(o))return;
   if(o.isLight){const p=new THREE.Vector3().setFromMatrixPosition(o.matrixWorld);const L={type:o.type,color:C(o.color),i:o.intensity,p:[p.x,p.y,p.z]};if(o.isPointLight||o.isSpotLight){L.dist=o.distance;L.decay=o.decay}
     if(o.isSpotLight){const t=new THREE.Vector3().setFromMatrixPosition(o.target.matrixWorld);L.t=[t.x,t.y,t.z];L.angle=o.angle;L.pen=o.penumbra}if(o.isDirectionalLight){const t=new THREE.Vector3().setFromMatrixPosition(o.target.matrixWorld);L.t=[t.x,t.y,t.z]}
     if(o.isHemisphereLight)L.ground=C(o.groundColor);if(o.castShadow)warn.add('shadow');lights.push(L);return}
   if(o.isReflector){const g=G(o.geometry);draws.push({k:'mirror',g,m:-1,M:[...o.matrixWorld.elements],ro:o.renderOrder,nd:__NID.get(o),col:o.material.uniforms.color?C(o.material.uniforms.color.value):null});return}
   if(!(o.isMesh||o.isPoints||o.isLine||o.isSprite))return;
   const k=o.isSprite?'sprite':o.isPoints?'points':o.isLineSegments?'lines':o.isLine?'linestrip':'mesh';if(o.isLine&&!o.isLineSegments)warn.add('linestrip');
   if(o.isSkinnedMesh)warn.add('skinned');if(o.morphTargetInfluences)warn.add('morph');
   const g=o.isSprite?-1:G(o.geometry),ms=[].concat(o.material),ext=isExt(o);
   const base={k,g,ro:o.renderOrder,ext,fc:o.frustumCulled,nd:__NID.get(o)};
   if(o.isSprite){draws.push(Object.assign({},base,{m:M(o.material),M:[...o.matrixWorld.elements],center:[o.center.x,o.center.y]}));return}
   const emit=(M4,ic,ii)=>{const xb=ic?{ic}:{};if(ii!==undefined)xb.ii=ii;if(Array.isArray(o.material)){for(const gr of o.geometry.groups)draws.push(Object.assign({},base,xb,{m:M(ms[gr.materialIndex]),M:M4,s:gr.start,c:gr.count}))}else{const dr=o.geometry.drawRange;draws.push(Object.assign({},base,xb,{m:M(o.material),M:M4,s:dr.start,c:dr.count===Infinity?-1:dr.count}))}};
   if(o.isInstancedMesh){const im=new THREE.Matrix4(),cc=new THREE.Color();for(let i=0;i<o.count;i++){o.getMatrixAt(i,im);mw.multiplyMatrices(o.matrixWorld,im);let ic=null;if(o.instanceColor){o.getColorAt(i,cc);ic=[cc.r,cc.g,cc.b]}emit([...mw.elements],ic,i)}}
   else emit([...o.matrixWorld.elements])});
 const total=new Uint8Array(off);let p=0;for(const u of bufs){total.set(u,p);p+=u.byteLength}
 return {bin:b64(total),geos,mats,texs,draws,lights,progs,warn:[...warn],fog:scene.fog?{color:C(scene.fog.color),density:scene.fog.density||0}:{color:[0,0,0],density:0}}});
fs.writeFileSync(OUT+'/geo.bin',zlib.gzipSync(Buffer.from(res.bin,'base64'),{level:9}));
for(const t of res.texs){fs.writeFileSync(`${OUT}/tex/t${t.id}.png`,Buffer.from(t.png,'base64'));delete t.png}
fs.writeFileSync(OUT+'/progs.json',JSON.stringify(res.progs,null,1));delete res.bin;
fs.writeFileSync(OUT+'/scene.json',JSON.stringify(res));
fs.writeFileSync(OUT+'/scene_raw.json.gz',zlib.gzipSync(fs.readFileSync(OUT+'/scene.json'),{level:9}));fs.writeFileSync(OUT+'/progs.json.gz',zlib.gzipSync(fs.readFileSync(OUT+'/progs.json'),{level:9}));lap('形・材質の書き出し');
// ---- 2026-12-13 動く物の記録: 見本の frame() を決まった刻みで進め、動いた物の位置・向き・大きさを記録する ----
// 長さ L=200π 秒(速さが .01 の倍数の動きは、ちょうど元に戻る)。0.2493 秒ごと(N=2520)に記録、1コマは その 1/5(見本の dt の上限 .05 秒より短く)
await pg.addScriptTag({path:path.join(__dirname,'anim_lib.js')});
// 2026-12-14: 書き出しは時刻 10 秒で止めてある(window.__T、make_site.py)。動きの記録はそこから時間を進める(__T を外すと frame() の dt が動く。U.time は 10 から進む)。
// 記録の 0 秒 = 書き出した瞬間なので、Unity の動きの 0 秒の姿勢は見本の画(時刻 10)と同じ
// 2026-12-27 指示 20261227161100260(0 から完成まで): 雛形の見本(templates/preview)は動きの入れ物 __A・frame・clock を持たない。その時は動きの記録を作らない
const an=await pg.evaluate(()=>{if(!window.__A||!__A.frame||!__A.clock)return null;const {scene,composer,camera}=__S,A=__A,NID=window.__NID;window.__T=null;const ms={};let t1=performance.now();const lp=n=>{ms[n]=((performance.now()-t1)/1000).toFixed(1)+'秒';t1=performance.now()};
 const L=200*Math.PI,N=2520,D=L/N,SUB=5;let dt=D/SUB;A.clock.getDelta=()=>dt;composer.render=()=>{};
 const run=k=>{for(let i=0;i<k;i++)A.frame()};
 const inCam=o=>{for(let p=o;p;p=p.parent)if(p===camera)return true;return false};
 const vis=o=>{for(let p=o;p;p=p.parent)if(p.visible===false)return false;return true};
 const nodes=[];scene.traverse(o=>{if(o!==scene&&!inCam(o)&&vis(o)&&NID.has(o))nodes.push(o)});const ix=new Map(nodes.map((o,i)=>[o,i]));
 scene.updateMatrixWorld(true);const W0=new Float32Array(nodes.length*16);nodes.forEach((o,i)=>W0.set(o.matrixWorld.elements,i*16));   // 書き出した瞬間の世界の行列
 const P3=new __S.THREE.Vector3(),Q3=new __S.THREE.Quaternion(),S3=new __S.THREE.Vector3();
 const trs=(o,x,at)=>{let p=o.position,q=o.quaternion,s=o.scale;if(!o.matrixAutoUpdate){o.matrix.decompose(P3,Q3,S3);p=P3;q=Q3;s=S3}x[at]=p.x;x[at+1]=p.y;x[at+2]=p.z;x[at+3]=q.x;x[at+4]=q.y;x[at+5]=q.z;x[at+6]=q.w;x[at+7]=s.x;x[at+8]=s.y;x[at+9]=s.z};
 const roots=new Map(),lab=(o,n)=>{if(o)roots.set(o,n)};   // どの動く物の中か(天球儀・クジラ…)。Unity でどれを動かすかを選ぶのに使う
 if(A.ARMI)lab(A.ARMI.g,'armi');(A.whales||[]).forEach(w=>lab(w.g,'whale'));(A.mantas||[]).forEach(m=>lab(m.m,'manta'));(A.JELLY||[]).forEach(j=>lab(j.g,'jelly'));lab(A.fishM,'fish');lab(A.ship,'ship');lab(A.station,'station');lab(A.CONST,'const');lab(A.rocksG,'rocks');(A.LIFTS||[]).forEach((l,i)=>{lab(l.cab,'lift'+i);(l.doors||[]).forEach(d=>{lab(d.l,'lift'+i);lab(d.r,'lift'+i)});(l.needles||[]).forEach(n=>lab(n,'lift'+i))});if(A.KIOSK)(A.KIOSK.star||[]).forEach(s=>lab(s,'kiosk'));(A.SIGNS||[]).forEach(s=>lab(s.rot,'sign'));if(window.__AQF){lab(window.__AQF.body,'aqf');lab(window.__AQF.tail,'aqf')}   // 2026-12-23 3F〜6F の丸い水槽の小魚(make_site.py、指示 20261223070500223)
 const grp=o=>{for(let p=o;p;p=p.parent)if(roots.has(p))return roots.get(p);return 'other'};
 // ① 30 秒動かして、変わった物(位置・向き・大きさ/並べた形の1つずつ/形の頂点)を探す
 const base=new Float32Array(nodes.length*10);nodes.forEach((o,i)=>trs(o,base,i*10));
 const ims=nodes.filter(o=>o.isInstancedMesh),imB=ims.map(o=>o.instanceMatrix.array.slice());
 const geos=new Map();for(const o of nodes)if((o.isMesh||o.isPoints||o.isLine)&&o.geometry&&o.geometry.attributes.position&&!geos.has(o.geometry)&&o.geometry.attributes.position.count<=20000)geos.set(o.geometry,{o,a:o.geometry.attributes.position.array.slice()});
 const mv=new Set(),imv=new Set(),gmv=new Set(),cur=new Float32Array(10);
 const look=()=>{nodes.forEach((o,i)=>{if(mv.has(i))return;trs(o,cur,0);for(let c=0;c<10;c++)if(Math.abs(cur[c]-base[i*10+c])>1e-6){mv.add(i);break}});
   ims.forEach((o,k)=>{if(imv.has(k))return;const a=o.instanceMatrix.array,b=imB[k];for(let j=0;j<a.length;j++)if(Math.abs(a[j]-b[j])>1e-6){imv.add(k);break}});
   for(const[g,e]of geos){if(gmv.has(g))continue;const a=g.attributes.position.array;if(a.length!==e.a.length){gmv.add(g);continue}for(let j=0;j<a.length;j++)if(Math.abs(a[j]-e.a[j])>1e-6){gmv.add(g);break}}};
 for(let s=0;s<15;s++){run(8*SUB);look()}lp('探す');
 // 2026-12-15 [2F〜7F] 指示 20261215121400075「カゴはアニメーションで動くはず」: エレベーター(カゴ・乗り場の扉・階の針)は、30 秒の間に動かなくても記録する
 //   (扉と針は、カゴがその階に来た時だけ動くため。見本 script.js 1649 行 liftStep・1677 行)
 const LR=/^lift\d$/;nodes.forEach((o,i)=>{if(roots.has(o)&&LR.test(roots.get(o)))mv.add(i)});
 // ② 記録: 動いた物の位置・向き・大きさを N+1 回。並べた形(InstancedMesh)は 2 回に1回(0.4986 秒ごと)、行列の上3行
 const C=[...mv].map(i=>nodes[i]),rec=C.map(()=>new Float32Array((N+1)*10));
 const IM=[...imv].map(k=>ims[k]),NI=N/2,irec=IM.map(o=>new Float32Array((NI+1)*o.count*12));
 const TU=window.__TEXU||[],ofs=()=>TU.map(t=>t?[t.offset.x,t.offset.y,t.rotation]:null),o0=ofs();let oM=null;
 for(let i=0;i<=N;i++){C.forEach((o,k)=>trs(o,rec[k],i*10));
   if(i%2===0){const r=i/2;IM.forEach((o,k)=>{const a=o.instanceMatrix.array,n=o.count,x=irec[k];for(let j=0;j<n;j++){const b=(r*n+j)*12;for(let c=0;c<4;c++)for(let e=0;e<3;e++)x[b+c*3+e]=a[j*16+c*4+e]}})}
   if(i===N/2)oM=ofs();if(i<N)run(SUB)}
 const oE=ofs();lp('記録');
 // ③ 周期を探し、1回分だけ残してキーを減らす
 const out={L,N,D,nodes:[],stuck:[],W:{},up:{},inst:[],morph:[],scroll:[],ms};
 const cs=new Set(C),cAnc=o=>{const r=[];for(let p=o.parent;p;p=p.parent)if(cs.has(p))r.push(NID.get(p));return r};
 const putW=o=>{if(o&&ix.has(o))out.W[NID.get(o)]=[...W0.subarray(ix.get(o)*16,ix.get(o)*16+16)].map(v=>+v.toPrecision(8))};
 const FULL=new Set(['jelly','whale','manta','fish']);
 const TN=[.002,.002,.002,.0005,.0005,.0005,.0005,.0005,.0005,.0005];
 const LIFTN={};
 C.forEach((o,k)=>{if(LR.test(grp(o))){(LIFTN[grp(o)]||(LIFTN[grp(o)]=[])).push(k);return}const x=rec[k],st=AL.maxStep(x,N+1,10,3),tol=TN.map((b,c)=>Math.max(1e-6,Math.min(b,.25*st[c])));
   const r=AL.periodLadder(x,N+1,10,tol,3,3,[1,4]);const e={nid:NID.get(o),pa:o.parent?NID.get(o.parent):-1,up:cAnc(o),grp:grp(o),type:o.type};putW(o);putW(o.parent);
   // 2026-12-15 [色] 指示 20261215113800070「魚が動いてない」: 周期の見つからない海の生き物(クラゲの漂い等。速さが乱数で周期が無い)は、記録の全部(L 秒)を1周にする。
   //   キーは to_unity.py が減らすので、8 刻み(約 2 秒)ごとの値を渡す(ゆっくりした動きなので、なめらかにつなげば十分)
   if(r.p<0&&FULL.has(e.grp)){const S8=8,n=Math.floor(N/S8)+1,y=new Float32Array(n*10);for(let i=0;i<n;i++)y.set(x.subarray(i*S8*10,i*S8*10+10),i*10);AL.quatCont(y,n,10,3);e.full=1;e.step=S8;e.p=N;e.lvl=-1;e.b64=AL.b64(y);out.nodes.push(e);return}
   if(r.p<0){out.stuck.push(e);return}
   AL.quatCont(x,r.p+1,10,3);e.p=r.p;e.lvl=r.lvl;e.ch=[];
   for(let c=0;c<10;c++){const ks=AL.reduce(x,r.p+1,10,c,TN[c]);e.ch.push({k:ks,v:ks.map(i=>AL.r6(x[i*10+c]))})}
   out.nodes.push(e)});
 // 2026-12-15 [2F〜7F] 指示 20261215121400075: エレベーターは見本の乱数で動くので周期が無い。1台ごとに、カゴ・扉・針の全部が同じ姿になる2つの時刻 s・c
 //   (いちばん離れた組)を探し、s から c までを1周にする(つなぎ目で跳ばない)。1台の物は全部同じ長さなので、Unity で同時に始まればずれない
 out.liftcut={};for(const[g,ks]of Object.entries(LIFTN)){
   const key=i=>ks.map(k=>{const x=rec[k];let q='';for(let c=0;c<10;c++)q+=Math.round(x[i*10+c]/(c<3?.01:.004))+',';return q}).join('|');
   const first=new Map();let best=[0,0];for(let i=0;i<=N;i++){const q=key(i);if(!first.has(q))first.set(q,i);else{const s0=first.get(q);if(i-s0>best[1]-best[0])best=[s0,i]}}
   out.liftcut[g]={s:best[0],c:best[1],sec:+((best[1]-best[0])*D).toFixed(1),n:ks.length};
   ks.forEach(k=>{const o=C[k],x=rec[k],[s0,c0]=best,n=c0-s0+1,y=x.slice(s0*10,(c0+1)*10);AL.quatCont(y,n,10,3);
     putW(o);putW(o.parent);out.nodes.push({nid:NID.get(o),pa:o.parent?NID.get(o.parent):-1,up:cAnc(o),grp:g,type:o.type,full:1,step:1,p:c0-s0,lvl:-1,b64:AL.b64(y)})})}
 for(const o of C)o.traverse(d=>{if((d.isMesh||d.isPoints||d.isLine||d.isSprite)&&NID.has(d)&&!(NID.get(d)in out.up)){const u=cAnc(d);if(cs.has(d))u.unshift(NID.get(d));out.up[NID.get(d)]=u}});
 IM.forEach((o,k)=>{const n=o.count,x=irec[k],per=[],parts=[];let off=0;
   for(let j=0;j<n;j++){const xj=new Float32Array((NI+1)*12);for(let r=0;r<=NI;r++)xj.set(x.subarray((r*n+j)*12,(r*n+j)*12+12),r*12);
     const st=AL.maxStep(xj,NI+1,12,-1),tol=[...st].map((v,c)=>c<9?Math.min(.3,Math.max(.01,.6*v)):Math.min(1,Math.max(.01,.6*v)));
     const r=AL.periodLadder(xj,NI+1,12,tol,-1,4,[1,2,4]);const p=r.p>0?r.p:0;per.push({p:r.p,lvl:r.lvl,o:off});parts.push(xj.subarray(0,(p+1)*12));off+=(p+1)*12}
   const all=new Float32Array(off);let q=0;for(const a of parts){all.set(a,q);q+=a.length}putW(o);
   out.inst.push({nid:NID.get(o),grp:grp(o),n,dt:2*D,per,b64:AL.b64(all)})});lp('周期');
 // ④ 形の頂点が動く物(エイのはばたき等): 1/60 秒ごとに 12 秒記録し、周期 1回分を K コマ(約 0.1 秒ごと)に引き直す
 const G=[...gmv],NM=720;if(G.length){dt=1/60;const mrec=G.map(g=>new Float32Array((NM+1)*g.attributes.position.count*3));
   for(let i=0;i<=NM;i++){G.forEach((g,k)=>mrec[k].set(g.attributes.position.array.subarray(0,g.attributes.position.count*3),i*g.attributes.position.count*3));if(i<NM)run(1)}
   G.forEach((g,k)=>{const vn=g.attributes.position.count,dim=vn*3,x=mrec[k],st=AL.maxStep(x,NM+1,dim,-1),tol=[...st].map(v=>Math.max(1e-5,Math.min(.005,.25*v)));
     const r=AL.periodLadder(x,NM+1,dim,tol,-1,3,[1,2]);const o=geos.get(g).o,e={nid:NID.get(o),grp:grp(o),vn,p:r.p,lvl:r.lvl};
     if(r.p>0){const P=r.p/60,K=Math.max(8,Math.min(256,Math.round(P/.1)));e.P=P;e.K=K;e.b64=AL.b64(AL.resample(x,r.p,dim,K))}out.morph.push(e)})}
 lp('頂点');
 // ⑤ 模様のずれ(流れる文字など): 速さ = 終わり−始め / L。途中の値が直線から外れていたら lin=0
 TU.forEach((t,i)=>{if(!t||!o0[i])return;const a=o0[i],m=oM[i],b=oE[i];if(Math.abs(b[0]-a[0])+Math.abs(b[1]-a[1])+Math.abs(b[2]-a[2])<1e-6)return;
   const sp=[(b[0]-a[0])/L,(b[1]-a[1])/L,(b[2]-a[2])/L];const lin=[0,1,2].every(c=>Math.abs(m[c]-(a[c]+sp[c]*L/2))<1e-3);out.scroll.push({tex:i,sp:sp.map(AL.r6),lin:lin?1:0})});
 // ⑥ 流れ星(script.js 1266〜1279 行): 乱数で出る板。決まった乱数で 120 秒(30 コマ/秒)動かし、出ている間の頂点4つと濃さ(opacity)を記録する
 //   (見本の乱数そのままでは毎回違うので、乱数だけ決まった並びに替える。出る場所・速さ・長さ・間隔の決め方は見本のまま)
 {const MS=window.__MET||[];if(MS.length){const r0=Math.random;let sd=20261215;Math.random=()=>{sd=sd+0x6D2B79F5|0;let t=Math.imul(sd^sd>>>15,1|sd);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
   const FPS=30,LM=120,NF=LM*FPS;dt=1/FPS;const lives=MS.map(()=>[]),cur=MS.map(()=>null);
   for(let i=0;i<=NF;i++){MS.forEach((o,k)=>{const a=o.material.opacity;if(a>0){if(!cur[k]){cur[k]={f0:i,r:[]};lives[k].push(cur[k])}cur[k].r.push([...o.geometry.attributes.position.array.subarray(0,12)].map(AL.r6).concat([AL.r6(a)]))}else cur[k]=null});if(i<NF)run(1)}
   Math.random=r0;
   // 始め・終わりの切れ目にかかる物は外す(途中から・途中までの流れ星を入れない)
   const lv=lives.map(L=>L.filter(x=>x.f0>=2&&x.f0+x.r.length<NF-1));
   out.meteor={dt:1/FPS,len:LM,nid:MS.map(o=>NID.get(o)),lives:lv};lp('流れ星')}}
 return out});
if(an){const aj=Buffer.from(JSON.stringify(an));fs.writeFileSync(OUT+'/anim.json.gz',zlib.gzipSync(aj,{level:9}));lap('動きの記録');
{const MB=b=>(b/1048576).toFixed(2)+'MB',sz=f=>fs.statSync(OUT+'/'+f).size,cnt={};for(const e of an.nodes)cnt[e.grp]=(cnt[e.grp]||0)+1;const sc={};for(const e of an.stuck)sc[e.grp]=(sc[e.grp]||0)+1;
 console.log('動く物(周期あり)',JSON.stringify(cnt),'周期なし(止めたまま)',JSON.stringify(sc));
 console.log('並べた形',an.inst.map(e=>`${e.grp}:${e.n}個(周期なし ${e.per.filter(p=>p.p<0).length})`).join(' '),'頂点が動く形',an.morph.map(e=>`${e.grp}:${e.vn}点 周期${e.P?e.P.toFixed(3)+'秒':'なし'}`).join(' '),'模様のずれ',an.scroll.length);
 console.log('記録の大きさ(gzip): anim.json.gz',MB(sz('anim.json.gz')),' scene_raw.json.gz',MB(sz('scene_raw.json.gz')),' progs.json.gz',MB(sz('progs.json.gz')));
 console.log('エレベーターの1周(s・c は記録のこま、sec は秒、n は動く物の数):',JSON.stringify(an.liftcut));console.log('かかった時間:',JSON.stringify(tm),'ページの中:',JSON.stringify(an.ms))}
}else console.log('動きの記録: なし(見本に動きの入れ物 __A が無い)');
console.log('geos',res.geos.length,'mats',res.mats.length,'texs',res.texs.length,'draws',res.draws.length,'lights',res.lights.length,'progs',res.progs.length,'warn',res.warn);
await b.close();srv.close()})();
