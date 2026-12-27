# 見本(docs/handoff の preview)を、書き出し用に少しだけ直したコピーを /tmp/sh/site に作る
# 直すのは「scene などを window.__S・__A に出す」1行と、index.html の中の script を script.js から読むことだけ(見た目は変えない)
import sys, zipfile, os
z = zipfile.ZipFile(sys.argv[1]); os.makedirs('/tmp/sh/site', exist_ok=True)
# 2026-12-27 指示 20261227161100260(0 から完成まで): 雛形から作った見本(new_world.sh、<名前>_handoff/preview/ に world.js)は直さずにそのまま置く
TOP = z.namelist()[0].split('/')[0]
if f"{TOP}/preview/script.js" not in z.namelist():
    for n in z.namelist():
        if n.startswith(f"{TOP}/preview/") and not n.endswith('/'):
            p = os.path.join('/tmp/sh/site', n[len(f"{TOP}/preview/"):]); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(z.read(n))
    print('ok(雛形の見本をそのまま)'); sys.exit(0)
s = z.read('SpaceHotel_handoff/preview/script.js').decode()
a = "$('lt').textContent='星を灯しています…';\nrequestAnimationFrame(frame);"
assert a in s
# 2026-12-13 動く物の記録用(claude/project-thread-9y6b9p から 2026-12-14 に取り込み): frame()・時計と、動く物の入れ物も出す(名前が無くても止まらないよう1つずつ try で拾う)
G = ['frame', 'clock', 'ARMI', 'whales', 'mantas', 'JELLY', 'FISH', 'fishM', 'ship', 'station', 'CONST', 'rocksG', 'KIOSK', 'LIFTS', 'SIGNS', 'tickers', 'holos']
grab = "window.__A={};for(const[k,f]of[" + ",".join(f"['{n}',()=>{n}]" for n in G) + "])try{window.__A[k]=f()}catch(e){};"
# 2026-12-20 指示 20261220185500154: 後から読み込むモデル(2F 水槽まわりの Sofa 02、tools/export/sofa2f.js)が置き終わってから window.__S を立てる。
#   書き出し・見本の画・席の表など、__S を待つ道具はみな置いた後の見本を見る。読み込みに失敗したら __S は立たず、待つ道具が止まる(黙って抜けない)
s = s.replace(a, "$('lt').textContent='星を灯しています…';\nPromise.all(window.__ML||[]).then(()=>{window.__S={scene,renderer,camera,composer,U,gradeP,THREE,HK,VIEWS,FL};" + grab + "}).catch(e=>{console.error('X: モデルの読み込みに失敗 '+e);setTimeout(()=>{throw new Error('モデルの読み込みに失敗: '+e)})});\nrequestAnimationFrame(frame);")
# 動く物の時間を止める(2026-12-14 [色]): window.__T が決まっていれば、時刻をその値に固定し、こまの間の時間を 0 にする。
# 見本の画(shoot_ref.js)と書き出し(export.js)が同じ時刻の動く物(魚・クラゲ・泡のシェーダー等)になるように。
# 明るさ(gradeP.expo)と霧はゆっくり近づく作りなので、止めている間は行き先にすぐ合わせる。__T が無ければ今までどおり
b = "const dt=Math.min(.05,clock.getDelta());U.time.value+=dt;"
assert s.count(b) == 1
s = s.replace(b, "const dt=window.__T!=null?(clock.getDelta(),0):Math.min(.05,clock.getDelta());U.time.value=window.__T!=null?window.__T:U.time.value+dt;")
c = "Math.min(1,dt*3)"
assert s.count(c) == 2
s = s.replace(c, "(window.__T!=null?1:Math.min(1,dt*3))")
# 2026-12-15 [2F〜7F] 指示 20261215121400076「ボタンで階にワープできて欲しい」: エレベーターの乗り場(1F・2F・3F・7F、見本の STOPS 1646 行)に、
#   階のボタン板を見本の側で足す(CLAUDE.md「見本に無い物も先に見本側で作ってから書き出す」)。見本の呼びボタン(callPanel、扉の左 phi−.64)と
#   同じ材質・作りで、扉の右(phi+.64・同じ高さ)に置く。ボタンは行き先の階の数だけ(今いる階は金色の光、見本の針と同じ glow(1.1,.85,.45))。
#   cluster では、ボタンを押すと見本の callLift(1647 行)と同じ所(その乗り場の前 AR+1.6・行き先の階)へワープする(Builder の BuildLiftButtons)
d = "      LIFTS[LPH.indexOf(phi)].doors=doors;"
assert s.count(d) == 1
s = s.replace(d, d + "{const LBF=[0,1,2,6],LI=LIFTS[LPH.indexOf(phi)];LI.btns=[];for(const f of LBF){const p2=new THREE.Group();p2.add(new THREE.Mesh(new THREE.BoxGeometry(.2,.62,.025),cupM));"
  "const ft2=new THREE.Mesh(new THREE.CircleGeometry(.1,16,0,Math.PI),cupM);ft2.position.set(0,.31,0);p2.add(ft2);const bs=[];"
  "LBF.forEach((t,j)=>{const yy=.21-j*.14,on=t===f;const bt=new THREE.Mesh(new THREE.CylinderGeometry(.045,.045,.02,20),on?glow(1.1,.85,.45):glow(.3,.3,.75));bt.rotation.x=Math.PI/2;bt.position.set(-.045,yy,.02);p2.add(bt);"
  "const c=cv(64,48),gg=c.getContext('2d');gg.fillStyle=on?'#ffd98a':'#c8ccff';gg.font='bold 34px sans-serif';gg.textAlign='center';gg.textBaseline='middle';gg.fillText((t+1)+'F',32,25);"
  "const lb=new THREE.Mesh(new THREE.PlaneGeometry(.08,.06),new THREE.MeshBasicMaterial({map:tex(c),transparent:true,depthWrite:false}));lb.position.set(.05,yy,.014);p2.add(lb);bs.push({t,y:yy})});"
  "face(p2,phi+.64,RG+.15,FL[f]+1.25,g);LI.btns.push({f,g:p2,bs})}}")
