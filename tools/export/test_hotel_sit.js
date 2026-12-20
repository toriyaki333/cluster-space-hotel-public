// ブラウザ版の宇宙ホテルで、人と同じ操作(目の前に立って、画面のその点をマウスで押す)で、全部の席に座って降り、全部のボタンでワープできるかを数え、3枚撮る
// (2026-12-20 指示 20261220134100129・20261220134000128。20261220150500133「エレベーターも使えないじゃないか」: 前は座る・ワープの関数を直接呼んでいて、
//  画面の上の板がクリックをさえぎる・押す所が届かない、といった人の操作でしか起きない事を見ていなかった。今はマウスで押す)
// 使い方: node tools/export/test_hotel_sit.js サイトのフォルダ 出力フォルダ
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const root=process.argv[2],OUT=process.argv[3];fs.mkdirSync(OUT,{recursive:true});
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':p.endsWith('.js')?'text/javascript':p.endsWith('.json')?'application/json':'text/html'});r.end(d)})}).listen(8125);
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:800,height:450}});const errs=[];pg.on('pageerror',e=>errs.push(e.message));
await pg.goto('http://localhost:8125/',{waitUntil:'domcontentloaded',timeout:120000});
await pg.waitForFunction(()=>window.__SITAPI&&window.__W&&window.__W.mode==='walk',null,{timeout:180000});
const A=await pg.evaluate(()=>({seats:window.__SITAPI.seats,L:window.__SITAPI.L}));
const frames=()=>pg.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
// 前に立って画面の点を押す。押した所に何があるか(canvas か、上にかぶる板か)も残す
async function press(eye,feet,to){await pg.evaluate(([e,f,t])=>window.__SITAPI.look(e,f,t),[eye,feet,to]);await frames();
  const [x,y,z]=await pg.evaluate(t=>window.__SITAPI.screen(t),to);if(z>1||x<0||y<0||x>800||y>450)return '画面の外';
  const top=await pg.evaluate(([x,y])=>{const e=document.elementFromPoint(x,y);return e?(e.tagName==='CANVAS'?'':e.tagName+(e.id?'#'+e.id:'')+' '+(e.textContent||'').trim().slice(0,12)):'なし'},[x,y]);
  await pg.mouse.click(x,y);await frames();return top}
const ng=[];let sat=0,off=0,warp=0;
for(let i=0;i<A.seats.length;i++){const q=A.seats[i],f=q.e.length?q.e[1]:q.s[1]-.45;const eye=[q.s[0]+q.fw[0]*1.2,0,q.s[2]+q.fw[1]*1.2];
  const top=await press(eye,f,q.c);const s=await pg.evaluate(()=>window.__SITAPI.sitting());
  if(s){sat++;await pg.keyboard.press('w');await frames();const p=await pg.evaluate(()=>window.__SITAPI.where());
    if(!await pg.evaluate(()=>window.__SITAPI.sitting())&&(!q.e.length||Math.hypot(p[0]-q.e[0],p[2]-q.e[2])<.1))off++;else ng.push(`降りた所が違う ${q.f}F ${q.k} ${i}`)}
  else ng.push(`座れない ${q.f}F ${q.k} ${i}${top?'(押した所に '+top+')':''}`)}
for(let j=0;j<A.L.btns.length;j++){const bt=A.L.btns[j],w=A.L.warps.find(x=>x.l===bt.l&&x.t===bt.t);const n=bt.n;
  const eye=[bt.c[0]+n[0]*1.0,0,bt.c[2]+n[2]*1.0];const top=await press(eye,bt.c[1]-1.32,bt.c);const p=await pg.evaluate(()=>window.__SITAPI.where());
  if(w&&Math.hypot(p[0]-w.p[0],p[2]-w.p[2])<.01&&Math.abs(p[1]-w.p[1])<.01)warp++;else ng.push(`ワープしない エレベーター${bt.l} ${bt.f+1}F→${bt.t+1}F${top?'(押した所に '+top+')':''}`)}
const shot=async n=>{await pg.waitForTimeout(1500);await pg.screenshot({path:path.join(OUT,n)})};
const sofa=A.seats.findIndex(q=>q.k==='sofa');if(sofa>=0){await pg.evaluate(i=>window.__SITAPI.sit(i),sofa);await shot('sit_1F_sofa.jpg');await pg.evaluate(()=>window.__SITAPI.off());await shot('off_1F_sofa.jpg')}
const b7=A.L.btns.findIndex(x=>x.t===6);if(b7>=0){await pg.evaluate(i=>window.__SITAPI.press(i),b7);await shot('warp_7F.jpg')}
const line=`ブラウザ版の座る・ワープ(マウスで押す): 席 ${A.seats.length}(座れた ${sat}・降りる所に降りた ${off}) / ボタン ${A.L.btns.length}(行き先に着いた ${warp}) / ページのエラー ${errs.length}`+(ng.length?'\n  だめな所(先頭 12): '+ng.slice(0,12).join(' / '):'');
console.log(line);fs.writeFileSync(path.join(OUT,'sit_report.txt'),line+'\n');await b.close();srv.close();
process.exit(sat===A.seats.length&&warp===A.L.btns.length?0:1)})().catch(e=>{console.log('止まった: '+e.message);process.exit(1)});
