# 宇宙ホテルのブラウザ版(見本の three.js)に「椅子をクリックで座る・ボタンでワープ」を足して、GitHub Pages に載せる形を作る
# (2026-12-20 指示 20261220134100129「ブラウザでテストしたい」)。make_site.py が作った /tmp/sh/site を出力先に写し、
# 歩きの中身を window.__W に出す1行と、座っている間は座る所に目を置く1行だけを足す(形・見た目は変えない)
# 使い方: python3 tools/export/make_site.py docs/handoff/SpaceHotel_handoff.zip && python3 tools/export/make_pages_hotel.py 出力先
import json, os, shutil, sys
out = sys.argv[1]; shutil.rmtree(out, ignore_errors=True); shutil.copytree('/tmp/sh/site', out)
p = os.path.join(out, 'script.js'); s = open(p, encoding='utf-8').read()
a = "let mode='walk',yaw=Math.PI,pitch=0,feet=0;const pos=V(0,1.7,-29);const keys={};"
assert s.count(a) == 1, '見本の歩きの変数の行が見つからない'
s = s.replace(a, a + "window.__W={pos,get yaw(){return yaw},set yaw(v){yaw=v},get feet(){return feet},set feet(v){feet=v},get pitch(){return pitch},set pitch(v){pitch=v},get mode(){return mode}};")
b = "function walk(dt,prevCab){"
assert s.count(b) == 1, '見本の walk 関数が見つからない'
s = s.replace(b, b + "if(window.__SIT){const q=window.__SIT;camera.position.set(q.s[0]*HK,q.s[1]+q.eye,q.s[2]*HK);camera.rotation.set(pitch,yaw,0);return}")
# 2026-12-20 指示 20261220150600134: 「音を出す」で、cluster と同じ曲(Assets/SpaceHotel/Audio/bgm_loop.ogg、tools/audio/lobby_bgm.py が作る)をくり返し鳴らす。
#   見本の startAudio は、その場で作る音楽の代わりにこの曲を鳴らす(エレベーターの「ポーン」などのために AC・master・rv は同じ名前で作る)
c = "function startAudio(){"
assert s.count(c) == 1, '見本の startAudio が見つからない'
s = s.replace(c, c + "AC=new (window.AudioContext||window.webkitAudioContext)();master=AC.createGain();master.gain.value=.8;master.connect(AC.destination);rv=AC.createGain();rv.gain.value=.3;rv.connect(master);"
              "fetch('bgm_loop.ogg').then(r=>r.arrayBuffer()).then(b=>AC.decodeAudioData(b)).then(buf=>{const s=AC.createBufferSource();s.buffer=buf;s.loop=true;s.connect(master);s.start()});return;")
open(p, 'w', encoding='utf-8').write(s)
for f in ['Assets/SpaceHotel/Data/seats.json', 'Assets/SpaceHotel/Data/lift_buttons.json', 'Assets/SpaceHotel/Data/seats_on.json', 'templates/hotel/sit.js', 'Assets/SpaceHotel/Audio/bgm_loop.ogg']:
    shutil.copy(f, out)
h = os.path.join(out, 'index.html'); t = open(h, encoding='utf-8').read()
assert '</body>' in t
open(h, 'w', encoding='utf-8').write(t.replace('</body>', '<script src="sit.js"></script></body>', 1))
seats = json.load(open('Assets/SpaceHotel/Data/seats.json'))['seats']
print(f'ブラウザ版: {out}・席 {len(seats)}・ボタン {len(json.load(open("Assets/SpaceHotel/Data/lift_buttons.json"))["btns"])}')
