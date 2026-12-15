# 今までの実績を工程ごとに数える(2026-12-15 [道具] 指示 20261215122500078・00080・00082)。数え方: docs/worklog.md の1行 = Claude が入った1回(push・結果を読む・判断)。
# 行は言葉で工程に分ける(上から最初に当たった物)。額は外の記録 credit-log.md(CREDIT_LOG)の最初と最後の額の差を行の数で割った見当(スレッドをまたぐので工程ごとの額は見当)。
# 使い方: python3 -I tools/world/baseline.py <リポジトリ>   新しいワールドでも同じ数え方で比べる
import re, sys, os
R = sys.argv[1]
ST = [("ミス・再発防止の記録", r"ミス|再発防止|selftest 7|CLAUDE\.md"),
      ("用意(Actions・GameCI・ライセンス・CCK)", r"ライセンス|GameCI|licens|CCK を入れ|Docker|cache|場所を空け|unity_diag\.sh|workflow を足"),
      ("見本の書き出し・見本を撮る", r"書き出|export|shoot|見本を撮|見本の画|render-bgm|見本の音"),
      ("現地調査からの直し", r"現地|指示 2026121511[3-9]|指示 202612151[2-9]|魚|看板|ソファ|エレベーター|星・流れ星"),
      ("上げる", r"cluster-upload|上げる|上げた|サムネイル|アップロード"),
      ("4つ向けの確かめ・組み立て", r"cluster-check|cluster の確かめ|組み立て|4つ向け|Windows|Mac|iOS|Android"),
      ("見た目合わせ(試し・比べ)", r"v\d+|r\d+|比べ|色の差|にじみ|霧|輪郭|明る|後処理|映り込み|床"),
      ("建物を組む(Builder)", r"Builder|階|椅子|部屋|壁|置い")]
CL = os.environ.get("CREDIT_LOG", "/mnt/project-files/space-hotel/credit-log.md")   # 額の記録はリポジトリの外(指示 20261215125900090)
L = [l for l in open(os.path.join(R, "docs/worklog.md"), encoding="utf-8") if re.match(r"- 20\d\d-", l)]
cnt = {}
for l in L:
    k = next((n for n, p in ST if re.search(p, l)), "その他")
    cnt[k] = cnt.get(k, 0) + 1
C = [(m.group(1), int(m.group(2))) for m in re.finditer(r"^- (20\S+ \S+) .*?\$(\d+)", (open(CL, encoding="utf-8").read() if os.path.exists(CL) else ""), re.M)]
if not C: print(f"worklog の行(Claude が入った回): {len(L)}(額は外の記録 {CL} が無いので出さない)"); sys.exit(0)
a, b = C[0], C[-1]
span = [l for l in L if l[2:18] >= a[0]]
per = (b[1] - a[1]) / max(1, len(span))
print(f"worklog の行(Claude が入った回): {len(L)}  / 額の記録 {a[0]} ${a[1]} → {b[0]} ${b[1]}(その間の行 {len(span)}、1行あたり 見当 ${per:.2f})")
for n, _ in ST + [("その他", "")]:
    if n in cnt: print(f"  {n}: {cnt[n]} 回(見当 ${cnt[n] * per:.0f})")
