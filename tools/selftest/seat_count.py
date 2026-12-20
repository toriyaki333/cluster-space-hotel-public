# 座れる席の数と、ソファの席の数え方を見張る(2026-12-15 [2F〜7F] 指示 20261215121400072 のミス)。
#   ソファの輪切りを 8 cm → 4 cm にした時、seats.js がソファの席を「14 枚ごと」のまま数え、1F sofa が 22 → 43 席に増えた(seats 75f6c14)。
#   1. seats.json の席の合計と種類ごとの数が決めた数(下の EXPECT)と同じか。わざと変える時は EXPECT を直し、理由を worklog に書く
#   2. seats.js のソファの間隔が、make_site.py(見本のクッションの間隔 i%N===N/2)と同じか
# 使い方: python3 -I tools/selftest/seat_count.py リポジトリ
import json, os, re, sys, collections
root = sys.argv[1]
EXPECT = {'total': 308, '2F sofa2f': 16, '1F stool': 18, '1F sofa': 22, '1F dining': 56, '2F dining': 116, '1F tub1': 4, '7F tub7': 54, '7F chair7': 10, '7F stool': 11, '7F bench': 1}   # 2026-12-20 指示 00133: 1F バーのスツール 18 を足した(274 → 292)。指示 00154: 2F 水槽まわりの Sofa 02 8 台に 2 席ずつ(292 → 308)
bad = []
p = os.path.join(root, 'Assets/SpaceHotel/Data/seats.json')
if os.path.exists(p):
    s = json.load(open(p, encoding='utf-8'))['seats']
    c = collections.Counter(f"{q['f']}F {q['k']}" for q in s); c['total'] = len(s)
    for k, v in EXPECT.items():
        if c.get(k, 0) != v: bad.append(f'seats.json の {k} が {c.get(k, 0)} 席(決めた数 {v})。形の刻みを変えたなら seats.js の数え方も直す')
    for k in c:
        if k not in EXPECT: bad.append(f'seats.json に決めていない種類 {k}')
else:
    bad.append('seats.json が無い')
ms = open(os.path.join(root, 'tools/export/make_site.py'), encoding='utf-8').read()
sj = open(os.path.join(root, 'tools/export/seats.js'), encoding='utf-8').read()
m = re.search(r'"if\(i%(\d+)===(\d+)\)\{const cu="\)', ms)
cu = (int(m.group(1)), int(m.group(2))) if m else (14, 7)   # make_site.py が変えていなければ見本のまま(i%14===7)
n = re.search(r'for\(let i=(\d+);i<NR;i\+=(\d+)\)\{const P2=', sj)
if not n: bad.append('seats.js にソファの席の数え方(for(let i=…;i<NR;i+=…))が無い')
elif (int(n.group(2)), int(n.group(1))) != cu: bad.append(f'seats.js のソファの間隔 i={n.group(1)}・+{n.group(2)} が見本のクッション i%{cu[0]}==={cu[1]} と違う')
for b in bad: print(b)
print('席の数: ' + ('合っている' if not bad else '違う'))
sys.exit(1 if bad else 0)
