# 予約表の1件を、見本との比べの数字で採るか捨てるか決める(2026-12-20 [予約表] 指示 20261218035500099・00101)。人も Claude も見ずに決める。
#   python3 -I tools/world/judge.py REPO 候補の summary.json [相手の summary.json]    → 1行目「採る」か「捨てる」、続けて理由。終了コード 0=採る 1=捨てる
# 比べる相手: docs/debug/pipeline/runs.log で一番新しい「結果=ok」の回(候補の回は除く)。
# 階は 1F と 2F〜7F に分けて見る(CLAUDE.md: 全体の平均で決めない、2026-12-14 指示 20261214070400060)。
# 値の出どころ(回3 69a0f78 → 回4 e2a9ccf の場所ごとの差。回4 で「悪くなった」と直した 13(形 -0.075)・23(形 -0.018)、そのまま受け入れた 09(形 -0.014)。
#   色の差の増えは受け入れた中で最大 +0.2): 場所1つの形の下がり 0.015 まで・色の差の増え 0.5 まで、階の組の平均は形 0.005・色 0.2 まで
import json, os, re, sys
R, CAND = sys.argv[1], sys.argv[2]
SHAPE1, COLOR1, SHAPE_AVG, COLOR_AVG = 0.015, 0.5, 0.005, 0.2
c = json.load(open(CAND, encoding="utf-8"))
why = []
if not c.get("ok"): why.append("要約が ng: " + " / ".join(c.get("look", []))[:300])
base = None
if len(sys.argv) > 3: base = json.load(open(sys.argv[3], encoding="utf-8")); bp = os.path.relpath(os.path.dirname(sys.argv[3]), R)
if base is None:   # 一番新しい ok の回のうち、比べた場所が一番多い回(見本の画が欠けた回 ac1c4ec の後の r10・r11 を相手にしない)
    oks = []
    LG = open(os.path.join(R, "docs/debug/pipeline/runs.log"), encoding="utf-8").read().splitlines()
    # 2026-12-20 指示 20261220131400126: r13 を main から戻した後も、r13 を比べる相手に選び、r14 を「三角形が増えた」で捨てた。
    #   main から戻した回は runs.log に「戻した → その回の場所」と書き、相手に選ばない
    back = {m.group(1) for m in (re.search(r"戻した .*→ (docs/debug/pipeline/\S+)$", l) for l in LG) if m}
    for l in reversed(LG):
        m = re.search(r"結果=ok .*→ (docs/debug/pipeline/\S+)$", l)
        if m and m.group(1) not in back and os.path.abspath(os.path.join(R, m.group(1))) != os.path.abspath(os.path.dirname(CAND)):
            try: oks.append((m.group(1), json.load(open(os.path.join(R, m.group(1), "summary.json"), encoding="utf-8"))))
            except (OSError, ValueError): continue
    if oks:
        mx = max(len(j.get("views", {})) for _, j in oks)
        bp, base = next((p, j) for p, j in oks if len(j.get("views", {})) == mx)
