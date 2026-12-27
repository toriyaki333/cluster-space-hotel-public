#!/bin/sh
# stash の数が前の push の時から変わっていたら止める(push.sh が呼ぶ)。
# なぜ: この環境の Claude の Bash では、git の呼び出しが環境の見張り(/root/.claude/rm-guard/…/git → /usr/bin/git)を先に通り、
#   tools/rtk/install.sh が ~/.local/bin/git に入れる git-guard を飛ばす。セッションが /home/user で始まるとリポジトリの
#   .claude/settings.json の見張りも読まれない。2026-12-22 [OmniRoute] で `git stash` がどちらにも止められずに通った(木がきれいで何も起きなかった)。
#   stash を作れば数が増え、古い stash を pop すれば数が減るので、数の変化で道によらず見つける。
# 2026-12-27 [2F〜7F]: `git stash` の直後に `git stash pop` で戻すと数は変わらず、見つからなかった(5回目、stash list のつもりで stash と打った)。
#   stash が作る commit(「index on 〜」を親に持つ「WIP on 〜」「On 〜」)は pop の後も、届かない commit として残るので、前の push の時に無かった物があれば止める
# 使い方: sh stash_check.sh <リポジトリ> check|record
R=${1:?}; M="$(git -C "$R" rev-parse --path-format=absolute --git-common-dir)/stash_count_at_push"
N=$(/usr/bin/git -C "$R" stash list 2>/dev/null | wc -l | tr -d ' ')
D="$M.dangling"
dang() { /usr/bin/git -C "$R" fsck --no-reflogs --unreachable --no-progress 2>/dev/null | awk '$2=="commit"{print $3}' | while read -r c; do
  m=$(/usr/bin/git -C "$R" log -1 --format=%s "$c"); case "$m" in "WIP on "*|"On "*) ;; *) continue;; esac
  /usr/bin/git -C "$R" log -1 --format=%s "$c^2" 2>/dev/null | grep -q "^index on " && echo "$c"; done | sort; }
case "$2" in
  record) echo "$N" > "$M"; dang > "$D";;
  check) if [ -f "$M" ] && [ "$(cat "$M")" != "$N" ]; then echo "push しない: stash の数が前の push の時($(cat "$M"))から $N に変わった。stash は使わない(git pull --rebase --autostash)。直したら $M を消す"; exit 1; fi
    if [ -f "$D" ]; then NEW=$(dang | comm -13 "$D" -); [ -z "$NEW" ] || { echo "push しない: 前の push の後に stash が作られた($(echo $NEW | cut -c1-12)…、pop で戻しても残る)。stash は使わない(git pull --rebase --autostash)。直したら $D を消す"; exit 1; }; fi;;
esac
