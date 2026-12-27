#!/usr/bin/env python3
"""見た目・当たり判定・家具の直しの commit を、総点検の一覧に結びつける関門(2026-12-23 指示 20261223071400230 本人「機械的な再発防止しろ」「今すぐ入れろ」)。
push.sh が push の前に回す。main に無い commit のうち、直しのファイル(FIX)を変えた物は、commit のことばに次のどちらかが要る:
  総点検: docs/debug/inspect/<日付-コミット-r回>/inspect.md#L<行>(その行が今の木にあること。一覧の元のコミットから main で直しのファイルが変わっていれば古いので止める)
  本人の写真(本人が cluster で撮った写真で場所が決まった直し。一覧がまだ無い間もこれは通る)
GitHub の機械(作者が「(GitHub Actions)」)の commit は見ない。使い方: python3 inspect_gate.py <リポジトリ> [比べる先 既定 origin/main]"""
import os, re, subprocess, sys
SAME = "道具の直し(宇宙ホテルの見た目は変えない)"
FIX = re.compile(r"^(Assets/SpaceHotel/Data/|Assets/SpaceHotel/Editor/SpaceHotelBuilder\.cs$|docs/handoff/)")
REF = re.compile(r"総点検:\s*(docs/debug/inspect/(\d{4}-\d{2}-\d{2})-([0-9a-f]{7,40})-r\d+/inspect(?:\.md|_all\.tsv))#L(\d+)")
R = sys.argv[1] if len(sys.argv) > 1 else "."; BASE = sys.argv[2] if len(sys.argv) > 2 else "origin/main"
def g(*a): return subprocess.run(["git", "-C", R] + list(a), capture_output=True, text=True).stdout.strip()
# 2026-12-27 指示 20261227161100260(0 から完成まで): 新しいワールド(world.env の WORLD_ID が space-hotel でない枝)は作る段階で、総点検の一覧がまだ無い。
#   その枝の始まり(new_world.sh)と作る直しは止めない。宇宙ホテル(main)の仕上げの直しだけを見る
try: WID = next((l.split("=", 1)[1].strip() for l in open(os.path.join(R, "tools/world/world.env"), encoding="utf-8") if l.startswith("WORLD_ID=")), "space-hotel")
except OSError: WID = "space-hotel"
if WID != "space-hotel": print(f"総点検の結びつき: 新しいワールド({WID})なので見ない"); sys.exit(0)
mb = g("merge-base", "HEAD", BASE)
if not mb: sys.exit(0)   # 比べる先が無い(手元だけの試し)
bad = []
for c in g("rev-list", "--reverse", f"{mb}..HEAD").split():
    if "(GitHub Actions)" in g("log", "-1", "--format=%an", c): continue
    files = [f for f in g("diff-tree", "--no-commit-id", "--name-only", "-r", c).splitlines() if FIX.search(f)]
    if not files: continue
    msg = g("log", "-1", "--format=%B", c); head = g("log", "-1", "--format=%h %s", c)[:60]
    if "本人の写真" in msg: continue
    # 2026-12-27 指示 20261227161100260(新しいワールドを回すための Builder の切り替え): 見た目の直しでない道具の直しは
    #   「道具の直し(宇宙ホテルの見た目は変えない)」と書き、予約表(go.sh)でだけ main に入れる。予約表の採否(judge.py)が、
    #   宇宙ホテルの全部の場所で形・色が変わらない(形 0.003・色の差 0.15 まで)のを確かめ、変われば捨てる。main へ直に送る push では止める
    if SAME in msg:
        if os.environ.get("PUSH_TO_MAIN") == "1": bad.append(f"{head}: 「{SAME}」は main へ直に送らない。予約表(sh tools/world/go.sh)で比べてから入る")
        continue
    m = REF.search(msg)
    if not m:
        bad.append(f"{head}: 直し({files[0]} ほか {len(files) - 1})に「総点検: docs/debug/inspect/…/inspect.md#L行」も「本人の写真」も無い"); continue
    path, sha, ln = m.group(1), m.group(3), int(m.group(4))
    txt = g("show", f"{c}:{path}")
    if not txt: bad.append(f"{head}: {path} がこの commit の木に無い(総点検を回して一覧を main に入れてから)"); continue
    if ln < 1 or ln > len(txt.splitlines()): bad.append(f"{head}: {path} に {ln} 行目が無い"); continue
    if not g("rev-parse", "-q", "--verify", sha + "^{commit}"): bad.append(f"{head}: 一覧の元のコミット {sha} が手元に無い(git fetch してから)"); continue
    ch = g("diff", "--name-only", sha, mb, "--", "Assets/SpaceHotel/Data", "Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs", "docs/handoff")
    if ch: bad.append(f"{head}: 一覧({sha})は古い。その後 main で {ch.splitlines()[0]} ほかが変わった。総点検を回し直して新しい一覧の行を書く")
if bad:
    print("push しない: 見た目・当たり判定・家具の直しが総点検の一覧に結びついていない(tools/selftest/inspect_gate.py)")
    for b in bad[:8]: print("  " + b)
    print("  全階の点検は総点検バッチの一覧だけで行う: tools/inspect/run.env を書き換えて main に push → docs/debug/inspect/<最新>/inspect.md の行を commit に書く")
    sys.exit(1)
