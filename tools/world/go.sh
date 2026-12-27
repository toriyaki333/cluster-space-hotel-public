#!/bin/sh
# ボタン1つ(2026-12-27 [道具] 指示 20261227115000256 本人「もう半分最優先実行」): 見本の書き出しから cluster に上げる手前(4つ向けの組み立て・CCK の検査・見本との比べ・採否)まで。
#   今のブランチ(claude/…)を候補として push し、予約表(tools/world/queue.txt)に1行足して main に push する。あとは world-queue.yml が Claude なしで最後まで回す
#   使い方: sh tools/world/go.sh "メモ(指示の番号と何を見るか)" [段(既定 ref,export,check,floors)] [向け(既定 windows,mac,ios,android)]
#   上げるのは本人の「上げて」の後だけ: 候補で tools/cluster/upload.env を UPLOAD=1 と指示の行にし、段に upload を足して回す(docs/new-world.md の 4)
#   結果を待って読む: sh tools/world/wait.sh
REPO=$(cd "$(dirname "$0")/../.." && pwd)
M=$1; ST=${2:-ref,export,check,floors}; PF=${3:-windows,mac,ios,android}; BASE=${GO_BASE:-main}   # GO_BASE=world/<名前> で新しいワールドの予約表に積む
[ -n "$M" ] || { echo "go しない: メモ(指示の番号と何を見るか)が無い"; exit 1; }
B=$(git -C "$REPO" rev-parse --abbrev-ref HEAD)
case "$B" in claude/*) ;; *) echo "go しない: 候補は claude/ のブランチから(今は $B)"; exit 1;; esac
echo "$ST" | grep -qE '^(ref|export|bgm|check|floors|upload)(,(ref|export|bgm|check|floors|upload))*$' || { echo "go しない: 段の書き方が違う($ST)"; exit 1; }
echo "$PF" | grep -qE '^(windows|mac|ios|android)(,(windows|mac|ios|android))*$' || { echo "go しない: 向けの書き方が違う($PF)"; exit 1; }
# 候補に main に無い commit が無いと、予約表の pick が「候補の先が main に入り済み」で捨てる(12-27 の1回目の通しで捨てられた)。積む前に止める
git -C "$REPO" fetch -q origin "$BASE" && if git -C "$REPO" merge-base --is-ancestor HEAD FETCH_HEAD; then echo "go しない: 候補に $BASE に無い直しが無い(commit してから)"; exit 1; fi
# 1) 候補を push(自己テストとコンパイルの確かめは push.sh の中)
# 2026-12-27: 前に積んだ同じ候補は、予約表が積む先を取り込んだ commit を足している(push が断られた)。先にそれを取り込む
if git -C "$REPO" fetch -q origin "+refs/heads/$B:refs/remotes/origin/$B" 2>/dev/null; then git -C "$REPO" merge -q --no-edit "origin/$B" || { echo "go しない: 前に積んだ候補 origin/$B と食い違った"; exit 1; }; fi
sh "$REPO/tools/selftest/push.sh" origin "HEAD:$B" || exit 1
# 2) 積む先($BASE)の写しに予約表の行を足して push(作業中の木は触らない)
W=$(mktemp -d); git -C "$REPO" fetch -q origin "$BASE" && git -C "$REPO" worktree add -q --detach "$W" FETCH_HEAD || exit 1
trap 'git -C "$REPO" worktree remove --force "$W" 2>/dev/null' EXIT
echo "待ち $B $PF $ST # $M" >> "$W/tools/world/queue.txt"
# 2026-12-27: 予約表の pick が同じ指示の「捨てる」の数で行を ng にし(メモに「見直し:」が要る)、1回むだに積んだ(試しの部屋の9回目)。
#   積む前に、同じ予約表の写しで pick を回して、この行が拾われるかを確かめる(前に待ちがあれば、その後ろとして先頭の待ちだけ外して見る)
QT=$(mktemp); grep -v '^待ち ' "$W/tools/world/queue.txt" > "$QT"; echo "待ち $B $PF $ST # $M" >> "$QT"
PK=$(python3 -I "$W/tools/world/queue.py" pick "$QT"); if ! echo "$PK" | grep -qx "branch=$B"; then echo "go しない: 予約表がこの行を拾わない($(tail -1 "$QT" | sed 's/.*\/ //'))"; rm -f "$QT"; exit 1; fi; rm -f "$QT"
# tools/ を変える commit には worklog の行が要る(selftest 7h)。1回目(12-27)はこれが無く、main の自己テストが落ちる形だった
echo "- $(TZ=Asia/Tokyo date '+%Y-%m-%d %H:%M') [go.sh] 予約表に $B を積んだ($ST・$PF): $M。確かめ: 未確かめ(予約表の結果待ち)" >> "$W/docs/worklog.md"
git -C "$W" commit -q -m "予約表: $B を積む($ST・$PF)" tools/world/queue.txt docs/worklog.md || exit 1
# 2026-12-27: 積む先(main)は予約表やほかの直しで数分ごとに進み、1回目の push が断られて go をやり直した(17:31)。取り込み直して3回まで送り直す(同じ push のやり直し)
ok=0; for i in 1 2 3; do
  if sh "$W/tools/selftest/push.sh" origin "HEAD:$BASE"; then ok=1; break; fi
  rm -f "$(git -C "$W" rev-parse --git-common-dir)/push_failed"; git -C "$W" pull -q --rebase origin "$BASE" || { git -C "$W" rebase --abort 2>/dev/null; break; }
done
[ "$ok" = 1 ] || { echo "go: 予約表の行を $BASE に送れなかった(候補 $B は送り済み)"; exit 1; }
echo "積んだ: $B($ST・$PF)。待って読むのは sh tools/world/wait.sh"
