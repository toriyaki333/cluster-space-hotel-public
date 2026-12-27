#!/bin/sh
# 新しいワールドの枝(world/<名前>)に main の道具の直しを取り込む(2026-12-27 指示 20261227161100260)。
#   枝の workflow は枝の中の物で動くので、main で道具を直したら、これで枝にも入れる。ワールドの中身(下の WORLD の場所)は枝のままにする。
#   それ以外で食い違ったら止める(ワールドの枝で道具を直さない。道具の直しは main で)。
# 使い方: sh tools/world/sync_world.sh world/<名前> [push]
B=$1; [ -n "${B##world/*}" ] && { echo "使い方: sh tools/world/sync_world.sh world/<名前> [push]"; exit 1; }
REPO=$(cd "$(dirname "$0")/../.." && pwd)
WORLD="Assets/SpaceHotel/Data Assets/SpaceHotel/Audio docs/ref docs/debug docs/handoff docs/world-spec.md templates/preview tools/world/world.env tools/world/queue.txt tools/cluster/upload.env tools/cluster/venues"   # upload.env・venues はワールドごと(宇宙ホテルの上げる印を持ち込まない)
W=$(mktemp -d); git -C "$REPO" fetch -q origin "+refs/heads/main:refs/remotes/origin/main" "+refs/heads/$B:refs/remotes/origin/$B" || exit 1
git -C "$REPO" worktree add -q --detach "$W" "origin/$B" || exit 1
cd "$W" || exit 1
M=$(git rev-parse origin/main)
git merge -q --no-commit --no-ff "$M" > /dev/null 2>&1
for p in $WORLD; do
  git rm -rqf --ignore-unmatch -- "$p" > /dev/null; rm -rf "$p"   # 一度全部外してから(食い違った物も)、枝にある物だけ戻す
  git cat-file -e "HEAD:$p" 2>/dev/null && git checkout HEAD -- "$p"
done
U=$(git diff --name-only --diff-filter=U)
[ -z "$U" ] || { echo "止める: ワールドの中身でない所が食い違った(道具の直しは main で): $U"; git merge --abort; cd "$REPO"; git worktree remove --force "$W"; exit 1; }
git diff --cached --quiet && [ "$(git rev-parse -q --verify MERGE_HEAD)" = "" ] && { echo "取り込む物なし"; cd "$REPO"; git worktree remove --force "$W"; exit 0; }
# 待ちの行があれば、予約表の行(コメント)を1つ足して、取り込んだ道具で予約表を動かす(予約表は queue.txt の変更で動く。取り消された待ちもこれで拾う)
grep -q "^待ち " tools/world/queue.txt 2>/dev/null && echo "# $(TZ=Asia/Tokyo date '+%Y-%m-%d %H:%M') main の道具を取り込んだので予約表を動かす(sync_world.sh)" >> tools/world/queue.txt && git add tools/world/queue.txt
echo "- $(TZ=Asia/Tokyo date '+%Y-%m-%d %H:%M') [道具] $B に main の道具の直しを取り込んだ(tools/world/sync_world.sh、ワールドの中身は枝のまま)" >> docs/worklog.md && git add docs/worklog.md
git commit -q -m "main の道具の直しを取り込む(ワールドの中身は $B のまま)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" || exit 1
echo "取り込んだ: $B ← main $(echo "$M" | cut -c1-7)($W)"
[ "$2" = push ] && { sh tools/selftest/push.sh origin "HEAD:$B" || exit 1; cd "$REPO"; git worktree remove --force "$W"; }
exit 0
