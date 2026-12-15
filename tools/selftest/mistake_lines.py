# docs/worklog.md の「ミス」「間違い」の行に、なぜ・記録・仕組み・やり直しの4つがそろっているかを見る
# (2026-12-14 指示 20261214070500061 ユーザー「聞いてなくてもこたえて」: ミスに気づいた時は聞かれなくても同じ報告に5行を入れる)
# 2026-12-14 07:05 より前の行は見ない(決まりの前)
import re, sys
p = (sys.argv[1] if len(sys.argv) > 1 else ".") + "/docs/worklog.md"
lines = open(p, encoding="utf-8").read().splitlines()
need = ["なぜ", "記録", "仕組み", "やり直し"]
bad = []
for i, s in enumerate(lines, 1):
    m = re.match(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2})", s)
    if not m or m[1] < "2026-12-14 07:05": continue
    if ("ミス" in s or "間違い" in s) and "ミスなし" not in s:
        miss = [w for w in need if w not in s]
        if miss: bad.append(f"{i} 行目: ミスの行に {'・'.join(miss)} が無い")
if bad: print("ミスの行: " + " / ".join(bad)); sys.exit(1)
print("ミスの行: 4つそろっている")
