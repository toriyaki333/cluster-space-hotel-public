# BGM をパブリックドメインのピアノの録音にする(2026-12-21 指示 20261221141200176 本人「曲はおすすめ(ジムノペディ1番)」= ジムノペディ1番)。
# 前の BGM(tools/audio/lobby_bgm.py の合成音)は本人「8ビットゲームみたいな音やめてね」「ピアノの音とかいれてね」(指示 00163・00164)で使わない。
# 1) Wikimedia Commons の API で録音の URL と権利(extmetadata の LicenseShortName)を読み、パブリックドメインでなければ止める
# 2) 曲を丸ごと(切らずに)使う。頭と終わりの無音を切り、終わりは最後の和音の消え際を 2 秒で、頭は 0.3 秒で 0 にし、くり返す時のつなぎ目で音がぶつっと切れないようにする
# 3) 音量を -18 LUFS にそろえ、ogg(Vorbis、モノラル)にする
# 4) つなぎ目を測る: 終わりの最後の音と頭の最初の音の差(seam_jump)・終わりと頭の 50 ms の大きさ(edge_rms)。seam_jump 0.04 以上か edge_rms 0.02 以上なら止める
# 使い方(GitHub の機械で。手元からは Commons に届かない): python3 tools/audio/piano_bgm.py <出力フォルダ> [名前 = gymnopedie]
import json, os, subprocess, sys, urllib.parse, urllib.request
import numpy as np
OUT = sys.argv[1]; NAME = sys.argv[2] if len(sys.argv) > 2 else "gymnopedie"; os.makedirs(OUT, exist_ok=True)
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
title = next(l.split("|", 1)[1].strip() for l in open(os.path.join(R, "tools/bgm/candidates.txt"), encoding="utf-8") if l.split("|")[0].strip() == NAME)
UA = {"User-Agent": "space-hotel-bgm/1.0 (world build tool)"}
q = urllib.parse.urlencode({"action": "query", "titles": title, "prop": "imageinfo", "iiprop": "url|extmetadata", "format": "json"})
info = next(iter(json.load(urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + q, headers=UA), timeout=60))["query"]["pages"].values()))["imageinfo"][0]
lic = info["extmetadata"].get("LicenseShortName", {}).get("value", "")
artist = info["extmetadata"].get("Artist", {}).get("value", "")
if lic.lower() not in ("public domain", "cc0"): sys.exit(f"権利がパブリックドメインでない: {lic}")
src = os.path.join(OUT, "src.ogg")
open(src, "wb").write(urllib.request.urlopen(urllib.request.Request(info["url"], headers=UA), timeout=300).read())
SR = 44100
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", str(SR), "-af", "loudnorm=I=-18:TP=-1.5:LRA=11", "-f", "f32le", "-"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, dtype=np.float32).copy()
env = np.abs(x); th = 10 ** (-50 / 20)
nz = np.flatnonzero(env > th); x = x[nz[0]:nz[-1] + 1]   # 頭と終わりの無音を切る
fi, fo = int(.3 * SR), int(2.0 * SR)
x[:fi] *= np.linspace(0, 1, fi, dtype=np.float32); x[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32) ** 2
w = 0.05 * SR; edge = float(max(np.sqrt(np.mean(x[:int(w)] ** 2)), np.sqrt(np.mean(x[-int(w):] ** 2))))
seam = float(abs(x[-1] - x[0]))
out = os.path.join(OUT, "bgm_loop.ogg")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libvorbis", "-q:a", "3", out], input=x.tobytes(), check=True)
j = {"source": title, "name": NAME, "license": lic, "performer": artist, "url": info["url"], "seconds": round(len(x) / SR, 1), "seam_jump": round(seam, 5), "edge_rms": round(edge, 5),
     "bytes": os.path.getsize(out), "fade_in_s": .3, "fade_out_s": 2.0, "loudness": "-18 LUFS"}
open(out + ".json", "w", encoding="utf-8").write(json.dumps(j, ensure_ascii=False, indent=1))
# 本人に聞かせる用の mp3 と index.html(指示 20261222081900197、iPhone の Claude Duet は ogg を鳴らせない)
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../bgm/listen.py"), OUT, "ワールドの BGM(聞く用)"], check=True)
print(json.dumps(j, ensure_ascii=False))
if seam >= .04 or edge >= .02: sys.exit(f"つなぎ目で音が切れる: seam_jump {seam:.4f}・edge_rms {edge:.4f}")
os.remove(src)
