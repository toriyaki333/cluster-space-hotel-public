#!/bin/sh
# 宇宙ホテル: Unity を開いたままにし、閉じたり固まったりしたら自動で開き直す(2026-12-13 v15)。
# 使い方(最初に1回、裏で動かしたままにする):
#   UNITY_BIN=<Unity の実行ファイル> nohup sh tools/muse/keep_unity.sh > /tmp/keep_unity.log 2>&1 &
#   UNITY_PROJECT: Unity のプロジェクトの場所(必ず付ける)
#   UNITY_ARGS: いつも付けている引数があれば(例 ライセンスや描き方の指定)
# 開いた Unity の中では SpaceHotelTrigger.Serve が run_diag.txt を0.5秒ごとに見て、置かれたら試しを回す(tools/muse/run.sh が置く)。
# 生きている印 unity_alive.txt が10分より古くなったら(試しの最中は書けないので長めに取る)固まったとみて開き直す。
set -u
# 2026-12-13 止めた: Muse の機械で Unity が11個にふくらみ、開き直しが止まらなかった(止める仕組みが働かなかった)。
# 原因が分かり、わざと失敗させて止まることを確かめるまで使わない。毎回の試しは run.sh が Unity を1回だけ起こして閉じる形
[ "${KEEP_UNITY_FORCE:-}" = 1 ] || { echo "keep_unity.sh は今は使いません(2026-12-13 止めた)。sh tools/muse/run.sh を使ってください"; exit 1; }
# 動いている間に git pull でこのファイルが書き変わると sh が読み違えるので、/tmp に写した物で動かす
# 写す先は毎回別の名前(2つ目を起こすと同じ名前の写しを上書きし、1つ目が読み違えるため)
if [ -z "${KEEP_SELF:-}" ]; then T=$(mktemp /tmp/keep_unity_run.XXXXXX); cp "$0" "$T"; export KEEP_SELF=1; exec sh "$T" "$@"; fi
: "${UNITY_BIN:?UNITY_BIN=<Unity の実行ファイル> を付けてください}"
P=${UNITY_PROJECT:-}
# 2026-12-13: 場所を当て推量しない(別のプロジェクトを開いてしまうため)。必ず UNITY_PROJECT で渡す
[ -n "$P" ] || { echo "UNITY_PROJECT=<Unity のプロジェクトの場所> を付けてください"; exit 1; }
[ -f "$P/Assets/SpaceHotel/Editor/SpaceHotelTrigger.cs" ] || { echo "$P に SpaceHotelTrigger.cs がありません。プロジェクトの場所が違うか、C# のコピーがまだです"; exit 1; }
echo "プロジェクト: $P"
[ -n "$P" ] && [ -d "$P/Assets" ] || { echo "Unity のプロジェクトが見つかりません。UNITY_PROJECT=... を付けてください"; exit 1; }
DESK=$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")
SS=${SPACEHOTEL_SS:-$DESK/宇宙ホテルSS}; mkdir -p "$SS"
# 同時に2つ動かさない(2つ目は止まる)。残った Unity を閉じるより先に見る(2つ目が1つ目の Unity を閉じてしまうため。自己テストで見つけた)
LOCK="$SS/keep_unity.lock"
if ! mkdir "$LOCK" 2>/dev/null; then
  if kill -0 "$(cat "$LOCK/pid" 2>/dev/null || echo 0)" 2>/dev/null; then echo "keep_unity.sh はもう動いています(pid $(cat "$LOCK/pid"))。2つ目は起こしません"; exit 1; fi
  rm -rf "$LOCK"; mkdir "$LOCK"
fi
echo $$ > "$LOCK/pid"; trap 'rm -rf "$LOCK"' EXIT; trap 'exit 1' INT TERM
# 同じプロジェクトを開いている Unity が残っていると、こちらの Unity は開けない(プロジェクトの鍵が取られている)。
# 前の試し(run.sh の古い版が -quit なしで起こした物など)が残っていれば閉じる
others() { pgrep -f -- "-projectPath $P" | grep -v "^$$\$" || true; }
o=$(others)
if [ -n "$o" ]; then
  echo "$(date '+%F %T') 同じプロジェクトの Unity が残っているので閉じます: $o"
  kill $o 2>/dev/null; sleep 10; kill -9 $(others) 2>/dev/null || true
fi
while true; do
  # 開く前に毎回、同じプロジェクトの物が残っていないか見る。残っていれば開かずに止める(閉じたはずの Unity が別の物を残していた時に増えないように)
  o=$(others)
  if [ -n "$o" ]; then echo "$(date '+%F %T') 同じプロジェクトの物が残っているので開かずに止めます: $o"; exit 1; fi
  echo "$(date '+%F %T') Unity を開きます"
  rm -f "$SS/unity_alive.txt"
  # -quit を付けないので、開いたままになる。-batchmode なので画面は出さない
  # shellcheck disable=SC2086
  # -executeMethod の Serve が止まらずに見張る(batchmode の毎こまの更新に頼らない。2026-12-13 v15 で、それに頼った形は閉じて開き直すのをくり返した)
  "$UNITY_BIN" -batchmode -projectPath "$P" -executeMethod SpaceHotel.SpaceHotelTrigger.Serve -logFile "$SS/unity.log" ${UNITY_ARGS:-} &
  pid=$!; started=$(date +%s)
  while kill -0 "$pid" 2>/dev/null; do
    sleep "${KEEP_POLL:-15}"
    if [ -f "$SS/unity_alive.txt" ]; then
      age=$(( $(date +%s) - $(cat "$SS/unity_alive.txt" 2>/dev/null || echo 0) ))
      if [ "$age" -gt 600 ]; then echo "$(date '+%F %T') 生きている印が ${age} 秒古いので開き直します"; kill "$pid"; sleep 10; kill -9 "$pid" 2>/dev/null; fi
    fi
  done
  echo "$(date '+%F %T') Unity が閉じました。unity.log の最後:"; tail -5 "$SS/unity.log" 2>/dev/null
  grep -q "another Unity instance is running" "$SS/unity.log" 2>/dev/null && echo "  → ほかの Unity が同じプロジェクトを開いています。それを閉じてください"
  # 1分もたずに閉じるのが3回続いたら、開き直すのをやめる(くり返しても直らないため。理由は上の unity.log の最後)
  if [ $(( $(date +%s) - started )) -lt 60 ]; then fast=$((${fast:-0}+1)); else fast=0; fi
  if [ "$fast" -ge 3 ]; then echo "$(date '+%F %T') 1分もたずに閉じるのが3回続いたので止めます。unity.log の最後の30行を貼ってください"; exit 1; fi
  echo "$(date '+%F %T') 5秒後に開き直します"
  sleep "${KEEP_GAP:-5}"
done
