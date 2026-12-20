// 見本(three.js)の「歩ける床の高さ」を格子で書き出す(2026-12-13、7階までのスレッド。各階の当たり判定を Unity で確かめるため)。
// 見本の歩き方は script.js の heights(x,z)(1584〜1591 行、歩きの座標 = 世界の座標 ÷ HK 1.3)。見本の中身は変えず、
// make_site.py が作ったコピーに window.__heights=heights を1つ足して、その関数をそのまま呼ぶ(C# に手で写さない: CLAUDE.md)。
// 出力: docs/ref/extra/walk_heights.json = {"step":1,"pts":[{"x":歩きのx,"z":歩きのz,"h":[床の高さ…]}…]}(床の無い点は書かない)
// 使い方: python3 tools/export/make_site.py docs/handoff/SpaceHotel_handoff.zip のあと node tools/export/walk_heights.js [出力ファイル]
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const src='/tmp/sh/site',root='/tmp/sh/site_walk',OUT=process.argv[2]||'docs/ref/extra/walk_heights.json';
fs.mkdirSync(root,{recursive:true});fs.mkdirSync(path.dirname(OUT),{recursive:true});
fs.cpSync(src,root,{recursive:true});fs.copyFileSync(path.join(src,'index.html'),path.join(root,'index.html'));
let s=fs.readFileSync(path.join(src,'script.js'),'utf8');const a='window.__S={';if(!s.includes(a))throw new Error('make_site.py の印が無い');
s=s.replace(a,'window.__heights=heights;'+a);fs.writeFileSync(path.join(root,'script.js'),s);
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':({'.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.bin':'application/octet-stream','.gltf':'model/gltf+json','.ogg':'audio/ogg'})[path.extname(p)]||'text/html'});r.end(d)})}).listen(8126);
(async()=>{const t0=Date.now();
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:320,height:180}});pg.on('pageerror',e=>console.log('E:',e.message));
await pg.goto('http://localhost:8126/#high',{waitUntil:'domcontentloaded',timeout:180000});
await pg.waitForFunction(()=>window.__S&&window.__heights,null,{timeout:180000});
const pts=await pg.evaluate(()=>{const o=[];for(let x=-40;x<=40;x++)for(let z=-40;z<=40;z++){const h=window.__heights(x,z);if(h&&h.length)o.push({x,z,h:h.map(v=>Math.round(v*1000)/1000)})}return o});
fs.writeFileSync(OUT,JSON.stringify({step:1,pts}));
console.log(`点 ${pts.length}・高さ ${pts.reduce((a,p)=>a+p.h.length,0)}・${((Date.now()-t0)/1000).toFixed(1)} 秒`);
await b.close();srv.close()})().catch(e=>{console.log('止まった:',e&&e.stack||e);process.exit(1)});
