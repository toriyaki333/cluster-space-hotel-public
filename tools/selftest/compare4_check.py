# 見本との比べは 4項目(形・色・明るさ・物)がそろって初めて「比べた」(2026-12-13 ユーザー「比べるのは何 ひかりかただけ？」「うっかりやん」)。
# 1. SpaceHotelFloors.cs が「4項目の表」と、4つの列(形・色・明るさ・物)を書く
# 2. docs/debug/floors の報告(4項目の前の r1・r2 は除く)に表があり、どの行も 4 列がそろう(値か「見本なし」)
# 使い方: python3 tools/selftest/compare4_check.py リポジトリ
import os, re, sys, glob
repo = sys.argv[1]
OLD = {"2026-12-13-84e06d4-r1", "2026-12-13-1df0484-r2"}   # 4項目を足す前の回
HEAD = "| 場所 | 階 | 名前 | 形 | 色 | 明るさ | 物 |"
HEAD2 = "| 組 | 場所 | 階 | 形 | 色 | 明るさ | 物 |"
COLS = [("形", r"形 (-?\d+\.\d+|見本なし)"), ("色", r"色 (\d+\.\d+|見本なし)"), ("明るさ", r"明るさ ([+-]?\d+\.\d+|見本なし)"), ("物", r"物 (ずれ\(-?\d+,-?\d+\)・違うマス \d+/32|見本なし)")]
bad = []
cs = os.path.join(repo, "Assets/SpaceHotel/Editor/SpaceHotelFloors.cs")
src = open(cs, encoding="utf-8").read() if os.path.exists(cs) else ""
if "4項目の表" not in src or HEAD not in src: bad.append("SpaceHotelFloors.cs が 4項目の表の見出しを書かない")
for k in ["形 {s.edgeR", "色 {s.c4.color", "明るさ {s.c4.lum", "物 ずれ({s.c4.dx}"]:
    if k not in src: bad.append(f"SpaceHotelFloors.cs の表の行に「{k.split(' ')[0]}」の列が無い")
n = 0
for f in sorted(glob.glob(os.path.join(repo, "docs/debug/floors/*/floors_report.txt"))):
    d = os.path.basename(os.path.dirname(f))
    if d in OLD: continue
    t = open(f, encoding="utf-8-sig").read()
    if HEAD not in t: bad.append(f"{d}: 4項目の表が無い"); continue
    # にじみの組ごとの表(HEAD2、組の列が先頭に1つ多い。2026-12-13 r12 から)も同じ4列を見る。見出し行は除く
    # 4項目の表(HEAD・HEAD2 の見出しから続く行)だけを見る。重さの表(2026-12-15 指示 00089、「| 場所 | 名前 | 見える形 |」)など別の表は見ない
    rows, inside = [], False
    for l in t.splitlines():
        if l in (HEAD, HEAD2): inside = True; continue
        if inside and l.startswith("| "): rows.append(l)
        else: inside = False
    if not rows: bad.append(f"{d}: 表に行が無い")
    for l in rows:
        cells = [c.strip() for c in l.strip("|").split("|")]
        if len(cells) != 7: bad.append(f"{d}: 列が 7 でない行 {l}"); continue
        for (name, pat), c in zip(COLS, cells[3:]):   # どちらの表も 4〜7 列目が 4項目
            if not re.fullmatch(pat, c): bad.append(f"{d}: {cells[0]} の「{name}」の列が欠けている・形が違う({c})")
    n += 1
if bad:
    print("4項目(形・色・明るさ・物)がそろっていない:"); [print("  " + b) for b in bad]; sys.exit(1)
print(f"4項目の表: SpaceHotelFloors.cs と報告 {n} 回でそろう")