# 2026-12-15 [2F〜7F] 指示 20261215121400072「ソファの端、ジャギジャギする」: 窓ぎわの長いソファ(script.js 653〜670 行)は、背の溝(.34 m ごと、|sin|)を
#   8 cm ごとの輪切りで作っていて、1 つの溝に輪切りが 4.25 枚しか無く、溝の形が溝ごとにばらばらの段々になる(背の上の縁がのこぎりの歯のように見える)。
#   輪切りを 4 cm ごとにして 1 つの溝を約 8.5 枚で作る。端を細くする長さ(輪切り 3 枚 = 24 cm)と、クッション・小机・当たり判定の間隔(輪切りの番号で数える)は
#   前と同じ長さのまま(番号を 2 倍)。rnd() を呼ぶ数(クッションの数)は変わらないので、ほかの物の乱数の並びも変わらない
for o, n in [("const NS=Math.round(span*r0/.08);", "const NS=Math.round(span*r0/.04);"),
             ("const end=Math.min(1,Math.min(u,1-u)*NS/3);", "const end=Math.min(1,Math.min(u,1-u)*NS/6);"),
             ("if(i%8===4)obs(p.x,p.z,.55,PY);", "if(i%16===8)obs(p.x,p.z,.55,PY);"),
             ("if(i%14===7){const cu=", "if(i%28===14){const cu="),
             ("if(i%40===20){const t=V(p.x+nx*1.15", "if(i%80===40){const t=V(p.x+nx*1.15"),
             # 2026-12-27 [2F〜7F] 指示 20261223075000225「ソファ横のメッシュがおかしい」: 両端の輪(断面 10 点)が開いたままで、端の中が見えていた
             #   (総点検 r8 docs/debug/inspect/2026-12-23-d52fcc3-r8/inspect_all.tsv#L462・L463「ほぼ閉じた形に縁の辺 20 本」= 両端 10 本ずつ)。
             #   断面の 10 番目の点(-.5,0、座の後ろの下)から扇で閉じる(断面はこの点から全部見える形)。向きは横の面の辺と逆回りにして表を外へ
             ("idx.push(a,c,b,b,c,d)}", "idx.push(a,c,b,b,c,d)}{const L=NS*M;for(let k=0;k<M-2;k++){idx.push(M-1,k,k+1);idx.push(L+M-1,L+k+1,L+k)}}")]:
    assert s.count(o) == 1, o
    s = s.replace(o, n)
