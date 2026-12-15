# 公開用の写しを作る(2026-12-15 指示 20261215125900090、ユーザー「ワールドの話だけは公開でいいよ」「他のこうどうきろくとかは絶対こうかいしたらあかんよ」)。
# 作業用のこのリポジトリは非公開のまま。履歴を書き換えても古い commit は番号で開け、回のページからも飛べる(GitHub の資料
#   https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)ので、
#   公開するのは今のファイルの写しを 1 つの commit にした物だけにする。
# すること: git archive で今の commit を出す → cluster の ID を sha256 の頭 12 文字に置き換える → 公開用の印 tools/publish/PUBLIC を置き、
#   upload.env を UPLOAD=0 に → privacy_guard --public が通らなければ止める。workflows は残し、公開用で回す(公開なら分が無料)。
# 使い方: python3 tools/publish/snapshot.py <出すフォルダ> [--push <公開用リポジトリの URL>]
#   --push は、ユーザーが公開用のリポジトリを作ると決めた後だけ。公開の切り替えはユーザーが GitHub の画面で押す。
import sys, os, re, io, hashlib, shutil, subprocess, tarfile, zipfile
here = os.path.dirname(os.path.abspath(__file__)); repo = os.path.dirname(os.path.dirname(here))
out = os.path.abspath(sys.argv[1]); push = sys.argv[sys.argv.index("--push") + 1] if "--push" in sys.argv else None
if os.path.exists(out) and os.listdir(out): sys.exit(f"{out} が空でない(上書きしない)")
os.makedirs(out, exist_ok=True)
head = subprocess.run(["git", "-C", repo, "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
tar = subprocess.run(["git", "-C", repo, "archive", "--format=tar", "HEAD"], capture_output=True, check=True).stdout
with tarfile.open(fileobj=io.BytesIO(tar)) as t: t.extractall(out, filter="data")
ID = re.compile(rb"\b(venue|group)_([0-9a-f]{20,})")
def hid(m): return m.group(1) + b"#" + hashlib.sha256(m.group(0)).hexdigest()[:12].encode()
n = 0
for d, _, ns in os.walk(out):
    for name in ns:
        p = os.path.join(d, name); b = open(p, "rb").read()
        if b"\0" in b[:8000] or not ID.search(b): continue
        open(p, "wb").write(ID.sub(hid, b)); n += 1
# 2026-12-15 指示 20261215141000092(コーディネーター: 公開にする目的は GitHub の回の分を無料にすること): workflows は残し、公開用で回す。
#   ただし最初の push は [skip ci](公開の切り替えと Secrets の前は非公開なので、回すと分を使う)。上げる(cluster-upload)は公開用では止まる。
open(os.path.join(out, "tools", "publish", "PUBLIC"), "w").write(
    "公開用のリポジトリの印。selftest と tools/hooks/pre-commit が privacy_guard --public を通し、cluster-upload は上げない。\n")
ue = os.path.join(out, "tools", "cluster", "upload.env")
if os.path.exists(ue):
    t = open(ue).read(); open(ue, "w").write(re.sub(r"(?m)^UPLOAD=1$", "UPLOAD=0", t))   # 読んでから書く(先に開くと空になる)
print(f"写し: 元 {head}、cluster の ID を置き換えたファイル {n} 個、公開用の印 tools/publish/PUBLIC を置いた")
g = subprocess.run([sys.executable, "-I", os.path.join(repo, "tools/selftest/privacy_guard.py"), out, "--public"])
if g.returncode: sys.exit("止める: 写しに公開しない物が残っている")
if push:
    env = dict(os.environ, GIT_AUTHOR_NAME="space-hotel", GIT_AUTHOR_EMAIL="space-hotel@users.noreply.github.com",
               GIT_COMMITTER_NAME="space-hotel", GIT_COMMITTER_EMAIL="space-hotel@users.noreply.github.com")
    for c in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", f"宇宙ホテル 公開用の写し(作業用の {head} から) [skip ci]"],
              ["push", "-f", push, "main"]):
        subprocess.run(["git", "-C", out] + c, env=env, check=True)
    print("push した(1 つの commit だけ)。公開の切り替えはユーザーが押す")
