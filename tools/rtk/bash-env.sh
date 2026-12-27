# 命令の道具(Claude の Bash)の側で効く RTK の見張り。~/.claude/settings.json の env の BASH_ENV か、~/.bashrc の頭の行から、bash が始まる時に読まれる。
# フックが読まれないスレッド(会話側の Claude が入れ物の外で動く形)用。検査は check.py、出力の切り取りは cap.py で、フックと同じ物。
# 命令の道具の bash(shell-snapshots を読む形)だけを見る。ほかの bash(スクリプト・フック・git の中)には何もしない。
# 検査が壊れた・命令の形が変わって読めない時は、全部の命令を止めずに、警告を出して通す(12/22 に全部止めたため)。
case "${BASH_EXECUTION_STRING:-}" in
"source "*"/shell-snapshots/snapshot-"*)
  unset BASH_ENV  # 中で動く bash には引き継がない
  __rtk_d=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
  case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) export PATH="$HOME/.local/bin:$PATH" ;; esac
  export RTK_TELEMETRY_DISABLED=1
  if ! command -v rtk > /dev/null 2>&1 && ! RTK_SHELL_CMD="$BASH_EXECUTION_STRING" python3 "$__rtk_d/check.py" --shell --is-install; then
    sh "$__rtk_d/install.sh" > /tmp/rtk-install.log 2>&1
    command -v rtk > /dev/null 2>&1 || { echo "RTK が無く、自動の導入も失敗したので命令を止めた(記録 /tmp/rtk-install.log を Read で読む)。通るのは sh $__rtk_d/install.sh だけ" >&2; exit 2; }
  fi
  # 2026-12-23 指示 20261223071400230「機械的な再発防止しろ」: シーン・プレハブの総なめを止める(tools/gates/search_gate.py、写しの gates)
  # 止めるのは番号 2 の時だけ。関門が壊れた時は警告を出して通す(全部の命令を止めないため)
  if [ -f "$__rtk_d/../gates/search_gate.py" ]; then
    python3 "$__rtk_d/../gates/search_gate.py" --cmd "$BASH_EXECUTION_STRING"; __rtk_r=$?
    [ $__rtk_r = 2 ] && exit 2; [ $__rtk_r = 0 ] || echo "警告: search_gate.py が動かなかった(番号 $__rtk_r)" >&2
  fi
  __rtk_m=$(RTK_SHELL_CMD="$BASH_EXECUTION_STRING" python3 "$__rtk_d/check.py" --shell 2> /dev/null); __rtk_r=$?
  case $__rtk_r in
  2) echo "$__rtk_m" >&2; exit 2 ;;
  0)
    # 危険な命令の関門(2026-12-24)。止めるのは番号 2 の時だけ。関門が壊れた時は警告を出して通す
    if [ -f "$__rtk_d/../gates/shell-gate.py" ]; then
      RTK_SHELL_CMD="$BASH_EXECUTION_STRING" python3 "$__rtk_d/../gates/shell-gate.py"; __rtk_r=$?
      [ $__rtk_r = 2 ] && exit 2; [ $__rtk_r = 0 ] || echo "警告: shell-gate.py が動かなかった(番号 $__rtk_r)" >&2
    fi
    exec {__cap}> >(exec python3 "$__rtk_d/cap.py" "$__rtk_m"); __capp=$!
    trap '__rc=$?; exec >&- 2>&-; wait $__capp; exit $__rc' EXIT
    exec >&"$__cap" 2>&1 {__cap}>&- ;;
  4) ;;
  *) echo "警告: RTK の見張りが命令を検査できなかった(番号 $__rtk_r)。check.py --shell を直す" >&2 ;;
  esac
  unset __rtk_d __rtk_m __rtk_r ;;
esac