# 2026-12-20 指示 20261220185500154(本人「2F水槽まわりの Sofa 02 を Unity 版に反映してほしい」): 水槽まわりの arcBox 4 組(座面・背・金の縁、script.js 1283 行)を、
#   Poly Haven の Sofa 02 を紫と金に染めて 33 度ずつ曲げた 8 台にする(tools/export/sofa2f.js)。当たり判定 obs(c.x,c.z,3.15,y) はそのまま
o = "for(let k=0;k<4;k++){const a0=(k*90+12)*D2R,a1=(k*90+78)*D2R;for(const m of[arcBox(2,2.85,a0,a1,.42,velvet,y),arcBox(1.8,2.02,a0,a1,.95,velvet,y),arcBox(1.78,1.82,a0,a1,.03,goldM,y+.95)]){m.position.set(c.x,0,c.z);scene.add(m)}}"
assert s.count(o) == 1, '2F 水槽まわりのソファの行が見本に無い'
s = s.replace(o, "(window.__ML=window.__ML||[]).push(import('./sofa2f.js').then(M=>M.default({THREE,scene,c:{x:c.x*HK,z:c.z*HK},y})));")
import shutil
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
shutil.copy(os.path.join(R, 'tools/export/sofa2f.js'), '/tmp/sh/site/sofa2f.js')
shutil.copytree(os.path.join(R, 'docs/models/sofa_02/original'), '/tmp/sh/site/models/sofa_02', dirs_exist_ok=True)   # 配布元のままの glTF と絵(CC0)
# 2026-12-20 指示 20261220191600155(本人「見た目を変えずにやろう」): 7F の1人掛けの椅子 64 脚(chair 10・tub 54、script.js 1349・1358 行)を ArmChair 01 そのままにする
#   (tools/export/armchair7f.js)。見本の形は隠して入れ物に残し(建物を組む時の場所の目安)、モデルを後から入れ物に足す。机は替えない
for o, n in [("g.add(s,b);g.position.set(x,y,z);g.rotation.y=Math.atan2(tx-x,tz-z);", "g.add(s,b);s.visible=b.visible=false;g.userData.seatKind='chair7';(window.__ARM7=window.__ARM7||[]).push(g);g.position.set(x,y,z);g.rotation.y=Math.atan2(tx-x,tz-z);"),
             ("g.add(seat,back,bi,cush);g.position.set(x,y,z);g.rotation.y=face;", "g.add(seat,back,bi,cush);for(const q of[seat,back,bi,cush])q.visible=false;g.userData.seatKind='tub7';(window.__ARM7=window.__ARM7||[]).push(g);g.position.set(x,y,z);g.rotation.y=face;")]:
    assert s.count(o) == 1, o
    s = s.replace(o, n)
