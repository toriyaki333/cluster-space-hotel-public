#!/usr/bin/env python3
"""1枚の説明(docs/world-spec.md)から、見本の表(rooms.json・place.json・views.json)を作る(2026-12-27 指示 20261227161100260「0から完成まで」の ③)。
Claude もブラウザも使わない。説明は表を3つ(部屋・置く物・視点)書くだけ。書き方は templates/world-spec.md(今の雛形と同じ表を作る見本)。
使い方: python3 -I tools/world/spec_to_preview.py <説明.md> <出すフォルダ(templates/preview)>   終わりのコード 0=作った 1=説明に誤り(誤りを全部出す)"""
import json, os, re, sys
SPEC, OUT = sys.argv[1], sys.argv[2]
COL = {"紺": "#2a3550", "紫": "#3a2a50", "白": "#e8e8e8", "黒": "#202020", "灰": "#707070", "茶": "#6b4b2b", "赤": "#8a2a2a",
       "青": "#2a4a8a", "緑": "#2a6a3a", "黄": "#c8b040", "暖かい白": "#ffe2b0", "青白": "#b0d0ff"}
PNAME = {"椅子": "chair", "机": "table", "テーブル": "table", "灯り": "lamp", "ランプ": "lamp", "ソファ": "sofa", "回る箱": "spinner"}
SPOT = {"真ん中": (0, 0), "奥": (0, -1), "手前": (0, 1), "左": (-1, 0), "右": (1, 0), "左奥": (-1, -1), "右奥": (1, -1), "左手前": (-1, 1), "右手前": (1, 1)}
err = []
txt = open(SPEC, encoding="utf-8").read()
parts_js = open(os.path.join(OUT, "parts.js"), encoding="utf-8").read()
KNOWN = set(re.findall(r"^\s+(\w+):\s*\(", parts_js, re.M))
m = re.search(r"^階の高さ:\s*([\d.]+)", txt, re.M); FH = float(m.group(1)) if m else 6.0
def table(head):   # 「## head」の下の表を、見出しの行と区切りの行を除いて返す
    m = re.search(rf"^## {head}\s*\n(?:(?:[^|#\n].*)?\n)*((?:\|.*\n?)+)", txt, re.M)   # 見出しと表の間の説明の行は飛ばす
    if not m: return []
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in m.group(1).strip().splitlines()]
    return [r for r in rows[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r)]
num = lambda s: [float(v) for v in re.split(r"\s*,\s*", s)]
def color(s, where):
    if re.fullmatch(r"#[0-9a-fA-F]{6}", s): return s.lower()
    if s in COL: return COL[s]
    err.append(f"{where}: 色「{s}」が分からない(使える色: {'・'.join(COL)}、または #rrggbb)"); return "#808080"
def fmt(v): return int(v) if float(v).is_integer() else round(v, 3)
rooms, R = [], {}
for i, r in enumerate(table("部屋"), 1):
    if len(r) < 6: err.append(f"部屋 {i} 行目: 6 列(名前・階・中心 x,z・幅×奥行×高さ・色・灯り)が要る"); continue
    name, fl, c, size, col, light = r[:6]
    try: x, z = num(c); w, d, h = [float(v) for v in re.split(r"\s*[×x]\s*", size)]
    except ValueError: err.append(f"部屋「{name}」: 中心は「x,z」、大きさは「幅×奥行×高さ」で書く"); continue
    fm = re.fullmatch(r"(\d+)F", fl)
    if not fm: err.append(f"部屋「{name}」: 階は 1F・2F の形で書く"); continue
    o = {"name": name, "floor": fl, "x": fmt(x), "y": fmt((int(fm.group(1)) - 1) * FH), "z": fmt(z), "w": fmt(w), "h": fmt(h), "d": fmt(d), "color": color(col, f"部屋「{name}」")}
    if light not in ("なし", ""): o["light"] = color(light, f"部屋「{name}」の灯り")
    rooms.append(o); R[name] = o
def at(room, s, where):   # 部屋の中の位置: 「x,z」(部屋の中心から m)か、言葉(左奥など、壁から 15% 内側)
    if room not in R: err.append(f"{where}: 部屋「{room}」が部屋の表に無い"); return None
    q = R[room]
    if s in SPOT: dx, dz = SPOT[s]; return [q["x"] + dx * q["w"] * .35, q["z"] + dz * q["d"] * .35]
    try: v = num(s)
    except ValueError: v = []
    if len(v) not in (2, 3): err.append(f"{where}: 位置「{s}」は「x,z」か {'・'.join(SPOT)}"); return None
    if abs(v[0]) > q["w"] / 2 or abs(v[1]) > q["d"] / 2: err.append(f"{where}: 位置「{s}」が部屋「{room}」(幅 {q['w']}・奥行 {q['d']})の外")
    return [q["x"] + v[0], q["z"] + v[1]] + v[2:]
place = []
for i, r in enumerate(table("置く物"), 1):
    if len(r) < 3: err.append(f"置く物 {i} 行目: 部品・部屋・位置 が要る"); continue
    part = PNAME.get(r[0], r[0])
    if part not in KNOWN: err.append(f"置く物 {i} 行目: 部品「{r[0]}」が parts.js に無い(使える部品: {'・'.join(sorted(set(PNAME) | KNOWN))})"); continue
    p = at(r[1], r[2], f"置く物 {i} 行目({r[0]})")
    if p is None: continue
    o = {"part": part, "pos": [fmt(p[0]), fmt(R[r[1]]["y"]), fmt(p[1])]}
    if len(r) > 3 and r[3] not in ("", "0"):
        try: o["rot"] = fmt(float(r[3]))
        except ValueError: err.append(f"置く物 {i} 行目: 向き「{r[3]}」は度の数で書く")
    place.append(o)
views = []
vt = table("視点") or [[f"{q['name']}入口から", q["name"], "手前", "真ん中"] for q in rooms]   # 視点の表が無ければ、部屋ごとに手前から真ん中を見る
for i, r in enumerate(vt, 1):
    if len(r) < 4: err.append(f"視点 {i} 行目: 名前・部屋・立つ所・見る所 が要る"); continue
    a, b = at(r[1], r[2], f"視点「{r[0]}」の立つ所"), at(r[1], r[3], f"視点「{r[0]}」の見る所")
    if a is None or b is None: continue
    y0 = R[r[1]]["y"]; ha = a[2] if len(a) > 2 else 1.6; hb = b[2] if len(b) > 2 else 1.2   # 目の高さ 1.6 m・見る所 1.2 m(雛形の 01 と同じ)
    nm = r[0] if re.match(r"\d{2}_", r[0]) else f"{i:02d}_{r[0]}"
    views.append({"name": nm, "pos": [fmt(a[0]), fmt(y0 + ha), fmt(a[1])], "look": [fmt(b[0]), fmt(y0 + hb), fmt(b[1])]})
if not rooms: err.append("部屋の表(## 部屋)に部屋が1つも無い")
if err:
    print("説明に誤り:"); [print("- " + e) for e in err]; sys.exit(1)
def dump(f, rows):
    open(os.path.join(OUT, f), "w", encoding="utf-8").write("[\n" + ",\n".join("  " + json.dumps(o, ensure_ascii=False) for o in rows) + "\n]\n")
dump("rooms.json", rooms); dump("place.json", place); dump("views.json", views)
print(f"見本の表を作った: 部屋 {len(rooms)}・置く物 {len(place)}・視点 {len(views)}({OUT})")
