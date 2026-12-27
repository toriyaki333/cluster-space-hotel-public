// 花瓶のライラックを手続きで組む(2026-12-27 指示 20261227163700260 本人「まだ直す」「ガビガビのモデル」「90度傾いててへん」)。
// AI の形(TripoSR を 3,933 三角形まで減らした物)はやめ、房を 4 枚花びらの小花の集まり + 中の芯(すき間から向こうが見えないように)+ 茎 + 葉 + 花瓶で組む。
// 色は部品ごとに 1 色(頂点の色は使わない。書き出しと Builder が材質の色で扱えるように)。花は薄紫(色相 270〜280 度)の 3 段、光を受けない版で置く。
// 同じファイルを、試し(tools/models/table_set.js)と見本への組み込み(tools/export/make_site.py)の両方が読む。THREE が無くても形の数(座標の並び)を作れ、
// lilacCheck で向き(花瓶が下・花が上・花瓶の軸が上を向く)と縦横の比を確かめる。外れたら置かずに止める(試しは撮らずに止まり、見本は書き出しで止まる)。
(function(G){
const HSL=(h,s,l)=>{h/=360;const q=l<.5?l*(1+s):l+s-l*s,p=2*l-q,f=t=>{t=(t%1+1)%1;return t<1/6?p+(q-p)*6*t:t<.5?q:t<2/3?p+(q-p)*(2/3-t)*6:p};return [f(h+1/3),f(h),f(h-1/3)]};
// 色: 花は画で色相 275 度付近になるように置く(1 回目 273〜280 度で画 267 度、2 回目 280〜285 度で画 281 度でピンク寄り→3 回目 272〜277 度)。花と芯の明るさの差を小さくして房の縁のざらつきを減らす(本人「色がピンク色？で浮いてる」→薄紫)。葉は暗く色の弱い緑、花瓶は深い青に金の縁(店の色: 深い青・金・紫)
const COLORS={core:HSL(262,.36,.42),stem:HSL(120,.18,.22),leaf:HSL(125,.22,.20),vase:HSL(228,.45,.30),rim:HSL(42,.55,.48)};
// 花の色は 6 段: 房の根元(f=0)は濃く、先(f=1)は淡い。色相は hue(既定 262 度、2026-12-27 本人「もっと青寄りの紫にしようか」で 275→262)から先へ +4 度。
// 一つ一つの花は段を ±1 ずらして揺らす(本人「色が均一すぎる」)。部品ごとに 1 色なのは前と同じ(書き出しは材質の色で扱う)
const SHADES=6,shade=(j,hue)=>{const f=j/(SHADES-1);return HSL(hue-4+12*f,.50-.20*f,.36+.40*f)};/* 4 回目は差が小さく(明るさ .46〜.72・色相 +4 度)まだ均一に見えたので、明るさ .36〜.76・色相 -4〜+8 度・彩度 .50〜.30 に広げた */
function rng(seed){return ()=>{seed|=0;seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296}}
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],mul=(a,s)=>[a[0]*s,a[1]*s,a[2]*s],
  dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>mul(a,1/Math.hypot(...a));
const perp=n=>{const t=Math.abs(n[1])<.9?[0,1,0]:[1,0,0];const u=norm(cross(n,t));return [u,cross(n,u)]};
function part(name,color){return {name,color,pos:[]}}
const tri=(P,a,b,c)=>P.pos.push(...a,...b,...c);
// 回転体(花瓶): prof は [半径, 高さ] の並び、seg は周の分け数
function lathe(P,prof,seg){for(let i=0;i<prof.length-1;i++)for(let k=0;k<seg;k++){const a0=k/seg*Math.PI*2,a1=(k+1)/seg*Math.PI*2;
  const v=(j,a)=>[prof[j][0]*Math.cos(a),prof[j][1],prof[j][0]*Math.sin(a)];const p00=v(i,a0),p01=v(i,a1),p10=v(i+1,a0),p11=v(i+1,a1);
  if(prof[i][0]>1e-6)tri(P,p00,p10,p01);if(prof[i+1][0]>1e-6)tri(P,p01,p10,p11)}}
// 細い四角柱(茎)
function rod(P,a,b,r){const d=norm(sub(b,a)),[u,w]=perp(d);const c=[0,1,2,3].map(k=>add(mul(u,Math.cos(k*Math.PI/2)*r),mul(w,Math.sin(k*Math.PI/2)*r)));
  for(let k=0;k<4;k++){const q=c[k],s=c[(k+1)%4];tri(P,add(a,q),add(b,q),add(a,s));tri(P,add(a,s),add(b,q),add(b,s))}}
// 円すい(房の中の芯): 底の中心 base、軸 ax、長さ L、底の半径 R
function cone(P,base,ax,L,R,seg){const [u,w]=perp(ax),tip=add(base,mul(ax,L));for(let k=0;k<seg;k++){const a0=k/seg*Math.PI*2,a1=(k+1)/seg*Math.PI*2;
  const p0=add(base,add(mul(u,Math.cos(a0)*R),mul(w,Math.sin(a0)*R))),p1=add(base,add(mul(u,Math.cos(a1)*R),mul(w,Math.sin(a1)*R)));tri(P,p0,tip,p1);tri(P,p0,p1,base)}}
// 4 枚花びらの小花: 中心 c、外向き n、大きさ s、ひねり ph。花びらはひし形 2 三角形、先を外へ少し反らす(平らな板に見えないように)
function flower(P,c,n,s,ph){const [u,w]=perp(n);for(let k=0;k<4;k++){const a=ph+k*Math.PI/2,d=add(mul(u,Math.cos(a)),mul(w,Math.sin(a))),e=cross(n,d);
  const tip=add(add(c,mul(d,s)),mul(n,s*.18)),mid=add(add(c,mul(d,s*.5)),mul(n,s*.08)),p1=add(mid,mul(e,s*.32)),p2=add(mid,mul(e,-s*.32));tri(P,c,p1,tip);tri(P,c,tip,p2)}}
// 葉: 付け根 a から dir の向きへ長さ L・幅 W のハート形、真ん中で少し折る
function leaf(P,a,dir,L,W){const d=norm(dir),side=norm(cross([0,1,0],d).some(x=>Math.abs(x)>1e-6)?cross([0,1,0],d):[1,0,0]),up=norm(cross(d,side));
  const pt=(x,y,z)=>add(a,add(add(mul(side,x*W),mul(d,y*L)),mul(up,z*W)));const R=[[.55,.18],[.6,.45],[.38,.72]],mid=[pt(0,.35,-.1),pt(0,.7,-.08)],tipP=pt(0,1,0);
  for(const sg of [1,-1]){const o=R.map(([x,y])=>pt(sg*x,y,.12));const f=sg>0?(x,y,z)=>tri(P,x,y,z):(x,y,z)=>tri(P,x,z,y);
    f(a,o[0],mid[0]);f(mid[0],o[0],o[1]);f(mid[0],o[1],mid[1]);f(mid[1],o[1],o[2]);f(mid[1],o[2],tipP)}}
// 形を作る。height は花瓶の底から房の先までの高さ(m)。原点は花瓶の底の真ん中、+y が上
function lilacParts(o={}){const H=o.height||.35,sc=H/.35,rnd=rng(o.seed||7);
  const P={vase:part('花瓶',COLORS.vase),rim:part('花瓶の縁',COLORS.rim),stem:part('茎',COLORS.stem),leaf:part('葉',COLORS.leaf),core:part('房の芯',COLORS.core),
};const hue=o.hue==null?262:o.hue,FL=[...Array(SHADES)].map((_,j)=>{const q=part(`花(${j+1})`,shade(j,hue));P['f'+j]=q;return q});
  lathe(P.vase,[[0,0],[.032,0],[.042,.03],[.044,.06],[.036,.10],[.024,.125],[.028,.14]],12);
  lathe(P.rim,[[.0285,.134],[.0292,.137],[.0292,.142],[.0285,.145]],12);
  const mouth=[0,.135,0];
  // 房は 5 つ: 真ん中 1(ほぼまっすぐ上)と周り 4(25 度ほど外へ)。房の付け根は口から 9 cm、長さ 12〜13 cm、底の半径 3.8 cm
  const pans=[{tilt:4,az:0,L:.13,n:96}].concat([0,1,2,3].map(k=>({tilt:24+rnd()*6,az:k*90+45+rnd()*20-10,L:.115+rnd()*.01,n:80})));
  for(const p of pans){const t=p.tilt*Math.PI/180,az=p.az*Math.PI/180,ax=norm([Math.sin(t)*Math.cos(az),Math.cos(t),Math.sin(t)*Math.sin(az)]);
    const base=add(mouth,mul(ax,.085)),Rb=.038;rod(P.stem,mouth,add(base,mul(ax,.02)),.0025);cone(P.core,base,ax,p.L*.98,Rb*.82,8);
    const [u,w]=perp(ax);
    for(let i=0;i<p.n;i++){const tt=(i+.5)/p.n,R=Rb*Math.pow(1-tt,.6)*(.90+rnd()*.05),th=i*2.39996+rnd()*.3;
      const rad=add(mul(u,Math.cos(th)),mul(w,Math.sin(th))),c=add(add(base,mul(ax,tt*p.L)),mul(rad,R)),n=norm(add(rad,mul(ax,.45)));
      const s=.007*(1-.2*tt)*(.92+rnd()*.16),dst=FL[Math.max(0,Math.min(SHADES-1,Math.round(tt*(SHADES-1)+(rnd()*2-1)*1.8)))];flower(dst,c,n,s,rnd()*Math.PI)}}
  for(let k=0;k<4;k++){const az=(k*90+rnd()*20)*Math.PI/180;leaf(P.leaf,[Math.cos(az)*.02,.138,Math.sin(az)*.02],[Math.cos(az),-.6,Math.sin(az)],.055,.032)}
  const parts=Object.values(P).filter(p=>p.pos.length);for(const p of parts)for(let i=0;i<p.pos.length;i++)p.pos[i]*=sc;return parts}
// 向きと縦横の比の確かめ。parts の pos は置いた後の世界の座標でもよい(試し・見本は置いた後の座標を渡す)。
// ① 全体の高さ ÷ 横の広い方 が 1.2〜2.6(倒れると 1 未満になる) ② 花瓶の底が全体の一番下(差 1 cm 以内) ③ 花(房の芯)の一番下が花瓶の真ん中の高さより上
// ④ 花瓶の口が上: 花瓶の上 1 割の点の、花瓶の軸からの距離の平均が、花瓶の一番太い所より細い ⑤ 花瓶の軸(底の真ん中→口の真ん中)が真上から 10 度以内
function box(pos){const b=[1e9,1e9,1e9,-1e9,-1e9,-1e9];for(let i=0;i<pos.length;i+=3)for(let k=0;k<3;k++){b[k]=Math.min(b[k],pos[i+k]);b[k+3]=Math.max(b[k+3],pos[i+k])}return b}
function lilacCheck(parts){const all=box(parts.flatMap(p=>p.pos)),v=parts.find(p=>p.name==='花瓶'),fl=parts.filter(p=>p.name==='房の芯'||p.name.startsWith('花('));
  const bad=[],H=all[4]-all[1],Wd=Math.max(all[3]-all[0],all[5]-all[2]),ratio=H/Wd;
  if(!(ratio>=1.2&&ratio<=2.6))bad.push(`縦横の比 ${ratio.toFixed(2)}(1.2〜2.6 の外、倒れている見当)`);
  if(!v||!fl.length)return {ok:false,ratio,up:0,bad:bad.concat('花瓶か花が無い')};
  const vb=box(v.pos),fb=box(fl.flatMap(p=>p.pos));
  if(vb[1]-all[1]>.01*(H/.35))bad.push(`花瓶の底が一番下でない(${(vb[1]-all[1]).toFixed(3)} m 上)`);
  if(!(fb[1]>(vb[1]+vb[4])/2))bad.push('花が花瓶の真ん中より下にある');
  // 花瓶の軸: 底の中心 → 口の真ん中(底の中心から一番遠い点たちの真ん中)
  const pts=[];for(let i=0;i<v.pos.length;i+=3)pts.push([v.pos[i],v.pos[i+1],v.pos[i+2]]);
  const ext=(sel)=>{const q=pts.filter(sel);return mul(q.reduce((s,x)=>add(s,x),[0,0,0]),1/q.length)};
  // 底の中心: 回転体の底は 1 点に 12 三角形が集まる(花瓶の中で一番多く出てくる点)。世界の y を使わないので、倒れても逆さでも求まる
  const cnt=new Map();for(const x of pts){const k=x.map(t=>Math.round(t*1e5)).join(',');cnt.set(k,(cnt.get(k)||0)+1)}
  const bk=[...cnt.entries()].sort((p,q)=>q[1]-p[1])[0][0],bottomC=bk.split(',').map(t=>+t/1e5);
  let md=0;for(const x of pts)md=Math.max(md,Math.hypot(...sub(x,bottomC)));const topC=ext(x=>Math.hypot(...sub(x,bottomC))>md*.97);
  const axis=norm(sub(topC,bottomC)),up=axis[1];
  if(!(up>=Math.cos(10*Math.PI/180)))bad.push(`花瓶の軸が真上から ${(Math.acos(Math.max(-1,Math.min(1,up)))*180/Math.PI).toFixed(0)} 度傾いている`);
  const hgt=x=>dot(sub(x,bottomC),axis),rad=x=>Math.hypot(...sub(sub(x,bottomC),mul(axis,hgt(x)))),hv=Math.max(...pts.map(hgt));
  const topR=pts.filter(x=>hgt(x)>hv*.9).map(rad),maxR=Math.max(...pts.map(rad));
  if(!(topR.reduce((s,x)=>s+x,0)/topR.length<maxR*.85))bad.push('花瓶の口が上でない(上の方が一番太い所と同じくらい太い)');
  return {ok:bad.length===0,ratio:+ratio.toFixed(2),up:+up.toFixed(3),bad}}
// THREE の形にする。unlit は光を受けない(MeshBasicMaterial)明るさの掛け目(0〜1)。無ければ光を受ける
function lilacMesh(T,o={}){const g=new T.Group();g.name='花瓶のライラック';const parts=lilacParts(o);let tri=0;
  for(const p of parts){const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(p.pos,3));geo.computeVertexNormals();tri+=p.pos.length/9;
    const k=o.unlit==null?1:o.unlit,c=new T.Color(p.color[0]*k,p.color[1]*k,p.color[2]*k);
    const mat=o.unlit==null?new T.MeshStandardMaterial({color:c,roughness:.8,side:T.DoubleSide}):new T.MeshBasicMaterial({color:c,side:T.DoubleSide});
    const m=new T.Mesh(geo,mat);m.name=p.name;g.add(m)}
  g.userData.tri=tri;return g}
// 置いた後の世界の座標で確かめる
function lilacCheckMesh(T,g){g.updateMatrixWorld(true);const parts=[];g.traverse(m=>{if(!m.isMesh)return;const a=m.geometry.attributes.position,v=new T.Vector3(),pos=[];
  for(let i=0;i<a.count;i++){v.fromBufferAttribute(a,i).applyMatrix4(m.matrixWorld);pos.push(v.x,v.y,v.z)}parts.push({name:m.name,pos})});return lilacCheck(parts)}
const api={lilacParts,lilacCheck,lilacMesh,lilacCheckMesh,COLORS,shade};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else Object.assign(G,{__lilac:api});
})(typeof window!=='undefined'?window:globalThis);