s = s.replace("Promise.all(window.__ML||[]).then(()=>{", "(window.__ML=window.__ML||[]).push(import('./armchair7f.js').then(M=>M.default({THREE,groups:window.__ARM7||[]})));Promise.all(window.__ML).then(()=>{", 1)
shutil.copy(os.path.join(R, 'tools/export/armchair7f.js'), '/tmp/sh/site/armchair7f.js')
shutil.copy(os.path.join(R, 'tools/export/chairs7f_skip.json'), '/tmp/sh/site/chairs7f_skip.json')   # 指示 00156: 減らす 7F の椅子
shutil.copytree(os.path.join(R, 'docs/models/ArmChair_01/original'), '/tmp/sh/site/models/ArmChair_01', dirs_exist_ok=True)
# 2026-12-21 指示 20261221081600160「エレベーターのカゴは外の壁を貫通」・00162「柵が変なとこがある(繋がってない)」:
#   見本は建物を横に 1.3 倍に広げる(HK、visit)時、横幅 4.3 m より小さい物だけ大きさを保つ。そのため、
#   ①カゴは下の光の円(半径 2.4 m)で 4.3 m を越えて 1.3 倍になり、半径 1.32→1.72 m でガラスの筒(半径 1.62 m、大きさを保つ)を突き抜けた。
#     カゴは大きさを保つ印(keepSize)を付け、筒と同じ扱いにする。
#   ②吹き抜けの手すりを、エレベーターの筒までつなぐ短い手すりは、広げる前の座標で長さを決めていたので、広げた後は両端とも 0.3〜0.6 m 離れた。
#     広げた後の座標(手すりの端は ×HK、筒は中心だけ ×HK)で長さと場所を決め、大きさを保つ物として置く(場所は ÷HK で戻す)。
#   ③吹き抜けに張り出したバルコニーは、床の円盤(4.8 m)は 1.3 倍・小さい手すりは大きさのまま、と混ざり、吹き抜けの手すりと 0.72 m 離れた。
#     バルコニーの物は全部、建物と一緒に 1.3 倍にする(印 hk。円は円のまま大きくなる)。下の④も
for o, n in [
    ("cab.rotation.y=Math.PI-phi;cab.position.copy(E);scene.add(cab);", "cab.rotation.y=Math.PI-phi;cab.position.copy(E);cab.userData.keepSize=true;scene.add(cab);"),
    ("const visit=(o,parent)=>{if(moving.has(o))return;", "const visit=(o,parent)=>{if(moving.has(o)||o.userData.hk)return;"),
    ("if(o.isLight||!isFinite(e)||e<4.3){", "if(o.isLight||!isFinite(e)||e<4.3||o.userData.keepSize){"),
    ("const P=PO(D,p+sd*gapL/2,y),dv=P.clone().sub(E);dv.y=0;const Q=E.clone().add(dv.normalize().multiplyScalar(2.0));\n    const L=Math.hypot(P.x-Q.x,P.z-Q.z),m=P.clone().add(Q).multiplyScalar(.5),ry=Math.atan2(-(P.z-Q.z),P.x-Q.x);",
     "const P0=PO(D,p+sd*gapL/2,y),Pr=V(P0.x*HK,y,P0.z*HK),Er=V(E.x*HK,y,E.z*HK),dv=Pr.clone().sub(Er);dv.y=0;const Qr=Er.clone().add(dv.normalize().multiplyScalar(2.0)),Q=V(Qr.x/HK,y,Qr.z/HK);\n    const L=Math.hypot(Pr.x-Qr.x,Pr.z-Qr.z),mr=Pr.clone().add(Qr).multiplyScalar(.5),m=V(mr.x/HK,y,mr.z/HK),ry=Math.atan2(-(Pr.z-Qr.z),Pr.x-Qr.x);"),
    ("  for(const a of bays){const c=PO(D,a,0);", "  for(const a of bays){const n0=scene.children.length;const c=PO(D,a,0);"),
    # ④吹き抜けの手すりのうち短い物(2 本のエレベーターの間 約 2 m)は小さい物として大きさを保ち、両端が 0.29 m 足りなかった。手すりは長さによらず建物と一緒に広げる
    ("g.position.set(cx,y+.53,cz);scene.add(g);", "g.position.set(cx,y+.53,cz);g.userData.hk=true;scene.add(g);"),
    ("const m=new THREE.Mesh(tg,mat);m.position.set(cx,y+dy,cz);scene.add(m)}", "const m=new THREE.Mesh(tg,mat);m.position.set(cx,y+dy,cz);m.userData.hk=true;scene.add(m)}"),
    ("    railArc(c.x,c.z,rb,a+Math.PI-hb,a+Math.PI+hb,y)}", "    railArc(c.x,c.z,rb,a+Math.PI-hb,a+Math.PI+hb,y);for(const o of scene.children.slice(n0))o.userData.hk=true}"),
]:
    assert s.count(o) == 1, o
    s = s.replace(o, n)
