# 花瓶のライラックの写真を Wikimedia Commons から1枚選ぶ(CC0 か Public domain だけ。作者・ライセンス・元のページを ai_log に残す)。
# 2026-12-27: TRELLIS・FLUX の公開 Space は GitHub の機械からだと ZeroGPU の枠が 0(「You have exceeded your ZeroGPU quota」)で使えなかったので、
#   画は写真から、形は TripoSR(MIT、CPU で動く)で作る(指示 20261227115600258)
import json, sys, os, urllib.request, urllib.parse
O = sys.argv[1]; os.makedirs(O, exist_ok=True); log = open(os.path.join(O, "ai_log.txt"), "a", encoding="utf-8")
def L(*a): print(*a); print(*a, file=log); log.flush()
UA = {"User-Agent": "space-hotel-world-tools/1.0 (GitHub Actions)"}
ok = []
# 名前を決めた写真(LILAC_TITLE)は、検索の並びが変わっても選べるよう、その名前で直接読む(r6: 検索の言葉を足して候補の並びが変わり、決めた写真が外れた)
T0 = os.environ.get("LILAC_TITLE")
if T0:
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "titles": T0, "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1024})
    for p in json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60)).get("query", {}).get("pages", {}).values():
        ii = (p.get("imageinfo") or [{}])[0]; md = ii.get("extmetadata", {}); lic = md.get("LicenseShortName", {}).get("value", "")
        if any(k in lic.lower() for k in ("cc0", "public domain", "pd")): ok.append(("名前で", p["title"], lic, md.get("Artist", {}).get("value", "")[:120], ii.get("descriptionurl"), ii.get("thumburl") or ii.get("url")))
for q in ([] if ok else os.environ.get("LILAC_QUERIES", "lilac vase|lilacs in a vase|Syringa vulgaris vase|lilac bouquet|Flieder Vase|Syringa vulgaris flowers|lilac flowers").split("|")):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search", "gsrsearch": q + " filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 40,
        "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1024})
    j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
    for p in sorted(j.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99)):
        ii = (p.get("imageinfo") or [{}])[0]; md = ii.get("extmetadata", {}); lic = md.get("LicenseShortName", {}).get("value", "")
        if not any(k in lic.lower() for k in ("cc0", "public domain", "pd")): continue
        # 写真だけ(撮った日時の EXIF がある物)。絵(r2 で Van Gogh の静物画を選んだ)・図は外す
        # 写真だけ: 絵(r2 で Van Gogh の静物画を選んだ)・図は名前と説明で外す。r3 は撮った日時(EXIF)まで求めて 0 枚になったので外した
        desc = (p["title"] + " " + md.get("ImageDescription", {}).get("value", "") + " " + md.get("Categories", {}).get("value", "")).lower()
        if any(w in desc for w in ("gogh", "painting", "gemälde", "still life", "drawing", "illustration", "manet", "renoir", "monet", "oil on")): continue
        if not any(w in desc for w in ("lilac", "syringa", "flieder", "lila")): continue
        ok.append((q, p["title"], lic, md.get("Artist", {}).get("value", "")[:120], ii.get("descriptionurl"), ii.get("thumburl") or ii.get("url")))
    if len(ok) >= 3: break
L("候補(CC0・Public domain):"); [L(" -", x[1], x[2], x[4]) for x in ok]
if not ok: L("止まった: CC0・Public domain の写真が無い"); sys.exit(1)
T = os.environ.get("LILAC_TITLE"); pick = [x for x in ok if x[1] == T] if T else ok
if not pick: L("止まった: 決めた写真が候補に無い:", T); sys.exit(1)
q, t, lic, art, page, url = pick[0]
open(os.path.join(O, "photo.jpg"), "wb").write(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read())
L("選んだ写真:", t, "・", lic, "・作者", art, "・", page)
