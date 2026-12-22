# BGM の見張り(2026-12-21 指示 20261221141200176: ピアノの録音にした。2026-12-22 指示 20261222202700211: 作曲AI(ACE-Step 1.5、MIT)の曲も可、ai_model の行が要る)。docs/debug/bgm/bgm_loop.ogg.json を読む。
#   ピアノの録音(source がある): パブリックドメイン・60 秒以上・つなぎ目の差 seam_jump 0.04 未満・つなぎ目の大きさ edge_rms 0.02 未満・ogg が 3 MB 以下で、json の bytes と同じ
#   前の合成音(lobby_bgm.py、source が無い): 600KB 以下・64 秒・seam_jump 0.04 未満(render-bgm がピアノの録音を置くまでの間だけ)
import json, os, sys
R = sys.argv[1]; og = os.path.join(R, "Assets/SpaceHotel/Audio/bgm_loop.ogg"); jp = os.path.join(R, "docs/debug/bgm/bgm_loop.ogg.json")
n = os.path.getsize(og); j = json.load(open(jp, encoding="utf-8")) if os.path.exists(jp) else {}
if j.get("source"):
    bad = [x for x, ok in [("パブリックドメインでない(作曲AI の曲はモデルが MIT)", j.get("license", "").lower() in ("public domain", "cc0") or (bool(j.get("ai_model")) and j.get("license", "").lower().startswith("mit"))), ("60 秒より短い", j.get("seconds", 0) >= 60),
        ("つなぎ目の差が大きい", j.get("seam_jump", 1) < .04), ("つなぎ目で音が切れる(大きいまま)", j.get("edge_rms", 1) < .02), ("3 MB より大きい", n <= 3 * 1024 * 1024),
        ("json と ogg の大きさが違う", j.get("bytes") == n)] if not ok]
else:
    lj = os.path.join(R, "docs/debug/bgm/lobby_bgm.json"); l = json.load(open(lj, encoding="utf-8")) if os.path.exists(lj) else {}
    bad = [] if n <= 614400 and l.get("seconds") == 64 and l.get("seam_jump", 1) < .04 else ["前の合成音の形でない"]
print("BGM: " + ("ok " + (j.get("name", "合成音")) if not bad else " / ".join(bad)))
sys.exit(1 if bad else 0)
