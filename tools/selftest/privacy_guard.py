# 公開してよいのはワールドの話だけ(2026-12-15 指示 20261215125900090、ユーザー「他のこうどうきろくとかは絶対こうかいしたらあかんよ」)。
# リポジトリに入れない物: Claude Duet のクレジット額・プランの使用率(週%・5時間%)の記録、ユーザーの呼び名、claude.ai の URL、cluster のワールド・グループの ID。
# クレジットの記録は /mnt/project-files/space-hotel/credit-log.md(リポジトリの外、CREDIT_LOG で変えられる)に書く。
# cluster のワールド・グループの ID は、上げる道(tools/cluster/upload.env)に要るので非公開の作業用リポジトリには残し、
#   公開用の写し(tools/publish/snapshot.py)で sha256 の頭 12 文字に置き換える。--public でその写しを見る時だけ ID も探す。
# 使い方: python3 privacy_guard.py <リポジトリか写しのフォルダ> [--public]  見つかれば 1 で終わる(ファイルと行を出し、中身は出さない)
import sys, os, re, subprocess, zipfile, io, hashlib
root = sys.argv[1]
PUBLIC = "--public" in sys.argv[2:]
# 呼び名はこのファイルにも書かない(2026-12-15 [道具] 公開用の写しの前の洗いで、ここに呼び名そのものが書いてあり公開に出るところだった)。
#   かなの2文字ずつの sha256 が NAME_SHA と同じなら呼び名とみなす。このファイルも見る(自分を外さない)。
NAME_SHA = "ed2db9d560e05fde6e12eda8065e0c7d22d5a0080535b2c107708a937e5ef90b"
KANA2 = re.compile(r"(?=([\u3041-\u30ff]{2}))")
class _Name:
    def search(self, line): return any(hashlib.sha256(m.group(1).encode()).hexdigest() == NAME_SHA for m in KANA2.finditer(line))
pats = [
    ("呼び名", _Name()),
    ("claude.ai の URL", re.compile(r"claude\.(ai|site)/(artifact|public|chat|project|messages)")),
    ("cluster の ID", re.compile(r"\b(venue|group)_[0-9a-f]{20,}")),
    ("プランの使用率", re.compile(r"(週|5\s*時間)\s*\d+(\.\d+)?\s*%")),
    ("クレジット額", re.compile(r"(クレジット|無料枠|usage_credit|額)[^\n]{0,40}\$\s?\d{2,}|\$\s?\d{2,}[^\n]{0,20}(クレジット|無料枠)")),
]
SKIP_LINE = re.compile(r"\[試し\]")   # selftest のわざと失敗させる見本の行(作り物の数)
if os.path.isdir(os.path.join(root, ".git")):
    files = subprocess.run(["git", "-C", root, "ls-files", "-z"], capture_output=True).stdout.split(b"\0")
else:   # 写しのフォルダ(git でない)は全部のファイル
    files = [os.path.relpath(os.path.join(d, n), root).encode() for d, _, ns in os.walk(root) for n in ns]
if not PUBLIC: pats = [x for x in pats if x[0] != "cluster の ID"]
# --only <一覧のファイル>: 一覧のファイルだけ洗う(公開用の写しで、前に通った中身と同じ物を飛ばす。tools/publish/verified.py)
if "--only" in sys.argv: files = [l.encode() for l in open(sys.argv[sys.argv.index("--only") + 1], encoding="utf-8").read().splitlines() if l]
bad = []
DOLLAR = re.compile(r"\$\s?(?!0\.)\d")   # 資料(.md・.txt)の $ の額はクレジットの記録とみなす(GitHub の単価のような 0. で始まる額は外れる)
# 2026-12-21: 仕組み図鑑(docs/mechanism-catalog.md)は公開側には仕組みの型の説明だけ。本人の言葉・チャットの記録・非公開側の中身が入ったら止める
CATALOG = re.compile(r"本人「|\u3093\u304a|channel_private|MEMORY\.md|world-making\.md|space-hotel-log|cmsg_|rules-gates\.md の(中身|表)|channel-log-archive")
def scan(name, text):
    doc = name.endswith((".md", ".txt"))
    if name.endswith("docs/mechanism-catalog.md"):
        for i, line in enumerate(text.splitlines(), 1):
            if CATALOG.search(line): bad.append(f"{name}:{i} 仕組み図鑑に本人の言葉・記録・非公開側の中身")
    for i, line in enumerate(text.splitlines(), 1):
        if SKIP_LINE.search(line): continue
        if doc and DOLLAR.search(line): bad.append(f"{name}:{i} クレジット額"); continue
        for lab, p in pats:
            if p.search(line): bad.append(f"{name}:{i} {lab}"); break
for f in files:
    if not f: continue
    f = f.decode()
    p = os.path.join(root, f)
    if f == "docs/credit-log.md": bad.append(f"{f} クレジットの記録はリポジトリの外(CREDIT_LOG)"); continue
    try: b = open(p, "rb").read()
    except OSError: continue
    if f.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            for n in z.namelist():
                if n.endswith((".txt", ".md", ".html", ".js", ".json", ".css")): scan(f"{f}!{n}", z.read(n).decode("utf-8", "replace"))
        continue
    if b"\0" in b[:8000]: continue
    scan(f, b.decode("utf-8", "replace"))
print("公開してよい物だけか:", ("見つかった " + str(len(bad)) + " か所: " + " / ".join(bad)) if bad else "使用量・呼び名・claude.ai の URL" + ("・cluster の ID" if PUBLIC else "") + " は無い")
sys.exit(1 if bad else 0)
