# 本人に聞かせる用の形を作る(2026-12-22 指示 20261222081900197: iPhone の Claude Duet は .ogg も .m4a も鳴らせず、本人が曲を聞けなかった)。
# フォルダの中の .ogg ごとに同じ名前の .mp3(128k、ステレオ 44.1 kHz)を作り、全部を <audio controls> で並べた index.html を置く。
# BGM を作る・候補を出す道具は ogg を出したら必ずこれを呼ぶ(tools/selftest/bgm_listen_check.py が .mp3 と index.html の無い ogg、呼ばない道具で止まる)。
# 使い方: python3 tools/bgm/listen.py <ogg のあるフォルダ> [ページの題] [置く所(無ければ同じフォルダ。Assets の ogg は docs/debug/bgm/listen へ)]
#   名前の説明は、同じフォルダの README.md の表(| 名前 | … |)か <名前>.ogg.json の "name" から取る(無ければファイル名)
import html, json, os, re, subprocess, sys

def make(d, title="宇宙ホテルの BGM(聞く用)", to=None):
    to = to or d; os.makedirs(to, exist_ok=True)
    oggs = sorted(f for f in os.listdir(d) if f.endswith(".ogg") and f != "src.ogg")
    if not oggs: sys.exit(f"{d}: ogg が無い")
    names = {}
    rd = os.path.join(d, "README.md")
    if os.path.exists(rd):
        for l in open(rd, encoding="utf-8"):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            if len(c) >= 2 and c[0] and not c[0].startswith("-") and c[0] != "名前": names[c[0]] = re.sub(r"^\[?File:|\.(ogg|oga|flac|wav|mp3)\b.*$", "", c[1]).strip()   # Commons のファイル名から「File:」と拡張子より後を外す
    rows = []
    for f in oggs:
        base = f[:-4]; mp3 = base + ".mp3"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(d, f), "-ac", "2", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", os.environ.get("LISTEN_BITRATE", "128k"), os.path.join(to, mp3)], check=True)
        jp = next((x for x in (os.path.join(d, f + ".json"), os.path.join(to, "..", f + ".json")) if os.path.exists(x)), ""); label = names.get(base) or (json.load(open(jp, encoding="utf-8")).get("name") if jp else "") or base
        rows.append(f'<section><h2>{html.escape(label)}</h2><audio controls preload="none" src="{html.escape(mp3)}"></audio></section>')
    page = ('<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{html.escape(title)}</title><style>body{{font-family:sans-serif;max-width:640px;margin:2em auto;padding:0 1em}}audio{{width:100%}}section{{margin:1.5em 0}}</style></head>\n'
            f'<body><h1>{html.escape(title)}</h1>\n' + "\n".join(rows) + "\n</body></html>\n")
    open(os.path.join(to, "index.html"), "w", encoding="utf-8").write(page)
    print(f"聞く用: {to} に mp3 {len(oggs)} 本と index.html")

if __name__ == "__main__":
    make(sys.argv[1], *(sys.argv[2:4]))
