# 最適化の記録(docs/optimizations.md)を見張る(2026-12-21 指示 20261221151900179)。
#   00178 で目標も実測も無いまま「最適化した」と報告した。最適化の行は、目標と前を数で書き、後は数か「測り中(…)」。
#   worklog に「最適化」と書いた指示は、この表に行が要る(2026-12-21 から)。
import re, sys, pathlib
R = pathlib.Path(sys.argv[1]); bad = []
t = (R / "docs/optimizations.md").read_text(encoding="utf-8") if (R / "docs/optimizations.md").exists() else ""
rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in t.splitlines() if re.match(r"^\| 20\d{15} ", l)]
num = re.compile(r"\d+(\.\d+)?\s*(分|秒|MB|%|回|個)")
ids = set()
for r in rows:
    if len(r) != 6: bad.append(f"列が 6 つでない: {r[0]}"); continue
    i, what, goal, before, after, chk = r; ids.add(i)
    if i >= "20261221151900179":
        if not num.search(goal): bad.append(f"{i} {what[:20]}: 目標に数が無い")
        if not num.search(before): bad.append(f"{i} {what[:20]}: 前に数が無い")
        if not (num.search(after) or after.startswith("測り中(")): bad.append(f"{i} {what[:20]}: 後が数でも測り中でもない")
w = (R / "docs/worklog.md").read_text(encoding="utf-8") if (R / "docs/worklog.md").exists() else ""
for l in w.splitlines():
    m = re.match(r"- (2026-12-2[1-9]|2026-12-3\d|202[7-9]-)", l)
    if m and "最適化" in l:
        for i in re.findall(r"指示 (20\d{15})", l):
            if i not in ids: bad.append(f"worklog に最適化の指示 {i} があるが docs/optimizations.md に行が無い")
print("最適化の記録: " + ("だめ " + " / ".join(sorted(set(bad))) if bad else f"{len(rows)} 行とも目標・前・後あり"))
sys.exit(1 if bad else 0)
