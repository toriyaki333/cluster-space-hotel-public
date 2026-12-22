#!/bin/sh
# 予約表(world-queue)の今の回が終わるのを待ち、main に届いた一番新しい回の要約 1 枚を出す(出力は tools/rtk/out.sh で rtk に通す)。
#   2026-12-22 指示 20261222081800195: 回の待ちと結果読みを、gh api・git show を手で打って素の出力で読んでいた。道具 1 つにまとめる
#   使い方: sh tools/world/wait.sh [待つ分(既定 110)]。WAIT_NOFETCH=1・WAIT_REF=参照 は自己テスト用
REPO=$(cd "$(dirname "$0")/../.." && pwd)
if [ -z "$RTK_WRAPPED" ]; then RTK_WRAPPED=1 exec sh "$REPO/tools/rtk/out.sh" sh "$0" "$@"; fi
N=${1:-110}; i=0
while :; do
  S=$(gh api "repos/toriyaki333/cluster-space-hotel-public/actions/workflows/world-queue.yml/runs?per_page=1" --jq '.workflow_runs[0]|.status+" "+(.conclusion//"")') || { echo "止める: gh api が答えない"; exit 1; }
  case "$S" in completed*) break;; esac
  i=$((i+1)); [ "$i" -ge "$N" ] && { echo "まだ回っている($S、${N}分待った)"; exit 2; }
  sleep 60
done
REF=${WAIT_REF:-origin/main}
[ -n "$WAIT_NOFETCH" ] || git -C "$REPO" fetch -q origin main
L=$(git -C "$REPO" show "$REF:docs/debug/pipeline/runs.log" | grep '→ docs/debug/pipeline/' | tail -n 1)
D=${L##*→ }
echo "回: $S / $L"
git -C "$REPO" show "$REF:$D/summary.md" | head -n 60
