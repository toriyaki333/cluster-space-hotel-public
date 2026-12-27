# 予約表(world-queue.yml)が呼ぶ workflow で「同じ組なら前の回を止める」(cancel-in-progress: true)物は、組の名前に inputs.ref を入れる。
# 2026-12-27 [色] r120: main への push で動いた shoot-ref・export-scene が、予約表の候補の回の同じ段を同じ組の名前で止め、7F の窓の外の案 A が ng になった
import re, sys, pathlib
W = pathlib.Path(sys.argv[1]) / ".github/workflows"; q = (W / "world-queue.yml").read_text(encoding="utf-8")
bad = []
for n in sorted(set(re.findall(r"uses: \./\.github/workflows/([\w.-]+\.yml)", q))):
    t = (W / n).read_text(encoding="utf-8"); m = re.search(r"^concurrency:\s*\{([^}]*)\}", t, re.M)
    if m and re.search(r"cancel-in-progress:\s*true", m.group(1)) and "inputs.ref" not in m.group(1): bad.append(f"{n}: 前の回を止める組の名前に inputs.ref が無い(main の回が予約表の候補の回を止める)")
print("\n".join(bad) or "予約表が呼ぶ workflow の組の名前: ok"); sys.exit(1 if bad else 0)