cv, bv = c.get("views", {}), (base or {}).get("views", {})
# 2026-12-27 [色] 指示 20261223…00226: 見本の画を撮り直した場所(7bd1529 で 5F・6F の 26〜29)は、相手の回と見本が違うので色の差を比べられない。
#   r97(1F の床の傷の直し、1F の色 -0.20)が、直しと関係ない 26・27 の色の差 +0.5・+0.6(見本の画が変わっただけ)で捨てられた。
#   相手の回と候補の回の間に docs/ref の画が変わった場所は比べない(git の差で決める。差が読めない時は今までどおり全部比べる)
import subprocess
REFCH = set()
if base and base.get("sha") and c.get("sha"):
    try:
        # 2026-12-27 r115・r116(7F の窓の外の案 A、見本を直して ref の段で撮り直した): 予約表の ref の段は撮り直しを候補のブランチへ push し、
        #   要約の sha は拾った時の main なので、base..候補の sha でも base..HEAD(main)でも撮り直しが見えず、13・14 を古い見本の数と比べて2回捨てた。
        #   差は base..候補のブランチの先(origin/JUDGE_BRANCH、world-queue の judge が渡す)・候補の sha・HEAD の全部で見る
        #   2026-12-27 r122: HEAD をいつも見ていたので、取り込み後の自己テスト(HEAD = 撮り直しを含む取り込み後)で昔の回どうしの比べまで 09・13・14 などを外し、
        #   「描く回数が増えた回は捨てる」が落ちて採るの直しが入らなかった。HEAD と候補のブランチは予約表の採否の段(JUDGE_BRANCH がある時)だけ見る
        jb = os.environ.get("JUDGE_BRANCH", "")
        tg = [c["sha"]] + (["HEAD", "origin/" + jb] if re.fullmatch(r"[\w./-]+", jb) else [])
        for t in tg:
            out = subprocess.run(["git", "-C", R, "-c", "core.quotepath=off", "diff", "--name-only", base["sha"], t, "--", "docs/ref"], capture_output=True, text=True, timeout=30)
            if out.returncode != 0: continue
            for l in out.stdout.splitlines():
                m = re.match(r"docs/ref/(?:extra/)?(\d{2})_", l)
                if not m or m.group(1) in REFCH: continue
                # 撮り直しで jpg の細かい揺れだけ変わった場所は比べる(r116: ブランチで全部撮り直し、24 か所が「変わった」になり 5 か所しか比べなかった)。
                #   前と後の画の明るさの平均の差(0〜255)が 2 より大きい場所だけを「見本が変わった」とする。画が読めない時は変わったとする
                try:
                    import io
                    from PIL import Image, ImageChops, ImageStat
                    g = lambda rev: Image.open(io.BytesIO(subprocess.run(["git", "-C", R, "show", f"{rev}:{l}"], capture_output=True, timeout=30).stdout)).convert("L").resize((200, 112))
                    if sum(ImageStat.Stat(ImageChops.difference(g(base["sha"]), g(t))).mean) <= 2: continue
                except Exception: pass
                REFCH.add(m.group(1))
    except (OSError, subprocess.SubprocessError): REFCH = set()
REFSKIP = sorted(k for k in cv if k in REFCH and k in bv)
if REFSKIP: bv = {k: v for k, v in bv.items() if k not in REFCH}
# 2026-12-21 軽い道(tools/world/route.py): 変わった階だけ撮った回は、相手もその階の場所だけと比べる(場所の数の見張りもその階だけで)
FLR = [x for x in os.environ.get("JUDGE_FLOORS", "").split(",") if x]
# 2026-12-21 指示 20261221144700178: 見た目に効かない直し(route.py が floors=none)は、比べの数字が無くて当たり前なので見ない
NOV = FLR == ["none"]
if NOV: bv = {}
elif FLR: bv = {k: v for k, v in bv.items() if v.get("floor") in FLR}
if not cv and not NOV: why.append("比べの数字が無い")
if (base is None or not bv) and not NOV: why.append("比べる相手(ok の回)が無い")
# 2026-12-20 指示 20261220120400116: 見本の画が消えた回(ac1c4ec)で比べが4か所だけになり、それでも「採る」にした。比べた場所が相手より少なければ捨てる
if bv and len(cv) < len(bv): why.append(f"比べた場所が {len(cv)} か所で、相手の {len(bv)} か所より少ない(見本の画が欠けている)")
# 2026-12-20 指示 20261220131400126: 升目に分ける直し(r13)で描く回数が 最大 656→1676 に増えたのに、見た目だけを見て「採る」にして main に入った。
#   軽量化の目標は2つ(docs/weight-goals.md、描く回数 100 以下・三角形 0.95M 以下)。どちらかの最大が 5% より増えたら捨てる
#   (コーディネーターの指摘 12-20 13:36: 色まとめ r12 も三角形 最大 2.23M→2.39M に増えたのを採っていた。根本原因は目標の片方しか見ていないこと)
# 2026-12-20 指示 20261220185500154: 本人が見た目のために重さの増えを決めた直し(2F のソファを Poly Haven の Sofa 02 に)は、予約表の行のメモに
#   「増えてよい:指示番号」を書く。world-queue が JUDGE_GROW に入れ、ここでは重さ・大きさの増えを「許した」として理由を出し、捨てない。
#   ただし上限(描く回数 +10%・三角形 +25%・大きさ +15%)を越えたら捨てる。見た目・動きの確かめ・比べた場所の数はいつもどおり見る
GROW = os.environ.get("JUDGE_GROW", "")
GROW = GROW if re.fullmatch(r"20\d{15}", GROW) else ""
grow = []
def heavy(msg, ratio, cap):
    if GROW and ratio <= cap: grow.append(f"許した(指示 {GROW}): " + msg)
    else: why.append(msg + (f"(許す上限 +{round((cap-1)*100)}% を越えた)" if GROW else ""))
