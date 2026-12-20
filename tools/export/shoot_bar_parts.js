// 見本(three.js)のバー(docs/ref/07 お酒の棚・08 ケーキと飲み物)を、そのまま・にじみなし・光なしで撮る(2026-12-14、色のスレッド。指示 20261214062700056 の r07・r08)。
// Unity の SpaceHotelDiag の C_にじみなし・D_光なしと同じ内訳を見本でも撮り、r07・r08 の差がどこから来るかを分けるため。見本の中身は変えない(撮る時だけ切る)。
// 使い方: python3 tools/export/make_site.py docs/handoff/SpaceHotel_handoff.zip のあと
//   node tools/export/shoot_bar_parts.js [出力フォルダ]   既定は /tmp/bar_parts(workflow はうまくいった時だけ docs/ref/bar_parts に写す)
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const src='/tmp/sh/site',root='/tmp/sh/site_bar',OUT=process.argv[2]||'/tmp/bar_parts',W=800,H=450;
fs.mkdirSync(OUT,{recursive:true});fs.mkdirSync(root,{recursive:true});
// v64: 5F・6F(26〜29)は見本にボタンが無いので、shoot_extra.js と同じ「歩きの位置と向きを決める関数」(window.__goto、中身はボタンの onclick と同じ)をコピーに1つ足す
fs.cpSync(src,root,{recursive:true});fs.copyFileSync(path.join(src,'index.html'),path.join(root,'index.html'));
{let s=fs.readFileSync(path.join(src,'script.js'),'utf8');const a='window.__S={';if(!s.includes(a))throw new Error('make_site.py の印が無い');
 fs.writeFileSync(path.join(root,'script.js'),s.replace(a,"window.__goto=(p,y,pt)=>{mode='walk';pos.set(...p);feet=p[1]-1.7;yaw=y;pitch=pt};"+a));}
const P=Math.PI,GOTO={'26':[[-3,34.5+1.7,-16.2],P-.15,.12],'27':[[3,34.5+1.7,16.2],-.15,.12],'28':[[-3,42+1.7,-16.2],P-.15,.12],'29':[[3,42+1.7,16.2],-.15,.12]};   // shoot_extra.js 18・19 行と同じ値
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':({'.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.bin':'application/octet-stream','.gltf':'model/gltf+json','.ogg':'audio/ogg'})[path.extname(p)]||'text/html'});r.end(d)})}).listen(8126);
(async()=>{const t0=Date.now();const lap=s=>console.log(`${s}: ${((Date.now()-t0)/1000).toFixed(1)} 秒`);
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:W,height:H},deviceScaleFactor:1});pg.on('pageerror',e=>console.log('E:',e.message));
await pg.addInitScript(()=>{window.__T=10});   // v64: 動く物の時刻を 10 秒に止める(shoot_ref.js 15 行と同じ。v62・v63 は止めておらず、霧と明るさの近づきも 4 こまでは終わらない)
await pg.goto('http://localhost:8126/#high',{timeout:180000});
await pg.waitForFunction(()=>window.__S&&window.__goto,null,{timeout:180000});lap('見本を開いた');
await pg.addStyleTag({content:'*{visibility:hidden!important} canvas{visibility:visible!important}'});
// にじみは UnrealBloomPass(script.js 1574 行、strength .6・radius .85・threshold .78)。光は PointLight・SpotLight・DirectionalLight(Unity の D と同じ)
const info=await pg.evaluate(()=>{const S=window.__S;const bl=S.composer.passes.filter(p=>p.strength!==undefined&&p.radius!==undefined&&p.threshold!==undefined);window.__bloom=bl;
  const ls=[];S.scene.traverse(o=>{if(o.isPointLight||o.isSpotLight||o.isDirectionalLight)ls.push(o)});window.__lights=ls;return [bl.length,ls.length]});
console.log('にじみ',info[0],'個・光',info[1],'個');if(info[0]!==1||info[1]<1)throw new Error('にじみが1つでない・光が無い');
// v63: 撮る場所(見本の番号)と撮る物は環境変数で変えられる。既定は v62 と同じ(07・08 を A・C・D)
const ALL={A:['A_そのまま',true,true],C:['C_にじみなし',false,true],D:['D_光なし',true,false]};
const shots=[...(process.env.SHOTS||'ACD')].map(k=>ALL[k]);
const views=(process.env.VIEWS||'07,08').split(',').map(n=>[+n-1,n]);   // 見本の番号 n はボタンの n 番目(docs/ref の 07 = ボタン 7 番目)
const FR=+(process.env.FRAMES||4);
for(const [idx,num] of views){
  const n=GOTO[num]?await pg.evaluate(g=>{window.__goto(...g);return 'goto'},GOTO[num]):await pg.evaluate(i=>{const bs=[...document.querySelectorAll('button[data-n]')];bs[i].onclick();return bs[i].dataset.n},idx);console.log('場所:',num,n);
  for(const [name,bv,lv] of shots){
    await pg.evaluate(([bv,lv])=>{for(const p of window.__bloom)p.enabled=bv;for(const l of window.__lights)l.visible=lv},[bv,lv]);
    await pg.evaluate(FR=>new Promise(r=>{let k=0;const f=()=>++k>=FR?r():requestAnimationFrame(f);requestAnimationFrame(f)}),FR);   // shoot_ref.js と同じ 4 こま(v62 は 30 こまで 1040 秒かかった)
    const url=await pg.evaluate(()=>{const S=window.__S;S.composer.render();return S.renderer.domElement.toDataURL('image/jpeg',.9)});
    fs.writeFileSync(path.join(OUT,`${num}_${name}.jpg`),Buffer.from(url.split(',')[1],'base64'));lap(num+' '+name);
  }
}
await b.close();srv.close();lap('合計')})().catch(e=>{console.log('止まった:',e&&e.stack||e);process.exit(1)});
