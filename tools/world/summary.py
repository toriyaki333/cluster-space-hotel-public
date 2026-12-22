# ワールドの流れ(world-pipeline.yml)の結果を1枚(60 行まで)の要約にする(2026-12-15 [道具] 指示 20261215122500078・00079)。
# Claude が毎回読むのはこの summary.md だけにする(各段の報告・画像は開かない。ng の時だけ、ここに書いた場所を開く)。
# 使い方: python3 -I tools/world/summary.py <リポジトリ> --sha <コミット> --run <回> --results '{"export":"success",...}' --out <置き場>
#   各段の結果フォルダは、呼ばれた手順が「日付-コミット7桁-...-r回」の名前で置く(呼ばれた手順の github.sha・run_number は呼んだ側の物)
import argparse, glob, json, os, re, sys
MAX_LINES = 60
a = argparse.ArgumentParser()
a.add_argument("repo"); a.add_argument("--sha", required=True); a.add_argument("--run", required=True)
a.add_argument("--results", default="{}"); a.add_argument("--out", required=True)
o = a.parse_args()
R, S7, RUN = o.repo, o.sha[:7], o.run
res = json.loads(o.results)

def rd(p):
    try: return open(p, encoding="utf-8-sig").read()
    except OSError: return ""
def env(p):
    return dict(re.findall(r"^([A-Z_]+)=(.*)$", rd(p), re.M))
W = env(os.path.join(R, "tools/world/world.env"))
title = W.get("WORLD_TITLE", "ワールド")
look = []   # Claude が見る所(ng と悪くなった所だけ)
mark = {"success": "ok", "failure": "ng", "skipped": "-", "cancelled": "止めた", "": "-"}

# 1) cluster の確かめ(向けごと)
cl = {}
req = [x for x in W.get("REQUIRE_LINES", "").split("|") if x]
for d in sorted(glob.glob(os.path.join(R, f"docs/debug/ci/*-{S7}-cluster-*-r{RUN}"))):
    m = re.search(r"-cluster-(\w+)-r\d+$", d)
    if not m or m.group(1) == "upload": continue
    rep = rd(os.path.join(d, "cluster_report.txt")); st = rd(os.path.join(d, "status.txt")).strip()
    mb = re.search(r"^合計 ([\d.]+) MB", rep, re.M)
    seats = re.search(r"^座れる椅子: (\d+)", rep, re.M)
    # 2026-12-20 指示 20261220132600127: 上げる前の動きの確かめ(席・ボタン・ワープ・動く物・出現場所)の「だめ」の数
    play = re.search(r"^動きの確かめ.*だめ (\d+)", rep, re.M)
    miss = [q for q in req if not re.search(q, rep, re.M)]
    p = m.group(1)
    cl[p] = {"ok": st.startswith("ok") and not miss, "mb": float(mb.group(1)) if mb else None,
             "cck": "通った" if re.search(r"^CCK の検査: 通った", rep, re.M) else "ng",
             "seats": int(seats.group(1)) if seats else None, "miss": miss, "play_ng": int(play.group(1)) if play else None,
             "stats": [l for l in rep.splitlines() if re.match(r"^(物の数|三角形|描く回数|光|Animator)", l)][:3] + [l for l in rep.splitlines() if l.startswith("空:")][:1]
             + [l for l in rep.splitlines() if l.startswith("動きの確かめ") or l.startswith("  だめな所")][:2]}
    if not cl[p]["ok"]:
        look.append(f"組み立て {p}: {st[:60] or '報告なし'}{'・無い行 ' + ', '.join(miss) if miss else ''} → {os.path.relpath(d, R)}/")

