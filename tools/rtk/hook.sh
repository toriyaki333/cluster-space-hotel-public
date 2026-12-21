#!/bin/sh
# Claude Code の命令の前の見張り(.claude/settings.json の PreToolUse、Bash の命令ごとに動く)。
# 2026-12-22 指示 20261222060700188 本人「RTK フックを .claude/settings.json に入れて」: RTK が縮められる命令(git・ls・grep など)は
#   全部 rtk を付けた形に書き換える(rtk hook claude)。RTK が無い時は命令を止め、入れる命令(tools/rtk/install.sh)だけ通す(CLAUDE.md の鉄則)。
#   書き換え・素通しは RTK_HOOK_AUDIT の記録(rtk hook-audit で見られる)に残る
export PATH="$HOME/.local/bin:$PATH" RTK_TELEMETRY_DISABLED=1 RTK_HOOK_AUDIT=1
IN=$(cat)
if ! command -v rtk > /dev/null 2>&1; then
  case "$IN" in *tools/rtk/install.sh*) exit 0 ;; esac
  echo "RTK が入っていないので命令を止めた。先に sh tools/rtk/install.sh を回す(CLAUDE.md の鉄則)" >&2; exit 2
fi
printf '%s' "$IN" | rtk hook claude
