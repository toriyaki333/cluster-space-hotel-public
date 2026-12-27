#!/bin/sh
# Claude Code の命令の前の見張り(.claude/settings.json の PreToolUse、Bash の命令ごとに動く)。逃げ道は無い。
# 2026-12-22 指示 20261222061700189・190 と ユーザー「RTKを使わなくていい状況はない」:
#   ①RTK が無ければ、公式リリースを自分で入れる(install.sh、sha256 を確かめる)。入らなければ install.sh 以外の命令を全部止める。
#   ②RTK が縮められる命令は rtk 付きに書き換える(rtk hook claude)。
#   ③書き換え後も rtk を通っていない出力系の命令は止める(check.py)。
#   ④通す命令は全部、出力を機械で切って長さを記録する形に包む(cap.py。一覧は over-limit.sh)。
# 試し: bash tools/rtk/hook-test.sh
export PATH="$HOME/.local/bin:$PATH" RTK_TELEMETRY_DISABLED=1 RTK_HOOK_AUDIT=1
IN=$(cat)
D=$(cd "$(dirname "$0")" && pwd)
if ! command -v rtk > /dev/null 2>&1; then
  printf '%s' "$IN" | python3 "$D/check.py" --is-install && exit 0
  sh "$D/install.sh" > /tmp/rtk-install.log 2>&1
  if ! command -v rtk > /dev/null 2>&1; then
    echo "RTK が無く、自動の導入も失敗したので命令を止めた(記録 /tmp/rtk-install.log を Read で読む)。通るのは sh tools/rtk/install.sh だけ" >&2; exit 2
  fi
fi
# 関門(危険な命令・画面の push の検査): tools/gates/gate.py
G="$D/../gates/gate.py"
if [ -f "$G" ]; then printf '%s' "$IN" | python3 "$G" || exit 2; fi
OUT=$(printf '%s' "$IN" | rtk hook claude 2>/dev/null)
# 検査そのものが壊れた時も通さない(0 以外は全部 exit 2)
printf '%s' "$IN" | OUT_J="$OUT" python3 "$D/check.py" || exit 2
