# 本人に聞かせる用の形の見張り(2026-12-22 指示 20261222081900197: iPhone の Claude Duet は .ogg も .m4a も鳴らせず、本人が曲を聞けなかった)。
#   ① BGM を作る・候補を出す道具(ogg を書く libvorbis がある .py・.js・workflow)は、tools/bgm/listen.py を呼ぶ
#   ② リポジトリの ogg には、同じ名前の .mp3 と、それを <audio controls> で鳴らす index.html がある
#      (docs の下は同じフォルダ、Assets の下は docs/debug/bgm/listen。Unity に音として読み込ませないため)
# 使い方: python3 -I tools/selftest/bgm_listen_check.py <リポジトリ>
import os, re, sys
R = sys.argv[1]; bad = []
for top in ("tools", ".github/workflows"):
    for dp, _, fs in os.walk(os.path.join(R, top)):
        for f in fs:
            p = os.path.join(dp, f); rel = os.path.relpath(p, R)
            if not f.endswith((".py", ".js", ".yml", ".sh")) or rel.startswith(("tools/selftest/", "tools/bgm/listen.py")): continue
            t = open(p, encoding="utf-8", errors="ignore").read()
            if "libvorbis" in t and "listen.py" not in t: bad.append(f"{rel}: ogg を作るのに listen.py(mp3 と index.html)を呼ばない")
for dp, ds, fs in os.walk(R):
    ds[:] = [d for d in ds if d not in (".git", "node_modules", "Library", ".ci")]
    for f in fs:
        if not f.endswith(".ogg") or f == "src.ogg": continue
        rel = os.path.relpath(os.path.join(dp, f), R); base = f[:-4]
        to = os.path.join(R, "docs/debug/bgm/listen") if rel.startswith("Assets/") else dp
        ix = os.path.join(to, "index.html")
        if not os.path.exists(os.path.join(to, base + ".mp3")): bad.append(f"{rel}: 聞く用の {base}.mp3 が無い(ogg だけで終わっている)")
        elif not os.path.exists(ix) or not re.search(r'<audio controls[^>]*src="%s\.mp3"' % re.escape(base), open(ix, encoding="utf-8").read()): bad.append(f"{rel}: index.html に {base}.mp3 の <audio controls> が無い")
print("聞く用の BGM: " + (" / ".join(bad) if bad else "ogg ごとに mp3 と index.html あり・作る道具は listen.py を呼ぶ"))
sys.exit(1 if bad else 0)
