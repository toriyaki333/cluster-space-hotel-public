# 曲の本物の演奏の録音と、ロビーの空気の音を、使ってよい条件の物だけ探して取る道具(2026-12-22 指示 20261222135700205 本人
#   「音質悪いなぁ フリーノベルゲームみたいな音質」「生演奏みたいな音質がいい」「ホテルのロビーっぽくしてくれ」「ゲームの、じゃなくてさ」)。
# 探す所: Wikimedia Commons(API の検索)と archive.org(advancedsearch)。残すのは権利がパブリックドメイン・CC0・CC BY の物だけ
#   (SA・NC・ND と、権利の書いていない物は落とす)。取れた物ごとに長さ・サンプリング・高い音の割合(古い録音は 5 kHz 以上がほぼ 0)を測り、
#   頭の 90 秒を聞く用に ogg にして listen.py で mp3(256k)と index.html を作る。表は <出力>/README.md と found.json
# 使い方(GitHub の機械で。手元からは届かない): python3 tools/bgm/find_recordings.py <出力フォルダ>
import json, os, re, subprocess, sys, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loudness import measure
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); TMP = "/tmp/found"; os.makedirs(TMP, exist_ok=True)
UA = {"User-Agent": "space-hotel-bgm/1.0 (world build tool)"}
MUSIC = ['"clair de lune" debussy', '"claire de lune"', 'debussy "suite bergamasque"']
AMB = ["hotel lobby ambience", "restaurant ambience", "cafe ambience", "lobby ambience", "room tone"]
def get(url, t=60): return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t).read()
def lic_ok(s):
    # パブリックドメイン・CC0・CC BY だけ。CC の URL は /licenses/ の後ろの種類(by・by-sa・by-nc…)で見分ける
    s = (s or "").lower().strip(); m = re.search(r"/licenses/([a-z-]+)/", s)
    if m: return m.group(1) == "by"
    if "publicdomain" in s or re.fullmatch(r"public domain|pd.*|cc0.*|cc-zero", s): return True
    return bool(re.fullmatch(r"cc[ -]by[ -][\d.]+", s))
found = []
def commons(q, kind):
    p = urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": q + " filetype:audio", "srnamespace": 6, "srlimit": 30, "format": "json"})
    for h in json.loads(get("https://commons.wikimedia.org/w/api.php?" + p))["query"]["search"]:
        t = h["title"]; q2 = urllib.parse.urlencode({"action": "query", "titles": t, "prop": "imageinfo", "iiprop": "url|extmetadata|size", "format": "json"})
        pg = next(iter(json.loads(get("https://commons.wikimedia.org/w/api.php?" + q2))["query"]["pages"].values()))
        if "imageinfo" not in pg: continue
        i = pg["imageinfo"][0]; m = i["extmetadata"]; g = lambda k: re.sub("<[^>]+>", "", m.get(k, {}).get("value", "")).strip()
        found.append({"kind": kind, "src": "commons", "title": t, "page": i.get("descriptionurl", ""), "url": i["url"], "license": g("LicenseShortName"), "author": g("Artist")[:100], "bytes": i.get("size", 0)})
def archive(q, kind):
    p = urllib.parse.urlencode({"q": f'({q}) AND mediatype:audio AND licenseurl:*', "fl[]": ["identifier", "title", "creator", "licenseurl", "date"], "rows": 40, "output": "json"}, doseq=True)
    for d in json.loads(get("https://archive.org/advancedsearch.php?" + p))["response"]["docs"]:
        try: md = json.loads(get(f"https://archive.org/metadata/{d['identifier']}"))
        except Exception: continue
        fs = [f for f in md.get("files", []) if re.search(r"\.(flac|wav|ogg|mp3)$", f["name"], re.I) and ("clair" in f["name"].lower() or kind == "amb" or len(md.get("files", [])) < 12)]
        fs.sort(key=lambda f: ({"flac": 0, "wav": 1, "ogg": 2, "mp3": 3}[f["name"].rsplit(".", 1)[1].lower()], -int(f.get("size", 0) or 0)))
        for f in fs[:1]:
            found.append({"kind": kind, "src": "archive.org", "title": f"{d.get('title', '')} / {f['name']}", "page": f"https://archive.org/details/{d['identifier']}",
                          "url": f"https://archive.org/download/{d['identifier']}/{urllib.parse.quote(f['name'])}", "license": d.get("licenseurl", ""), "author": str(d.get("creator", ""))[:100],
                          "bytes": int(f.get("size", 0) or 0), "date": str(d.get("date", ""))})
