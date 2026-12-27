#!/bin/sh
# 上限(cap.py: 80行・5000バイト)を超えて切られた命令の一覧と、全体の出力量を出す。後から取り出す用。
# 使い方: sh tools/rtk/over-limit.sh   (ログは ~/.claude/rtk-output.log)
python3 - <<'PY'
import json, os
p = os.path.expanduser("~/.claude/rtk-output.log")
rows = [json.loads(l) for l in open(p)] if os.path.exists(p) else []
cut = [r for r in rows if r["cut"]]
print("記録 %d 件 / 合計 %d バイト(切る前) / 上限超え %d 件" % (len(rows), sum(r["bytes"] for r in rows), len(cut)))
for r in cut:
    print("%s %6dB %4d行  %s" % (r["t"], r["bytes"], r["lines"], r["cmd"][:100]))
PY
