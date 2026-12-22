#!/bin/sh
# 宇宙ホテル: GitHub Actions の中(GameCI の Unity の Docker)で、Muse と同じ短い試しを1回回す(2026-12-13、ユーザー「GameCI やって」)。
# .github/workflows/unity-diag.yml が docker run で呼ぶ。Muse の流れ(tools/muse/)は変えない。
# 段: Mesa を入れる → CI 用のプロジェクトを組む → ライセンス → (初回だけ)色空間を Linear → 撮る → ライセンスを返す
# 結果: $CI_OUT に diag_report.txt・画像・ci_times.txt・ci_project.txt・unity_tail.txt(ユーザー名とパスワードは消してから置く)
# 環境変数:
#   UNITY_EMAIL・UNITY_PASSWORD: Unity のアカウント(GitHub の Secrets から。ライセンスの取り出しと返しに使う)
#   UNITY_LICENSE: (なくてよい)Unity_lic.ulf の中身。上の2つで取れなかった時だけ使う
#   CI_REPO(既定 /work)・CI_PROJECT(既定 $CI_REPO/.ci/project)・CI_OUT(既定 /out)
#   CI_DIAG・CI_VIEWS・CI_SIZE: tools/ci/diag.env の撮る物を、この回だけ変える
#   CI_METHOD・CI_RESULT・CI_REPORT: 撮る入口・結果のフォルダ(宇宙ホテルSS の下)・報告の名前。既定は短い試し
#     (SpaceHotel.SpaceHotelCi.Run・Unity_1F_diag・diag_report.txt)。階ごとの比べ(.github/workflows/unity-floors.yml)は
#     SpaceHotel.SpaceHotelFloors.RunCi・Unity_floors・floors_report.txt(2026-12-13、7階までのスレッド)
#   CI_MANIFEST: Packages/manifest.json の元(リポジトリからの道。既定 tools/ci/project/Packages/manifest.json)。
#     cluster に上げる前の確かめ(.github/workflows/cluster-check.yml)は Creator Kit 入りの tools/ci/cluster/manifest.json(2026-12-15 [色])
#   CI_EXTRA_CS: Assets/Editor に足して写す .cs(リポジトリからの道、空白で区切る)
#   CI_BUILD_TARGET: Unity を起こす時の -buildTarget(例 Win・OSXUniversal・iOS・Android。Docker の Unity に入っている向けだけ)
#   CI_OK_GREP: 報告にこの文が無ければ失敗(7)にする
#   CI_NO_QUIT=1: -quit を付けない(cluster の通信は async。入口が終わったら自分で EditorApplication.Exit する。tools/ci/SpaceHotelClusterUpload.cs)
#   CLUSTER_ACCESS_TOKEN: cluster のトークン(cluster-upload.yml の時だけ。ログからは消す)
#   自己テスト用: UNITY_CMD(既定 unity-editor)・LIC_CMD・CI_SKIP_APT=1・SPACEHOTEL_SS
set -u
REPO=${CI_REPO:-/work}; P=${CI_PROJECT:-$REPO/.ci/project}; OUT=${CI_OUT:-/out}
UNITY=${UNITY_CMD:-unity-editor}
SS=${SPACEHOTEL_SS:-$HOME/Desktop/宇宙ホテルSS}   # SpaceHotelTrigger・Diag はデスクトップ/宇宙ホテルSS を使う(Docker の中では $HOME/Desktop)
mkdir -p "$OUT" "$SS"
now() { date +%s.%N; }
dt() { awk -v a="$1" -v b="$2" 'BEGIN{printf "%.1f", b-a}'; }
TIMES="$OUT/ci_times.txt"; : > "$TIMES"
lap() { t=$(now); echo "  $1: $(dt "$T" "$t") 秒" >> "$TIMES"; T=$t; }
status() { echo "$1" > "$OUT/status.txt"; echo "[CI] $1"; }
# ユーザー名・パスワードを消す(Unity は引数をログに書くため。消してから $OUT に置く)
scrub() { python3 -I -c '
import os,sys
s=open(sys.argv[1],encoding="utf-8",errors="replace").read()
for k in ("UNITY_PASSWORD","UNITY_EMAIL","UNITY_LICENSE","CLUSTER_ACCESS_TOKEN"):
    v=os.environ.get(k,"")
    if len(v)>=3: s=s.replace(v,"***")
sys.stdout.write(s)' "$1"; }
HOW=""
give_back() {
  # ライセンスを返す(返さないと Unity Personal の席が CI に残り、Muse の機械など別の所で使えなくなるおそれ)
  [ "$HOW" = client ] || return 0
  "$UNITY" -quit -nographics -returnlicense -username "$UNITY_EMAIL" -password "$UNITY_PASSWORD" -logFile /tmp/ci_return.log >/dev/null 2>&1
  if grep -q "Successfully returned" /tmp/ci_return.log 2>/dev/null; then echo "ライセンス: 返した" >> "$TIMES"; else echo "ライセンス: 返せたか分からない(Unity のアカウントのページで確かめる)" >> "$TIMES"; fi
  rm -f /tmp/ci_return.log
}
finish() {
  give_back
  [ -f "$OUT/unity.log" ] && { scrub "$OUT/unity.log" > "$OUT/unity.log.tmp"; mv "$OUT/unity.log.tmp" "$OUT/unity.log"; tail -n 80 "$OUT/unity.log" > "$OUT/unity_tail.txt"; }
  # 最後の守り: 消し残しがあればそのファイルを捨てる
  for k in "${UNITY_PASSWORD:-}" "${UNITY_EMAIL:-}" "${CLUSTER_ACCESS_TOKEN:-}"; do
    [ ${#k} -ge 3 ] || continue
    grep -rlF -- "$k" "$OUT" 2>/dev/null | while read -r f; do rm -f "$f"; echo "消し残しがあったので捨てた: $(basename "$f")" >> "$TIMES"; done
  done
  echo "  全体(Docker の中): $(dt "$T0" "$(now)") 秒" >> "$TIMES"
}
T0=$(now); T=$T0
trap finish EXIT

# 0. ライセンスの秘密が無ければ Unity を起こさない
if { [ -z "${UNITY_EMAIL:-}" ] || [ -z "${UNITY_PASSWORD:-}" ]; } && [ -z "${UNITY_LICENSE:-}" ]; then
  status "ライセンスの秘密がありません(GitHub の Settings → Secrets and variables → Actions に UNITY_EMAIL・UNITY_PASSWORD を入れる)"; exit 3
fi

# 1. 描く物を Muse と同じ Mesa(llvmpipe)にする(Docker の Unity には入っていないことがあるため。Ubuntu 24.04 の更新版)
if [ "${CI_SKIP_APT:-}" != 1 ]; then
  apt-get -q update >/dev/null 2>&1 && apt-get -q install -y --no-install-recommends libgl1-mesa-dri libglx-mesa0 >/dev/null 2>&1 || echo "[CI] Mesa を入れられませんでした(そのまま進む)"
fi
lap "Mesa を入れる"

# 2. CI 用のプロジェクト(Packages と ProjectVersion は tools/ci/project、Assets/SpaceHotel はリポジトリから上書き。Library は前の回の物を使う)
mkdir -p "$P/Assets/Editor" "$P/Packages" "$P/ProjectSettings"
cp "$REPO/${CI_MANIFEST:-tools/ci/project/Packages/manifest.json}" "$P/Packages/manifest.json"
cp "$REPO/tools/ci/project/ProjectSettings/ProjectVersion.txt" "$P/ProjectSettings/"
# Assets/SpaceHotel の下のフォルダは全部写す(Built・Cache は Unity の中で作る物なので除く)。
# 2026-12-15 [色]: Editor・Shaders・Data の3つだけを名前で写していて、足した Audio(BGM)が写らず、回4・回5 の組み立てに曲が入らなかった(selftest 7g が見張る)
mkdir -p "$P/Assets/SpaceHotel"
for m in $(cd "$REPO/Assets/SpaceHotel" && ls -d */ | tr -d /); do
  case "$m" in Built|Cache) continue ;; esac
  rm -rf "$P/Assets/SpaceHotel/$m"; cp -r "$REPO/Assets/SpaceHotel/$m" "$P/Assets/SpaceHotel/"
  [ -f "$REPO/Assets/SpaceHotel/$m.meta" ] && cp "$REPO/Assets/SpaceHotel/$m.meta" "$P/Assets/SpaceHotel/"
done
cp "$REPO/tools/ci/SpaceHotelCi.cs" "$P/Assets/Editor/"
for f in ${CI_EXTRA_CS:-}; do cp "$REPO/$f" "$P/Assets/Editor/"; done
BT=""; [ -n "${CI_BUILD_TARGET:-}" ] && BT="-buildTarget $CI_BUILD_TARGET"
Q="-quit"; [ "${CI_NO_QUIT:-}" = 1 ] && Q=""
lap "プロジェクトを組む"
TCOPY=$(tail -1 "$TIMES" | sed 's/.*: \(.*\) 秒/\1/')

# 3. ライセンス(Unity の licensing client で Personal を取る。だめなら UNITY_LICENSE の .ulf)
if [ -n "${UNITY_EMAIL:-}" ] && [ -n "${UNITY_PASSWORD:-}" ]; then
  LC=${LIC_CMD:-$(find "${UNITY_PATH:-/opt/unity}" -type f -name Unity.Licensing.Client 2>/dev/null | head -1)}
  if [ -n "$LC" ]; then
    "$LC" --activate-all --include-personal --username "$UNITY_EMAIL" --password "$UNITY_PASSWORD" > /tmp/ci_act.log 2>&1
    if grep -qE "Serial number assigned to|ASSIGN_SEAT|Activation processed successfully" /tmp/ci_act.log; then HOW=client; else scrub /tmp/ci_act.log | tail -n 30 > "$OUT/license_try.txt"; fi
    rm -f /tmp/ci_act.log
  else echo "licensing client が見つかりません" > "$OUT/license_try.txt"; fi
fi
if [ -z "$HOW" ] && [ -n "${UNITY_LICENSE:-}" ]; then
  mkdir -p "$HOME/.local/share/unity3d/Unity"; printf '%s\n' "$UNITY_LICENSE" | tr -d '\r' > "$HOME/.local/share/unity3d/Unity/Unity_lic.ulf"; HOW=ulf
fi
[ -n "$HOW" ] || { status "ライセンスを取れませんでした(license_try.txt。Unity のアカウントの2段階認証が有ると取れません)"; exit 4; }
echo "ライセンス: $HOW" >> "$TIMES"
lap "ライセンスを取る"

# 4. 初回だけ: 色空間を Linear にして保存(SpaceHotelBuilder は Gamma だと作らずに止まる)。2回目からは Library と一緒に残る
if ! grep -q "m_ActiveColorSpace: 1" "$P/ProjectSettings/ProjectSettings.asset" 2>/dev/null; then
  "$UNITY" -quit -projectPath "$P" $BT -force-glcore -executeMethod SpaceHotel.SpaceHotelCi.Prepare -logFile "$OUT/unity_prepare.log" >/dev/null 2>&1
  [ -f "$OUT/unity_prepare.log" ] && { scrub "$OUT/unity_prepare.log" | tail -n 60 > "$OUT/unity_prepare_tail.txt"; rm -f "$OUT/unity_prepare.log"; }
  lap "初回の準備(取り込み・色空間)"
  if ! grep -q "m_ActiveColorSpace: 1" "$P/ProjectSettings/ProjectSettings.asset" 2>/dev/null; then
    if grep -qi "no valid.*license\|license.*not.*valid\|not.*activated" "$OUT/unity_prepare_tail.txt" 2>/dev/null; then status "Unity がライセンスを受け付けませんでした(unity_prepare_tail.txt)"; else status "色空間を Linear にできませんでした(unity_prepare_tail.txt)"; fi
    exit 5
  fi
fi

# 5. 撮る(Muse の run.sh と同じ run_diag.txt を置き、SpaceHotelTrigger.RunNow を1回だけ)
rm -f "$SS/run_diag_done.txt"
{ grep -v '^\s*#' "$REPO/tools/ci/diag.env" | grep '=.' | grep -v "^SPACEHOTEL_DIAG=\|^SPACEHOTEL_VIEWS=\|^SPACEHOTEL_SIZE="
  D=${CI_DIAG:-$(sed -n 's/^SPACEHOTEL_DIAG=//p' "$REPO/tools/ci/diag.env")}; [ -n "$D" ] && echo "SPACEHOTEL_DIAG=$D"
  V=${CI_VIEWS:-$(sed -n 's/^SPACEHOTEL_VIEWS=//p' "$REPO/tools/ci/diag.env")}; [ -n "$V" ] && [ "$V" != all ] && echo "SPACEHOTEL_VIEWS=$V"
  Z=${CI_SIZE:-$(sed -n 's/^SPACEHOTEL_SIZE=//p' "$REPO/tools/ci/diag.env")}; [ -n "$Z" ] && echo "SPACEHOTEL_SIZE=$Z"
  [ -f "$REPO/docs/ref/version.txt" ] && echo "SPACEHOTEL_REF_DIR=$REPO/docs/ref"
  echo "SPACEHOTEL_T_PULL=0"; echo "SPACEHOTEL_T_COPY=$TCOPY"; echo "BUILD=0"
} > "$SS/run_diag.tmp"
mv "$SS/run_diag.tmp" "$SS/run_diag.txt"
cp "$SS/run_diag.txt" "$OUT/run_diag.txt"
METHOD=${CI_METHOD:-SpaceHotel.SpaceHotelCi.Run}; REP=${CI_REPORT:-diag_report.txt}
CI_OUT="$OUT" timeout "${CI_UNITY_TIMEOUT:-2400}" "$UNITY" $Q -projectPath "$P" $BT -force-glcore -executeMethod "$METHOD" -logFile "$OUT/unity.log" >/dev/null 2>&1
lap "Unity で撮る(起動・取り込み・作る・撮る)"
D="$SS/${CI_RESULT:-Unity_1F_diag}"
if [ ! -f "$SS/run_diag_done.txt" ] || [ ! -f "$D/$REP" ]; then status "終わりの印か $REP がありません(unity_tail.txt)"; exit 6; fi
cp "$D/$REP" "$OUT/"; cp "$D"/*.jpg "$OUT/" 2>/dev/null || true; cp "$D"/*.tsv "$OUT/" 2>/dev/null || true   # 2026-12-23 総点検の全部の行(inspect_all.tsv)
cp "$D"/*_hdr.f16.gz "$OUT/" 2>/dev/null || true   # v43: 後処理の前の HDR(Diag の SET hdr=1)
if [ -n "${CI_OK_GREP:-}" ] && ! grep -qF -- "$CI_OK_GREP" "$D/$REP"; then status "ng($REP に「$CI_OK_GREP」が無い)"; exit 7; fi
status "ok"
exit 0