# 2026-12-21 指示 20261221092700167(本人「モダンアートチェアーをさいよう」)・00168(「椅子の向きちがうよー」): 2F の食卓の椅子 116 脚(script.js 749〜751 行)を
#   Modern Arm Chair 01 にする(tools/export/dining2f.js、前向きは形から求めて机へ向け、外れたら止まる)。見本の椅子の形は隠して入れ物に残す。1F の食卓の椅子は替えない
# 2026-12-21 指示 20261221092700166(本人「エレベーターはあんに」): 扉のガラスに行き先の階を淡く光る細い数字と FLOOR で出す(tools/export/liftlabels.js)
o = "g.position.set(cx,y,cz);g.rotation.y=Math.atan2(cx-x,cz-z);scene.add(g)}"
assert s.count(o) == 1, o
s = s.replace(o, "g.position.set(cx,y,cz);g.rotation.y=Math.atan2(cx-x,cz-z);scene.add(g);if(y===12){for(const q of g.children)q.visible=false;g.userData.seatKind='dining';(window.__DIN2=window.__DIN2||[]).push(g)}}")
o = "Promise.all(window.__ML).then(()=>{"
assert s.count(o) == 1, o
s = s.replace(o, "window.__ML.push(import('./dining2f.js').then(M=>M.default({THREE,groups:window.__DIN2||[]})));window.__ML.push(import('./liftlabels.js').then(M=>M.default({THREE,scene,LIFTS,HK})));" + o)
shutil.copy(os.path.join(R, 'tools/export/dining2f.js'), '/tmp/sh/site/dining2f.js')
shutil.copy(os.path.join(R, 'tools/export/liftlabels.js'), '/tmp/sh/site/liftlabels.js')
shutil.copy(os.path.join(R, 'tools/export/model_front.js'), '/tmp/sh/site/model_front.js')
shutil.copy(os.path.join(R, 'tools/export/tables.js'), '/tmp/sh/site/tables.js')   # 2026-12-21 指示 20261221120300170: 机と、席が机のほうを向いているかの確かめ
shutil.copytree(os.path.join(R, 'tools/fonts'), '/tmp/sh/site/fonts', dirs_exist_ok=True)
shutil.copytree(os.path.join(R, 'docs/models/modern_arm_chair_01/original'), '/tmp/sh/site/models/modern_arm_chair_01', dirs_exist_ok=True)
# 2026-12-27 [色] 指示 20261223…00224「もっと壮大な景色にしたい」「両サイドの建物？が視界を遮りすぎかも」・20261227114500254(本人「おまかせ」→ 案 A):
#   外のホテル棟(hotelWing、script.js 497 行)と紫の網の屋根(canopy、523 行)を 14 m 下げる(半径・角度・高さは変えない)。7F の目の高さ 51 m より上に出ず、
#   窓の外の惑星と星が見える(案の画: docs/debug/models/7f_view、総点検 回10 tsv#L783〜790 の 7F の窓ぎわでふさがる 0〜30%)。三角形は今と同じ(見本の数 3713940)
for o, n in [("hotelWing(62,-150,-30,40,-12,-90,[-125,-55]);hotelWing(86,-10,62,62,-24,26,[8,44]);hotelWing(78,135,205,46,-16,null,[150,190]);",
              "hotelWing(62,-150,-30,40,-26,-90,[-125,-55]);hotelWing(86,-10,62,62,-38,26,[8,44]);hotelWing(78,135,205,46,-30,null,[150,190]);"),
             ("canopy(86,-14,66,-24,62,0);canopy(62,-156,-24,-12,40,1.5);", "canopy(86,-14,66,-38,62,0);canopy(62,-156,-24,-26,40,1.5);")]:
    assert s.count(o) == 1, o
    s = s.replace(o, n)
