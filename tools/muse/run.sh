#!/bin/sh
# 宇宙ホテル: Muse が1つのコマンドで短い試しを回す(v15〜)。段ごとの秒を測り、数字を先に push、画像はあとで push。
# 使い方: sh tools/muse/run.sh v15 [撮る物 例 A]
#   UNITY_BIN: Unity の実行ファイル。毎回 -batchmode -quit で1回だけ起こし、SpaceHotelTrigger.RunNow が撮って閉じる(保存したシーンを開く)
#   UNITY_ARGS: いつも付けている引数があれば
#   UNITY_PROJECT: Unity のプロジェクトの場所(必ず付ける)
set -eu
V=${1:?版を書いてください 例 v15}; PICK=${2:-}
REPO=$(cd "$(dirname "$0")/../.." && pwd)
now() { date +%s.%N; }
dt() { awk -v a="$1" -v b="$2" 'BEGIN{printf "%.1f", b-a}'; }
P=${UNITY_PROJECT:-}
# 2026-12-13: 場所を当て推量しない(別のプロジェクトを開いてしまうため)。必ず UNITY_PROJECT で渡す
[ -n "$P" ] || { echo "UNITY_PROJECT=<Unity のプロジェクトの場所> を付けてください"; exit 1; }
[ -f "$P/Assets/SpaceHotel/Editor/SpaceHotelTrigger.cs" ] || { echo "$P に SpaceHotelTrigger.cs がありません。プロジェクトの場所が違うか、C# のコピーがまだです"; exit 1; }
echo "プロジェクト: $P"
[ -n "$P" ] && [ -d "$P/Assets" ] || { echo "Unity のプロジェクトが見つかりません。UNITY_PROJECT=... を付けてください"; exit 1; }
DESK=$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")
SS=${SPACEHOTEL_SS:-$DESK/宇宙ホテルSS}; mkdir -p "$SS"
# 見本の画の版(撮る前の確かめで使う)。無ければ一番新しい docs/debug/*/ref を使う
# 2026-12-13: 撮り直した今の見本は docs/ref(GitHub Actions が置く)。無ければ前の docs/debug/*/ref
if [ -z "${SPACEHOTEL_REF_DIR:-}" ]; then [ -f "$REPO/docs/ref/version.txt" ] && SPACEHOTEL_REF_DIR="$REPO/docs/ref" || SPACEHOTEL_REF_DIR=$(ls -d "$REPO"/docs/debug/*/ref 2>/dev/null | sort | tail -1 || true); fi
OUT="$REPO/docs/debug/$(date +%Y-%m-%d)-$V"; mkdir -p "$OUT"

# 重い仕事を同時に走らせない(同じ機械の力を取り合って両方遅くなるため)
if pgrep -f "shoot_ref.js|export.js|chrome|chromium" >/dev/null 2>&1; then echo "見本を撮る物(shoot_ref.js・export.js・ブラウザ)が動いています。終わってから回してください"; exit 1; fi
t0=$(now)
# 前の回の push が裏でまだ動いていれば終わるまで待つ(取り込みとぶつからないように。最大30秒)
i=0; while [ -d "$REPO/.git/spacehotel_push.lock" ] && [ $i -lt 30 ]; do sleep 1; i=$((i+1)); done
rmdir "$REPO/.git/spacehotel_push.lock" 2>/dev/null || true   # 30秒待っても残っていれば、前の回が途中で止まった印なので外す
# 取り込み(2026-12-13: 9.3秒・実測 → 変わっていなければ1回問い合わせるだけ。変わっていれば main だけを取り込む)
R=$(git -C "$REPO" ls-remote origin refs/heads/main | cut -f1)
if [ -n "$R" ] && [ "$R" != "$(git -C "$REPO" rev-parse HEAD)" ]; then
  git -C "$REPO" fetch -q --no-tags origin main && git -C "$REPO" merge -q --ff-only FETCH_HEAD
fi
t1=$(now)
# 前の回から変わった Assets/SpaceHotel の物だけコピー(何も消さない)。初めての時は Editor の C# と source_version.txt
LAST="$P/.spacehotel_last"; HEAD=$(git -C "$REPO" rev-parse HEAD)
if [ -f "$LAST" ] && git -C "$REPO" cat-file -e "$(cat "$LAST")" 2>/dev/null; then
  CH=$(git -C "$REPO" diff --name-only "$(cat "$LAST")" HEAD -- Assets/SpaceHotel)
else
  CH=$(cd "$REPO" && ls Assets/SpaceHotel/Editor/*.cs Assets/SpaceHotel/Data/source_version.txt)
fi
BUILD=0; NCOPY=0
for f in $CH; do
  [ -f "$REPO/$f" ] || continue
  cmp -s "$REPO/$f" "$P/$f" && continue   # 中身が同じなら写さない(写すと Unity が読み直してコンパイルする)
  NCOPY=$((NCOPY+1))
  mkdir -p "$P/$(dirname "$f")"; cp "$REPO/$f" "$P/$f"
  # Mirror.shader は材質を作り直さなくても効く(足した値は既定のまま使われる)ので、作る段(約32秒)を起こさない
  case "$f" in */Shaders/Mirror.shader) ;; *SpaceHotelBuilder.cs|*/Shaders/*) BUILD=1;; */Data/source_version.txt) ;; */Data/*) BUILD=1;; esac
done
t2=$(now)
rm -f "$SS/run_diag_done.txt"
{ echo "SPACEHOTEL_FAST=1"; echo "SPACEHOTEL_FALLOFF=1"; echo "SPACEHOTEL_CELL=8"
  [ -n "$PICK" ] && echo "SPACEHOTEL_DIAG=$PICK"
  # 2026-12-13: 速さのため、既定は 04 の1か所だけ撮る(1枚 15〜22秒・実測)。全部の場所は VIEWS=all、選ぶ時は VIEWS=05旧,04
  V2=${VIEWS:-04}; [ "$V2" = all ] || echo "SPACEHOTEL_VIEWS=$V2"
  # 撮る大きさ(既定 800x450。数字だけ見る回は SIZE=400x225 で描く時間を減らせる見込み・見当)
  [ -n "${SIZE:-}" ] && echo "SPACEHOTEL_SIZE=$SIZE"
  [ -n "${SPACEHOTEL_REF_DIR:-}" ] && echo "SPACEHOTEL_REF_DIR=$SPACEHOTEL_REF_DIR"
  [ $NCOPY -eq 0 ] && echo "REFRESH=0"
  echo "BUILD=$BUILD"; echo "SPACEHOTEL_T_PULL=$(dt "$t0" "$t1")"; echo "SPACEHOTEL_T_COPY=$(dt "$t1" "$t2")"
} > "$SS/run_diag.tmp"
mv "$SS/run_diag.tmp" "$SS/run_diag.txt"
# Unity を1回だけ起こし、撮ったら閉じる(-quit)。同じプロジェクトの Unity が残っていれば起こさずに止める(2つ以上は鍵の取り合いで壊れる)
[ -n "${UNITY_BIN:-}" ] || { rm -f "$SS/run_diag.txt"; echo "UNITY_BIN=<Unity の実行ファイル> を付けてください"; exit 1; }
n=$(pgrep -f -- "-projectPath $P" | wc -l)
if [ "$n" -gt 0 ]; then rm -f "$SS/run_diag.txt"; echo "同じプロジェクトの Unity が $n 個 残っています。全部閉じてから回してください(pkill -f -- \"-projectPath $P\")"; exit 1; fi
[ -f "$P/Assets/SpaceHotel_1F.unity" ] && echo "保存したシーン: あり(作る段を省けます)" || echo "保存したシーン: なし(この回は作る段 約32秒がかかり、保存されます)"
"$UNITY_BIN" -batchmode -quit -projectPath "$P" -executeMethod SpaceHotel.SpaceHotelTrigger.RunNow -logFile "$SS/unity.log" ${UNITY_ARGS:-} >/dev/null 2>&1 || true
# 閉じたあとに同じプロジェクトの物が残っていないか(残ると次の回が止まる。起動の仕組みが別の物を残す時の見張り)
n=$(pgrep -f -- "-projectPath $P" | wc -l); [ "$n" -gt 0 ] && echo "注意: Unity を閉じたのに同じプロジェクトの物が $n 個 残っています。次の回の前に pkill -f -- \"-projectPath $P\""
[ -f "$SS/run_diag_done.txt" ] || { echo "終わりの印がありません。unity.log の最後の30行を貼ってください"; exit 1; }
t3=$(now)
D="$SS/Unity_1F_diag"
cp "$D/diag_report.txt" "$OUT/"
cp "$D"/*.jpg "$OUT/" 2>/dev/null || true
echo "$HEAD" > "$LAST"
# 数字を先に出す。全体 = 取り込み〜数字が出るまで(2026-12-13: push は裏に回した。目標 60 秒)
sed -n '1,/^$/p' "$OUT/diag_report.txt"
echo "  全体(取り込み〜数字): $(dt "$t0" "$t3") / 60$(awk -v a="$t0" -v b="$t3" 'BEGIN{if(b-a>60)print "  ←超え"}')"
# 数字と画像を1回で push(裏で。終わりは $SS/push.log。次の回は終わるまで待つ)
mkdir "$REPO/.git/spacehotel_push.lock" 2>/dev/null || true
(
  set +e; trap 'rmdir "$REPO/.git/spacehotel_push.lock" 2>/dev/null' EXIT   # 途中で失敗しても印を必ず外す(外れないと次の回が30秒待つ。自己テストで見つけた)
  git -C "$REPO" add "$OUT"; git -C "$REPO" commit -q -m "$V 短い試しの数字と画像" || { echo "前の回と同じ中身なので push しません"; exit 0; }
  n=0; until git -C "$REPO" push -q origin HEAD:main; do n=$((n+1)); [ $n -ge 4 ] && { echo "push できませんでした"; break; }; sleep $((n*2)); git -C "$REPO" pull -q --rebase; done
  t5=$(now); echo "push: $(dt "$t3" "$t5") 秒"
) > "$SS/push.log" 2>&1 &
echo "  push は裏で動いています(結果は $SS/push.log)"
