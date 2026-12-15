#!/bin/sh
# 自己テスト用の偽の Unity(本物の Unity は使わない)。FAKE_MODE で動きを選ぶ:
#   ok     撮った物と終わりの印を置いて閉じる(本物の RunNow の代わり)
#   early  1秒で閉じる(起動に失敗する Unity のまね)
#   hang   閉じない(固まった Unity のまね)
#   detach 自分は閉じるが、同じ -projectPath を持つ子を残す(起動の仕組みが別の物を残すまね)
# 起きた時に、同じプロジェクトの偽 Unity が自分を含めて何個いるかを FAKE_LOG に書く(同時に2つ以上なら失敗)
P=""; prev=""
for a in "$@"; do [ "$prev" = "-projectPath" ] && P=$a; prev=$a; done
if [ "${1:-}" = child ]; then sleep "${FAKE_CHILD_SEC:-30}"; exit 0; fi
# 数えるのは pgrep を直に(ほかの書き方だと、数える途中の自分の写しまで数えてしまう)
pgrep -f -- "-projectPath $P" > "$FAKE_LOG.$$"; n=$(wc -l < "$FAKE_LOG.$$"); rm -f "$FAKE_LOG.$$"
echo "start $$ count=$n" >> "$FAKE_LOG"
case "${FAKE_MODE:-ok}" in
  ok)
    SS=$SPACEHOTEL_SS; D="$SS/Unity_1F_diag"; mkdir -p "$D"
    printf '時間(実測の秒 / 目標):\n  撮る 04: 0.1 / 2.5\n\n本文\n' > "$D/diag_report.txt"
    printf 'x' > "$D/04_A.jpg"
    sleep "${FAKE_SEC:-1}"; echo done > "$SS/run_diag_done.txt" ;;
  early) sleep 1; exit 1 ;;
  hang) sleep 300 ;;
  detach) "$0" child -projectPath "$P" >/dev/null 2>&1 & sleep 1 ;;
esac
echo "end $$" >> "$FAKE_LOG"
