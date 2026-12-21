#!/usr/bin/env python3
"""返事の表(Actions の要約用): 件・HTTP・秒・回数・返事の有無だけを出し、送った文と返事の中身は出さない。"""
import json, sys
print("| 件 | HTTP | 秒 | 回 | 結果 |\n|---|---|---|---|---|")
for l in open(sys.argv[1], encoding="utf-8"):
    if not l.strip(): continue
    d = json.loads(l); res = "返事あり" if d.get("text") else str(d.get("error", ""))[:120].replace("|", "/")
    print(f"| {d.get('id')} | {d.get('http')} | {d.get('seconds')} | {d.get('tries')} | {res} |")
