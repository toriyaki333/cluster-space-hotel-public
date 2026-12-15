# Unity を回すワークフロー(unityci/editor を使う物)の順番待ちを見張る。
# 1) どれも concurrency に queue: max がある(既定の single だと新しい待ちが古い待ちを消す。2026-12-13 v28 の回が消された)
# 2) 組は2つまで(Unity のライセンスの1席は同時に2台まで。https://support.unity.com/hc/en-us/articles/4402049280276 。3つ目は席が足りない)
import re, sys, pathlib
wf = pathlib.Path(sys.argv[1]) / ".github/workflows"
groups, bad = {}, []
for f in sorted(wf.glob("*.yml")):
    t = f.read_text(encoding="utf-8")
    if "unityci/editor" not in t:
        continue
    m = re.search(r"^concurrency:\s*\{([^}]*)\}", t, re.M)
    if not m or "queue: max" not in m.group(1):
        bad.append(f"queue: max が無い: {f.name}")
        continue
    g = re.search(r"group:\s*([\w.-]+)", m.group(1))
    groups.setdefault(g.group(1) if g else "?", []).append(f.name)
for g, fs in groups.items():
    print(f"  組 {g}: {', '.join(fs)}")
if len(groups) > 2:
    bad.append(f"組が {len(groups)} 個(同時に回る Unity が2台を超える)")
for b in bad:
    print("  " + b)
sys.exit(1 if bad else 0)
