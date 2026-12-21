#!/usr/bin/env python3
"""箱の中の OmniRoute に Gemini(OpenAI 互換の口を中継ごしに)を1つだけつなぐ(キーは標準入力から受け、引数・記録に出さない)。
つないだ後、DB で「つなぎ先は決まった1つだけ・全部 proxy_enabled=0・aihorde が無い」を確かめ、違えば止まる。
使い方: printf %s "$KEY" | register.py <ポート> <モデル> <中継の baseUrl> <storage.sqlite>"""
import json, os, sqlite3, sys, time, urllib.request
port, prov, model, base, db = sys.argv[1:6]
key = sys.stdin.read().strip()
if not key: sys.exit("止める: キーが空")
body = {"provider": prov, "name": "gemini-official", "apiKey": key, "defaultModel": model,
        "providerSpecificData": {"baseUrl": base}, "proxyEnabled": False}
req = urllib.request.Request(f"http://127.0.0.1:{port}/api/providers", data=json.dumps(body).encode(),
                             headers={"content-type": "application/json"}, method="POST")
try:
    with urllib.request.urlopen(req, timeout=30) as r: print("つないだ: HTTP", r.status)
except urllib.error.HTTPError as e: sys.exit(f"止める: つなげない HTTP {e.code} {e.read()[:300]!r}")
time.sleep(1)
c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
rows = list(c.execute("select provider, proxy_enabled, is_active, provider_specific_data from provider_connections"))
bad = [r for r in rows if r[0] != prov or r[1] != 0]
for r in rows: print(f"つなぎ先: {r[0]} proxy_enabled={r[1]} is_active={r[2]} baseUrl={json.loads(r[3] or '{}').get('baseUrl')}")
if os.environ.get("REGISTER_ALLOW_INACTIVE") != "1" and rows and rows[0][2] != 1: sys.exit("止める: Gemini のつなぎが有効にならない(キーが違う・中継で止まった、を relay.log で見る)")
if not rows or bad or any("aihorde" in r[0] for r in rows): sys.exit(f"止める: つなぎ先の形が違う {bad}")
