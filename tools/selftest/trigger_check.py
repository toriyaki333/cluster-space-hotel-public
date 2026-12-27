#!/usr/bin/env python3
"""main への push で、どの Unity の回(unityci/editor を使う workflow)が動き出すかを先に出し、commit のことばに「回す: 名前,…」が無ければ止める
(2026-12-23 [道具] 指示 20261223071400230 の作業中のミス: 総点検の道具を main に入れた push で、要らない unity-diag(1F の試し)まで動き出し、Unity の席を1つ使った。
 Actions の回は Claude からは止められない(403)ので、動き出す前に止める)。push.sh が main への push の時だけ回す。
使い方: python3 trigger_check.py <リポジトリ> <比べる先 既定 origin/main>"""
import fnmatch, os, re, subprocess, sys
R = sys.argv[1] if len(sys.argv) > 1 else "."; BASE = sys.argv[2] if len(sys.argv) > 2 else "origin/main"
def g(*a): return subprocess.run(["git", "-C", R] + list(a), capture_output=True, text=True).stdout
mb = g("merge-base", "HEAD", BASE).strip()
if not mb: sys.exit(0)
files = [f for f in g("diff", "--name-only", mb, "HEAD").splitlines() if f]
msg = g("log", "--format=%B", f"{mb}..HEAD")
if not files: sys.exit(0)
def match(pat, f):
    rx = "^" + re.escape(pat).replace(r"\*\*", ".*").replace(r"\*", "[^/]*") + "$"
    return re.match(rx, f) is not None
fire = []
wd = os.path.join(R, ".github/workflows")
for n in sorted(os.listdir(wd)):
    t = open(os.path.join(wd, n), encoding="utf-8").read()
    if "unityci/editor" not in t: continue
    m = re.search(r"^on:\s*\n(.*?)(?=^\S)", t, re.M | re.S)
    if not m: continue
    on = m.group(1); p = re.search(r"^\s{2}push:\s*\n((?:\s{4,}.*\n)+)", on, re.M)
    if not p: continue
    blk = p.group(1)
    br = re.search(r"branches:\s*\[([^\]]*)\]", blk)
    if br and "main" not in [x.strip() for x in br.group(1).split(",")]: continue
    pats = re.findall(r"^\s+-\s+['\"]?([^'\"#\s]+)", blk, re.M)
    inline = re.search(r"paths:\s*\[([^\]]*)\]", blk)
    if inline: pats += [x.strip().strip("'\"") for x in inline.group(1).split(",")]
    if not pats: continue
    hit = False
    for f in files:
        ok = False
        for q in pats:
            if q.startswith("!"):
                if match(q[1:], f): ok = False
            elif match(q, f): ok = True
        hit = hit or ok
    if hit: fire.append(n.replace(".yml", ""))
want = set()
for m in re.finditer(r"回す:\s*([^\n]+)", msg): want |= {x.strip() for x in re.split(r"[,、・ ]+", m.group(1)) if x.strip()}
# 2026-12-27 [2F〜7F]: commit のことばに [skip ci] があれば、GitHub は push で動く workflow を1つも回さない(docs.github.com「Skipping workflow runs」)。
#   workflow の直し(unity-diag.yml の push の繰り返し)だけで Unity を回さないために使う
if "[skip ci]" in msg: fire = []
miss = [w for w in fire if w not in want]
if miss:
    print("push しない: この push で動き出す Unity の回が commit に書かれていない: " + ", ".join(miss) + "(tools/selftest/trigger_check.py)")
    print("  動かしたい回だけなら commit のことばに「回す: " + ", ".join(fire) + "」と書く。要らない回が動くなら、その workflow の paths に当たらない形に分けて push する(Actions の回は Claude からは止められない)")
    sys.exit(1)
