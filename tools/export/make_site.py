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
open('/tmp/sh/site/script.js', 'w').write(s)
h = z.read('SpaceHotel_handoff/preview/index.html').decode()
i = h.find('<script type="module">'); j = h.find('</script>', i)
open('/tmp/sh/site/index.html', 'w').write(h[:i] + '<script type="module" src="script.js"></script>' + h[j+9:])
print('ok')
