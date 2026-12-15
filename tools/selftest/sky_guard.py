#!/usr/bin/env python3
# 空はスカイボックスで描く(物として置かない)。cluster のカメラの描く範囲(far)の外に形を置かない。
# 2026-12-15 [道具] 指示 20261215120000086 ユーザー「スカイボックスにすべきものをオブジェクトにしてしまったのはミスだね」:
#   見本の空(半径 3000 の球)をそのまま形で置き、cluster の既定の far 1000 m で星・太陽が消えた。
#   Builder.SkyToSkybox が gen_shaders.py の G{n}Sky に置き換え、cluster_report の「空:」の行で数を出す。
import re, sys, pathlib
R = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
rd = lambda p: (R / p).read_text(encoding="utf-8") if (R / p).exists() else ""
b, g, c = rd("Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs"), rd("tools/export/gen_shaders.py"), rd("tools/ci/SpaceHotelCluster.cs")
bad = []
if not re.search(r"if \(!NOSKYBOX\) SkyToSkybox\(root\);", b): bad.append("Builder が空をスカイボックスにしない(SkyToSkybox の呼び出しが無い)")
if "RenderSettings.skybox =" not in b: bad.append("Builder が RenderSettings.skybox を決めない")
if not re.search(r"const float FAR_SKY = 1000;", b): bad.append("Builder の FAR_SKY が cluster の既定の far 1000 m でない")
if "Sky.shader" not in g or '"Queue"="Background"' not in g: bad.append("gen_shaders.py がスカイボックス用 G{n}Sky を作らない")
if not re.search(r'\\n空: スカイボックス', c) or "を超える形" not in c: bad.append("cluster_report に「空:」の行(スカイボックスと far の外の形の数)が無い")
for f in ("SpaceHotelFloors.cs", "SpaceHotelDiag.cs", "SpaceHotelChecker.cs"):
    t = rd("Assets/SpaceHotel/Editor/" + f)
    if t and not re.search(r"cam\.clearFlags = CameraClearFlags\.Skybox", t): bad.append(f"{f} の撮るカメラがスカイボックスを描かない(cluster と違う)")
if "スカイボックス" not in rd("CLAUDE.md"): bad.append("CLAUDE.md に空はスカイボックスの決まりが無い")
for x in bad: print("  " + x)
sys.exit(1 if bad else 0)