cw, bw = c.get("weight") or {}, (base or {}).get("weight") or {}
if cw.get("draws_max") and bw.get("draws_max"):
    dd, bd = cw["draws_max"], bw["draws_max"]
    if dd > bd * 1.05: heavy(f"描く回数 最大 {bd}→{dd} に増えた(目標は 100 以下)", dd / bd, 1.10)
    if cw.get("tri_max") and bw.get("tri_max") and cw["tri_max"] > bw["tri_max"] * 1.05:
        heavy(f"三角形 最大 {bw['tri_max']}M→{cw['tri_max']}M に増えた(目標は 0.95M 以下)", cw['tri_max'] / bw['tri_max'], 1.25)
# 2026-12-22 指示 20261222120100199: SetPass(Unity の数え)が両方にあれば、最大が 5% より増えたら捨てる(cluster の記事の目安 100 回)
csp, bsp = (cw.get("sp") or {}).get("max"), (bw.get("sp") or {}).get("max")
spl = "SetPass(Unity の数え)"
if not (csp and bsp): csp, bsp, spl = (cw.get("spe") or {}).get("max"), (bw.get("spe") or {}).get("max"), "SetPass の見当(材質の種類)"   # Unity の数えが読めない時は見当(材質の種類)で見る
if csp and bsp and csp > bsp * 1.05: heavy(f"SetPass 最大 {bsp}→{csp} に増えた(目安は 100 以下)", csp / bsp, 1.10)
# 2026-12-20 指示 20261220150800135: 上げる大きさ(Windows の MB)が相手より 2% より増えたら捨てる(相手に数が無い時は見ない)
cm, bm = ((c.get("cluster") or {}).get("windows") or {}).get("mb"), (((base or {}).get("cluster") or {}).get("windows") or {}).get("mb")
# 2026-12-20 指示 20261220223700157: 本人が大きさの数(51.7 MB)を見て決めた時は、行のメモの「大きさ上限:NNMB」を JUDGE_GROW_MB に入れ、その MB までを許す(+15% の代わり)
GMB = os.environ.get("JUDGE_GROW_MB", ""); GMB = float(GMB) if GROW and re.fullmatch(r"\d{1,3}(\.\d)?", GMB) else 0
if cm and bm and cm > bm * 1.02: heavy(f"上げる大きさ Windows {bm}→{cm} MB に増えた(目標は 26 MB 以下)" + (f"・本人が見て決めた上限 {GMB} MB" if GMB else ""), cm / bm, (GMB / bm + 1e-9) if GMB else 1.15)
# 2026-12-20 指示 20261220132600127: 動きの確かめ(席・ボタン・ワープ・動く物・出現場所)の「だめ」が相手より増えたら捨てる(相手に数が無い時は見ない)
pn = lambda j: max([v.get("play_ng") for v in (j or {}).get("cluster", {}).values() if v.get("play_ng") is not None] or [-1])
if pn(base) >= 0 and pn(c) > pn(base): why.append(f"動きの確かめの「だめ」が {pn(base)} → {pn(c)} に増えた")
grp = lambda f: "1F" if f == "1F" else "2F〜7F"
# 2026-12-22 指示 20261222120100199(本人「減るならいいんじゃない？」): 本人が比べの画と数を見て入れると決めた場所は、行のメモの
#   「見た目よい:指示番号:場所=色の差」(例 見た目よい:20261222120100199:06=6.2)を JUDGE_LOOK に入れ、その場所だけ見せた数(+0.1)までの色の差を許す
LOOK = {}
for t in os.environ.get("JUDGE_LOOK", "").split(","):
    mm = re.fullmatch(r"(20\d{15}):(\d{2})=(\d{1,2}(?:\.\d)?)", t.strip())
    if mm: LOOK[mm.group(2)] = (mm.group(1), float(mm.group(3)))
