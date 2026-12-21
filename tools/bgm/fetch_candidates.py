# ホテルらしいピアノの曲の候補を Wikimedia Commons から取り、権利を Commons の API で確かめ、聞く用の短い ogg を作る
# (2026-12-21 指示 20261221081600163・20261221081800164)。bgm-candidates.yml が GitHub の上で動かす(手元は Commons に届かない)。
# 残すのは録音の権利がパブリックドメイン・CC0・CC BY の物だけ。CC BY-SA・ND・NC やわからない物は落とし、理由を README に書く。
# 使い方: python3 tools/bgm/fetch_candidates.py tools/bgm/candidates.txt docs/bgm/candidates
import json, os, re, subprocess, sys, urllib.parse, urllib.request
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "space-hotel-bgm-candidates/1.0 (GitHub Actions)"}
OK = re.compile(r"^(Public domain|PD|CC0|CC BY \d)", re.I)
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
rows, lines = [], [l for l in open(SRC, encoding="utf-8") if l.strip() and not l.startswith("#")]
for l in lines:
    name, title = [x.strip() for x in l.split("|", 1)]
    q = urllib.parse.urlencode({"action": "query", "titles": title, "prop": "imageinfo", "iiprop": "extmetadata|url|mime|size", "format": "json"})
    p = list(json.loads(get("https://commons.wikimedia.org/w/api.php?" + q))["query"]["pages"].values())[0]
    if "imageinfo" not in p: rows.append((name, title, "見つからない", "", "", "")); continue
    i = p["imageinfo"][0]; m = i["extmetadata"]; g = lambda k: re.sub("<[^>]+>", "", m.get(k, {}).get("value", "")).strip()
    lic, who, page = g("LicenseShortName"), g("Artist")[:80], i.get("descriptionurl", "")
    if not OK.match(lic) or "SA" in lic or "ND" in lic or "NC" in lic: rows.append((name, title, lic, who, page, "権利が合わず落とした")); continue
    raw = os.path.join("/tmp", name + os.path.splitext(i["url"])[1]); open(raw, "wb").write(get(i["url"]))
    dst = os.path.join(OUT, name + ".ogg")
    # 聞く用: 頭から 75 秒・最後の 4 秒で消える・音量をそろえる(-16 LUFS)・ステレオ 44.1 kHz・Vorbis q4
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-t", "75", "-af", "loudnorm=I=-16:TP=-1.5,afade=t=out:st=71:d=4", "-ac", "2", "-ar", "44100", "-c:a", "libvorbis", "-q:a", "4", dst], check=True)
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", raw], capture_output=True, text=True).stdout.strip()
    rows.append((name, title, lic, who, page, f"残した(元の長さ {float(dur or 0):.0f} 秒、聞く用は頭の 75 秒)"))
with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8") as f:
    f.write("# ホテルらしいピアノの曲の候補(聞く用、指示 20261221081600163・00164)\n\n録音の権利は Wikimedia Commons の API(extmetadata の LicenseShortName)で読んだ物。CC BY は作者の表記が要る。\n\n")
    f.write("| 名前 | Commons のファイル | 録音の権利 | 作者(演奏) | 結果 |\n|---|---|---|---|---|\n")
    for r in rows: f.write(f"| {r[0]} | [{r[1]}]({r[4]}) | {r[2]} | {r[3]} | {r[5]} |\n")
print(open(os.path.join(OUT, "README.md"), encoding="utf-8").read())
# 本人に聞かせる用の mp3 と index.html(指示 20261222081900197、iPhone の Claude Duet は ogg を鳴らせない)
if any(f.endswith(".ogg") for f in os.listdir(OUT)): subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "listen.py"), OUT, "ホテルのピアノ曲の候補(聞く用)"], check=True)
if not any("残した" in r[5] for r in rows): sys.exit("残せる候補が無い")
