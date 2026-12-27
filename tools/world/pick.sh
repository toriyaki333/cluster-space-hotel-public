#!/bin/sh
# 予約表の先頭の「待ち」を「回し中」にし、候補のブランチに main を取り込んで push する(world-queue.yml の pick の段)。
# 2026-12-20 指示 20261220103700111: 公開用の1回目で、候補へ main を取り込む所が「queue.txt を変えたまま候補へ checkout」して止まった
#   (00110 で足した時は selftest が文字を grep するだけで、一度も動かしていなかった)。workflow の中に書かず、ここに出して selftest が本当に動かす。
#   候補の取り込みは別の作業場(git worktree)でし、main の作業場の queue.txt に触らない。
# 使い方: GITHUB_OUTPUT=<出す先> sh tools/world/pick.sh   (origin は GitHub のリポジトリ。main を checkout した所で)
set -e
Q=tools/world/queue.txt; OUT=${GITHUB_OUTPUT:?}
B0=${BASE:-main}   # 取り込む先(main か world/<名前>。2026-12-27 指示 20261227161100260)
git fetch -q origin "$B0"
python3 -I tools/world/queue.py pick "$Q" | tee -a "$OUT"
git diff --quiet && exit 0
B=$(sed -n 's/^branch=//p' "$OUT" | tail -1)
if [ -n "$B" ] && ! git ls-remote --exit-code -q origin "refs/heads/$B" > /dev/null; then
  python3 -I tools/world/queue.py mark "$Q" "$B" ng ブランチが無い; echo "found=0" >> "$OUT"
fi
git config user.name "world-queue (GitHub Actions)"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
# 候補に main を取り込んでから組む(古い main の上で比べない。食い違えば ng、手で直すのはその時だけ)
# 2026-12-20 指示 20261220110700114: Actions の権限(GITHUB_TOKEN)は workflow のファイルを変える push ができない。候補が main と違う workflow を持つと、
#   候補への取り込みの push も、採った後の main への取り込みも断られる(公開用の3回目で取り込みの push が断られ、古い候補のまま組んだ)。先に見分けて ng にする
# 2026-12-21 指示 20261221151900179: Claude が候補の push に失敗したまま予約表の行を push し、main に入り済みの古い候補で Unity を回した(r39)。
#   候補の先が main に入り済み(新しい直しが無い)なら、組まずに ng にする
if [ -n "$B" ] && grep -q "^回し中 $B " "$Q"; then
  git fetch -q origin "$B"
  if git merge-base --is-ancestor FETCH_HEAD origin/$B0; then
    python3 -I tools/world/queue.py mark "$Q" "$B" ng "候補の先が main に入り済み(新しい直しが無い)。候補を push してから積み直す"; echo "found=0" >> "$OUT"
  fi
fi
if [ -n "$B" ] && grep -q "^回し中 $B " "$Q"; then
  git fetch -q origin "$B"
  # 候補が自分で workflow を変えた時だけ ng(main 側だけが変えた時は、組むのは main の workflow なので進める。4回目で、main を後から直しただけで ng にしていた)
  if git diff --name-only "$(git merge-base origin/$B0 FETCH_HEAD)" FETCH_HEAD -- .github/workflows | grep -q .; then
    python3 -I tools/world/queue.py mark "$Q" "$B" ng "候補が workflow のファイルを変えている(Actions からは push できない)。Claude が workflow の変更を先に main に入れ、候補に main を取り込んでから積み直す"; echo "found=0" >> "$OUT"
  fi
fi
if [ -n "$B" ] && grep -q "^回し中 $B " "$Q"; then
  W=$(mktemp -d); rmdir "$W"
  git fetch -q origin "$B" && git worktree add -q --detach "$W" FETCH_HEAD
  # 2026-12-20 指示 20261220223700157: main で道具を直すと main でも書き出し・席の表が走り、その出力(Assets/SpaceHotel/Data・docs/debug/export・docs/ref)が
  #   候補の同じ出力と食い違って ng になった(2回)。出力だけの食い違いは候補の側を取る(候補の見本から作った物。段に ref・export があれば回の中で作り直す)。
  #   ほかのファイルが1つでも食い違えば今までどおり ng
  GEN='^(Assets/SpaceHotel/Data/|docs/debug/export/|docs/ref/)'
  mg() { git -C "$W" merge -q --no-edit origin/$B0 -m "予約表: main を取り込む [skip ci]" && return 0
    # core.quotePath=false: 日本語の名前(docs/ref/01_ロビー入口から.jpg)を "\346..." で囲まずに出す
    U=$(git -C "$W" -c core.quotePath=false diff --name-only --diff-filter=U); [ -n "$U" ] && ! echo "$U" | grep -qvE "$GEN" || return 1
    echo "$U" | while read -r f; do git -C "$W" checkout -q --ours -- "$f" && git -C "$W" add -- "$f"; done
    git -C "$W" commit -q --no-edit -m "予約表: main を取り込む(書き出しの出力の食い違いは候補の側) [skip ci]"; }
  if mg; then git -C "$W" push -q origin "HEAD:refs/heads/$B" || echo "候補への取り込みは push できなかった(main 側で workflow が変わった時は Actions の権限で断られる)。候補のまま組み、採った時の main への取り込みで合わせる"
  else git -C "$W" merge --abort; python3 -I tools/world/queue.py mark "$Q" "$B" ng main と食い違い、候補のブランチで取り込みを直す; echo "found=0" >> "$OUT"; fi
  git worktree remove --force "$W"
fi
git commit -q -am "予約表: $B を回し始めた [skip ci]"
ok=0; for i in 1 2 3 4; do if git pull -q --rebase --autostash origin "$B0" && git push -q origin HEAD:"$B0"; then ok=1; break; fi; git rebase --abort 2>/dev/null || true; sleep $((i*3)); done
[ "$ok" = 1 ] || { echo "予約表を push できなかった"; exit 1; }
