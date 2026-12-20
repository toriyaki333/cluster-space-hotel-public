// 柵(手すり)のつながっていない所を洗い出す(2026-12-21 指示 20261221081600162 本人「柵が変なとこがある(繋がってない)」)。
// 見本(make_site.py の後、建物を横に 1.3 倍した後の世界)の金の手すり(太さ 5 cm の輪の一部 TorusGeometry と、10 cm 角の箱)の端を全部出し、
//   端から同じ高さのほかの手すりまでの近さが 12 cm〜3 m なら「すき間」とする(3 m より遠い端は、わざと止めた所と見なす)。
//   エレベーターの筒の外の輪(筒の中心から 1.98 m)に 15 cm 以内で着く端はつながっている物とする。
// 出力: docs/ref/extra/rails_gaps.json {"ends":端の数,"gaps":[{"f":階の床の高さ,"x","z","d":近さ,"to":[一番近い点 x,z]}]}(世界の座標。Unity では z を反転)
// 使い方: python3 tools/export/make_site.py docs/handoff/SpaceHotel_handoff.zip のあと node tools/export/rails.js [出力]
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const root='/tmp/sh/site',OUT=process.argv[2]||'docs/ref/extra/rails_gaps.json';fs.mkdirSync(path.dirname(OUT),{recursive:true});
const srv=http.createServer((q,r)=>{let p=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':({'.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.bin':'application/octet-stream','.gltf':'model/gltf+json','.ogg':'audio/ogg'})[path.extname(p)]||'text/html'});r.end(d)})}).listen(8129);
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:320,height:180}});pg.on('pageerror',e=>console.log('E:',e.message));
await pg.addInitScript(()=>{window.__T=10});await pg.goto('http://localhost:8129/#high',{waitUntil:'domcontentloaded',timeout:180000});
await pg.waitForFunction(()=>window.__S,null,{timeout:180000});await pg.evaluate(()=>{window.requestAnimationFrame=()=>0});
const res=await pg.evaluate(()=>{const {scene,THREE,HK}=__S;scene.updateMatrixWorld(true);const V=(x,y,z)=>new THREE.Vector3(x,y,z);
  const pcs=[];
  scene.traverse(m=>{if(!m.isMesh||!m.visible)return;const g=m.geometry,p=g&&g.parameters||{};
    if(g.type==='TorusGeometry'&&Math.abs(p.tube-.05)<1e-4&&p.arc<6.2){const ts=p.tubularSegments,rs=p.radialSegments,pa=g.attributes.position,line=[];
      for(let i=0;i<=ts;i++){const c=V(0,0,0);for(let j=0;j<=rs;j++)c.add(V(pa.getX(j*(ts+1)+i),pa.getY(j*(ts+1)+i),pa.getZ(j*(ts+1)+i)));c.multiplyScalar(1/(rs+1)).applyMatrix4(m.matrixWorld);line.push(c)}
      pcs.push({line,ends:[line[0],line[line.length-1]]})}
    else if(g.type==='BoxGeometry'&&Math.abs(p.height-.1)<1e-4&&Math.abs(p.depth-.1)<1e-4&&p.width>.3){const line=[];for(let k=0;k<=10;k++)line.push(V(-p.width/2+p.width*k/10,0,0).applyMatrix4(m.matrixWorld));
      pcs.push({line,ends:[line[0],line[10]]})}});
  const L=(__A.LIFTS||[]).map(l=>V(l.E.x*HK,0,l.E.z*HK));const gaps=[];let ends=0;
  pcs.forEach((a,ia)=>{for(const e of a.ends){ends++;let d=1e9,to=null;
    pcs.forEach((b,ib)=>{if(ib===ia)return;for(const q of b.line){if(Math.abs(q.y-e.y)>.15)continue;const dd=Math.hypot(q.x-e.x,q.z-e.z);if(dd<d){d=dd;to=q}}});
    const tube=L.some(c=>Math.abs(Math.hypot(e.x-c.x,e.z-c.z)-1.98)<.15);
    if(!tube&&d>.12&&d<3)gaps.push({f:+(e.y-1.06).toFixed(2),x:+e.x.toFixed(2),z:+e.z.toFixed(2),d:+d.toFixed(2),to:[+to.x.toFixed(2),+to.z.toFixed(2)]})}});
  return {pieces:pcs.length,ends,gaps}});
fs.writeFileSync(OUT,JSON.stringify(res,null,1));console.log(`手すり ${res.pieces} 本・端 ${res.ends}・すき間 ${res.gaps.length}`);for(const g of res.gaps)console.log(`  すき間: 床 ${g.f} m の (${g.x}, ${g.z}) から ${g.d} m`);
await b.close();srv.close()})().catch(e=>{console.log('止まった:',e.message);process.exit(1)});
