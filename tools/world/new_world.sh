#!/bin/sh
# 新しいワールドを始める(2026-12-27 [道具] 指示 20261227161100260 本人「0から完成までを自動化するんやで？」)。
#   同じ公開リポジトリに world/<名前> の枝を作り、宇宙ホテルの中身(書き出したデータ・見本の画・回の記録・見本の zip・曲)を外し、
#   見本の雛形(templates/preview)から見本の zip を作って入れ、tools/world/world.env をそのワールドの物にする。
#   道具(workflow・tools・Builder)はそのまま使い回す。Unity の合言葉(Secrets)も同じリポジトリなのでそのまま、公開リポジトリなので機械の時間は無料
#   NW_BASE=元にする版(既定は origin の main。試しは HEAD)
#   使い方: sh tools/world/new_world.sh <名前(英小文字・数字・-)> "<題名>" [push]   push を付けると origin に送る(push.sh 経由)
REPO=$(cd "$(dirname "$0")/../.." && pwd)
ID=$1; TITLE=$2
echo "$ID" | grep -qE '^[a-z][a-z0-9-]{1,30}$' || { echo "作らない: 名前は英小文字・数字・- の 2〜31 文字($ID)"; exit 1; }
[ "$ID" != space-hotel ] || { echo "作らない: space-hotel は宇宙ホテル(main)"; exit 1; }
[ -n "$TITLE" ] || { echo "作らない: 題名が無い"; exit 1; }
B=world/$ID
git -C "$REPO" fetch -q origin main || exit 1
if git -C "$REPO" ls-remote --exit-code -q origin "refs/heads/$B" > /dev/null 2>&1; then echo "作らない: $B はもうある"; exit 1; fi
W=$(mktemp -d); rmdir "$W"; git -C "$REPO" worktree add -q -b "$B" "$W" "${NW_BASE:-FETCH_HEAD}" || exit 1
cd "$W" || exit 1
# 宇宙ホテルの中身を外す(道具は残す)
git rm -rq --ignore-unmatch Assets/SpaceHotel/Data Assets/SpaceHotel/Audio docs/ref docs/debug docs/handoff > /dev/null
mkdir -p Assets/SpaceHotel/Data docs/handoff && : > Assets/SpaceHotel/Data/.keep && git add Assets/SpaceHotel/Data/.keep
# 見本の zip を雛形から作る(中は <名前>_handoff/preview/…、宇宙ホテルの SpaceHotel_handoff/preview/ と同じ形)
cp templates/world-spec.md docs/world-spec.md && sed -i -e "s|^WORLD_ID=.*|WORLD_ID=$ID|" tools/world/world.env && sh tools/world/pack_preview.sh > /dev/null || exit 1   # 見本は1枚の説明(docs/world-spec.md)から作る
git add "docs/handoff/${ID}_handoff.zip"
# 設定をこのワールドの物に
sed -i -e "s|^WORLD_ID=.*|WORLD_ID=$ID|" -e "s|^WORLD_TITLE=.*|WORLD_TITLE=$TITLE|" -e "s|^PREVIEW_ZIP=.*|PREVIEW_ZIP=docs/handoff/${ID}_handoff.zip|" -e "s|^REQUIRE_LINES=.*|REQUIRE_LINES=^CCK の検査: 通った|" tools/world/world.env
# 予約表と記録は空から(頭の説明は残す)
sed -i '/^\(待ち\|回し中\|済\|ng\) /d' tools/world/queue.txt
# 2026-12-27 ④: 上げる印は空から(宇宙ホテルのワールドの VENUE・GROUP・指示の行を持ち込まない。cluster-upload は新しいワールドを新しく登録して上げる)
cat > tools/cluster/upload.env <<'UP'
# cluster に上げる印(.github/workflows/cluster-upload.yml)。UPLOAD=1 にしてよいのは、ユーザーの「上げて」の後だけ。その指示の番号と言葉を「# 指示:」の行に書く。
# 新しいワールドは、初めて上げる時に cluster に新しく登録する(非公開のまま)。ID は鍵をかけて tools/cluster/venues/<名前>.enc に置く(tools/cluster/venue_ids.sh)。
# VENUE・GROUP・REUSE_RUN は書かない(ほかのワールドに上げないため、cluster-upload が止める)。サムネイルは docs/ref の 01 の画
UPLOAD=0
UP
rm -rf tools/cluster/venues
# 記録は追記だけ(自己テスト 7h が消すのを止める)。宇宙ホテルの行の後ろに、このワールドの始まりの行を足す
echo "- $(TZ=Asia/Tokyo date '+%Y-%m-%d %H:%M') [new_world.sh] 新しいワールド「$TITLE」を始めた(枝 $B、見本は templates/preview の雛形。ここから上はこの枝の元の宇宙ホテルの記録)。確かめ: この枝の自己テスト" >> docs/worklog.md
git add -A && git commit -q -m "新しいワールド「$TITLE」を始める(枝 $B、new_world.sh)" || exit 1
echo "作った: $B($W)"
if [ "$3" = push ]; then sh tools/selftest/push.sh origin "HEAD:refs/heads/$B" || exit 1; fi
