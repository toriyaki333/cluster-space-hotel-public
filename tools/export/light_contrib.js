// 見本(three.js)で、撮る場所の近くの光を1つずつ消して撮り、画の明るさがどれだけ下がるかを出す(2026-12-14、7階までのスレッド)。
// Unity 側の同じ試し(SpaceHotelFloors の SPACEHOTEL_LIGHTTEST、近い光 10 個)と並べて、どの光の効き方が違うかを見るため。
// 見本の中身は変えない。make_site.py が作ったコピーに、shoot_extra.js と同じ window.__goto を1つ足すだけ(ボタンの onclick と同じ置き方)。
// 明るさ = 画素の (0.299R+0.587G+0.114B) の平均(0〜255、最後の画。Unity 側の L と同じ式)。4×3 マスごとにも出す。
// 使い方: python3 tools/export/make_site.py docs/handoff/SpaceHotel_handoff.zip のあと node tools/export/light_contrib.js [出力ファイル]
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const src='/tmp/sh/site',root='/tmp/sh/site_light',OUT=process.argv[2]||'docs/ref/extra/light_contrib.txt',W=800,H=450,P=Math.PI;
fs.mkdirSync(root,{recursive:true});fs.mkdirSync(path.dirname(OUT),{recursive:true});
fs.cpSync(src,root,{recursive:true});fs.copyFileSync(path.join(src,'index.html'),path.join(root,'index.html'));
let s=fs.readFileSync(path.join(src,'script.js'),'utf8');const a='window.__S={';if(!s.includes(a))throw new Error('make_site.py の印が無い');
s=s.replace(a,"window.__U=U;window.__goto=(p,y,pt)=>{mode='walk';pos.set(...p);feet=p[1]-1.7;yaw=y;pitch=pt};"+a);fs.writeFileSync(path.join(root,'script.js'),s);
// 場所は SpaceHotelFloors.cs の Views と同じ値(番号・歩きの位置・向き・見上げ)
const VIEWS=[['03',[0,13.7,-15.6],P,.16],['13',[27.6,49.5+1.7,15.9],-2.09,-.02],['14',[28.4,12+1.7,13.8],-2.03,.12]];
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':({'.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.bin':'application/octet-stream','.gltf':'model/gltf+json','.ogg':'audio/ogg'})[path.extname(p)]||'text/html'});r.end(d)})}).listen(8127);
(async()=>{const t0=Date.now();const out=[];
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:W,height:H},deviceScaleFactor:1});pg.on('pageerror',e=>console.log('E:',e.message));
await pg.addInitScript(()=>{window.__T=10}); // r29: 見本の画(shoot_ref.js)と同じく時刻を 10 秒に止める
await pg.goto('http://localhost:8127/#high',{timeout:180000});
await pg.waitForFunction(()=>window.__S&&window.__goto,null,{timeout:180000});
await pg.addStyleTag({content:'*{visibility:hidden!important} canvas{visibility:visible!important}'});
// 1枚撮って、平均と 4×3 マスの明るさを返す(composer.render は shoot_extra.js と同じ)
await pg.evaluate(()=>{window.__lum=()=>{const S=window.__S;S.composer.render();const c=document.createElement('canvas');c.width=S.renderer.domElement.width;c.height=S.renderer.domElement.height;
  const x=c.getContext('2d');x.drawImage(S.renderer.domElement,0,0);const d=x.getImageData(0,0,c.width,c.height).data;let t=0;const g=new Array(12).fill(0),bl=new Array(12).fill(0),n=new Array(12).fill(0);
  for(let y=0;y<c.height;y++)for(let i=0;i<c.width;i++){const k=(y*c.width+i)*4;const l=.299*d[k]+.587*d[k+1]+.114*d[k+2];t+=l;const j=Math.min(2,Math.floor(y*3/c.height))*4+Math.min(3,Math.floor(i*4/c.width));g[j]+=l;bl[j]+=d[k+2];n[j]++}
  return {m:t/(c.width*c.height),g:g.map((v,j)=>v/n[j]),b:bl.map((v,j)=>v/n[j])}}});
