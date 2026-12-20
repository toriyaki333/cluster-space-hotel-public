# 見本(docs/handoff の preview)を、書き出し用に少しだけ直したコピーを /tmp/sh/site に作る
# 直すのは「scene などを window.__S・__A に出す」1行と、index.html の中の script を script.js から読むことだけ(見た目は変えない)
import sys, zipfile, os
z = zipfile.ZipFile(sys.argv[1]); os.makedirs('/tmp/sh/site', exist_ok=True)
s = z.read('SpaceHotel_handoff/preview/script.js').decode()
a = "$('lt').textContent='星を灯しています…';\nrequestAnimationFrame(frame);"
assert a in s
# 2026-12-13 動く物の記録用(claude/project-thread-9y6b9p から 2026-12-14 に取り込み): frame()・時計と、動く物の入れ物も出す(名前が無くても止まらないよう1つずつ try で拾う)
G = ['frame', 'clock', 'ARMI', 'whales', 'mantas', 'JELLY', 'FISH', 'fishM', 'ship', 'station', 'CONST', 'rocksG', 'KIOSK', 'LIFTS', 'SIGNS', 'tickers', 'holos']
grab = "window.__A={};for(const[k,f]of[" + ",".join(f"['{n}',()=>{n}]" for n in G) + "])try{window.__A[k]=f()}catch(e){};"
s = s.replace(a, "$('lt').textContent='星を灯しています…';\nwindow.__S={scene,renderer,camera,composer,U,gradeP,THREE,HK,VIEWS,FL};" + grab + "\nrequestAnimationFrame(frame);")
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
# 2026-12-20 指示 20261220160000137「ボタンが小さいため狙った階に行くのが困難」: 板を縦1列の大きなパネルに作り替える。
#   ボタン 1 つ 28 cm 角(押す所の目安 25〜30 cm、コーディネーターの指示)、間 4 cm、上から 7F・3F・2F・1F(階の高い順)、数字は大きく。今いる階は金色の光で押せない(書き出さない)
#   パネル 50 cm × 136 cm、真ん中は床から 1.25 m(前の板と同じ)。押す所の大きさは lift_buttons.js が "s" で書き出し、Builder とブラウザ版が同じ大きさにする
s = s.replace(d, d + "{const LBF=[0,1,2,6],ORD=[6,2,1,0],LI=LIFTS[LPH.indexOf(phi)];LI.btns=[];for(const f of LBF){const p2=new THREE.Group();p2.add(new THREE.Mesh(new THREE.BoxGeometry(.5,1.36,.025),cupM));"
  "const ft2=new THREE.Mesh(new THREE.CircleGeometry(.25,24,0,Math.PI),cupM);ft2.position.set(0,.68,0);p2.add(ft2);const bs=[];"
  "ORD.forEach((t,j)=>{const yy=.48-j*.32,on=t===f;const bt=new THREE.Mesh(new THREE.BoxGeometry(.28,.28,.03),on?glow(1.1,.85,.45):glow(.3,.3,.75));bt.position.set(0,yy,.02);p2.add(bt);"
  "const c=cv(128,96),gg=c.getContext('2d');gg.fillStyle=on?'#3a2a00':'#ffffff';gg.font='bold 80px sans-serif';gg.textAlign='center';gg.textBaseline='middle';gg.fillText((t+1)+'F',64,50);"
  "const lb=new THREE.Mesh(new THREE.PlaneGeometry(.24,.18),new THREE.MeshBasicMaterial({map:tex(c),transparent:true,depthWrite:false}));lb.position.set(0,yy,.037);p2.add(lb);bs.push({t,y:yy,s:[.28,.28]})});"
  "face(p2,phi+.64,RG+.15,FL[f]+1.25,g);LI.btns.push({f,g:p2,bs})}}")
# 2026-12-15 [2F〜7F] 指示 20261215121400072「ソファの端、ジャギジャギする」: 窓ぎわの長いソファ(script.js 653〜670 行)は、背の溝(.34 m ごと、|sin|)を
#   8 cm ごとの輪切りで作っていて、1 つの溝に輪切りが 4.25 枚しか無く、溝の形が溝ごとにばらばらの段々になる(背の上の縁がのこぎりの歯のように見える)。
#   輪切りを 4 cm ごとにして 1 つの溝を約 8.5 枚で作る。端を細くする長さ(輪切り 3 枚 = 24 cm)と、クッション・小机・当たり判定の間隔(輪切りの番号で数える)は
#   前と同じ長さのまま(番号を 2 倍)。rnd() を呼ぶ数(クッションの数)は変わらないので、ほかの物の乱数の並びも変わらない
for o, n in [("const NS=Math.round(span*r0/.08);", "const NS=Math.round(span*r0/.04);"),
             ("const end=Math.min(1,Math.min(u,1-u)*NS/3);", "const end=Math.min(1,Math.min(u,1-u)*NS/6);"),
             ("if(i%8===4)obs(p.x,p.z,.55,PY);", "if(i%16===8)obs(p.x,p.z,.55,PY);"),
             ("if(i%14===7){const cu=", "if(i%28===14){const cu="),
             ("if(i%40===20){const t=V(p.x+nx*1.15", "if(i%80===40){const t=V(p.x+nx*1.15")]:
    assert s.count(o) == 1, o
    s = s.replace(o, n)
open('/tmp/sh/site/script.js', 'w').write(s)
h = z.read('SpaceHotel_handoff/preview/index.html').decode()
i = h.find('<script type="module">'); j = h.find('</script>', i)
open('/tmp/sh/site/index.html', 'w').write(h[:i] + '<script type="module" src="script.js"></script>' + h[j+9:])
print('ok')
