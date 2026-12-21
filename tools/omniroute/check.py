#!/usr/bin/env python3
"""OmniRoute の決まりの見張り(selftest が毎回呼ぶ。指示 20261222062500190):
 - 素の omniroute serve をどこにも書かない(起こすのは tools/omniroute/start.sh だけ)
 - 入口は1つ: モデルは auto でない・同時に1件・60秒・20秒待って1回
 - Playwright・ブラウザの無料プロバイダ・TLS の確かめを切る設定を入れない
 - start.sh に依頼文の起動の値が全部ある・中継は TLS の確かめありで宛先1つ"""
import os, re, sys
R = sys.argv[1]; H = os.path.join(R, "tools/omniroute"); bad = []
cfg = dict(l.strip().split("=", 1) for l in open(os.path.join(H, "config.env")) if "=" in l and not l.startswith("#"))
if cfg["OMNI_MODEL"].startswith("auto") or cfg["OMNI_CONCURRENCY"] != "1" or cfg["OMNI_TIMEOUT_SEC"] != "60" or cfg["OMNI_RETRY_WAIT_SEC"] != "20" or cfg["OMNI_RETRIES"] != "1":
    bad.append("config.env の入口の決まり(モデル固定・1件・60秒・20秒・1回)と違う")
st = open(os.path.join(H, "start.sh"), encoding="utf-8").read()
for need in ["OMNIROUTE_PROXY_ECHO_URL=\"http://127.0.0.1", "OMNIROUTE_DISABLE_BACKGROUND_SERVICES=true", "NO_UPDATE_NOTIFIER=1", "OMNIROUTE_NO_UPDATE_NOTIFIER=1", "AIHORDE_CATALOG_BACKGROUND_REFRESH_ENABLED=false", "hosts_report.py", "exit 3", "ip netns add"]:
    if need not in st: bad.append(f"start.sh に {need} が無い")
if '"proxyEnabled": False' not in open(os.path.join(H, "register.py"), encoding="utf-8").read(): bad.append("register.py が proxyEnabled を切っていない")
rl = open(os.path.join(H, "relay.py"), encoding="utf-8").read()
if "ssl.create_default_context()" not in rl or re.search(r"CERT_NONE|check_hostname\s*=\s*False", rl): bad.append("relay.py の TLS の確かめが切れている")
for root, _, fs in os.walk(R):
    if any(x in root for x in ("/.git", "/node_modules", "/Library", "/docs/debug")): continue
    for f in fs:
        if not f.endswith((".sh", ".yml", ".yaml", ".py", ".mjs", ".js", ".json")): continue
        p = os.path.join(root, f); rel = os.path.relpath(p, R)
        try: t = open(p, encoding="utf-8").read()
        except Exception: continue
        if rel in ("tools/omniroute/check.py",) or rel.startswith("tools/selftest/"): continue
        if re.search(r"\bomniroute(\.mjs)?[\"']?\s+serve\b", t) and rel != "tools/omniroute/start.sh": bad.append(f"{rel}: 素の omniroute serve(start.sh を使う)")
        if rel.startswith("tools/omniroute/") or "omniroute" in rel:
            if re.search(r"ignoreHTTPSErrors|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*['\"]?0|MITM_DISABLE_TLS_VERIFY|playwright\s+install|--insecure|verify\s*=\s*False", t): bad.append(f"{rel}: TLS を切る設定かブラウザの入れ方がある")
for b in bad: print("失敗:", b)
print("omniroute の決まり: " + ("OK" if not bad else f"{len(bad)} 件")); sys.exit(1 if bad else 0)
