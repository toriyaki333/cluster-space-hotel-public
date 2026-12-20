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
# --branch: 予約表の候補を公開用のブランチに送る(2026-12-20 指示 20261220103700111: 非公開側の Actions が月の上限で止まり、予約表を公開用で回す)。
#   親は公開用の main(その時の写し)なので、公開用の world-queue が候補に main を取り込んでも食い違わない。先に main の写しを送ってから使う
branch = sys.argv[sys.argv.index("--branch") + 1] if "--branch" in sys.argv else "main"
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
# 2026-12-15 指示 20261215141000094(ユーザー「送り込みと洗い直しに時間がかかるのは仕方ないことで、改善できないの？」):
#   1) 過去の回の画は送らない: docs/debug/floors・ci の画(jpg・png・exr)は一番新しい回の物だけ残す(最初の写し 293 MB のうち 211 MB が過去の画だった)。文の記録は残す。
OLD_IMG = (".jpg", ".jpeg", ".png", ".exr", ".hdr")
dropped = 0
for kind in ("floors", "ci"):
    base = os.path.join(out, "docs", "debug", kind)
    if not os.path.isdir(base): continue
    runs = [d for d in os.listdir(base) if re.match(r"\d{4}-\d{2}-\d{2}-", d) and os.path.isdir(os.path.join(base, d))]
    # 一番新しい回 = 作業用のリポジトリでそのフォルダを最後に変えた commit の時刻(r の番号は workflow ごとに別なので使わない)
    when = lambda d: int(subprocess.run(["git", "-C", repo, "log", "-1", "--format=%ct", "--", f"docs/debug/{kind}/{d}"], capture_output=True, text=True).stdout.strip() or 0)
    keep = max(runs, key=when) if runs else ""
    for d in runs:
        if d == keep: continue
        for dd, _, ns in os.walk(os.path.join(base, d)):
            for nm in ns:
                if nm.lower().endswith(OLD_IMG): os.remove(os.path.join(dd, nm)); dropped += 1
print(f"写し: 元 {head}、cluster の ID を置き換えたファイル {n} 個、公開用の印 tools/publish/PUBLIC を置いた、過去の回の画 {dropped} 個は送らない", flush=True)
#   2) 前に見張りを通した中身と同じファイルは洗い直さない(tools/publish/verified.py。見張りが変われば全部洗う)
sys.dont_write_bytecode = True; sys.path.insert(0, here); import verified
guard = os.path.join(repo, "tools/selftest/privacy_guard.py"); gsha = verified.sha(guard)
H = verified.tree_hashes(out); scan = verified.to_scan(H, verified.load(), gsha)
if not scan: print(f"前に確かめた中身と同じ(tree {verified.tree_id(H)[:12]})。洗い直しは飛ばす")
else:
    lst = os.path.join(os.path.dirname(out), os.path.basename(out) + ".scan.txt"); open(lst, "w", encoding="utf-8").write("\n".join(scan))
    print(f"洗うファイル {len(scan)} 個(全 {len(H)} 個のうち、前に通った中身と違う物)", flush=True)
    g = subprocess.run([sys.executable, "-I", guard, out, "--public"] + (["--only", lst] if len(scan) < len(H) else []))
    if g.returncode: sys.exit("止める: 写しに公開しない物が残っている")
    verified.save(H, gsha)
#   3) 送るのは前の写しとの差だけ: 公開用の main(1 つ前の写し)の上に commit を足す。git が持っていない物だけ送る(強制の push をしない)
if push:
    env = dict(os.environ, GIT_AUTHOR_NAME="space-hotel", GIT_AUTHOR_EMAIL="space-hotel@users.noreply.github.com",
               GIT_COMMITTER_NAME="space-hotel", GIT_COMMITTER_EMAIL="space-hotel@users.noreply.github.com")
    git = lambda *c, **k: subprocess.run(["git", "-C", out] + list(c), env=env, **k)
    git("init", "-q", "-b", "main", check=True); git("remote", "add", "origin", push, check=True)
    # 前の写しは木だけ取る(中身の blob は取らない。293 MB を落とさずに、どれが向こうにあるかだけ分かる)
    has = git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", "main").returncode == 0
    if has: git("reset", "-q", "--mixed", "FETCH_HEAD", check=True)
    # 2026-12-20 指示 20261220103700111: 公開用で予約表が回ると、公開用の main に結果が足される。戻さずに main を写すと消えるので止める(tools/publish/pull_back.py)
    if has and branch == "main":
        top = git("log", "-1", "--format=%H%n%s", "FETCH_HEAD", capture_output=True, text=True).stdout.split("\n")
        pf = os.path.join(repo, "tools", "publish", "pulled.txt"); pulled = open(pf).read().strip() if os.path.exists(pf) else ""
        if not top[1].startswith("宇宙ホテル 公開用の写し") and top[0] != pulled:
            sys.exit(f"止める: 公開用の main に写しの後の commit がある({top[0][:7]})。先に python3 tools/publish/pull_back.py {push} で戻す")
    git("add", "-A", check=True)
    if has and git("-c", "diff.renames=false", "diff", "--cached", "--quiet").returncode == 0: print("公開用と中身が同じ。送る物は無い"); sys.exit(0)
    git("commit", "-q", "-m", f"宇宙ホテル 公開用の写し(作業用の {head} から{'' if branch == 'main' else '、予約表の候補 ' + branch}) [skip ci]", check=True)
    git("push", "origin", f"HEAD:refs/heads/{branch}", check=True)
    print("push した(前の写しとの差だけ)。公開の切り替えはユーザーが押す" if has else "push した(最初の写し)。公開の切り替えはユーザーが押す")
