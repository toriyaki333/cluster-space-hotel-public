#!/usr/bin/env python3
"""本物の命令の道具(claude mcp serve)に命令を1つずつ渡し、「止」か「通+出力の頭」を1行で返す。user-settings-test.sh から呼ぶ。
引数: 作業場所 命令…。HOME と SHLVL は呼んだ側の物を使う(サインインは要らない)。"""
import json
import os
import select
import subprocess
import sys
import time

env = {k: os.environ[k] for k in ("HOME", "PATH", "SHLVL") if k in os.environ}
env["SHELL"] = "/bin/bash"
p = subprocess.Popen(["claude", "mcp", "serve"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                     text=True, env=env, cwd=sys.argv[1])


def send(**o):
    p.stdin.write(json.dumps(dict(jsonrpc="2.0", **o)) + "\n")
    p.stdin.flush()


def recv(i):
    end = time.time() + 40
    while time.time() < end:
        if select.select([p.stdout], [], [], 1)[0]:
            line = p.stdout.readline()
            if not line:
                break
            o = json.loads(line)
            if o.get("id") == i:
                return o
    return {}


send(id=1, method="initialize", params={"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}})
recv(1)
send(method="notifications/initialized")
out = []
for n, c in enumerate(sys.argv[2:], 2):
    send(id=n, method="tools/call", params={"name": "Bash", "arguments": {"command": c, "description": "t"}})
    text = (recv(n).get("result") or {}).get("content", [{"text": "返事なし"}])[0]["text"]
    if "ので止めた" in text:
        out.append("止")
        continue
    try:
        text = json.loads(text)["stdout"]
    except (ValueError, KeyError):
        pass
    lines = text.splitlines()
    nums = [x for x in lines if x.isdigit()]
    out.append("通%d行" % len(nums) if len(nums) > 1 else "通" + (lines[0].split()[0] if lines and lines[0].split() else ""))
p.kill()
print(" ".join(out))
