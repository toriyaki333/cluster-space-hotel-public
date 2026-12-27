// 見本(three.js)の script.js の一部を書き換えた「案」を、元と同じ場所から撮って並べる(見本のファイル・zip は変えない。ブラウザに渡す script.js だけを書き換える)。
// 2026-12-23 指示 20261223…00224 本人「もっと壮大な景色にしたい」「両サイドの建物？が視界を遮りすぎかも」。CLAUDE.md「見本に無い物も先に見本(three.js)側で作ってから書き出す」。
// 総点検 回10(docs/debug/inspect/2026-12-23-4c92657-r10/inspect_all.tsv#L783〜790): 7F の窓ぎわから外を見る線のうち、外の形(ホテル棟 hotelWing・屋根 canopy)でふさがる割合 0〜30%。
// 設定(tools/models/*.json の "refVariants"): variants[].replace = [[元の文, 新しい文], ...](元の文が script.js にちょうど 1 回あること)、views = ボタンの名前の一部。
// 使い方: make_site.py のあと node tools/models/ref_variant.js 設定.json 出力フォルダ
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const CFG=JSON.parse(fs.readFileSync(process.argv[2],'utf8')),OUT=process.argv[3];fs.mkdirSync(OUT,{recursive:true});
const RV=CFG.refVariants,root='/tmp/sh/site',orig=fs.readFileSync(path.join(root,'script.js'),'utf8');let cur=orig;
const types={'.js':'text/javascript','.json':'application/json','.gltf':'model/gltf+json','.glb':'model/gltf-binary','.bin':'application/octet-stream','.jpg':'image/jpeg','.png':'image/png'};
const srv=http.createServer((q,r)=>{const u=decodeURIComponent(q.url.split('?')[0]);if(u==='/script.js'){r.writeHead(200,{'Content-Type':'text/javascript'});r.end(cur);return}
  let p=path.join(root,u);if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':types[path.extname(p)]||'text/html'});r.end(d)})}).listen(8129);
const all=[{label:'00_今の見本',replace:[]},...RV.variants.map((v,i)=>({...v,label:String(i+1).padStart(2,'0')+'_'+v.label}))];
for(const v of all)for(const [a] of v.replace){const n=orig.split(a).length-1;if(n!==1)throw new Error(`${v.label}: 元の文が ${n} 回(1 回のはず): ${a.slice(0,80)}`)}
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const lines=[];
for(const v of all){cur=orig;for(const [a,c] of v.replace)cur=cur.replace(a,()=>c);
  const pg=await b.newPage({viewport:{width:800,height:450}});pg.on('pageerror',e=>console.log('E:',v.label,e.message));
  await pg.addInitScript(()=>{window.__T=10});await pg.goto('http://localhost:8129/#high',{waitUntil:'domcontentloaded',timeout:180000});
  await pg.waitForFunction(()=>window.__S,null,{timeout:180000});
  await pg.addStyleTag({content:'*{visibility:hidden!important} canvas{visibility:visible!important}'});
  const info=[];
  for(const vw of RV.views){const name=typeof vw==='string'?vw:vw.button,label=typeof vw==='string'?vw:vw.label;
    const n=await pg.evaluate(k=>[...document.querySelectorAll('button[data-n]')].map(b=>b.dataset.n).find(x=>x.includes(k)),name);if(!n)throw new Error('ボタンが無い: '+name);
    await pg.evaluate(n=>document.querySelector(`button[data-n="${n}"]`).onclick(),n);

    await pg.evaluate(()=>new Promise(r=>{let k=0;const f=()=>++k>=4?r():requestAnimationFrame(f);requestAnimationFrame(f)}));
    // 近くから撮る(views の {button,label,pos,at}、見本の座標): ボタンの場所に行ってから、撮る直前にカメラを pos に置いて at を見る
    const [u,inf]=await pg.evaluate(vw=>{const S=window.__S,RI=S.renderer.info;if(vw.pos){const T=S.THREE,cam=S.camera,w=new T.Vector3(...vw.pos);
      cam.parent?(cam.parent.updateMatrixWorld(true),cam.position.copy(cam.parent.worldToLocal(w))):cam.position.copy(w);cam.updateMatrixWorld(true);cam.lookAt(...vw.at);cam.updateMatrixWorld(true)}RI.autoReset=false;RI.reset();S.composer.render();const inf={calls:RI.render.calls,tri:RI.render.triangles};RI.autoReset=true;return [S.renderer.domElement.toDataURL('image/jpeg',.9),inf]},typeof vw==='string'?{}:vw);
    fs.writeFileSync(path.join(OUT,`${v.label}_${label.replace(/[\s（）()]/g,'')}.jpg`),Buffer.from(u.split(',')[1],'base64'));info.push(`${label} 描く回数 ${inf.calls}・三角形 ${inf.tri}`)}
  const tri=await pg.evaluate(()=>{let t=0;window.__S.scene.traverse(m=>{if(m.isMesh&&m.visible){const g=m.geometry;t+=((g.index?g.index.count:g.attributes.position.count)/3)*(m.isInstancedMesh?m.count:1)}});return Math.round(t)});
  lines.push(`${v.label}${v.note?`(${v.note})`:''}: 全体の三角形 ${tri}(見本の数)・${info.join(' / ')}`);await pg.close()}
fs.writeFileSync(path.join(OUT,'report.txt'),`見本の案の試し(${CFG.name}):\n`+lines.map(s=>'- '+s).join('\n')+'\n');console.log(lines.join('\n'));
await b.close();srv.close()})().catch(e=>{console.log('止まった:',e.message);process.exit(1)});
