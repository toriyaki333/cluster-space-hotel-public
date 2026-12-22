# 予約表の1回ごとに、段ごとの時間・やり直しを自動で記録し、「無駄」を機械で見つける(2026-12-21 指示 20261221125000174
#   本人「もう無駄0こです！って言えるまで改善せなあかん」「掘れば掘るほどでてくるやん」)。手で無駄を探さない。
# 記録: docs/debug/pipeline/stages.tsv(追記だけ、.gitattributes で merge=union)に「日時・回・ブランチ・段の組・段・分・やり直し」を1行ずつ。
# 無駄として出す物(waste.md と要約の末尾):
#   1) 前の同じ段の組の回より、ある段が 1.5 倍かつ 3 分より長くなった
#   2) 段のやり直し(GitHub の run_attempt が 2 以上)
#   3) 同じブランチを 24 時間に 3 回より多く回した(やり直しの多さ)
#   4) 同じ確かめの2回目(同じ commit の候補を同じ段の組で2回回した)
#   線: 無駄が 3 つ以上なら STOP を置き、予約表は次の行を自分で呼ばない(Claude が見て直すまで止める)
# 使い方: python3 -I tools/world/waste.py <リポジトリ> --run <run_id> --branch B --steps ,ref,... --sha <候補の sha> --out <この回の要約のフォルダ>
#   段の時間は gh api(GITHUB_TOKEN)で読む。手元の試しは --jobs <jobs.json> で渡す
import json, os, subprocess, sys, datetime as D
a = sys.argv[1:]; R = a[0]; o = {a[i][2:]: a[i + 1] for i in range(1, len(a) - 1, 2)}
TSV = os.path.join(R, "docs/debug/pipeline/stages.tsv"); now = D.datetime.now(D.timezone.utc)
if "jobs" in o: J = json.load(open(o["jobs"], encoding="utf-8"))
else: J = json.loads(subprocess.run(["gh", "api", f"repos/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/{o['run']}/jobs?per_page=100"], capture_output=True, text=True).stdout or "{}")
def t(x): return D.datetime.fromisoformat(x.replace("Z", "+00:00"))
cur = {}
for j in J.get("jobs", []):
    if not j.get("started_at") or j.get("conclusion") == "skipped": continue
    end = t(j["completed_at"]) if j.get("completed_at") else now
    st = j["name"].split(" / ")[0].strip()
    m = round((end - t(j["started_at"])).total_seconds() / 60, 1)
    att = int(j.get("run_attempt", 1) or 1)
    c = cur.setdefault(st, [0.0, 1]); c[0] = max(c[0], m); c[1] = max(c[1], att)   # 同じ段の中の並びの job は一番長い物(並んで動くため)
rows = [l.split("\t") for l in open(TSV, encoding="utf-8").read().splitlines()[1:]] if os.path.exists(TSV) else []
waste = []
prev = [r for r in rows if len(r) >= 8 and r[3] == o["steps"] and r[1] != o["run"]]
for st, (m, att) in sorted(cur.items()):
    ps = [float(r[5]) for r in prev if r[4] == st][-3:]
    if ps:
        base = sorted(ps)[len(ps) // 2]
        if m > base * 1.5 and m - base > 3: waste.append(f"{st}: {m} 分(前の同じ段の組 {base} 分の {m / base:.1f} 倍)")
    if att > 1: waste.append(f"{st}: やり直し {att} 回目")
day = {r[1] for r in rows if len(r) >= 8 and r[2] == o["branch"] and (now - t(r[0])).total_seconds() < 86400} | {o["run"]}
if len(day) > 3: waste.append(f"{o['branch']} を 24 時間に {len(day)} 回回した")
# 5) 2026-12-23 指示 20261223071400230: 総点検バッチがあるのに手で探した(関門 tools/gates/search_gate.py が止めた)回数。push.sh が docs/debug/pipeline/manual-search.tsv に写す
MS = os.path.join(R, "docs/debug/pipeline/manual-search.tsv")
ms = [l.split("\t") for l in open(MS, encoding="utf-8").read().splitlines()[1:]] if os.path.exists(MS) else []
def mt(x):
    try: return D.datetime.strptime(x, "%Y-%m-%dT%H:%M:%S%z")
    except ValueError: return None
nms = sum(1 for r in ms if r and mt(r[0]) and (now - mt(r[0])).total_seconds() < 86400)
if nms: waste.append(f"総点検バッチがあるのに手で探した: 24 時間に {nms} 回(関門が止めた、docs/debug/pipeline/manual-search.tsv)")
if any(len(r) >= 8 and r[7] == o.get("sha", "") and r[3] == o["steps"] and r[1] != o["run"] for r in rows): waste.append("同じ候補(同じ commit)を同じ段で2回目に回した")
for st, (m, att) in sorted(cur.items()):
    rows.append([now.isoformat(timespec="seconds"), o["run"], o["branch"], o["steps"], st, str(m), str(att), o.get("sha", "")])
open(TSV, "w", encoding="utf-8").write("日時\t回\tブランチ\t段の組\t段\t分\tやり直し\t候補\n" + "\n".join("\t".join(r) for r in rows) + "\n")
lines = ["段ごとの時間(分): " + "・".join(f"{st} {m}" for st, (m, _) in sorted(cur.items()))]
lines.append("無駄: " + ("なし" if not waste else f"{len(waste)} 個"))
lines += [f"- {w}" for w in waste]
od = o.get("out", "."); os.makedirs(od, exist_ok=True)
open(os.path.join(od, "waste.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
if len(waste) >= 3: open(os.path.join(od, "STOP"), "w", encoding="utf-8").write("無駄が 3 つ以上。予約表は次の行を呼ばない\n")
print("\n".join(lines))
