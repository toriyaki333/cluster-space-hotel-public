#!/bin/sh
# 自己テストとコンパイルの確かめが両方通った時だけ push する(2026-12-14 [2F〜7F] `selftest.sh | tail -1 && git commit` で
# パイプが失敗を隠し、selftest が落ちたまま 22caaeb を push した。GitHub 側の selftest で Unity の回が止まる)。
# 使い方: sh tools/selftest/push.sh [git push に渡す引数…](既定 origin と今のブランチ)
# 2026-12-15 [2F〜7F]: 落ちた時は「失敗:」の行を先に出し、全部を /tmp/selftest_last_fail.log に残す(休んだ後の1回目だけ 12 個落ち、すぐ回すと通ることが3回あり、どれが落ちたか tail 30 行では見えなかった)
REPO=$(cd "$(dirname "$0")/../.." && pwd)
OUT=$(mktemp)
if ! sh "$REPO/tools/selftest/selftest.sh" > "$OUT" 2>&1; then grep "失敗:" "$OUT"; cp "$OUT" /tmp/selftest_last_fail.log; tail -n 30 "$OUT"; echo "push しない: 自己テストが失敗"; exit 1; fi
tail -n 1 "$OUT"
if ! sh "$REPO/tools/compile-check/check.sh" > "$OUT" 2>&1; then tail -n 20 "$OUT"; echo "push しない: コンパイルの確かめが失敗"; exit 1; fi
rm -f "$OUT"
if [ $# -eq 0 ]; then set -- origin "$(git -C "$REPO" rev-parse --abbrev-ref HEAD)"; fi
# 2026-12-21 指示 20261221120300170: 予約表の候補(claude/ のブランチ)に workflow の変更を入れて積み、予約表が「Actions からは push できない」で ng にした。
#   候補へ push する時、main に無い .github/workflows の変更があれば止める(先に main へ入れてから候補に main を取り込む)
case "$*" in *:claude/*) git -C "$REPO" fetch -q origin main 2>/dev/null
  W=$(git -C "$REPO" diff --name-only FETCH_HEAD HEAD -- .github/workflows 2>/dev/null)
  if [ -n "$W" ]; then echo "$W"; echo "push しない: 候補に main と違う workflow がある(予約表の Actions は workflow を push できない)。先に main へ入れる"; exit 1; fi;; esac
# 2026-12-14 [2F〜7F]: `push.sh | tail -1` で git push の断り(non-fast-forward)が隠れ、credit-log の行が main に入らなかった。
#   最後の行に必ず「push 済」か「push 失敗」を出す(tail -1 でも分かるように)
if git -C "$REPO" push -q "$@"; then echo "push 済: $*"; else echo "push 失敗: $* (取り込み直してからやり直す)"; exit 1; fi
