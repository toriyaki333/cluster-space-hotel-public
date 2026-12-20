// 見本(three.js)に撮る場所(ボタン)が無い階を、見本から撮る(2026-12-13、7階までのスレッド。5F・6F には見本の画が無いため)。
// 見本の中身は変えない。make_site.py が作ったコピーに「歩きの位置と向きを決める関数」(window.__goto)を1つ足すだけで、
// その中身はボタンの onclick(script.js 1622 行)と同じ(mode='walk'・pos・feet・yaw・pitch)。
// 場所は Assets/SpaceHotel/Editor/SpaceHotelFloors.cs の 26〜29 と同じ値(17「吹き抜けのバルコニー」の置き方を FL[4]・FL[5] に移した)。
// 確かめ: 17 もこの関数で撮って check_17.jpg に置く(ボタンで撮った docs/ref/17 と同じ画になれば、置き方が合っている)。
// 使い方: python3 tools/export/make_site.py docs/handoff/SpaceHotel_handoff.zip のあと
//   node tools/export/shoot_extra.js [出力フォルダ] [見本のzip]   既定は docs/ref/extra docs/handoff/SpaceHotel_handoff.zip
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const src='/tmp/sh/site',root='/tmp/sh/site_extra',OUT=process.argv[2]||'docs/ref/extra',W=800,H=450;
const ZIP=process.argv[3]||'docs/handoff/SpaceHotel_handoff.zip';
fs.mkdirSync(root,{recursive:true});fs.mkdirSync(OUT,{recursive:true});
fs.cpSync(src,root,{recursive:true});fs.copyFileSync(path.join(src,'index.html'),path.join(root,'index.html'));
let s=fs.readFileSync(path.join(src,'script.js'),'utf8');const a='window.__S={';if(!s.includes(a))throw new Error('make_site.py の印が無い');
s=s.replace(a,"window.__goto=(p,y,pt)=>{mode='walk';pos.set(...p);feet=p[1]-1.7;yaw=y;pitch=pt};"+a);fs.writeFileSync(path.join(root,'script.js'),s);
fs.writeFileSync(path.join(OUT,'version.txt'),require('crypto').createHash('sha256').update(fs.readFileSync(ZIP)).digest('hex')+'\n');
const P=Math.PI;
const VIEWS=[['check_17','吹き抜けのバルコニー(確かめ)',[-3,27+1.7,-16.2],P-.15,.12],
 ['26','5F吹き抜けのバルコニー',[-3,34.5+1.7,-16.2],P-.15,.12],['27','5F吹き抜けの向かい側',[3,34.5+1.7,16.2],-.15,.12],
 ['28','6F吹き抜けのバルコニー',[-3,42+1.7,-16.2],P-.15,.12],['29','6F吹き抜けの向かい側',[3,42+1.7,16.2],-.15,.12]];
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':({'.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.bin':'application/octet-stream','.gltf':'model/gltf+json','.ogg':'audio/ogg'})[path.extname(p)]||'text/html'});r.end(d)})}).listen(8125);
(async()=>{const t0=Date.now();const lap=s=>console.log(`${s}: ${((Date.now()-t0)/1000).toFixed(1)} 秒`);
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:W,height:H},deviceScaleFactor:1});pg.on('pageerror',e=>console.log('E:',e.message));
await pg.addInitScript(()=>{window.__T=10});   // 2026-12-14: 動く物の時刻を 10 秒に止める(色のスレッドの shoot_ref.js・make_site.py と同じ。5F・6F の 26〜29 も書き出しと同じ時刻にする)
await pg.goto('http://localhost:8125/#high',{timeout:180000});   // 2026-12-14: 30 秒で止まった(時刻を止めた最初の回)ので shoot_ref と同じく見本を開く待ちを長くする
await pg.waitForFunction(()=>window.__S&&window.__goto,null,{timeout:180000});lap('見本を開いた');
await pg.addStyleTag({content:'*{visibility:hidden!important} canvas{visibility:visible!important}'});
for(const [no,name,p,y,pt] of VIEWS){
  await pg.evaluate(([p,y,pt])=>window.__goto(p,y,pt),[p,y,pt]);
  await pg.evaluate(()=>new Promise(r=>{let k=0;const f=()=>++k>=4?r():requestAnimationFrame(f);requestAnimationFrame(f)}));   // shoot_ref.js と同じ 4 こま
  const url=await pg.evaluate(()=>{const S=window.__S;S.composer.render();return S.renderer.domElement.toDataURL('image/jpeg',.9)});
  const file=path.join(OUT,`${no}_${name.replace(/[\s（）()]/g,'')}.jpg`);fs.writeFileSync(file,Buffer.from(url.split(',')[1],'base64'));lap(path.basename(file));
}
await b.close();srv.close();lap('合計')})().catch(e=>{console.log('止まった:',e&&e.stack||e);process.exit(1)});
