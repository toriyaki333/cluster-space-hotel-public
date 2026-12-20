#!/bin/sh
# 組み立て・比べの結果のフォルダを、いつも main(呼んだ側のブランチ)の今の上に1つの commit で置いて push する。
# 2026-12-20 [予約表] 指示 20261220110700114: 予約表から候補のブランチで呼ばれた時、結果を候補の上で commit して main へ rebase し、
#   候補の書き出しの commit(scene.json.gz など)まで main へ運ぼうとして食い違い、結果が届かなかった。候補と main が同じ中身の試しでしか回しておらず、
#   違う候補で一度も動かしていなかった。ここに出して、selftest が「main と食い違う候補の上から」本当に動かす。
# 使い方: sh tools/ci/push_result.sh ブランチ "commit の文" フォルダ [追記するファイル 追記する行]
set -e
B=$1; MSG=$2; D=$3; LOG=${4:-}; LINE=${5:-}
RT=$(mktemp -d); cp -r "$D" "$RT/d"
ok=0
for i in 1 2 3 4; do
  git fetch -q origin "$B" && git checkout -q -f -B push-result FETCH_HEAD
  mkdir -p "$(dirname "$D")"; rm -rf "$D"; cp -r "$RT/d" "$D"; git add "$D"
  if [ -n "$LOG" ]; then echo "$LINE" >> "$LOG"; git add "$LOG"; fi
  git commit -q -m "$MSG" || { ok=1; break; }
  if git push -q origin "HEAD:$B"; then ok=1; break; fi
  sleep $((i*3))
done
rm -rf "$RT"
[ "$ok" = 1 ] || { echo "結果を push できなかった"; exit 1; }
