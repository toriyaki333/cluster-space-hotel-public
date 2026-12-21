# Poly Haven(CC0)から絵を取る(.github/workflows/fetch-texture.yml から呼ぶ)。2026-12-21 指示 20261221192600183。
# 接続先は api.polyhaven.com と dl.polyhaven.org(Poly Haven の配布元)だけ。ライセンスは CC0(https://polyhaven.com/license)。
# 使い方: python3 tools/textures/fetch.py <リポジトリ>   (tools/textures/want.txt の行を順に)
import json, os, sys, urllib.request
R = sys.argv[1]; OUT = os.path.join(R, "docs/textures"); os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "space-hotel-textures/1.0 (world build tool)"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
def j(u): return json.loads(get(u))
def ok_host(u): return u.startswith("https://dl.polyhaven.org/") or u.startswith("https://api.polyhaven.com/")
assets = None
for line in open(os.path.join(R, "tools/textures/want.txt"), encoding="utf-8"):
    w = line.split("#")[0].split()
    if len(w) != 2: continue
    if w[0] == "search":
        if assets is None: assets = j("https://api.polyhaven.com/assets?t=textures")
        word = w[1].lower(); rows = []
        for k, v in sorted(assets.items()):
            txt = " ".join([v.get("name", "")] + v.get("tags", []) + v.get("categories", [])).lower()
            if word in txt: rows.append(f"- {k}: {v.get('name')} / 種類 {', '.join(v.get('categories', []))} / タグ {', '.join(v.get('tags', [])[:10])} / https://polyhaven.com/a/{k}")
        open(os.path.join(OUT, f"search_{word}.md"), "w", encoding="utf-8").write(f"# Poly Haven の絵で「{word}」が名前・タグ・種類にある物({len(rows)} 個、CC0)\n\n" + "\n".join(rows) + "\n")
        print(f"search {word}: {len(rows)} 個")
    elif w[0] == "get":
        slug = w[1]; d = os.path.join(OUT, slug); os.makedirs(d, exist_ok=True)
        files = j(f"https://api.polyhaven.com/files/{slug}"); info = j(f"https://api.polyhaven.com/info/{slug}")
        key = next((k for k in ("Diffuse", "diffuse", "diff") if k in files), None)
        if key is None: sys.exit(f"{slug}: 色の絵が無い({list(files)[:10]})")
        u = files[key]["1k"]["jpg"]["url"]
        if not ok_host(u): sys.exit(f"{slug}: 知らない配布先 {u}")
        b = get(u); fn = f"{slug}_diff_1k.jpg"; open(os.path.join(d, fn), "wb").write(b)
        open(os.path.join(d, "README.md"), "w", encoding="utf-8").write(
            f"# {info.get('name', slug)}\n元の絵: Poly Haven「{info.get('name', slug)}」 作者 {', '.join(info.get('authors', {}))} https://polyhaven.com/a/{slug}\n"
            f"ライセンス: CC0(https://polyhaven.com/license)\n- {fn}: 配布元の 1k の色の絵のまま({len(b)} バイト、{u})\n")
        print(f"get {slug}: {len(b)} バイト")
