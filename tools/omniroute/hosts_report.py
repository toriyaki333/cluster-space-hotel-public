#!/usr/bin/env python3
"""箱の記録(dns.log・ip.log・netguard.log・relay.log)から、出ようとした先を全部並べる。
許した先・known-hosts.txt のどちらにも無い先が1つでもあれば、終わりのコード 1(start.sh が本番を起こさない)。
使い方: hosts_report.py <作業の場所> <probe|final>"""
import collections, json, os, sys
W, phase = sys.argv[1], sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
cfg = dict(l.strip().split("=", 1) for l in open(os.path.join(here, "config.env")) if "=" in l and not l.startswith("#"))
known = {l.split()[0]: " ".join(l.split()[1:]) for l in open(os.path.join(here, "known-hosts.txt")) if l.strip() and not l.startswith("#")}
loop = {"localhost", "127.0.0.1", "::1", "0.0.0.0", "::", cfg["HOST_IP"]}
seen = collections.Counter(); base = {}; kinds = collections.defaultdict(set); relay = collections.Counter()
def rows(name):
    p = os.path.join(W, name)
    return [json.loads(l) for l in open(p) if l.strip()] if os.path.exists(p) else []
for d in rows("dns.log"): seen[d["host"]] += 1; kinds[d["host"]].add("名前")
for d in rows("netguard.log"):
    if d["kind"] in ("dns", "connect"): seen[str(d["host"]).lower()] += 1; kinds[str(d["host"]).lower()].add("node")
for d in rows("ip.log"):
    h = d["host"]
    if h == cfg["HOST_IP"] and (d.get("port") == 53 or (phase == "final" and d.get("port") == int(cfg["RELAY_PORT"]))): continue
    k = f'{h}:{d.get("port")}/{d.get("proto")}'; seen[k] += 1; kinds[k].add("IP"); base[k] = h
for d in rows("relay.log"):
    if d.get("allowed"): relay[(d["host"], d.get("status"))] += 1
bad = []
print(f"## 出ようとした先({'中継を開ける前の起動' if phase == 'probe' else '本番を含む全部'})\n")
print("| 先 | 回数 | 見えた所 | 区分 |\n|---|---|---|---|")
for h, n in sorted(seen.items(), key=lambda x: -x[1]):
    h0 = base.get(h, h)
    if h0 in loop or h0.startswith("127."): cls = "箱の中(許す)"
    elif h0 in known: cls = f"知っている先・止めた({known[h0]})"
    else: cls = "**知らない先**"; bad.append(h)
    print(f"| {h} | {n} | {'・'.join(sorted(kinds[h]))} | {cls} |")
if not seen: print("| (無し) | 0 | | |")
if relay:
    print("\n## 中継が外へ送った先(これだけが箱の外へ出た)\n\n| 先 | HTTP | 回数 |\n|---|---|---|")
    for (h, s), n in sorted(relay.items()): print(f"| {h} | {s} | {n} |")
print(f"\n知らない先: {len(bad)}" + (f"({', '.join(bad)})" if bad else ""))
sys.exit(1 if bad else 0)
