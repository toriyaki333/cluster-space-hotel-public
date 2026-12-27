#!/usr/bin/env python3
"""標準入力を上限(80行・5000バイト)まで流し、超えた分は捨てて、元の長さを記録する(check.py が全命令に付ける)。
記録: ~/.claude/rtk-output.log に1命令1行の JSON。上限超えの一覧は sh tools/rtk/over-limit.sh
"""
import json
import os
import sys
import time

MAX_LINES, MAX_BYTES = 80, 5000
size = lines = shown = 0
cut = False
last = b""
while True:
    chunk = os.read(0, 65536)
    if not chunk:
        break
    size += len(chunk)
    last = chunk[-1:]
    if not cut:
        keep = chunk[:MAX_BYTES - shown]
        parts = keep.split(b"\n")
        if lines + len(parts) - 1 >= MAX_LINES:
            keep = b"\n".join(parts[:MAX_LINES - lines]) + b"\n"
        cut = len(keep) < len(chunk)
        shown += len(keep)
        if cut:
            keep = keep.decode("utf-8", "ignore").encode()
        os.write(1, keep)
    lines += chunk.count(b"\n")
if size and last != b"\n":
    lines += 1
if cut:
    os.write(1, ("\n[rtk cap] 出力を切った: 元 %d行 %dバイト → 上限 %d行・%dバイト。--jq・grep・範囲の指定で絞る\n"
                 % (lines, size, MAX_LINES, MAX_BYTES)).encode())
log = os.path.expanduser("~/.claude/rtk-output.log")
os.makedirs(os.path.dirname(log), exist_ok=True)
with open(log, "a", encoding="utf-8") as f:
    f.write(json.dumps({"t": time.strftime("%Y-%m-%d %H:%M:%S"), "bytes": size, "lines": lines, "cut": cut,
                        "cmd": " ".join(sys.argv[1:])}, ensure_ascii=False) + "\n")
