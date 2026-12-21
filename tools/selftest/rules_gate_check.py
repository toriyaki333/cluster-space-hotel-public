# 決まりの仕組み化の見張り(2026-12-21 指示 20261221124000172 本人「ルールに書いたやつ全部仕組み化すればええやん」・00173 仕組み図鑑)。
# CLAUDE.md の決まりの行(「- 」で始まる行)は、どれも行の終わりに次のどれかを持つ:
#   〔止め: ファイル …〕   その決まりを破ると止まる仕組み(ファイルはこのリポジトリに在ること)
#   〔人の判断: 理由〕     コードで止められない物(理由を書く)
#   〔案内〕               決まりでなく資料への案内
# 印の無い行・在らないファイルを名指す行があれば失敗する。数は docs/rules-gates.md(非公開側)と docs/mechanism-catalog.md の頭に写す
import os, re, sys
R = sys.argv[1]; bad = []; n = {"止め": 0, "人の判断": 0, "案内": 0}
for i, l in enumerate(open(os.path.join(R, "CLAUDE.md"), encoding="utf-8").read().splitlines(), 1):
    if not l.startswith("- "): continue
    m = re.search(r"〔(止め|人の判断|案内)(?::\s*([^〕]*))?〕\s*$", l)
    if not m: bad.append(f"{i} 行: 止める仕組みの印が無い: {l[2:50]}"); continue
    n[m.group(1)] += 1
    if m.group(1) == "止め":
        fs = re.findall(r"[\w./-]+\.(?:py|sh|yml|js|mjs|cs|txt|json)|tools/hooks/pre-commit", m.group(2) or "")
        if not fs: bad.append(f"{i} 行: 〔止め:〕にファイルが無い")
        for f in fs:
            if not os.path.exists(os.path.join(R, f)): bad.append(f"{i} 行: 〔止め:〕のファイルが無い: {f}")
    if m.group(1) == "人の判断" and len((m.group(2) or "").strip()) < 6: bad.append(f"{i} 行: 〔人の判断:〕に理由が無い")
for b in bad: print("  " + b)
print(f"決まり {sum(n.values())} 行: 止まる {n['止め']}・人の判断 {n['人の判断']}・案内 {n['案内']}")
sys.exit(1 if bad else 0)