# 2) 見本との比べ(4項目の表)
fl, views, weight = None, {}, {}
fd = sorted(glob.glob(os.path.join(R, f"docs/debug/floors/*-{S7}-r{RUN}")))
if fd:
    fl = fd[-1]; rep = rd(os.path.join(fl, "floors_report.txt"))
    for m in re.finditer(r"^\| (\w+) \| (\w+) \| ([^|]+) \| 形 ([\d.]+) \| 色 ([\d.]+) \| 明るさ ([-+\d.]+) \| 物 [^|]*違うマス (\d+)/(\d+) \|", rep, re.M):
        views[m.group(1)] = {"floor": m.group(2), "name": m.group(3).strip(), "shape": float(m.group(4)),
                             "color": float(m.group(5)), "light": float(m.group(6)), "cells": int(m.group(7))}
    # 重さ(2026-12-15 [道具] 指示 20261215125900089「品質下げずに軽量化」): SpaceHotelFloors の「重さ(全 N か所)」の行
    m = re.search(r"^重さ\(全 \d+ か所\): 描く回数 平均 (\d+)・最大 (\d+) / 三角形\(光の描き足し込み\) 平均 ([\d.]+)M・最大 ([\d.]+)M\((\w+)\)", rep, re.M)
    if m: weight = {"draws": int(m.group(1)), "draws_max": int(m.group(2)), "tri": float(m.group(3)), "tri_max": float(m.group(4)), "tri_max_at": m.group(5)}
    m = re.search(r"^まとめる前の形なら.*?描く回数 平均 (\d+)・最大 (\d+) / 三角形 平均 ([\d.]+)M・最大 ([\d.]+)M\((\w+)\) / まとめた光の描き足し 平均 (\d+)", rep, re.M)
    if m and weight: weight["old"] = {"draws": int(m.group(1)), "draws_max": int(m.group(2)), "tri": float(m.group(3)), "tri_max": float(m.group(4)), "tri_max_at": m.group(5), "fold": int(m.group(6))}
    m = re.search(r"^インスタンシングで1回にまとめた分.*?平均 (\d+)・最大 (\d+)", rep, re.M)   # 2026-12-21 指示 20261221092700167(SpaceHotelFloors の Measure)
    if m and weight: weight["inst"] = {"avg": int(m.group(1)), "max": int(m.group(2))}
    # 2026-12-22 指示 20261222120100199: Unity の数え(ProfilerRecorder の SetPass・Draw Calls・Batches、SpaceHotelFloors の Render 1 回ずつ)
    m = re.search(r"^Unity の数え\(ProfilerRecorder[^)]*\): SetPass 平均 (\d+)・最大 (\d+)\((\w+)\) / Draw Calls 平均 (\d+)・最大 (\d+) / Batches 平均 (\d+)・最大 (\d+)", rep, re.M)
    if m and weight: weight["sp"] = {"avg": int(m.group(1)), "max": int(m.group(2)), "at": m.group(3), "dc": int(m.group(4)), "dc_max": int(m.group(5)), "bt": int(m.group(6)), "bt_max": int(m.group(7))}
    elif weight and re.search(r"^Unity の数え\(ProfilerRecorder\): 読めない", rep, re.M): weight["sp"] = {"none": 1}
    m = re.search(r"^SetPass の見当\(計算[^)]*\): 平均 (\d+)・最大 (\d+)\((\w+)\)", rep, re.M)   # r78: エディタの Render では Unity の数えが増えない。描く形の材質の種類で見当を出す
    if m and weight: weight["spe"] = {"avg": int(m.group(1)), "max": int(m.group(2)), "at": m.group(3)}
    st = rd(os.path.join(fl, "status.txt")).strip()
    if not st.startswith("ok"): look.append(f"比べ: {st[:60] or '報告なし'} → {os.path.relpath(fl, R)}/")

# 3) 前の回(要約の数字)と比べる
prev = {}
log = os.path.join(R, "docs/debug/pipeline/runs.log")
for l in reversed(rd(log).splitlines()):
    m = re.search(r"→ (docs/debug/pipeline/\S+)$", l)
    if m and not m.group(1).endswith(f"-r{RUN}"):
        try: prev = json.load(open(os.path.join(R, m.group(1), "summary.json"), encoding="utf-8")); break
        except (OSError, ValueError): continue
pv = prev.get("views", {})
def d(x, y, f="{:+.1f}"):
    return "" if x is None or y is None else f.format(x - y)

# 4) 書く
ok_all = all(v in ("success", "skipped", "") for v in res.values()) and all(c["ok"] for c in cl.values()) and not look
L = []
L.append(f"{title} ワールドの流れ r{RUN}({S7}): {'ok' if ok_all else 'ng'}")
L.append("段: " + " / ".join(f"{k} {mark.get(v, v)}" for k, v in res.items()))
for k, v in res.items():
    if v == "failure": look.append(f"段 {k} が失敗(Actions の r{RUN} のその段のログ)")