for q in MUSIC:
    for fn in (commons, archive):
        try: fn(q, "music")
        except Exception as e: print("探せなかった", fn.__name__, q, e)
for q in AMB:
    for fn in (commons, archive):
        try: fn(q, "amb")
        except Exception as e: print("探せなかった", fn.__name__, q, e)
seen, rows, n = set(), [], 0
for f in found:
    if f["url"] in seen: continue
    seen.add(f["url"]); f["使える"] = lic_ok(f["license"]); f["理由"] = "" if f["使える"] else "権利が合わない・書いていない"
    if f["使える"] and f["kind"] == "music" and not re.search(r"clair|bergamasque", f["title"], re.I): f["使える"], f["理由"] = False, "曲名が違う"
    if f["使える"] and f["bytes"] and f["bytes"] > 300e6: f["使える"], f["理由"] = False, "大きすぎる(300 MB 超)"
    if f["使える"] and n < 14:
        try:
            raw = os.path.join(TMP, f"raw{n}"); open(raw, "wb").write(get(f["url"], 300))
            pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=sample_rate,channels,bit_rate", "-of", "json", raw], capture_output=True, text=True).stdout)
            f["seconds"] = round(float(pr["format"]["duration"])); f["sample_rate"] = int(pr["streams"][0]["sample_rate"]); f["channels"] = pr["streams"][0]["channels"]
            if f["kind"] == "music" and f["seconds"] < 90: f["使える"], f["理由"] = False, "短すぎる(90 秒未満)"
            else:
                base = f"{f['kind']}{n:02d}"; ogg = os.path.join(TMP, base + ".ogg"); f["file"] = base
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-t", "90", "-af", "afade=t=out:st=86:d=4", "-ar", "44100", "-ac", "2", "-c:a", "libvorbis", "-q:a", "7", ogg], check=True)
                f["measure"] = measure(ogg); n += 1
        except Exception as e: f["使える"], f["理由"] = False, f"取れない: {str(e)[:60]}"
    rows.append(f)
json.dump(rows, open(os.path.join(OUT, "found.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
md = ["# 本物の演奏の録音とロビーの空気の音(指示 20261222135700205)\n", "権利はパブリックドメイン・CC0・CC BY だけ使う。聞く用は頭の 90 秒。\n", "| 名前 | 中身 |", "|---|---|"]
md += [f"| {f['file']} | {'曲' if f['kind'] == 'music' else '空気'}: {f['title'][:70]}({f['license']}・{f.get('seconds', '?')} 秒) |" for f in rows if f.get("file")]
md += ["", "| 種類 | 題 | 権利 | 作者 | 長さ秒 | Hz | 5 kHz 以上 % | 結果 | 出典 |", "|---|---|---|---|---|---|---|---|---|"]
md += [f"| {f['kind']} | {f['title'][:60]} | {f['license'][:40]} | {f['author'][:30]} | {f.get('seconds', '')} | {f.get('sample_rate', '')} | {f.get('measure', {}).get('hi5k_pct', '')} | {f.get('file') or f['理由']} | {f['page']} |" for f in rows]
open(os.path.join(TMP, "README.md"), "w", encoding="utf-8").write("\n".join(md[:4 + n]) + "\n"); open(os.path.join(OUT, "README.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
print("\n".join(md))
if n: subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "listen.py"), TMP, "本物の演奏とロビーの空気の音(聞く用)", OUT], check=True)
