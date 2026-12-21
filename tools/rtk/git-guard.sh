#!/bin/sh
# git の前に置く見張り(tools/rtk/install.sh が ~/.local/bin/git に入れる)。
# `git stash` と `git stash pop` を分けて使うと、残しておくべき古い stash を出してしまう
#   (2026-12-14 [色] で古い stash を出して食い違い、2026-12-21 [予約表/バッチ化] でも決まりを破って分けて使った)。
#   stash は list・show だけ通し、ほかは止めて `git pull --rebase --autostash` を案内する。ほかの git はそのまま次の git に渡す。
sub=""; nxt=""; skip=0
for a in "$@"; do
  if [ "$skip" = 1 ]; then skip=0; continue; fi
  case "$a" in -C|-c|--git-dir|--work-tree) skip=1; continue;; -*) [ -z "$sub" ] && continue;; esac
  if [ -z "$sub" ]; then sub="$a"; elif [ -z "$nxt" ]; then nxt="$a"; fi
done
if [ "$sub" = stash ]; then case "$nxt" in list|show) ;; *) echo "git-guard: stash は使わない。取り込みは git pull --rebase --autostash(CLAUDE.md)" >&2; exit 1;; esac; fi
# 次の git に渡す時は、見張り(この中身)の置き場所を PATH から外して渡す。外さないと、次の git(ほかの見張り)が
#   PATH から git を探し直してここに戻り、回り続ける(2026-12-21 selftest で 2 分回り続けた)
np=""; IFS=:; for d in $PATH; do [ -f "$d/git" ] && grep -q "git-guard:" "$d/git" 2>/dev/null && continue; np="${np:+$np:}$d"; done; unset IFS
PATH="$np"; export PATH; exec git "$@"
