#!/bin/sh
# 宇宙ホテル: 見張りが生きているかを30秒で確かめる(本番の試しの前に1回。2026-12-13 v15 の再発防止)
# 使い方: sh tools/muse/check_alive.sh   (UNITY_PROJECT・SPACEHOTEL_SS は run.sh と同じ)
P=${UNITY_PROJECT:-}
# 2026-12-13: 場所を当て推量しない(別のプロジェクトを開いてしまうため)。必ず UNITY_PROJECT で渡す
[ -n "$P" ] || { echo "UNITY_PROJECT=<Unity のプロジェクトの場所> を付けてください"; exit 1; }
[ -f "$P/Assets/SpaceHotel/Editor/SpaceHotelTrigger.cs" ] || { echo "$P に SpaceHotelTrigger.cs がありません。プロジェクトの場所が違うか、C# のコピーがまだです"; exit 1; }
echo "プロジェクト: $P"
DESK=$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")
SS=${SPACEHOTEL_SS:-$DESK/宇宙ホテルSS}
echo "keep_unity.sh: $(pgrep -f keep_unity_run.sh >/dev/null && echo 動いている || echo 動いていない)"
echo "同じプロジェクトの Unity: $(pgrep -f -- "-projectPath $P" | wc -l) 個(1個が正しい)"
i=0; while [ $i -lt 30 ]; do
  if [ -f "$SS/unity_alive.txt" ]; then age=$(( $(date +%s) - $(cat "$SS/unity_alive.txt") )); [ $age -lt 5 ] && { echo "見張り: 生きている(印は ${age} 秒前)→ run.sh を回してよい"; exit 0; }; fi
  sleep 1; i=$((i+1))
done
echo "見張り: 30秒たっても生きている印がない → run.sh は回さない。/tmp/keep_unity.log と unity.log の最後の30行を貼ってください"; exit 1
