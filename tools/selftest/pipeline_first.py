# くり返す機械の作業は、ワールドの流れ(world-pipeline.yml)に入れてから回す(2026-12-15 [道具] 指示 20261215122900083
#   ユーザー「何かを頼んだ時、それを最高効率でやる仕組みの開発から始めなかったのはミス」)。
# 1) ブラウザ(playwright)か Unity(unityci/editor)を使う手順は、流れから呼ばれる(workflow_call があり world-pipeline.yml が uses する)か、
#    下の「流れの外」に理由付きで載っている物だけ。新しい手順を足して、どちらにも無ければ失敗する
# 2) 流れが呼ぶ手順は、組み立てる版(inputs.ref)で取り出す(書き出しが push した物を使うため)
# 3) CLAUDE.md に「手で回す前に道具から」の決まりがある
import re, sys, pathlib
R = pathlib.Path(sys.argv[1]); W = R / ".github/workflows"; bad = []
OUTSIDE = {  # 流れの外に置く手順と理由
    "inspect.yml": "仕上げの総点検(全階を数えて一覧1枚)。run.env の push で回し、直しの commit は一覧の行に結びつける(inspect_gate.py、指示 20261223071400230)",
    "setpass-probe.yml": "本当の SetPass を試しのプレイヤーで測る調べ(エディタの Render では Unity の数えが増えない、予約表 r78)。probe.env の push で回す",
    "cluster-upload.yml": "上げるはユーザーの「上げて」の後に upload.env の push だけで動く(cluster_upload_guard)",
    "unity-diag.yml": "1F の見た目の試し(diag.env の版ごとの調べ)。流れの比べは floors",
    "shoot-extra.yml": "見本に無い場所の見本の画を撮る1回きりの調べ",
    "shoot-bar-parts.yml": "部品ごとの見本の画の1回きりの調べ",
    "shoot-floor-parts.yml": "部品ごとの見本の画の1回きりの調べ",
    "light-contrib.yml": "光ごとの効き方の1回きりの調べ",
    "walk-heights.yml": "歩く高さの1回きりの調べ",
    "seats.yml": "座る所の書き出し(席の形が変わった時だけ)",
    "try-model.yml": "無料のモデルに置き換えた見た目を、決める前に1回撮る調べ(2026-12-20 指示 00142・00143)",
    "shoot-top7f.yml": "7F の椅子の向きを上から撮る1回きりの確かめ(2026-12-21 指示 20261221111600169)。毎回の向きの確かめは書き出しの armchair7f.js が流れの中でする",
    "lilac-ai.yml": "花瓶のライラックを無料の AI で作り、決める前に食卓に置いて1回撮る調べ(2026-12-27 指示 20261227115600258 本人「ライラックも改善しろ」)。入れると決めたら見本の直しとして予約表へ",
    "template-shot.yml": "見本の雛形(templates/preview)を直した時だけ、ブラウザで組めて撮れるかの確かめ(2026-12-20 指示 00121)",
}
pl = (W / "world-pipeline.yml").read_text(encoding="utf-8") if (W / "world-pipeline.yml").exists() else ""
if not pl: bad.append("world-pipeline.yml が無い")
called = set(re.findall(r"uses: \./\.github/workflows/([\w.-]+\.yml)", pl))
for f in sorted(W.glob("*.yml")):
    t = f.read_text(encoding="utf-8")
    if f.name == "world-pipeline.yml" or not re.search(r"playwright|unityci/editor", t): continue
    if f.name in called:
        if "workflow_call:" not in t: bad.append(f"{f.name} を流れが呼ぶのに workflow_call が無い")
        n = len(re.findall(r"- uses: actions/checkout@v4", t)); k = t.count("ref: '${{ inputs.ref }}'")
        if k < n: bad.append(f"{f.name} の取り出し {n} か所のうち {n - k} か所が inputs.ref を使っていない")
    elif f.name not in OUTSIDE:
        bad.append(f"{f.name} はブラウザか Unity を使うのに、流れ(world-pipeline.yml)にも「流れの外」にも無い")
# 4) workflow が git add する決まった名前のファイルが .gitignore で外れていない(2026-12-15 [道具] world-pipeline 回1: *.log で runs.log が外れ、要約の push が止まった)
import subprocess
for f in sorted(W.glob("*.yml")):
    for m in re.finditer(r"git add ([^\n|;&]+)", f.read_text(encoding="utf-8")):
        for x in m.group(1).split():
            if x.startswith(("-", "$", '"$')) or "$" in x or "*" in x: continue
            if subprocess.run(["git", "-C", str(R), "check-ignore", "-q", "--no-index", x]).returncode == 0:
                bad.append(f"{f.name} が git add する {x} が .gitignore で外れている")
cm = (R / "CLAUDE.md").read_text(encoding="utf-8") if (R / "CLAUDE.md").exists() else ""
if "手で回す前に" not in cm or "world-pipeline" not in cm: bad.append("CLAUDE.md に「手で回す前に道具(world-pipeline)から」の決まりが無い")
for b in bad: print("  " + b)
sys.exit(1 if bad else 0)
