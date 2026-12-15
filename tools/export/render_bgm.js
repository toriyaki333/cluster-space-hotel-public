// 見本の「音を出す」の音(script.js の startAudio、index.html 1773〜1786 行)を、見本のコードそのままで書き出す(2026-12-15 [色]、指示 20261215081600066)。
// 手で C# に写さない(CLAUDE.md「見本は丸ごと書き出す」)。startAudio の文字列を make_site.py のコピーから切り出し、空のページで動かす。
// 変えるのは「AudioContext を OfflineAudioContext に差し替える」「setTimeout を音の時計で動かす」の2つだけ。音の作り・音量(master .8 など)は見本のまま。
//   OfflineAudioContext は実時間を待たずに作れ、音の出口の無い GitHub の機械でも止まらない。setTimeout は suspend(t) で音の時計に合わせる。
// 出す物: <出力>/bgm_raw.f32(左右交互の 32bit 小数、OfflineAudioContext の出口=見本でスピーカーに行く音そのもの)と bgm_info.json
// 使い方: python3 tools/export/make_site.py docs/handoff/SpaceHotel_handoff.zip のあと node tools/export/render_bgm.js [出力フォルダ] [秒]
const {chromium}=require('playwright');const fs=require('fs'),path=require('path');
const OUT=process.argv[2]||'/tmp/bgm_out',SEC=+(process.argv[3]||104),SR=48000;fs.mkdirSync(OUT,{recursive:true});
const s=fs.readFileSync('/tmp/sh/site/script.js','utf8');
const i=s.indexOf('function startAudio(){'),j=s.indexOf('\nfunction ding(',i);if(i<0||j<0)throw new Error('startAudio が見つからない');
const fn=s.slice(i,j);
(async()=>{const t0=Date.now();const lap=m=>console.log(`${m}: ${((Date.now()-t0)/1000).toFixed(1)} 秒`);
const b=await chromium.launch();const pg=await b.newPage();pg.on('pageerror',e=>console.log('E:',e.message));pg.on('console',m=>console.log('page:',m.text()));
await pg.setContent('<html><body></body></html>');
const info=await pg.evaluate(async([fn,SEC,SR])=>{
  const ctx=new OfflineAudioContext(2,Math.round(SEC*SR),SR),Q=128/SR,done=new Set(),q=[];let n=0;
  const at=t=>{t=Math.ceil(t/Q)*Q;if(t>=SEC||done.has(t))return;done.add(t);ctx.suspend(t).then(()=>{const now=ctx.currentTime;const run=q.filter(x=>x.t<=now+1e-9);for(const x of run){q.splice(q.indexOf(x),1);n++;x.f()}ctx.resume()})};
  window.setTimeout=(f,ms)=>{const t=ctx.currentTime+(ms||0)/1000;q.push({t,f});at(t);return 0};
  window.AudioContext=function(){return ctx};window.webkitAudioContext=undefined;
  (0,eval)('let AC=null,master=null,rv=null;'+fn+';startAudio();');
  const buf=await ctx.startRendering();window.__buf=buf;
  let pk=0,ss=0;for(let c=0;c<2;c++){const d=buf.getChannelData(c);for(let k=0;k<d.length;k++){const v=Math.abs(d[k]);if(v>pk)pk=v;ss+=v*v}}
  return {sr:buf.sampleRate,frames:buf.length,callbacks:n,peak:pk,rms:Math.sqrt(ss/(2*buf.length))}},[fn,SEC,SR]);
lap('作った '+JSON.stringify(info));
if(info.callbacks<10||info.peak<1e-4)throw new Error('音が鳴っていない(setTimeout の数か大きさが少ない)');
const fd=fs.openSync(path.join(OUT,'bgm_raw.f32'),'w'),CH=SR*8;
for(let k=0;k<info.frames;k+=CH){const b64=await pg.evaluate(([k,CH])=>{const B=window.__buf,a=B.getChannelData(0),c=B.getChannelData(1),m=Math.min(CH,B.length-k),o=new Float32Array(m*2);for(let x=0;x<m;x++){o[2*x]=a[k+x];o[2*x+1]=c[k+x]}
  let s='';const u=new Uint8Array(o.buffer);for(let x=0;x<u.length;x+=32768)s+=String.fromCharCode.apply(null,u.subarray(x,x+32768));return btoa(s)},[k,CH]);fs.writeSync(fd,Buffer.from(b64,'base64'))}
fs.closeSync(fd);fs.writeFileSync(path.join(OUT,'bgm_info.json'),JSON.stringify({...info,sec:SEC,source:'script.js startAudio(見本 index.html 1773-1786)'},null,1));
await b.close();lap('合計')})().catch(e=>{console.log('止まった:',e&&e.stack||e);process.exit(1)});
