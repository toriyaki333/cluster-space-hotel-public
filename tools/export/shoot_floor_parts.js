// 見本(three.js)の 1F 受付(docs/ref/11)で、床の重なり(鏡 Reflector と大理石の板 marbleTop)を1つずつ消して撮る(2026-12-13、色のスレッド v32)。
// Unity の床が見本より暗い原因を、見本側の内訳(鏡だけ・大理石だけ)と比べて分けるため。見本の中身は変えない(消すのは撮る時だけ、visible を切る)。
// 使い方: python3 tools/export/make_site.py docs/handoff/SpaceHotel_handoff.zip のあと
//   node tools/export/shoot_floor_parts.js [出力フォルダ]   既定は docs/ref/floor_parts
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const root='/tmp/sh/site',OUT=process.argv[2]||'docs/ref/floor_parts',W=800,H=450;
fs.mkdirSync(OUT,{recursive:true});
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':({'.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.bin':'application/octet-stream','.gltf':'model/gltf+json','.ogg':'audio/ogg'})[path.extname(p)]||'text/html'});r.end(d)})}).listen(8126);
(async()=>{const t0=Date.now();const lap=s=>console.log(`${s}: ${((Date.now()-t0)/1000).toFixed(1)} 秒`);
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:W,height:H},deviceScaleFactor:1});pg.on('pageerror',e=>console.log('E:',e.message));
await pg.goto('http://localhost:8126/#high',{waitUntil:'domcontentloaded',timeout:180000});
await pg.waitForFunction(()=>window.__S,null,{timeout:180000});lap('見本を開いた');
await pg.addStyleTag({content:'*{visibility:hidden!important} canvas{visibility:visible!important}'});
// docs/ref/11 と同じ場所(ボタンの 11 番目)
const n=await pg.evaluate(()=>{const bs=[...document.querySelectorAll('button[data-n]')];bs[10].onclick();return bs[10].dataset.n});console.log('場所:',n);
// 鏡は Reflector(isReflector)、大理石の板は透けて 0.74 の MeshStandardMaterial(index.html 298・300行)
const found=await pg.evaluate(()=>{const S=window.__S;let m=0,t=0;S.scene.traverse(o=>{if(o.isReflector){window.__mir=o;m++}else if(o.isMesh&&o.material&&o.material.transparent&&Math.abs(o.material.opacity-.74)<1e-6&&Math.abs(o.position.y-.008)<1e-6){window.__top=o;t++}});return [m,t]});
console.log('鏡',found[0],'個・大理石の板',found[1],'個');if(found[0]!==1||found[1]!==1)throw new Error('鏡か大理石の板が1つずつ見つからない');
const shots=[['A_そのまま',true,true],['J_大理石なし(鏡だけ)',true,false],['I_鏡なし(大理石だけ)',false,true],['O_両方なし',false,false]];
for(const [name,mv,tv] of shots){
  await pg.evaluate(([mv,tv])=>{window.__mir.visible=mv;window.__top.visible=tv},[mv,tv]);
  await pg.evaluate(()=>new Promise(r=>{let k=0;const f=()=>++k>=4?r():requestAnimationFrame(f);requestAnimationFrame(f)}));   // shoot_ref.js と同じ 4 こま
  const url=await pg.evaluate(()=>{const S=window.__S;S.composer.render();return S.renderer.domElement.toDataURL('image/jpeg',.9)});
  fs.writeFileSync(path.join(OUT,`11_${name}.jpg`),Buffer.from(url.split(',')[1],'base64'));lap(name);
}
await b.close();srv.close();lap('合計')})().catch(e=>{console.log('止まった:',e&&e.stack||e);process.exit(1)});
