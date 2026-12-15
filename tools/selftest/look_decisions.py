# 見た目の設定(霧・にじみなど)を決めた記録 docs/look-decisions.md を見張る
# (2026-12-14 指示 20261214070400060: 霧を 29 か所の平均 1 つで全体なしに決めたミス。1F と 2F〜7F は向きが逆で、見本は 1F だけ霧だった script.js 1687 行)
# 行の形: - YYYY-MM-DD HH:MM [スレッド名] 設定の名前: 1F … → 選んだ方 / 2F〜7F … → 選んだ方 / 決め: …
# 失敗にする物: ファイルが無い・階ごとの「→」が2つ未満・「決め:」が無い・階で選んだ方が違うのに見本のコードの行(script.js 123 行 など)が無い
import re, sys
p = (sys.argv[1] if len(sys.argv) > 1 else ".") + "/docs/look-decisions.md"
try: lines = open(p, encoding="utf-8").read().splitlines()
except OSError: print("look-decisions: docs/look-decisions.md が無い"); sys.exit(1)
part = re.compile(r"(\d+F(?:〜\d+F)?)\s[^/]*?→\s*([^\s/]+)")
ref = re.compile(r"(script\.js|index\.html)\s*\d+")
bad, n = [], 0
for i, s in enumerate(lines, 1):
    if not s.startswith("- "): continue
    n += 1
    ps = part.findall(s)
    if len(ps) < 2: bad.append(f"{i} 行目: 階ごとの結果(1F … → 選んだ方 / 2F〜7F … → 選んだ方)が2つ無い"); continue
    if "決め:" not in s: bad.append(f"{i} 行目: 「決め:」が無い"); continue
    if len({c for _, c in ps}) > 1 and not ref.search(s):
        bad.append(f"{i} 行目: 階で向きが逆({', '.join(f + '→' + c for f, c in ps)})なのに、階ごとの設定かを示す見本のコードの行(script.js 123 行 など)が無い")
if bad: print("look-decisions: " + " / ".join(bad)); sys.exit(1)
print(f"look-decisions: {n} 行・形どおり")
