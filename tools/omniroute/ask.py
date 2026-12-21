#!/usr/bin/env python3
"""下請けの入口(1つだけ): 小さい要約・下書きを、箱の中の OmniRoute 経由で決まった無料モデルに1件ずつ投げる。
決まり: モデルは config.env の OMNI_MODEL に固定(auto・auto/fast は使わない)、同時に1件、60秒で時間切れ、
失敗したら20秒待って1回だけやり直す。送る前に content_guard で中身を見張り、引っかかった件は送らない。
入力: 1行1件の JSON {"id": "...", "prompt": "...", "system": "(なくてよい)"}  出力: 1行1件の JSON
  {"id","http","seconds","tries","model","text"(返事) or "error"}
使い方: python3 ask.py <入力.jsonl> <出力.jsonl> [外の言葉の一覧]"""
import fcntl, json, os, sys, time, urllib.request, urllib.error
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from content_guard import check
cfg = dict(l.strip().split("=", 1) for l in open(os.path.join(here, "config.env")) if "=" in l and not l.startswith("#"))
PROV, MODEL, TIMEOUT, WAIT, RETRIES, PORT = cfg["OMNI_PROVIDER"], cfg["OMNI_MODEL"], int(cfg["OMNI_TIMEOUT_SEC"]), int(cfg["OMNI_RETRY_WAIT_SEC"]), int(cfg["OMNI_RETRIES"]), cfg["OMNI_PORT"]
assert int(cfg["OMNI_CONCURRENCY"]) == 1 and not MODEL.startswith("auto"), "入口の決まりと違う"
src, dst = sys.argv[1], sys.argv[2]
extra = [l.strip() for l in open(sys.argv[3], encoding="utf-8") if l.strip() and not l.startswith("#")] if len(sys.argv) > 3 and os.path.exists(sys.argv[3]) else []
lock = open("/tmp/omniroute-ask.lock", "w"); fcntl.flock(lock, fcntl.LOCK_EX)  # 同時に1件だけ
def once(msgs):
    body = json.dumps({"model": f"{PROV}/{MODEL}", "messages": msgs, "stream": False}).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/v1/chat/completions", data=body, headers={"content-type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r: code, data = r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: code, data = e.code, {"error": e.read()[:400].decode("utf-8", "replace")}
    except Exception as e: code, data = 0, {"error": f"{type(e).__name__}: {e}"[:400]}
    return code, round(time.time() - t0, 2), data
with open(src, encoding="utf-8") as f, open(dst, "w", encoding="utf-8") as out:
    for line in f:
        if not line.strip(): continue
        job = json.loads(line); rid = job.get("id", "")
        hits = check(job.get("prompt", "") + "\n" + job.get("system", ""), extra)
        if hits: out.write(json.dumps({"id": rid, "http": None, "error": "送らなかった: " + "・".join(hits)}, ensure_ascii=False) + "\n"); continue
        msgs = ([{"role": "system", "content": job["system"]}] if job.get("system") else []) + [{"role": "user", "content": job["prompt"]}]
        tries = 0
        while True:
            tries += 1; code, sec, data = once(msgs)
            if code == 200 or tries > RETRIES or code in (400, 401, 403, 404): break  # 決まって断られる形はやり直しても同じなので待たない
            time.sleep(WAIT)
        rec = {"id": rid, "http": code, "seconds": sec, "tries": tries, "model": data.get("model", MODEL) if isinstance(data, dict) else MODEL}
        try: rec["text"] = data["choices"][0]["message"]["content"]
        except Exception: rec["error"] = str(data.get("error", data))[:400] if isinstance(data, dict) else str(data)[:400]
        out.write(json.dumps(rec, ensure_ascii=False) + "\n"); out.flush()
