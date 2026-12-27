// 見本(three.js)の今の姿で、VIEWS の全部の場所を同じ大きさで撮り直す(見本の screenshots は古い位置・古い中身の物があるため。2026-12-13)
// 使い方: python3 tools/export/make_site.py docs/handoff/SpaceHotel_handoff.zip のあと
//   node tools/export/shoot_ref.js [出力フォルダ] [幅] [高さ] [見本のzip]   既定は /tmp/sh/ref 800 450 docs/handoff/SpaceHotel_handoff.zip
// 2026-12-27 ボタン1つ(go.sh)の通しの印(指示 20261227115000256。試しだけで main に入れない候補の差)
// 画面の上の文字やボタンは隠し、絵(canvas)だけを撮る。場所はボタンと同じ手順(歩きの位置・向き)で決める
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const root='/tmp/sh/site',OUT=process.argv[2]||'/tmp/sh/ref',W=+(process.argv[3]||800),H=+(process.argv[4]||450);
fs.mkdirSync(OUT,{recursive:true});
// どの版の見本で撮ったかを残す(Unity の短い試しは Assets/SpaceHotel/Data/source_version.txt と比べ、違えば止まる)
const ZIP=process.argv[5]||'docs/handoff/SpaceHotel_handoff.zip';
fs.writeFileSync(path.join(OUT,'version.txt'),require('crypto').createHash('sha256').update(fs.readFileSync(ZIP)).digest('hex')+'\n');
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':({'.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.bin':'application/octet-stream','.gltf':'model/gltf+json','.ogg':'audio/ogg'})[path.extname(p)]||'text/html'});r.end(d)})}).listen(8124);
(async()=>{const t0=Date.now();const lap=s=>console.log(`${s}: ${((Date.now()-t0)/1000).toFixed(1)} 秒`);
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:W,height:H},deviceScaleFactor:1});pg.on('pageerror',e=>console.log('E:',e.message));
await pg.addInitScript(()=>{window.__T=10});   // 動く物の時刻を 10 秒に止める(make_site.py。見本の画と書き出しで同じ時刻にする)
await pg.goto('http://localhost:8124/#high',{waitUntil:'domcontentloaded',timeout:180000});
await pg.waitForFunction(()=>window.__S,null,{timeout:180000});lap('見本を開いた');
await pg.addStyleTag({content:'*{visibility:hidden!important} canvas{visibility:visible!important}'});
const names=await pg.evaluate(()=>[...document.querySelectorAll('button[data-n]')].map(b=>b.dataset.n));console.log('場所の数:',names.length);
for(let i=0;i<names.length;i++){
  await pg.evaluate(n=>document.querySelector(`button[data-n="${n}"]`).onclick(),names[i]);
  // 位置を変えたあと数こま描かせてから撮る(動く物はその時の位置のまま)
  await pg.evaluate(()=>new Promise(r=>{let k=0;const f=()=>++k>=4?r():requestAnimationFrame(f);requestAnimationFrame(f)}));
  const file=path.join(OUT,`${String(i+1).padStart(2,'0')}_${names[i].replace(/[\s（）()]/g,'')}.jpg`);
  // 画面を撮る方法は GitHub の機械で2回とも時間切れになった(絵の要素: 動きが止まるのを待つ/画面ごと: 次のこまを待つ)。
  // そこで見本の描く手順(composer)を1回だけ呼び、その直後に絵を jpg で取り出す(同じ流れの中なので、描いた物が消える前に読める)
  const url=await pg.evaluate(()=>{const S=window.__S;S.composer.render();return S.renderer.domElement.toDataURL('image/jpeg',.9)});
  fs.writeFileSync(file,Buffer.from(url.split(',')[1],'base64'));
  lap(file.split('/').pop());
}
await b.close();srv.close();lap('合計')})().catch(e=>{console.log('止まった:',e&&e.stack||e);process.exit(1)});
