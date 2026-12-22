# 直しの予約表(tools/world/queue.txt)を読み書きする(2026-12-20 [予約表] 指示 20261218035500099「上限を超えても動けるように」・00101「画像比較とかもぜーんぶバッチ化」)。
# world-queue.yml が使う。Claude はブランチを push して予約表に1行足すだけ。組み立て・比べ・採否・main への取り込みは Actions がする。
#   python3 -I tools/world/queue.py pick FILE            先頭の「待ち」を「回し中」にし、GITHUB_OUTPUT 向けに found/branch/platforms を出す
#   python3 -I tools/world/queue.py mark FILE BRANCH 状態 メモ   「回し中 BRANCH」の行を 状態(済・ng)にしてメモを足す
#   python3 -I tools/world/queue.py left FILE            「待ち」の数
# 行の形: 状態 ブランチ 向け [段] # メモ   (状態 = 待ち・回し中・済・ng、向け = windows など、段 = ref,export,bgm,check,floors から。無ければ check,floors)
#   ref・export・bgm は候補のブランチに書き出して push し、そのブランチで組み立てと比べをする(見本を直した時)
import os, re, sys
A = sys.argv[1:]; F = A[1]
L = open(F, encoding="utf-8").read().splitlines()
ROW = re.compile(r"^(待ち|回し中|済|ng) +(\S+) +(\S+)((?: +[a-z,]+)?)(.*)$")
STEPS = {"ref", "export", "bgm", "check", "floors", "upload"}   # upload: 2026-12-20 指示 00131。採って main に入れた後、候補が upload.env に「# 指示:」の行を足していれば cluster へ上げる
def save(): open(F, "w", encoding="utf-8").write("\n".join(L) + "\n")
if A[0] == "pick":
    for i, l in enumerate(L):
        m = ROW.match(l)
        if m and m.group(1) == "待ち":
            st = m.group(4).strip() or "check,floors"
            if not re.fullmatch(r"[\w./-]+", m.group(2)) or not re.fullmatch(r"(windows|mac|ios|android)(,(windows|mac|ios|android))*", m.group(3)) or not set(st.split(",")) <= STEPS:
                L[i] = f"ng {m.group(2)} {m.group(3)}{m.group(4)}{m.group(5)} / 行の形が違う"; save(); continue
            # 2026-12-21 本人「じゃあさ、ルールに書いたやつ全部仕組み化すればええやん」: CLAUDE.md「『違う』が2回続いたら、直し方ではなくやり方そのものを見直す」を予約表で止める。
            #   同じ指示番号の直しが採否で2回「捨てる」になっていたら、メモに「見直し:」(何を変えたか)が無い3回目は回さない(r32・r33 の 00167 のように)
            ids = {x[-5:] for x in re.findall(r"(?<!\d)(?:20\d{15}|0\d{4})(?!\d)", m.group(5))}
            nng = sum(1 for x in L[:i] if (mm := ROW.match(x)) and mm.group(1) == "ng" and "捨てる" in mm.group(5) and ids & {y[-5:] for y in re.findall(r"(?<!\d)(?:20\d{15}|0\d{4})(?!\d)", mm.group(5))})
            if ids and nng >= 2 and "見直し:" not in m.group(5):
                L[i] = f"ng {m.group(2)} {m.group(3)}{m.group(4)}{m.group(5)} / 同じ指示の直しが {nng} 回「捨てる」。やり方を見直し、メモに「見直し:」と何を変えたかを書いて積み直す"; save(); continue
            # 2026-12-21 指示 20261221192800184 本人「うーん、見えないならもういいよ」: 大理石のすじの試し(試しだけ:00183)を、前の回で見えたかを数で見ずに
            #   4 回組み立てた(試しの行は「捨てる」にならないので上の止めに数えられなかった)。同じ試しの番号の 3 回目からは、メモに「見直し:」(何を変えたか)と
            #   「前の結果: docs/debug/…」(前の回の画・数の場所。リポジトリにある所)が無ければ回さない
            tid = re.search(r"試しだけ:(20\d{15})", m.group(5))
            if tid:
                ntr = sum(1 for x in L[:i] if (mm := ROW.match(x)) and mm.group(1) in ("済", "ng") and f"試しだけ:{tid.group(1)}" in mm.group(5))
                pr = re.search(r"前の結果:\s*(docs/debug/\S+)", m.group(5)); root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(F))))
                prok = pr and (not F.endswith("tools/world/queue.txt") or os.path.exists(os.path.join(root, pr.group(1))))
                if ntr >= 2 and not ("見直し:" in m.group(5) and prok):
                    L[i] = f"ng {m.group(2)} {m.group(3)}{m.group(4)}{m.group(5)} / 同じ試しが {ntr} 回済。前の回の画・数を見て、メモに「見直し:」と「前の結果: docs/debug/…」を書いて積み直す"; save(); continue
            L[i] = f"回し中 {m.group(2)} {m.group(3)}{m.group(4)}{m.group(5)}"; save()
            gw = re.search(r"増えてよい:(20\d{15})", m.group(5))   # 2026-12-20 指示 00154: 本人が決めた重さの増え(judge.py の JUDGE_GROW)
            gm = re.search(r"大きさ上限:(\d{1,3}(?:\.\d)?)MB", m.group(5))   # 2026-12-20 指示 00157: 本人が見て決めた上げる大きさ(judge.py の JUDGE_GROW_MB)
            lk = re.findall(r"見た目よい:(20\d{15}):(\d{2})=(\d{1,2}(?:\.\d)?)", m.group(5))   # 2026-12-22 指示 20261222120100199: 本人が画で決めた場所ごとの色の差(judge.py の JUDGE_LOOK)
            tr = re.search(r"試しだけ:(20\d{15})", m.group(5))   # 2026-12-20 指示 00156: 測るだけで main に入れない(採否は出すが取り込まない)
            print(f"found=1\nbranch={m.group(2)}\nplatforms={m.group(3)}\nsteps=,{st},\ngrow={gw.group(1) if gw else ''}\ntrial={tr.group(1) if tr else ''}\ngrowmb={gm.group(1) if gm else ''}\nlook={','.join(f'{a}:{b}={c}' for a, b, c in lk)}"); sys.exit(0)
    print("found=0"); sys.exit(0)
if A[0] == "mark":
    br, st, note = A[2], A[3], " ".join(A[4:])
    for i, l in enumerate(L):
        m = ROW.match(l)
        if m and m.group(1) == "回し中" and m.group(2) == br:
            L[i] = f"{st} {br} {m.group(3)}{m.group(4)}{m.group(5)} / {note}"; save(); sys.exit(0)
    sys.exit(f"回し中の行が無い: {br}")
if A[0] == "left":
    print(sum(1 for l in L if (m := ROW.match(l)) and m.group(1) == "待ち")); sys.exit(0)
sys.exit("使い方: pick / mark / left")