G = {}
for k, v in cv.items():
    b = bv.get(k)
    if not b: continue
    ds, dc = v["shape"] - b["shape"], v["color"] - b["color"]
    if ds < -SHAPE1: why.append(f"{k} {v['name']} 形 {b['shape']}→{v['shape']}")
    if dc > COLOR1:
        if k in LOOK and v["color"] <= LOOK[k][1] + .1: grow.append(f"{k} {v['name']} 色の差 {b['color']}→{v['color']}(本人が画で決めた、指示 {LOOK[k][0]}・見せた数 {LOOK[k][1]})")
        else: why.append(f"{k} {v['name']} 色の差 {b['color']}→{v['color']}")
    g = G.setdefault(grp(v["floor"]), [0, 0.0, 0.0]); g[0] += 1; g[1] += ds; g[2] += dc
for g, (n, s, col) in G.items():
    if s / n < -SHAPE_AVG: why.append(f"{g} の形の平均 {s/n:+.3f}")
    if col / n > COLOR_AVG: why.append(f"{g} の色の差の平均 {col/n:+.2f}")
# 2026-12-27 指示 20261227161100260: 候補の commit に「道具の直し(宇宙ホテルの見た目は変えない)」があれば(inspect_gate.py が main へ直に送らせない)、
#   見た目が変わらないことをここで確かめる: 比べた全部の場所で 形の差 0.003・色の差 0.15 まで(値の出どころ: 同じ見本・同じ組み立ての回どうしの揺れの見当。広すぎれば下げる)
SAME = "道具の直し(宇宙ホテルの見た目は変えない)"
JB = os.environ.get("JUDGE_BRANCH", ""); JBASE = os.environ.get("BASE", "main")
ok_ref = lambda r: subprocess.run(["git", "-C", R, "rev-parse", "-q", "--verify", r + "^{commit}"], capture_output=True).returncode == 0
if re.fullmatch(r"[\w./-]+", JB) and re.fullmatch(r"[\w./-]+", JBASE) and ok_ref(f"origin/{JB}") and ok_ref(f"origin/{JBASE}"):   # 枝が無い所(自己テストの使い捨ての git)では見ない
    lr = subprocess.run(["git", "-C", R, "log", "--format=%B", f"origin/{JBASE}..origin/{JB}"], capture_output=True, text=True); lg = lr.stdout
    if lr.returncode != 0: why.append(f"候補の commit(origin/{JBASE}..origin/{JB})を読めず、「{SAME}」の確かめができない")
    if SAME in lg:
        if NOV or not G: why.append(f"「{SAME}」の候補は比べの段(floors)で確かめる(比べた場所が無い)")
        for k, v in cv.items():
            b = bv.get(k)
            if b and (abs(v["shape"] - b["shape"]) > .003 or abs(v["color"] - b["color"]) > .15): why.append(f"「{SAME}」なのに {k} {v['name']} が変わった: 形 {b['shape']}→{v['shape']}・色の差 {b['color']}→{v['color']}")
print("捨てる" if why else "採る")
print("比べた相手: " + (bp if base else "なし") + " / " + "・".join(f"{g} {n}か所 形{s/n:+.3f} 色{col/n:+.2f}" for g, (n, s, col) in G.items()))
for w in why: print("- " + w)
for w in grow: print("- " + w)
if REFSKIP: print("- 見本の画を撮り直した場所は比べない: " + "・".join(REFSKIP))
if csp: print(f"{spl} 最大 {bsp if bsp else '-'}→{csp}")
sys.exit(1 if why else 0)
