# 座れる席が近くの机を向いているかを、組み立てに入るデータ(Assets/SpaceHotel/Data の scene.json.gz・geo.bin・seats.json)で数える
# (2026-12-21 指示 20261221192500187「椅子の向きは全部治った？」「7回、2回」。書き出しの seats.js/tables.js の tableCheck と同じ決まり:
#  天板のふちから 1.6 m 以内のいちばん近い机へ、席の前の向きが 30 度以内か、前へ伸ばした線が天板に当たる)。
# 使い方: python3 -I tools/world/seat_face.py <リポジトリ> [seats.json の場所]  → 階ごとの 席・机の近くの席・机を向く席。外れが1つでもあれば終わりの値 1
import json, gzip, math, collections, sys, array
R = sys.argv[1]; SP = sys.argv[2] if len(sys.argv) > 2 else R + "/Assets/SpaceHotel/Data/seats.json"
d = json.load(gzip.open(R + "/Assets/SpaceHotel/Data/scene.json.gz")); b = gzip.open(R + "/Assets/SpaceHotel/Data/geo.bin").read()
TOPS = [(.55, .05), (.9, .04), (.42, .03), (.42, .04)]   # tables.js の TABLE_TOPS(半径・厚み)
NEAR, MAX = 1.6, 30
cand = {}
for i, g in enumerate(d["geos"]):
    if g["vn"] == 0 or g["vn"] > 400: continue
    a = array.array("f"); a.frombytes(b[g["pos"]:g["pos"] + g["vn"] * 12])
    x0, x1, y0, y1, z0, z1 = min(a[0::3]), max(a[0::3]), min(a[1::3]), max(a[1::3]), min(a[2::3]), max(a[2::3])
    for r, h in TOPS:
        if abs((x1 - x0) / 2 - r) < .01 and abs((z1 - z0) / 2 - r) < .01 and abs((y1 - y0) - h) < .005: cand[i] = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, r)
T = []
for dr in d["draws"]:
    if dr["g"] not in cand: continue
    M = dr["M"]; cx, cy, cz, r = cand[dr["g"]]   # M は three.js の並び(列ごと)
    T.append((M[0]*cx + M[4]*cy + M[8]*cz + M[12], M[1]*cx + M[5]*cy + M[9]*cz + M[13], M[2]*cx + M[6]*cy + M[10]*cz + M[14], r * math.hypot(M[0], M[1], M[2])))
st = collections.defaultdict(lambda: [0, 0, 0]); bad = []
for q in json.load(open(SP, encoding="utf-8"))["seats"]:
    x, y, z = q["s"]; fx, fz = q["fw"]; best = None; bd = 9e9; st[q["f"]][0] += 1
    for t in T:
        if abs(t[1] - y) > 1: continue
        dd = math.hypot(t[0] - x, t[2] - z) - t[3]
        if dd < NEAR and dd < bd: bd, best = dd, t
    if not best: continue
    st[q["f"]][1] += 1
    dx, dz = best[0] - x, best[2] - z; dl = math.hypot(dx, dz) or 1; fl = math.hypot(fx, fz) or 1
    deg = math.degrees(math.acos(max(-1, min(1, (fx * dx + fz * dz) / dl / fl))))
    if deg <= MAX or ((fx * dx + fz * dz) / fl > 0 and abs(fx * dz - fz * dx) / fl < best[3]): st[q["f"]][2] += 1
    else: bad.append(f"{q['f']}F {q['k']} ({x:.2f}, {z:.2f}) 机から {deg:.0f} 度")
print(f"机 {len(T)}")
for f in sorted(st): print(f"{f}F 席 {st[f][0]}・机の近く {st[f][1]}・机を向く {st[f][2]}/{st[f][1]}")
if bad: print("机を向いていない席:\n" + "\n".join(bad)); sys.exit(1)
