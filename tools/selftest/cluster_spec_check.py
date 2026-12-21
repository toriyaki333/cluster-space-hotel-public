# docs/knowhow.md の「## 7. cluster の仕様」の行は、全部 https の出どころ(公式の資料・ガイド)を付ける。
# 2026-12-21 指示 20261221141300177 の前の訂正(00165): cluster の仕様を、公式ガイド(creator.cluster.mu)を読まずに
#   「限定公開の道は無い」と答えた。仕様はここに出どころ付きで書き、答える前にここと公式を見る。
import sys, pathlib, re
t = (pathlib.Path(sys.argv[1]) / "docs/knowhow.md").read_text(encoding="utf-8")
m = re.search(r"^## 7\. cluster の仕様.*?(?=^## |\Z)", t, re.S | re.M)
if not m: print("cluster の仕様の節が無い"); sys.exit(1)
bad = [l for l in m.group(0).splitlines() if l.startswith("- ") and "https://" not in l]
print("cluster の仕様: " + ("出どころの無い行 " + str(len(bad)) + ": " + " / ".join(b[:40] for b in bad) if bad else "全部出どころ付き"))
sys.exit(1 if bad else 0)
