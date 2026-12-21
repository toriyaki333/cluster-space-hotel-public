#!/usr/bin/env python3
"""Claude のセッションから下請けに出す入口(指示 20261222062500190)。
 1) 送る前に content_guard で見張る(外の言葉の一覧 = リポジトリに書かない私的な言葉。既定は下の PRIVATE_TERMS)
 2) 公開用リポジトリの omniroute-ask(Actions)を1回だけ起こし、何件でもまとめて送る(1件ずつ順に投げる)
 3) 終わるのを待ち、鍵のかかった返事を取り、外に置いた鍵(ANSWER_KEY)で開けて表示する
使い方: python3 tools/omniroute/ask_remote.py 入力.jsonl [出力.jsonl]
入力: 1行1件 {"id": "...", "prompt": "...", "system": "(なくてよい)"}"""
import base64, gzip, io, json, os, subprocess, sys, time, zipfile
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from content_guard import check
REPO = os.environ.get("OMNI_REPO", "toriyaki333/cluster-space-hotel-public")
PRIVATE_TERMS = os.environ.get("OMNI_PRIVATE_TERMS", "/mnt/project-files/omniroute/private-terms.txt")
ANSWER_KEY = os.environ.get("OMNI_ANSWER_KEY", "/mnt/project-files/omniroute/answer_key.pem")
def gh(*a, raw=False):
    r = subprocess.run(["gh", "api", *a], capture_output=True)
    if r.returncode: sys.exit(f"止める: gh api {' '.join(a[:2])} が失敗 {r.stderr[:300]!r}")
    return r.stdout if raw else json.loads(r.stdout or b"null")
src = sys.argv[1]; dst = sys.argv[2] if len(sys.argv) > 2 else None
extra = [l.strip() for l in open(PRIVATE_TERMS, encoding="utf-8") if l.strip() and not l.startswith("#")] if os.path.exists(PRIVATE_TERMS) else []
jobs = [json.loads(l) for l in open(src, encoding="utf-8") if l.strip()]
for j in jobs:
    h = check(j.get("prompt", "") + "\n" + j.get("system", ""), extra)
    if h: sys.exit(f"止める: 件 {j.get('id')} に {'・'.join(h)}。送らない")
payload = base64.b64encode(gzip.compress("\n".join(json.dumps(j, ensure_ascii=False) for j in jobs).encode())).decode()
if len(payload) > 60000: sys.exit("止める: まとめた入力が大きすぎる(分ける)")
req = time.strftime("%Y%m%d%H%M%S") + f"-{os.getpid()}"; t0 = time.time()
gh("-X", "POST", f"repos/{REPO}/actions/workflows/omniroute-ask.yml/dispatches", "-f", "ref=main", "-f", f"inputs[req]={req}", "-f", f"inputs[jobs_gz_b64]={payload}", raw=True)
run = None
for _ in range(120):
    time.sleep(10 if run else 5)
    runs = gh(f"repos/{REPO}/actions/workflows/omniroute-ask.yml/runs?per_page=10")["workflow_runs"]
    run = next((r for r in runs if r.get("display_title", "").endswith(req)), None)
    if run and run["status"] == "completed": break
if not run or run["status"] != "completed": sys.exit(f"止める: 20分で終わらない(req {req})")
print(f"回: {run['html_url']} 結果: {run['conclusion']} 全体 {round(time.time() - t0)} 秒")
arts = gh(f"repos/{REPO}/actions/runs/{run['id']}/artifacts")["artifacts"]
if not arts: sys.exit("止める: 成果物が無い")
z = zipfile.ZipFile(io.BytesIO(gh(f"repos/{REPO}/actions/artifacts/{arts[0]['id']}/zip", raw=True)))
names = z.namelist()
for n in ("hosts-final.md", "times.env"):
    if n in names: print(z.read(n).decode())
if "answer.enc" not in names: sys.exit("返事なし(キー待ちか、起こす前に止まった。上の表を見る)")
k = subprocess.run(["openssl", "pkeyutl", "-decrypt", "-inkey", ANSWER_KEY, "-pkeyopt", "rsa_padding_mode:oaep", "-pkeyopt", "rsa_oaep_md:sha256"], input=z.read("answer.key.enc"), capture_output=True, check=True).stdout
kf = f"/tmp/omni-k-{os.getpid()}"; open(kf, "wb").write(k)
out = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-pass", f"file:{kf}"], input=z.read("answer.enc"), capture_output=True, check=True).stdout.decode(); os.remove(kf)
if dst: open(dst, "w", encoding="utf-8").write(out)
for l in out.splitlines():
    d = json.loads(l); print(f"[{d.get('id')}] HTTP {d.get('http')} {d.get('seconds')} 秒 {d.get('tries')} 回: {d.get('text') or d.get('error')}")
