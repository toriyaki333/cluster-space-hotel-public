// ライラックの形(tools/models/lilac_proc.js)の確かめ: 立てた形は通り、90 度倒した形・逆さの形・横に寝かせた形は止まる。三角形は AI の版(3,933)以下
const L=require(process.argv[2]||'../models/lilac_proc.js');
const parts=L.lilacParts({height:.35}),tri=parts.reduce((s,p)=>s+p.pos.length/9,0);
const rot=(ps,f)=>ps.map(p=>{const q=[];for(let i=0;i<p.pos.length;i+=3)q.push(...f(p.pos[i],p.pos[i+1],p.pos[i+2]));return {...p,pos:q}});
const c=(a)=>[Math.cos(a*Math.PI/180),Math.sin(a*Math.PI/180)];
const tests=[['立てた形',parts,true],['y で 37 度回した形',rot(parts,(x,y,z)=>{const [k,s]=c(37);return [x*k-z*s,y,x*s+z*k]}),true],
 ['x で 90 度倒した形',rot(parts,(x,y,z)=>[x,-z,y]),false],['z で 90 度倒した形',rot(parts,(x,y,z)=>[-y,x,z]),false],['逆さ',rot(parts,(x,y,z)=>[x,-y,z]),false],['x で 20 度傾けた形',rot(parts,(x,y,z)=>{const [k,s]=c(20);return [x,y*k-z*s,y*s+z*k]}),false]];
let ng=0;console.log(`三角形 ${tri}・部品 ${parts.length}(${parts.map(p=>p.name+' '+p.pos.length/9).join('・')})`);
if(tri>3933){console.log('三角形が AI の版より多い');ng++}
for(const [n,ps,want] of tests){const r=L.lilacCheck(ps);console.log(`${n}: ${r.ok?'通る':'止まる'}(比 ${r.ratio}・上向き ${r.up}${r.bad.length?'・'+r.bad.join(' / '):''})`);if(r.ok!==want)ng++}
process.exit(ng?1:0);
