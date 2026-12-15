# 7u: 数え上げる見積もり(面積・個数・MB を出す Diag の関数)は、上位の物を名前付きで書き出し、桁外れの物を外して書き出す。
# 2026-12-15 [色] v69: 光の焼き込みの見積もりで空(半径 3000)と地球まで数え、面積 1 億 m2 超の数を出した。
import re, sys, pathlib
root = pathlib.Path(sys.argv[1])
bad = []
for p in (root / "Assets/SpaceHotel/Editor").glob("*.cs"):
    s = p.read_text(encoding="utf-8")
    for m in re.finditer(r"static string (\w+)\([^)]*\)\s*\{", s):
        body = s[m.end(): s.find("\n        }\n", m.end())]
        if "見積もり" not in body: continue
        if "上位" not in body: bad.append(f"{p.name} {m.group(1)}: 上位の物を名前付きで書き出していない")
        if "桁外れ" not in body: bad.append(f"{p.name} {m.group(1)}: 桁外れの物を外して書き出していない")
print("\n".join(bad) if bad else "見積もりの関数: 上位と桁外れを書き出している")
sys.exit(1 if bad else 0)
