# 無料枠の記録(リポジトリの外 /mnt/project-files/space-hotel/credit-log.md、CREDIT_LOG で変えられる)を見張る(2026-12-14 ユーザー「無料枠が使えるのか使えないのか判断しながらかいはつしてくれる？」)
# 行の形: - YYYY-MM-DD HH:MM [スレッド名] 前|後 $額 週N% メモ(前/後の無い読みの行も可)(日本時間。額は get_project_settings の usage_credit、週N% は usage のプランの週の使用率)
# 止める合図(2026-12-14 指示 20261214070100059): 額が増えず、プランの週% が上がった時だけ。額が増えないだけでは止めない(GitHub の Unity は額を使わない。06:55 にこれで止めたのは間違い)
# 失敗にする物: ファイルが無い・形の違う行・「後」の額が直前の「前」から増えていないのに週% が書いていない・額が増えず週% が上がったのに「止め」が無い
# --sum: 直近24時間の増え方と、いつ空くかの見込みを出す(見るだけ。線では止めない。止める合図は上の1つだけ)
import re, sys, datetime as dt
repo = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "."
# 2026-12-15 指示 20261215125900090: 記録はリポジトリの外(公開してよいのはワールドの話だけ)。<repo>/docs/credit-log.md は selftest のわざと失敗させる見本だけが使う
import os
EXT = os.environ.get("CREDIT_LOG", "/mnt/project-files/space-hotel/credit-log.md")
p = repo + "/docs/credit-log.md"
if not os.path.exists(p): p = EXT
if not os.path.exists(p):
    if not os.path.isdir(os.path.dirname(os.path.dirname(EXT))): print(f"credit-log: この機械には外の記録 {EXT} の置き場が無い(GitHub の機械など。見ない)"); sys.exit(0)
    print(f"credit-log: {EXT} が無い"); sys.exit(1)
lines = open(p, encoding="utf-8").read().splitlines()
pat = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2})(?:\(日本時間\))? \[([^\]]+)\] (?:(前|後) )?[^$]*\$(\d+(?:\.\d+)?)(?!\d).*$")
bad, rows, last_before, last_week = [], [], {}, {}
wk = re.compile(r"週(\d+)%")
for i, s in enumerate(lines, 1):
    if not s.startswith("- "): continue
    m = pat.match(s)
    if not m: bad.append(f"{i} 行目の形が違う: {s}"); continue
    t, th, amt, kind = dt.datetime.strptime(m[1], "%Y-%m-%d %H:%M"), m[2], float(m[4]), m[3]
    rows.append((t, th, amt, kind))
    w = wk.search(s); w = int(w[1]) if w else None
    if kind == "前": last_before[th] = amt; last_week[th] = w
    elif kind == "後" and th in last_before and amt <= last_before[th] and "止め" not in s:
        if w is None: bad.append(f"{i} 行目: 額が手の前(${last_before[th]:.0f})から増えていないのに、プランの週% を書いていない(読んで書く)")
        elif last_week.get(th) is not None and w > last_week[th]: bad.append(f"{i} 行目: 額が増えず、プランの週% が上がった({last_week[th]}→{w})＝プランに付いているのに「止め」が無い")
if bad: print("credit-log: " + " / ".join(bad)); sys.exit(1)
if "--sum" in sys.argv and rows:
    now = max(r[0] for r in rows); lo = now - dt.timedelta(hours=24)
    old = [r for r in rows if r[0] <= lo]; base = old[-1][2] if old else min(r[2] for r in rows)
    inc = max(r[2] for r in rows) - base
    nxt = next((r[0] + dt.timedelta(hours=24) for r in rows if r[0] > lo and r[2] > base), None)
    print(f"直近24時間の増え ${inc:.0f}(上限の見当 $75。見込みだけで、ここでは止めない)" + (f"。$70 を超えた: {nxt:%m-%d %H:%M} に古い行が外れる(止めるのは額が止まり週%・5時間% が上がった時だけ)" if inc >= 70 else ""))
print(f"credit-log: {len(rows)} 行・形どおり")
