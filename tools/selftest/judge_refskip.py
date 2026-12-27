# 採否(tools/world/judge.py)の「見本を撮り直した場所は比べない」を、予約表と同じ形で本当に動かして確かめる(2026-12-27 [色])。
# 根本の原因: 7F の窓の外の案 A(指示 00224)が r115・r116 で 2 回捨てられた。予約表の ref の段は撮り直しを「候補のブランチ」へ push し、
#   要約の sha は拾った時の main なのに、judge.py の差の取り方(base..候補の sha、次に base..HEAD)を流れと同じ形で試さずに決めた。
# 形: base の commit(見本 13・14)→ main はそのまま → 候補のブランチで 13 を大きく変え(撮り直し)、14 は揺れだけ。
#   judge.py は JUDGE_BRANCH を渡すと 13 を比べから外して「採る」、14 は比べに残す(PIL がある時)。13 が残れば失敗
import os, sys, json, subprocess, tempfile, shutil
REPO = sys.argv[1]
T = tempfile.mkdtemp(); R = os.path.join(T, "r")
def g(*a): return subprocess.run(["git", "-C", R, *a], capture_output=True, text=True, check=True).stdout.strip()
os.makedirs(os.path.join(R, "docs/ref")); os.makedirs(os.path.join(R, "tools/world"))
shutil.copy(os.path.join(REPO, "tools/world/judge.py"), os.path.join(R, "tools/world/judge.py"))
try:
    from PIL import Image
    def img(p, v): Image.new("L", (200, 112), v).save(p, "JPEG")
    pil = True
except Exception:
    def img(p, v): open(p, "wb").write(bytes([v]) * 64)
    pil = False
subprocess.run(["git", "init", "-q", "-b", "main", R], check=True)
g("config", "user.email", "t@t"); g("config", "user.name", "t")
img(os.path.join(R, "docs/ref/13_a.jpg"), 40); img(os.path.join(R, "docs/ref/14_b.jpg"), 90)
g("add", "-A"); g("commit", "-q", "-m", "base"); base = g("rev-parse", "HEAD")
g("checkout", "-q", "-b", "claude/x"); img(os.path.join(R, "docs/ref/13_a.jpg"), 200); img(os.path.join(R, "docs/ref/14_b.jpg"), 91)
g("add", "-A"); g("commit", "-q", "-m", "撮り直し"); g("checkout", "-q", "main")
g("update-ref", "refs/remotes/origin/claude/x", g("rev-parse", "claude/x"))
v = lambda c: {"13": {"floor": "7F", "name": "窓の外", "shape": .834 if c == 0 else .811, "color": 5.0, "light": 0, "cells": 0},
               "14": {"floor": "7F", "name": "棟", "shape": .9, "color": 5.4 if c == 0 else 5.5, "light": 0, "cells": 0}}
bj = {"run": "1", "sha": base, "ok": True, "views": v(0), "weight": {}, "cluster": {}}; cj = {"run": "2", "sha": base, "ok": True, "views": v(1), "weight": {}, "cluster": {}}
os.makedirs(os.path.join(R, "b")); os.makedirs(os.path.join(R, "c"))
json.dump(bj, open(os.path.join(R, "b/summary.json"), "w")); json.dump(cj, open(os.path.join(R, "c/summary.json"), "w"))
o = subprocess.run([sys.executable, os.path.join(R, "tools/world/judge.py"), R, os.path.join(R, "c/summary.json"), os.path.join(R, "b/summary.json")],
                   capture_output=True, text=True, env={**os.environ, "JUDGE_BRANCH": "claude/x"}).stdout
# 2026-12-27 r122: 取り込み後の自己テストは HEAD が撮り直しを含む。JUDGE_BRANCH が無い時(予約表の採否の段の外)は HEAD を見ず、13 も比べに残す
g("merge", "-q", "--ff-only", "claude/x"); env2 = {k: x for k, x in os.environ.items() if k != "JUDGE_BRANCH"}
o2 = subprocess.run([sys.executable, os.path.join(R, "tools/world/judge.py"), R, os.path.join(R, "c/summary.json"), os.path.join(R, "b/summary.json")],
                    capture_output=True, text=True, env=env2).stdout
shutil.rmtree(T)
bad = []
if "比べない: 13" in o2: bad.append("JUDGE_BRANCH が無いのに HEAD の撮り直しを見て 13 を外した(取り込み後の自己テストで昔の回の比べが崩れる)")
if not o.startswith("採る"): bad.append("候補のブランチで撮り直した 13 を比べから外さず捨てた")
if "比べない: 13" not in o: bad.append("撮り直した場所の行に 13 が無い")
if pil and "14" in o.split("比べない:")[-1].split("\n")[0]: bad.append("揺れだけの 14 まで比べから外した")
print(o.strip().replace("\n", " / ")); print("judge の撮り直しの試し:", "だめ " + "・".join(bad) if bad else "ok", f"(PIL {'あり' if pil else 'なし'})")
sys.exit(1 if bad else 0)
