# 2026-12-13: 進み具合を「建物は済・半分」と記憶で答えた(見本は7階、色を合わせたのは1Fの1か所)。
# docs/progress.md の階の行の数が見本(index.html の FL)の階の数と同じか、「全体: NN%」が表から計算した割合と同じかを見る。
import sys, re, zipfile, math
repo = sys.argv[1]
zipp = sys.argv[2] if len(sys.argv) > 2 else repo + "/docs/handoff/SpaceHotel_handoff.zip"
z = zipfile.ZipFile(zipp)
html = z.read([n for n in z.namelist() if n.endswith("preview/index.html")][0]).decode("utf-8")
m = re.search(r"FL=\[([^\]]*)\]", html)
fl = [x for x in m.group(1).split(",") if x.strip()]
md = open(repo + "/docs/progress.md", encoding="utf-8").read()
rows = [l for l in md.splitlines() if re.match(r"^\|\s*\d+F\s*\|", l)]
ng = []
if len(rows) != len(fl):
    ng.append(f"階の数が合わない: 見本 {len(fl)} 階 / 表 {len(rows)} 行")
score, cells = 0.0, 0
for r in rows:
    c = [x.strip() for x in r.strip().strip("|").split("|")][3:]
    if len(c) != 5:
        ng.append(f"マスが5つでない行: {r[:20]}"); continue
    for x in c:
        cells += 1
        if x.startswith("済"): score += 1
        elif x.startswith("途中"): score += .5
        elif x.startswith("未"): pass
        else: ng.append(f"済・途中・未で始まらないマス: {x[:15]}")
pct = round(100 * score / cells) if cells else 0
s = re.search(r"全体:\s*(\d+)%", md)
if not s: ng.append("「全体: NN%」の行が無い")
elif int(s.group(1)) != pct: ng.append(f"全体の割合が表と合わない: 書いた {s.group(1)}% / 表から {pct}%")
print(f"見本 {len(fl)} 階・表 {len(rows)} 行・表から {pct}%({score:g} ÷ {cells})")
for x in ng: print("NG " + x)
sys.exit(1 if ng else 0)
