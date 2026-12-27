#!/bin/sh
# push.sh から呼ぶ: push して、main 向けで断られたら取り込み直して push し直す(3回まで)。通れば 0、だめなら 1
# 入ってきた変更が記録(docs/ と tools/world/queue.txt・allow.txt)だけの時だけ、自己テストを回し直さずに push し直す
REPO=$1; shift
# 2026-12-27 [道具] ミス: 自己テストを通さず push_retry.sh を直に回して push した(push.sh を飛ばす抜け道になっていた)。
#   push.sh が自己テストを通した木の番号を PUSH_SELFTEST_TREE に入れて呼ぶ時だけ動く。理由は push_retry.log に残し、push.sh の最後の行に出す
LOG="$(git -C "$REPO" rev-parse --absolute-git-dir)/push_retry.log"; : > "$LOG"
say() { echo "$*"; echo "$*" >> "$LOG"; }
if [ -z "$PUSH_SELFTEST_TREE" ] || [ "$PUSH_SELFTEST_TREE" != "$(git -C "$REPO" rev-parse 'HEAD^{tree}')" ]; then say "直に回さない: 自己テストを通した木と違う(push.sh から回す)"; exit 1; fi
try_push() { PUSH_VIA_SH=1 git -C "$REPO" push -q "$@"; }
n=0
while [ $n -lt 4 ]; do
  if try_push "$@"; then exit 0; fi
  case "$*" in *:main|*" main") ;; *) break;; esac
  n=$((n+1)); [ $n -lt 4 ] || break
  # 自己テストを通した木の元(今の HEAD と新しい main の分かれ目)から、新しい main までに入った変更だけを見る
  #   (2026-12-27 1回目: 取り込む前の origin/main を元にしたので古く、記録だけなのに止まった)
  git -C "$REPO" fetch -q origin main 2>/dev/null; NEW=$(git -C "$REPO" rev-parse FETCH_HEAD); OLD=$(git -C "$REPO" merge-base HEAD "$NEW")
  git -C "$REPO" rebase -q --autostash "$NEW" 2>/dev/null || { git -C "$REPO" rebase --abort 2>/dev/null; say "取り込みで食い違い(直してからやり直す)"; exit 1; }
  IN=$(git -C "$REPO" diff --name-only "$OLD" "$NEW" 2>/dev/null | grep -v -E '^(docs/|tools/world/(queue|allow)\.txt$)' || true)
  if [ -n "$IN" ]; then say "main に記録でない変更が入った(自己テストからやり直す): $(echo "$IN" | head -3 | tr "\n" " ")"; exit 1; fi
  say "main が進んだので取り込み直した(記録だけ、$n 回目)。自己テストは回し直さない"
done
say "4回 push しても main が先に進んで通らなかった"; exit 1
