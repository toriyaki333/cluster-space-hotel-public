# 7v: 場所ごとの設定(箱・範囲の後処理など)の決めごと(docs/look-decisions.md)には、範囲に入る撮る場所を全部並べ、場所ごとの結果を書く。
# 2026-12-15 [色] v71: バーだけにじみを強くする箱の強さ 9 を r07・r08 の2か所だけで決めて「おすすめ」として出し、範囲に入る r06・r16・12 を見ていなかった(試すと r06 の色の差 4.42 から 27.35)。
# 行の形: …「範囲内の場所: r06 4.42 から 27.35・r07 …」(場所の名前と数字の組を 1 つ以上)。2026-12-15 からの行で「箱」か「範囲」を含む物を見る。
import re, sys
p = (sys.argv[1] if len(sys.argv) > 1 else ".") + "/docs/look-decisions.md"
bad = []
for i, s in enumerate(open(p, encoding="utf-8").read().splitlines(), 1):
    m = re.match(r"- (\d{4}-\d{2}-\d{2}) ", s)
    if not m or m.group(1) < "2026-12-15" or not re.search(r"箱|範囲", s): continue
    k = s.find("範囲内の場所:")
    if k < 0: bad.append(f"{i} 行目: 場所ごとの設定なのに「範囲内の場所:」が無い"); continue
    seg = s[k:].split("/")[0]
    if not re.search(r"(r\d{2}|\b\d{2}\b)[^・]*\d+\.\d+", seg): bad.append(f"{i} 行目: 範囲内の場所に、場所ごとの数字が無い")
print("\n".join(bad) if bad else "範囲の決めごと: 範囲内の場所と場所ごとの数字がある")
sys.exit(1 if bad else 0)
