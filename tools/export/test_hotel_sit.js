// ブラウザ版の宇宙ホテルで、全部の席に座って降り、全部のボタンでワープできるかを数で確かめ、3枚撮る
// (2026-12-20 指示 20261220134100129・20261220134000128)。人がクリックした時と同じ関数(window.__SITAPI)を通す
// 使い方: node tools/export/test_hotel_sit.js サイトのフォルダ 出力フォルダ
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const root=process.argv[2],OUT=process.argv[3];fs.mkdirSync(OUT,{recursive:true});
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':p.endsWith('.js')?'text/javascript':p.endsWith('.json')?'application/json':'text/html'});r.end(d)})}).listen(8125);
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:800,height:450}});const errs=[];pg.on('pageerror',e=>errs.push(e.message));
await pg.goto('http://localhost:8125/',{waitUntil:'domcontentloaded',timeout:120000});
await pg.waitForFunction(()=>window.__SITAPI,null,{timeout:180000});
const r=await pg.evaluate(async()=>{const A=window.__SITAPI,ng=[];let sat=0,off=0,warp=0;
  for(let i=0;i<A.seats.length;i++){A.sit(i);if(window.__SIT)sat++;else ng.push('座れない '+i);A.off();const p=A.where(),q=A.seats[i];
    if(!window.__SIT&&(!q.e||Math.hypot(p[0]-q.e[0],p[2]-q.e[2])<.01))off++;else ng.push(`降りた所が違う ${q.f}F ${q.k} ${i}`)}
  for(let j=0;j<A.L.btns.length;j++){const ok=A.press(j),p=A.where(),bt=A.L.btns[j],w=A.L.warps.find(x=>x.l===bt.l&&x.t===bt.t);
    if(ok&&w&&Math.hypot(p[0]-w.p[0],p[2]-w.p[2])<.01&&Math.abs(p[1]-w.p[1])<.01)warp++;else ng.push(`ワープしない ボタン${j}`)}
  return {n:A.seats.length,sat,off,btn:A.L.btns.length,warp,ng:ng.slice(0,12)}});
const shot=async n=>{await pg.waitForTimeout(1500);await pg.screenshot({path:path.join(OUT,n)})};
const sofa=await pg.evaluate(()=>window.__SITAPI.seats.findIndex(q=>q.k==='sofa'));await pg.evaluate(i=>window.__SITAPI.sit(i),sofa);await shot('sit_1F_sofa.jpg');
await pg.evaluate(()=>window.__SITAPI.off());await shot('off_1F_sofa.jpg');
const b7=await pg.evaluate(()=>window.__SITAPI.L.btns.findIndex(x=>x.t===6));await pg.evaluate(i=>window.__SITAPI.press(i),b7);await shot('warp_7F.jpg');
const line=`ブラウザ版の座る・ワープ: 席 ${r.n}(座れた ${r.sat}・降りる所に降りた ${r.off}) / ボタン ${r.btn}(行き先に着いた ${r.warp}) / ページのエラー ${errs.length}`+(r.ng.length?'\n  だめな所: '+r.ng.join(' / '):'');
console.log(line);fs.writeFileSync(path.join(OUT,'sit_report.txt'),line+'\n');await b.close();srv.close();
process.exit(r.sat===r.n&&r.warp===r.btn?0:1)})().catch(e=>{console.log('止まった: '+e.message);process.exit(1)});
