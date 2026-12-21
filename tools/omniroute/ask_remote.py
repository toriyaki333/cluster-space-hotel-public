#!/usr/bin/env python3
"""Claude のセッションから下請けに出す入口(指示 20261222062500190)。
 1) 送る前に content_guard で見張る(外の言葉の一覧 = リポジトリに書かない私的な言葉)
 2) 依頼をまとめて1つの鍵つきファイル tools/omniroute/req/<番号>.enc にし、今のブランチ(claude/…)に push.sh で push する
    → Actions の omniroute-ask が動く(この連携では Actions を API で起こせず、成果物も取り出せないため、git で運ぶ)
 3) 同じブランチに返事 tools/omniroute/ans/<番号>.md・.enc が来るのを待ち、外に置いた鍵で開けて表示する
使い方: python3 tools/omniroute/ask_remote.py 入力.jsonl [出力.jsonl]   (公開用リポジトリの作業場で)
入力: 1行1件 {"id": "...", "prompt": "...", "system": "(なくてよい)"}"""
import json, os, subprocess, sys, time
here = os.path.dirname(os.path.abspath(__file__)); repo = os.path.dirname(os.path.dirname(here)); sys.path.insert(0, here)
from content_guard import check
K = os.environ.get("OMNI_KEYS", "/mnt/project-files/omniroute")
PRIVATE_TERMS, ANSWER_KEY, INPUT_KEY = f"{K}/private-terms.txt", f"{K}/answer_key.pem", f"{K}/input-key.txt"
git = lambda *a, **k: subprocess.run(["git", "-C", repo, *a], check=True, capture_output=True, **k).stdout
src = sys.argv[1]; dst = sys.argv[2] if len(sys.argv) > 2 else None
extra = [l.strip() for l in open(PRIVATE_TERMS, encoding="utf-8") if l.strip() and not l.startswith("#")] if os.path.exists(PRIVATE_TERMS) else []
jobs = [json.loads(l) for l in open(src, encoding="utf-8") if l.strip()]
for j in jobs:
    h = check(j.get("prompt", "") + "\n" + j.get("system", ""), extra)
    if h: sys.exit(f"止める: 件 {j.get('id')} に {'・'.join(h)}。送らない")
br = git("rev-parse", "--abbrev-ref", "HEAD").decode().strip()
if not br.startswith("claude/"): sys.exit(f"止める: claude/ のブランチで動かす(今 {br})")
req = time.strftime("%Y%m%d%H%M%S") + f"-{os.getpid()}"; rel = f"tools/omniroute/req/{req}.enc"
os.makedirs(os.path.join(repo, "tools/omniroute/req"), exist_ok=True)
plain = "\n".join(json.dumps(j, ensure_ascii=False) for j in jobs).encode()
subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-pass", f"file:{INPUT_KEY}", "-out", os.path.join(repo, rel)], input=plain, check=True)
# 依頼の行を docs/worklog.md に足す(tools/ を変えた push には行が要る。中身は書かない)
wl = os.path.join(repo, "docs/worklog.md"); now = subprocess.run(["date", "+%Y-%m-%d %H:%M"], env={**os.environ, "TZ": "Asia/Tokyo"}, capture_output=True, text=True).stdout.strip()
open(wl, "a", encoding="utf-8").write(f"- {now} [OmniRoute] 下請けの依頼 {len(jobs)} 件を送った({rel}、鍵つき)。返事は tools/omniroute/ans/{req}.md\n")
git("add", rel, "docs/worklog.md"); git("-c", "user.name=Claude", "-c", "user.email=noreply@anthropic.com", "commit", "-q", "-m", f"OmniRoute の下請けの依頼 {req}(鍵つき)")
t0 = time.time(); p = subprocess.run(["sh", os.path.join(repo, "tools/selftest/push.sh"), "origin", br], capture_output=True, text=True)
print(p.stdout.strip().splitlines()[-1] if p.stdout.strip() else p.stderr[-300:])
if p.returncode: sys.exit("止める: 依頼を push できない")
ans = f"tools/omniroute/ans/{req}"
for _ in range(100):
    time.sleep(15)
    subprocess.run(["git", "-C", repo, "fetch", "-q", "origin", br], capture_output=True)
    if subprocess.run(["git", "-C", repo, "cat-file", "-e", f"origin/{br}:{ans}.md"], capture_output=True).returncode == 0: break
else: sys.exit(f"止める: 25 分で返事が来ない(依頼 {req})")
print(f"返事まで {round(time.time() - t0)} 秒(push から)")
print(git("show", f"origin/{br}:{ans}.md").decode())
subprocess.run(["git", "-C", repo, "pull", "-q", "--rebase", "--autostash", "origin", br], capture_output=True)
try: enc, kenc = git("show", f"origin/{br}:{ans}.enc"), git("show", f"origin/{br}:{ans}.key.enc")
except subprocess.CalledProcessError: sys.exit("返事の中身なし(キー待ち・鍵待ちか、起こす前に止まった。上の表を見る)")
k = subprocess.run(["openssl", "pkeyutl", "-decrypt", "-inkey", ANSWER_KEY, "-pkeyopt", "rsa_padding_mode:oaep", "-pkeyopt", "rsa_oaep_md:sha256"], input=kenc, capture_output=True, check=True).stdout
kf = f"/tmp/omni-k-{os.getpid()}"; open(kf, "wb").write(k)
out = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-pass", f"file:{kf}"], input=enc, capture_output=True, check=True).stdout.decode(); os.remove(kf)
if dst: open(dst, "w", encoding="utf-8").write(out)
for l in out.splitlines():
    d = json.loads(l); print(f"[{d.get('id')}] HTTP {d.get('http')} {d.get('seconds')} 秒 {d.get('tries')} 回: {d.get('text') or d.get('error')}")
