// 7F の椅子の向きを上から撮って数で確かめる(2026-12-21 指示 20261221111600169 本人「7階の椅子も大丈夫？むき」)。見本の中身は変えない。
// make_site.py が作ったコピー(7F の椅子は armchair7f.js が ArmChair 01 に入れ替え済み)を開き、残っている椅子ごとに
//   ① モデルの前向き(model_front.js、背もたれの側の反対)を世界の向きに直し、
//   ② いちばん近い机のほう(tables.js)と比べる(2026-12-21 指示 20261221120300170「机に背を向けておくなんておかしいやろ」。近くに机が無い椅子は見本の回し方)。
//   30 度より外れた椅子があれば止める(exit 1)。
// 画: 7F の床より 2.4 m 上の物を隠し、真上から正投影で撮る。椅子ごとに前向きの矢印(chair は黄・tub は水色)を足す。
// 予約表から main に入った時は world-queue.yml が呼ぶ(取り込みの push では paths の決まりで走らないため)
// 使い方: python3 tools/export/make_site.py docs/handoff/SpaceHotel_handoff.zip のあと node tools/export/shoot_top7f.js [出力フォルダ]
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const root='/tmp/sh/site',OUT=process.argv[2]||'/tmp/top7f',W=1200,H=1200;fs.mkdirSync(OUT,{recursive:true});
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':p.endsWith('.js')?'text/javascript':p.endsWith('.html')?'text/html':p.endsWith('.json')||p.endsWith('.gltf')?'application/json':'application/octet-stream'});r.end(d)})}).listen(8126);
(async()=>{
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:W,height:H},deviceScaleFactor:1});pg.on('pageerror',e=>console.log('E:',e.message));pg.on('console',m=>{const t=m.text();if(/^X:|失敗|Error|ずれ/.test(t))console.log('C:',t.slice(0,300))});   // 2026-12-21: 3 分待って止まった時に理由が見えなかった(モデルの読み込みの失敗は console に出る)
await pg.addInitScript(()=>{window.__T=10});   // 動く物の時刻を 10 秒に止める(shoot_ref.js と同じ)
await pg.goto('http://localhost:8126/#high',{waitUntil:'domcontentloaded',timeout:180000});
await pg.waitForFunction(()=>window.__S,null,{timeout:300000});
await pg.addStyleTag({content:'*{visibility:hidden!important} canvas{visibility:visible!important}'});
const r=await pg.evaluate(async()=>{
  const S=window.__S,T=S.THREE,{frontOf}=await import('./model_front.js'),{tablesOf,tableCheck}=await import('./tables.js'),TB=tablesOf(T,S.scene);
  const G=(window.__ARM7||[]).filter(g=>g.parent);if(!G.length)throw new Error('7F の椅子の入れ物が無い');
  const rows=[],Y=Math.max(...G.map(g=>g.getWorldPosition(new T.Vector3()).y));   // 7F は低い輪と高い輪がある。高い方から 2.4 m 上を隠す
  S.scene.updateMatrixWorld(true);
  for(const g of G){
    const p=g.getWorldPosition(new T.Vector3()),q=g.getWorldQuaternion(new T.Quaternion());
    // 2026-12-21 指示 20261221120300170: 比べる相手を「見本の回し方」から「いちばん近い机のほう」に(tables.js)。近くに机が無ければ見本の回し方
    const f=frontOf(T,g),got=f?new T.Vector3(f.x,0,f.z).applyQuaternion(q):null;if(got){got.y=0;got.normalize()}
    const t=got?tableCheck(TB,{x:p.x,y:p.y+.45,z:p.z},got):null,want=t?new T.Vector3(t.table.x-p.x,0,t.table.z-p.z).normalize():new T.Vector3(0,0,1).applyQuaternion(q).setY(0).normalize();
    const deg=got?Math.round(Math.acos(Math.max(-1,Math.min(1,got.dot(want))))*180/Math.PI):999;
    rows.push({kind:g.userData.seatKind,x:+p.x.toFixed(2),z:+p.z.toFixed(2),deg,table:!!t});
    const ar=new T.ArrowHelper(got||want,new T.Vector3(p.x,p.y+1.3,p.z),1.1,g.userData.seatKind==='chair7'?0xffd400:0x40e0ff,.45,.35);S.scene.add(ar);
  }
  // 7F の床より 2.4 m 上の物(天井・ドーム)を隠す
  const box=new T.Box3();S.scene.traverse(o=>{if(o.isMesh||o.isPoints||o.isLine||o.isSprite){if(o.type==='ArrowHelper'||o.parent&&o.parent.type==='ArrowHelper')return;box.setFromObject(o);if(box.min.y>Y+2.4)o.visible=false}});
  const xs=rows.map(a=>a.x),zs=rows.map(a=>a.z),cx=(Math.min(...xs)+Math.max(...xs))/2,cz=(Math.min(...zs)+Math.max(...zs))/2,h=Math.max(Math.max(...xs)-Math.min(...xs),Math.max(...zs)-Math.min(...zs))/2+4;
  const cam=new T.OrthographicCamera(-h,h,h,-h,.1,400);cam.position.set(cx,Y+200,cz);cam.up.set(0,0,-1);cam.lookAt(cx,Y,cz);cam.updateProjectionMatrix();
  if(S.scene.fog)S.scene.fog=null;S.renderer.render(S.scene,cam);
  return {rows,url:S.renderer.domElement.toDataURL('image/jpeg',.9),Y};
});
fs.writeFileSync(path.join(OUT,'7f_top.jpg'),Buffer.from(r.url.split(',')[1],'base64'));
const bad=r.rows.filter(a=>a.deg>30),by=k=>r.rows.filter(a=>a.kind===k);
const txt=[`7F の椅子の向き(床の高さ ${r.Y.toFixed(2)} m、いちばん近い机のほうと比べたずれ、30 度より外れたら止める)`,
 ...['chair7','tub7'].map(k=>`${k==='chair7'?'背がまっすぐな椅子':'丸い背の椅子'}: ${by(k).length} 脚(近くに机がある ${by(k).filter(a=>a.table).length} 脚)・ずれ 最大 ${Math.max(0,...by(k).map(a=>a.deg))} 度`),
 `外れた椅子: ${bad.length} 脚`,...r.rows.map(a=>`${a.kind} (${a.x}, ${a.z}) ${a.deg} 度`)].join('\n')+'\n';
fs.writeFileSync(path.join(OUT,'7f_top.txt'),txt);console.log(txt.split('\n').slice(0,4).join('\n'));
await b.close();srv.close();if(bad.length)process.exit(1)})().catch(e=>{console.log('止まった:',e&&e.stack||e);process.exit(1)});