if res.get("ref") == "success":   # 見本を撮った回: 前の撮影から変わった画だけを並べる(見本を直した時に、どこが変わったかを1行で見る)
    import subprocess
    g = subprocess.run(["git", "-C", R, "log", "-1", "--author=shoot-ref", "--name-only", "--format="], capture_output=True, text=True).stdout.split()
    ch = [os.path.basename(x)[:-4] for x in g if x.endswith(".jpg")]
    L.append(f"見本の画: 変わった {len(ch)} 枚" + (": " + "・".join(ch[:12]) + ("…" if len(ch) > 12 else "") if ch else "(前の撮影と同じ)"))
    # 2026-12-20 指示 20261220120500118: 撮り直しの4項目の比べ(tools/export/ref_compare.py の compare.md)。予約表では候補のブランチ(B)にある
    b = os.environ.get("B", ""); cm = ""
    if b: cm = subprocess.run(["git", "-C", R, "show", f"origin/{b}:docs/ref/compare.md"], capture_output=True, text=True).stdout
    cm = cm or rd(os.path.join(R, "docs/ref/compare.md"))
    for x in cm.splitlines()[:12]: L.append("  " + x)
ex = rd(os.path.join(R, "docs/debug/export/export_log.txt"))
if res.get("export") == "success":
    first = ex.splitlines()[0] if ex else ""
    n = len(re.findall(r"^ ?[MADR?]{1,2} ", ex.split("--- 変わったファイル")[-1], re.M)) if S7 in first else None
    L.append(f"書き出し: 変わったファイル {n} 個" if n is not None else "書き出し: この回の記録が無い(docs/debug/export/export_log.txt の1行目のコミットが違う)")
if cl:
    L.append(""); L.append("| 向け | 結果 | 大きさ MB | 前の回との差 | CCK | 座れる席 |"); L.append("|---|---|---|---|---|---|")
    for p, c in cl.items():
        pm = prev.get("cluster", {}).get(p, {}).get("mb")
        L.append(f"| {p} | {'ok' if c['ok'] else 'ng'} | {c['mb'] if c['mb'] is not None else '?'} | {d(c['mb'], pm) or '-'} | {c['cck']} | {c['seats'] if c['seats'] is not None else '-'} |")
    st = next((c["stats"] for c in cl.values() if c["stats"]), [])
    for s in st: L.append(f"  {s[:110]}")
