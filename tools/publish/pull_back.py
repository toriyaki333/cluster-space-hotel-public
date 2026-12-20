#!/usr/bin/env python3
# 公開用で回った予約表の結果を、作業用(このリポジトリ)の main に戻す(2026-12-20 指示 20261220103700111)。
# なぜ: 予約表は公開用の world-queue で回す(非公開側の Actions が月の上限で止まったため)。公開用の main には、取り込んだ直し・要約・予約表の行・worklog が
#   GitHub Actions から足される。snapshot.py は作業用の今の木で公開用の main を置き換えるので、戻さずに写すと、公開用で足された物が消える。
# すること: 公開用の main で、一番新しい写しの commit(「宇宙ホテル 公開用の写し」)からの差を取り、このリポジトリに git apply -3 で当てる。
#   公開用の印(tools/publish/PUBLIC)と upload.env は戻さない。当てたら、戻した所までの公開用の commit を tools/publish/pulled.txt に書く
#   (snapshot.py は、公開用の main が写しの commit でも pulled.txt の commit でもない時、戻し忘れとして止まる)。
# 使い方: python3 tools/publish/pull_back.py <公開用の URL>   (当てた後の commit と push は、いつもの push.sh で)
import os, sys, subprocess, tempfile
here = os.path.dirname(os.path.abspath(__file__)); repo = os.path.dirname(os.path.dirname(here))
url = sys.argv[1]
PREFIX = "宇宙ホテル 公開用の写し"
SKIP = ["tools/publish/PUBLIC", "tools/cluster/upload.env", "tools/publish/pulled.txt"]
d = tempfile.mkdtemp(prefix="pull-back-")
run = lambda *c, **k: subprocess.run(list(c), check=True, capture_output=True, text=True, **k).stdout
run("git", "clone", "-q", "--filter=blob:none", "--single-branch", "-b", "main", url, d)
head = run("git", "-C", d, "rev-parse", "HEAD").strip()
base = run("git", "-C", d, "log", "-1", "--format=%H", "--fixed-strings", f"--grep={PREFIX}", "HEAD").strip()
if not base: sys.exit("公開用に写しの commit が見つからない")
pf = os.path.join(repo, "tools/publish/pulled.txt")
if head == base or (os.path.exists(pf) and open(pf).read().strip() == head): print("戻す物は無い"); sys.exit(0)
diff = subprocess.run(["git", "-C", d, "diff", "--binary", base, head, "--", "."] + [f":(exclude){p}" for p in SKIP],
                      check=True, capture_output=True).stdout
if diff:
    a = subprocess.run(["git", "-C", repo, "apply", "-3", "--whitespace=nowarn"], input=diff, capture_output=True)
    if a.returncode:
        sys.stderr.write(a.stderr.decode(errors="replace")); sys.exit("止める: 当たらない所がある(食い違いを直してから、もう一度)")
n = len([l for l in run("git", "-C", d, "diff", "--name-only", base, head).splitlines() if l not in SKIP])
open(pf, "w").write(head + "\n")
print(f"戻した: 公開用 {base[:7]}..{head[:7]} のファイル {n} 個。tools/publish/pulled.txt に {head[:7]}。commit と push は push.sh で")