// 2026-12-14 r22 の前: 14(外の棟のバルコニー)の手前はオーロラの幕(自作シェーダー auroraIn、script.js 1032 行、U.time で模様が動く)。
//   Unity は見本より明るさが -17 暗い。撮った時刻の違いだけで明るさがどれだけ動くかを、見本の時刻を決めて撮って測る(MODE=time、光の試しはしない)。
//   時刻 = U.time.value(script.js 1675 行で 1 コマ最大 .05 秒ずつ進む)。撮る直前に値を入れる
const MODE=process.env.LC_MODE||'hide',TIMES=[0,2,5,10,20,40,80,160,320,640];
for(const [no,p,y,pt] of VIEWS){
  await pg.evaluate(([p,y,pt])=>window.__goto(p,y,pt),[p,y,pt]);
  await pg.evaluate(()=>new Promise(r=>{let k=0;const f=()=>++k>=4?r():requestAnimationFrame(f);requestAnimationFrame(f)}));
  if(MODE==='time'){const t0v=await pg.evaluate(()=>window.__U.time.value);out.push(`${no}: 着いた時の見本の時刻 ${t0v.toFixed(2)}`);
    for(const t of TIMES){const r=await pg.evaluate(t=>{window.__U.time.value=t;return window.__lum()},t);
      out.push(`  ${no}: 時刻 ${t} → 平均の明るさ ${r.m.toFixed(1)} マス ${r.g.map(v=>v.toFixed(0)).join(' ')}`)}
    console.log(out.slice(-TIMES.length-1).join('\n'));continue}
  // r22(2026-12-14): MODE=hide は 14 だけ。幕(auroraIn = 自作で fragmentShader に pleat がある物)を隠して撮る。Unity の SPACEHOTEL_HIDETEST と 4×3 マスで並べ、
  //   幕と奥の壁のどちらで Unity が暗いかを分ける。時刻は r21 の時刻の試し(0〜640 で平均 93〜110)から 4 つ
  // r22(2026-12-14): MODE=hide は 14 だけ。自作シェーダー(ShaderMaterial)を材質ごとに1つずつ隠して撮り、平均の明るさが 1 以上動く物を出す。
  //   1回目(auroraIn = pleat の物を隠す)は差 0 だった。14 のマスに当たるのは 2F の水中レストランの幕(curtSh、script.js 314 行、CylinderGeometry)と見当
  //   Unity の SPACEHOTEL_HIDETEST と 4×3 マスで並べ、幕と奥のどちらで Unity が暗いかを分ける。時刻は 0 と 320(r21 の時刻の試しで平均 107・108)
  // r29(2026-12-14): 見本を時刻 10 で撮り直したので時刻は 10 だけ。場所は LC_HIDE(既定 14,13)。13・14 は Unity が見本より 19・34 暗い。
  //   自作シェーダーに加えて、光の点(Sprite)・点の群れ(Points)・にじみ(UnrealBloomPass)も1つずつ外して、何が明るさを足しているかを出す
  // r34(2026-12-14): 場所の既定を 03(天球儀)に。Unity は輪が青く光り真ん中のマスの青が +27〜+45。映り込み(scene.environment)を外した画も撮り、
  //   Unity の SPACEHOTEL_NOENV(既定の映り込みを切る)と並べて、輪の青が映り込みから来ているかを分ける
  if(MODE==='hide'){if(!(process.env.LC_HIDE||'03').split(',').includes(no))continue;
    const rs=await pg.evaluate(()=>{const S=window.__S,G=new Map();S.scene.traverse(o=>{if(!o.visible)return;let k=null;
        if(o.isMesh&&o.material&&o.material.isShaderMaterial)k=o.material.fragmentShader||'';else if(o.isSprite)k='光の点(Sprite)';else if(o.isPoints)k='点の群れ(Points)';
        if(k==null)return;if(!G.has(k))G.set(k,[]);G.get(k).push(o)});
      const bp=S.composer&&S.composer.passes.find(p=>'strength' in p&&'threshold' in p&&'radius' in p);
      const R=[];for(const t of [10]){if(bp){bp.enabled=false;window.__U.time.value=t;R.push({t,l:'にじみなし',a:window.__lum()});bp.enabled=true}window.__U.time.value=t;const a=window.__lum();R.push({t,l:'そのまま',a});
        {const ev=S.scene.environment;S.scene.environment=null;window.__U.time.value=t;R.push({t,l:'映り込みなし(scene.environment=null)',a:window.__lum()});S.scene.environment=ev}
        for(const [k,M] of G){M.forEach(o=>o.visible=false);window.__U.time.value=t;const b=window.__lum();M.forEach(o=>o.visible=true);
          if(Math.abs(b.m-a.m)>=1)R.push({t,l:`${M[0].isSprite||M[0].isPoints?k:''}${M[0].isSprite||M[0].isPoints?'':'自作'}(${M.length} 個、${M[0].geometry.type}、順${M[0].renderOrder}、透明${M[0].material.transparent}、混ぜ方${M[0].material.blending}、中身「${k.replace(/\s+/g,' ').slice(0,90)}」)を隠す`,a:b})}}
      return R});
    for(const r of rs)out.push(`  ${no}: 時刻 ${r.t} ${r.l} → 平均 ${r.a.m.toFixed(1)} マス ${r.a.g.map(v=>v.toFixed(0)).join(' ')} / 青のマス ${r.a.b.map(v=>v.toFixed(0)).join(' ')}`);
    console.log(out.slice(-rs.length).join('\n'));continue}
  const res=await pg.evaluate(()=>{const S=window.__S,cp=S.camera.position.clone();const L=[];S.scene.traverse(o=>{if((o.isPointLight||o.isSpotLight)&&o.visible)L.push(o)});
    const wp=o=>{const v=new S.THREE.Vector3();o.getWorldPosition(v);return v};
    L.sort((a,b)=>wp(a).distanceTo(cp)-wp(b).distanceTo(cp));const base=window.__lum();const rows=[];
    for(const l of L.slice(0,10)){l.visible=false;const r=window.__lum();l.visible=true;const q=wp(l);
      rows.push({type:l.type,p:[q.x,q.y,q.z].map(v=>+v.toFixed(1)),i:l.intensity,dist:l.distance,decay:l.decay,col:'#'+l.color.getHexString(),d:+q.distanceTo(cp).toFixed(1),m:r.m,g:r.g})}
    // 2026-12-14 r17 のあと: にじみ(UnrealBloomPass)を切って、近い光 2 つ(消して一番変わる物)の効き方をもう一度測る。
    //   Unity の天球儀(03 の中のマス)は見本の 6 割の明るさで、天井の光の効き −11 が Unity −2。にじみが効き方を大きくしているかを分けるため
    const bp=S.composer.passes.find(p=>'strength' in p&&'threshold' in p&&'radius' in p);const nb=[];
    if(bp){bp.enabled=false;const b0=window.__lum();nb.push({l:'にじみなし',m:b0.m,g:b0.g});
      for(const l of L.slice(0,10)){l.visible=false;const r=window.__lum();l.visible=true;const q=wp(l);if(Math.abs(r.m-b0.m)>=1)nb.push({l:`にじみなしで ${l.type} (${[q.x,q.y,q.z].map(v=>+v.toFixed(1))}) を消す`,m:r.m,g:r.g.map((v,j)=>v-b0.g[j])})}
      bp.enabled=true}
    // 2026-12-14: 4×3 マスの真ん中に何が写っているか(一番手前の見える形の材質)。Unity 側と同じ所に同じ材質が来ているかを比べるため
    const T=S.THREE,rc=new T.Raycaster(),vis=o=>{for(let q=o;q;q=q.parent)if(!q.visible)return false;return true},hits=[];
    for(let j=0;j<12;j++){const nx=((j%4)+.5)/4*2-1,ny=1-(Math.floor(j/4)+.5)/3*2;rc.setFromCamera(new T.Vector2(nx,ny),S.camera);
      const h=rc.intersectObjects(S.scene.children,true).find(x=>x.object.isMesh&&vis(x.object));
      if(!h){hits.push('なし');continue}const m=Array.isArray(h.object.material)?h.object.material[h.face?h.face.materialIndex:0]:h.object.material;
      const c=m.color?'#'+m.color.getHexString():'-',e=m.emissive?'#'+m.emissive.getHexString()+'×'+(m.emissiveIntensity??1):'-';
      const sx=m.isShaderMaterial?` 自作(uniforms ${Object.keys(m.uniforms||{}).join('/')}・混ぜ方${m.blending}・奥行き書き${m.depthWrite}・形${h.object.geometry.type})`:'';
      hits.push(`${m.type}${sx} 色${c} 発光${e} 粗さ${m.roughness??'-'} 金属${m.metalness??'-'} 映り${m.envMapIntensity??'-'} 透明${m.transparent?m.opacity:'no'} 距離${h.distance.toFixed(1)} 点(${[h.point.x,h.point.y,h.point.z].map(v=>v.toFixed(1))})`)}
    return {cam:[cp.x,cp.y,cp.z].map(v=>+v.toFixed(1)),base,rows,hits,nb}});
  out.push(`${no}: カメラ(見本の世界) (${res.cam}) 平均の明るさ ${res.base.m.toFixed(1)} マス ${res.base.g.map(v=>v.toFixed(0)).join(' ')}`);
  for(const r of res.rows) out.push(`  ${no}: ${r.type} 見本の位置 (${r.p}) 強さ ${r.i} 範囲 ${r.dist} 弱まり ${r.decay} 色 ${r.col} 距離 ${r.d} → 消すと平均の明るさ ${res.base.m.toFixed(1)}→${r.m.toFixed(1)} マスの差 ${r.g.map((v,j)=>(v-res.base.g[j]).toFixed(0)).join(' ')}`);
  res.nb.forEach(x=>out.push(`  ${no}: ${x.l} → 平均 ${x.m.toFixed(1)} マス${x.l==='にじみなし'?'':'の差'} ${x.g.map(v=>v.toFixed(0)).join(' ')}`));
  res.hits.forEach((h,j)=>out.push(`  ${no}: マス${j}(${['上','中','下'][Math.floor(j/4)]}${j%4+1}) ${h}`));
  console.log(out.slice(-res.rows.length-13-res.nb.length).join('\n'));
}
fs.writeFileSync(OUT,out.join('\n')+'\n');console.log(`${((Date.now()-t0)/1000).toFixed(1)} 秒`);
await b.close();srv.close()})().catch(e=>{console.log('止まった:',e&&e.stack||e);process.exit(1)});