if views:
    L.append(""); L.append("| 階 | 場所 | 形(1が同じ) | 色の差(0が同じ) | 明るさの差 | 前の回との色の差 |"); L.append("|---|---|---|---|---|---|")
    fs = {}
    for k, v in views.items(): fs.setdefault(v["floor"], []).append(k)
    for f in sorted(fs):
        ks = fs[f]; avg = lambda key, src=views, kk=ks: sum(src[x][key] for x in kk) / len(kk)
        pc = [pv[x]["color"] for x in ks if x in pv]
        dc = d(avg("color"), sum(pc) / len(pc)) if len(pc) == len(ks) else "-"
        L.append(f"| {f} | {len(ks)} | {avg('shape'):.3f} | {avg('color'):.1f} | {avg('light'):+.1f} | {dc or '-'} |")
    ch = sorted(((views[k]["color"] - pv[k]["color"], k) for k in views if k in pv), reverse=True)
    worse = [(x, k) for x, k in ch if x > 0][:5]
    if worse: L.append("色が悪くなった場所: " + "・".join(f"{k} {views[k]['name']} {x:+.1f}" for x, k in worse))
    top = sorted(views, key=lambda k: -views[k]["color"])[:5]
    L.append("見本と一番違う5か所(色の差): " + "・".join(f"{k} {views[k]['name']} {views[k]['color']:.1f}" for k in top))
    obj = [k for k in views if views[k]["cells"] > 0]
    if obj: L.append("物の数が違うマスがある場所: " + "・".join(f"{k}({views[k]['cells']})" for k in obj[:8]))
    if weight:
        pw = prev.get("weight") or {}
        L.append(f"重さ(見本と比べた全部の場所): 描く回数 平均 {weight['draws']}・最大 {weight['draws_max']} / 三角形 平均 {weight['tri']:.2f}M・最大 {weight['tri_max']:.2f}M({weight['tri_max_at']})"
                 + (f" / 前の回 描く回数 {pw['draws']}・三角形 {pw['tri']:.2f}M" if pw else ""))
        # 2026-12-20 指示 20261220120400116「目標もきめてね」: 目標(world.env の GOAL_DRAWS・GOAL_TRI、出どころは docs/weight-goals.md)までの残りと、描く回数の内訳
        gd, gt = W.get("GOAL_DRAWS"), W.get("GOAL_TRI")
        gm = W.get("GOAL_MB"); wmb = (cl.get("windows") or {}).get("mb")
        if gm and wmb is not None: L.append(f"大きさの目標(docs/weight-goals.md): Windows {wmb} MB → {gm} MB 以下 {'済' if wmb <= float(gm) else 'まだ'}")
        if gd and gt: L.append(f"軽量化の目標(docs/weight-goals.md): 描く回数 最大 {weight['draws_max']} → {gd} 以下 {'済' if weight['draws_max'] <= float(gd) else 'まだ'}・三角形 最大 {weight['tri_max']:.2f}M → {gt}M 以下 {'済' if weight['tri_max'] <= float(gt) else 'まだ'}")
        m2 = re.search(r"^描く回数の内訳\((.*?)\): (.*)$", rep, re.M) if fd else None
        if m2: L.append(f"  描く回数の内訳({m2.group(1)}): {m2.group(2)[:150]}")
        sp = weight.get("sp")
        if sp and sp.get("none"): L.append("  SetPass(Unity の数え): 読めない(Render の前後で数が増えない)")
        elif sp: L.append(f"  SetPass(Unity の数え): 平均 {sp['avg']}・最大 {sp['max']}({sp['at']}) → 100 以下 {'済' if sp['max'] <= 100 else 'まだ'} / Draw Calls 平均 {sp['dc']}・最大 {sp['dc_max']} / Batches 平均 {sp['bt']}・最大 {sp['bt_max']}")
        if weight.get("spe"): se = weight["spe"]; L.append(f"  SetPass の見当(計算、描く形の材質の種類): 平均 {se['avg']}・最大 {se['max']}({se['at']}) → 100 以下 {'済' if se['max'] <= 100 else 'まだ'}")
        if weight.get("inst"): L.append(f"  インスタンシングで1回にまとめた分(描く回数に足していない、実機の数は未測): 平均 {weight['inst']['avg']}・最大 {weight['inst']['max']}")
        if weight.get("old"):
            wo = weight["old"]; L.append(f"  まとめる前の形なら(光ごとに描き足す): 描く回数 平均 {wo['draws']}・最大 {wo['draws_max']} / 三角形 平均 {wo['tri']:.2f}M・最大 {wo['tri_max']:.2f}M({wo['tri_max_at']}) / まとめた光の描き足し 平均 {wo['fold']}")
    if fl: L.append(f"画: {os.path.relpath(fl, R)}/(左が見本・右が Unity)")
L.append(""); L.append("Claude が見る所: " + ("なし" if not look else ""))
for x in look[:10]: L.append(f"- {x}")
if ok_all and cl: L.append("次: 上げるならユーザーの「上げて」の後に tools/cluster/upload.env を UPLOAD=1 にして push")
if len(L) > MAX_LINES: L = L[:MAX_LINES - 1] + [f"(ここで切った。{len(L) - MAX_LINES + 1} 行は summary.json に)"]

os.makedirs(o.out, exist_ok=True)
open(os.path.join(o.out, "summary.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump({"run": RUN, "sha": o.sha, "ok": ok_all, "results": res, "cluster": cl, "views": views, "weight": weight, "look": look},
          open(os.path.join(o.out, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from datetime import datetime, timedelta, timezone
now = datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d %H:%M")
os.makedirs(os.path.dirname(log), exist_ok=True)
with open(log, "a", encoding="utf-8") as f:
    f.write(f"{now}(JST) world-pipeline r{RUN} {S7} 結果={'ok' if ok_all else 'ng'} 見る所={len(look)} → {os.path.relpath(o.out, R)}\n")
print("\n".join(L))