# 2026-12-27 [色] 指示 20261227115600257 本人「いやケーキはカウンターにあるやつをだせ」(00229「ケーキとかグラスにしてよ」の続き):
#   1F の食卓(diningTable、script.js 746〜748 行、総点検 回10 tsv#L650)の光る玉とグラス 3 つを、バーのカウンターにある夜空のケーキ(cake、1245 行)と
#   星の飲み物(drink、1239 行)に置き換える。ケーキと飲み物の作りはカウンターと同じ(関数をそのまま呼ぶ、高さだけ食卓の上 .78 m)。2F の黒い布の食卓(neon)は今のまま
#   r110 で Unity の三角形 最大 2.94M→3.09M(+5.1%)で捨てられたので、食卓の分は細かさを落とす(lite: 飲み物のグラスの回り 48→16・中身 32×6→12×1・霜の輪 8×40→4×16、ケーキの皿 40→16 など)。カウンターの分は今のまま
for o, n in [('function cake(x,z,rot){const g=new THREE.Group();const pl=new THREE.Mesh(new THREE.CylinderGeometry(.12,.1,.01,40),plateM);', 'function cake(x,z,rot,yy=top,lite=false){const g=new THREE.Group();const pl=new THREE.Mesh(new THREE.CylinderGeometry(.12,.1,.01,lite?16:40),plateM);'), ('const pr=new THREE.Mesh(new THREE.TorusGeometry(.115,.003,6,40),goldRim);', 'const pr=new THREE.Mesh(new THREE.TorusGeometry(.115,.003,lite?3:6,lite?16:40),goldRim);'), ('const sb=new THREE.Mesh(new THREE.SphereGeometry(.013,12,8),galaxyM);', 'const sb=new THREE.Mesh(new THREE.SphereGeometry(.013,lite?8:12,lite?6:8),galaxyM);'), ('g.position.set(x,top,z);g.rotation.y=rot;g.scale.setScalar(1.5);scene.add(g)}', 'g.position.set(x,yy,z);g.rotation.y=rot;g.scale.setScalar(1.5);scene.add(g)}'), ('function drink(x,z,rot){const g=new THREE.Group();g.add(new THREE.Mesh(fluteGeo,fluteM));', 'let _lf=null;const liteFlute=()=>_lf||(_lf=(()=>{const g=new THREE.LatheGeometry(flutePts,16);const p=g.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i);const r=Math.hypot(x,z),a=Math.atan2(z,x);const rr=r*(1+.13*Math.sin(a*4+y*38)*Math.min(1,y/.03));p.setXYZ(i,rr*Math.cos(a),y,rr*Math.sin(a))}g.computeVertexNormals();return g})());function drink(x,z,rot,yy=top,lite=false){const g=new THREE.Group();g.add(new THREE.Mesh(lite?liteFlute():fluteGeo,fluteM));'), ('const lq=new THREE.Mesh(new THREE.CylinderGeometry(.058,.026,.16,32,6),iceDrinkM);', 'const lq=new THREE.Mesh(new THREE.CylinderGeometry(.058,.026,.16,lite?12:32,lite?1:6),iceDrinkM);'), ('const fr=new THREE.Mesh(new THREE.TorusGeometry(.066,.009,8,40),frostM);', 'const fr=new THREE.Mesh(new THREE.TorusGeometry(.066,.009,lite?4:8,lite?16:40),frostM);'), ('new THREE.SphereGeometry(.018,8,6),mintM', 'new THREE.SphereGeometry(.018,lite?5:8,lite?4:6),mintM'), ('new THREE.CylinderGeometry(.005,.005,.3,8)', 'new THREE.CylinderGeometry(.005,.005,.3,lite?4:8)'), ('g.position.set(x,top,z);g.rotation.y=rot;scene.add(g)}', 'g.position.set(x,yy,z);g.rotation.y=rot;scene.add(g)}'), ('  for(let k=0;k<18;k++){const a=k*20*D2R,p=PO(3.35,a,0);', '  window.__barCake=cake;window.__barDrink=drink;\n  for(let k=0;k<18;k++){const a=k*20*D2R,p=PO(3.35,a,0);'), ('const c=new THREE.Mesh(new THREE.SphereGeometry(.06,12,8),new THREE.MeshBasicMaterial({color:new THREE.Color(2.4,1.6,.8)}));c.position.set(x,y+.86,z);scene.add(c);', 'if(!neon&&y===0&&window.__barCake)window.__barCake(x,z,Math.atan2(x,z),y+.78,true);else{const c=new THREE.Mesh(new THREE.SphereGeometry(.06,12,8),new THREE.MeshBasicMaterial({color:new THREE.Color(2.4,1.6,.8)}));c.position.set(x,y+.86,z);scene.add(c)}'), ('for(let k=0;k<3;k++){const a=k/3*TAU+.4;const g=new THREE.Mesh(new THREE.CylinderGeometry(.05,.03,.16', 'for(let k=0;k<3;k++){const a=k/3*TAU+.4;if(!neon&&y===0&&window.__barDrink){window.__barDrink(x+Math.cos(a)*.5,z+Math.sin(a)*.5,a,y+.78,true);continue}const g=new THREE.Mesh(new THREE.CylinderGeometry(.05,.03,.16')]:
    assert s.count(o) == 1, o
    s = s.replace(o, n)
