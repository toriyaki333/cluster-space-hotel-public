#!/usr/bin/env python3
# cluster で描く範囲(カメラの far)が見本のカメラ以上あるかを見る。
# 2026-12-15 [色] 指示 20261215121400073/074: cluster の既定(WorldRuntimeSetting なし = far 1000 m)のまま上げ、
# 見本の空(半径 3000、星・太陽を描く)と planet2(約 1309 m)が描かれなかった。試しは見本のカメラ(far 6000)で撮っていて気づかなかった。
import re, sys, zipfile, pathlib
R = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
code = (R / "tools/ci/SpaceHotelCluster.cs").read_text(encoding="utf-8")
with zipfile.ZipFile(R / "docs/handoff/SpaceHotel_handoff.zip") as z:
    js = next(z.read(n).decode("utf-8") for n in z.namelist() if n.endswith("script.js"))
bad = []
cam = re.search(r"PerspectiveCamera\(\s*[\d.]+\s*,[^,]*,\s*([\d.]+)\s*,\s*([\d.]+)\s*\)", js)
if not cam: bad.append("見本 script.js のカメラ(PerspectiveCamera)が見つからない")
m = re.search(r"NEAR\s*=\s*([\d.]+)f\s*,\s*FAR\s*=\s*([\d.]+)f", code)
if not m: bad.append("SpaceHotelCluster.cs に NEAR・FAR が無い")
elif cam:
    if float(m.group(2)) < float(cam.group(2)): bad.append(f"FAR {m.group(2)} が見本のカメラの far {cam.group(2)} より近い")
    if not (.01 <= float(m.group(1)) <= .1): bad.append("NEAR が CCK の許す 0.01〜0.1 の外")
for k in ("WorldRuntimeSetting.WorldRuntimeSetting", '"useCustomClippingPlanes").boolValue = true', '"farPlane").floatValue = FAR', "カメラの描く範囲"):
    if k not in code: bad.append(f"WorldRuntimeSetting で描く範囲を決めて報告する所が無い({k})")
for b in bad: print("  " + b)
sys.exit(1 if bad else 0)