# 2026-12-23 [2F〜7F] 指示 20261223070500223「死んだ魚？がある 3階に 他にもいるかも」: 3F〜6F の丸い水槽の小魚(AQF、script.js 1099〜1108 行、4 匹 × 64 水槽 = 256 匹)は、
#   ①水槽の真ん中 q.c を建物を広げる前の座標のまま使い(InstancedMesh なので広げる処理が動かさない)、広げた水槽(半径 23.6 m)より 5.4 m 内側(18.2 m)の宙を泳いでいた。
#   ②泳ぐ速さと振れの比(.73・1.31)が1周(200π 秒)で元に戻らず、書き出しが周期を見つけられずに 256 匹のうち 161 匹(尾は 238 匹)を止めたまま置いていた。
#   直し: 水槽の真ん中は横を HK 倍(泳ぐ幅は大きさを保つ)。速さは .04 刻み・振れの比は .75・1.25 にして 200π 秒で必ず元に戻す(rnd() を呼ぶ数は前と同じ)。
#   書き出しが小魚と分かるように window.__AQF に置く(export.js が aqf と名を付け、Unity で動かす)
for o, n in [("sp:rr(.3,.55)*(rnd()<.5?1:-1),y0:", "sp:(x=>[.32,.36,.4,.48,.56].reduce((b,v)=>Math.abs(v-x)<Math.abs(b-x)?v:b))(rr(.3,.55))*(rnd()<.5?1:-1),y0:"),
             # 2026-12-27: 速さは 200π 秒の記録(2520 コマ)の中で周期 8π/速さ がちょうどコマの整数倍になる .32・.36・.40・.48・.56 だけにする(.44・.52 は周期が見つからず 200π 秒まで伸び、キーが 11 倍になった)。
             #   体と尾の速い揺れ(script.js 1105・1106 行の sin(T*6)・sin(T*9)、周期 1.0 秒・0.7 秒)は、書き出しの記録が 0.25 秒ごとで写せない(Unity では乱れた揺れになる)ので外す。
             #   見当: 1 匹 201 キー(揺れあり 476・周期が伸びた物は ×11、r95 は 1 匹 1683 キー)。7 cm の小魚の揺れが無くなる
             ("o.rotation.set(0,ry+hd+Math.sin(T*6+f.ph)*.1,", "o.rotation.set(0,ry+hd,"),
             ("t.rotation.set(0,o.rotation.y+Math.sin(T*9+f.ph)*.4,", "t.rotation.set(0,o.rotation.y,"),
             ("ly=f.y0+Math.sin(u*.73+f.p2)*.12,lz=Math.sin(u*1.31+f.p3)*.13;", "ly=f.y0+Math.sin(u*.75+f.p2)*.12,lz=Math.sin(u*1.25+f.p3)*.13;"),
             ("vz=Math.cos(u*1.31+f.p3)*.13*1.31*f.sp,vy=Math.cos(u*.73+f.p2)*.12*.73*f.sp;", "vz=Math.cos(u*1.25+f.p3)*.13*1.25*f.sp,vy=Math.cos(u*.75+f.p2)*.12*.75*f.sp;"),
             ("o.position.set(f.q.c.x+Math.cos(ry)*lx+Math.sin(ry)*lz,f.q.c.y+ly,f.q.c.z-Math.sin(ry)*lx+Math.cos(ry)*lz);", "o.position.set(f.q.c.x*HK+Math.cos(ry)*lx+Math.sin(ry)*lz,f.q.c.y+ly,f.q.c.z*HK-Math.sin(ry)*lx+Math.cos(ry)*lz);"),
             ("body.setColorAt(i,c);tail.setColorAt(i,c)});scene.add(body,tail);", "body.setColorAt(i,c);tail.setColorAt(i,c)});scene.add(body,tail);window.__AQF={body,tail};")]:
    assert s.count(o) == 1, o
    s = s.replace(o, n)
open('/tmp/sh/site/script.js', 'w').write(s)
h = z.read('SpaceHotel_handoff/preview/index.html').decode()
i = h.find('<script type="module">'); j = h.find('</script>', i)
open('/tmp/sh/site/index.html', 'w').write(h[:i] + '<script type="module" src="script.js"></script>' + h[j+9:])
print('ok')
