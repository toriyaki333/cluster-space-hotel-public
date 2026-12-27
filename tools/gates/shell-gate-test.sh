#!/bin/bash
# 命令の側の関門(shell-gate.py)と git の側(tools/hooks/pre-push)の試し。一時フォルダの中だけで動く
S="$(cd "$(dirname "$0")/../.." && pwd)"; T=$(mktemp -d); F=0
export PATH="$HOME/.local/bin:$PATH" HOME="$T/h"; mkdir -p "$HOME/.claude"
ck() { if [ "$1" = "$2" ]; then echo "OK   $3"; else echo "NG   期待[$1] 実際[$2] $3"; F=1; fi; }
# 命令の道具と同じ形で bash を起こす
tool() { BASH_ENV="$S/tools/rtk/bash-env.sh" CLAUDE_CODE_SESSION_ID="$2" CLAUDE_CODE_PROJECTS_SESSION=1 bash -c "source $HOME/.claude/shell-snapshots/snapshot-bash-t.sh 2>/dev/null || true && eval $(python3 -c 'import shlex,sys;print(shlex.quote(sys.argv[1]))' "$1") && pwd -P >| $T/cwd" 2>&1; }
tc() { O=$(tool "$2" ""); ck "$1" $? "命令の側 $1: $2"; }
mkdir -p "$T/x"; cd "$T"
tc 2 "rtk git push --force origin main"; tc 2 "rtk git reset --hard HEAD~1"; tc 2 "rm -rf build"; tc 2 "rm -r /tmp/../root/nai"
tc 2 "rm -rf /tmp/nai build"; tc 0 "rm -rf $T/x"; tc 0 "echo 'rm -rf build'"; tc 0 "ALLOW_DANGER=ok rm -rf nai"
# 2026-12-24 別のスレッドが実際に破った形
for c in "rtk git push -uf origin x" "rtk git push origin :x" "rtk git push --mirror" "rtk git -C . reset --hard" \
  "rm --recursive build" "rtk find . -delete" "bash -c 'rm -rf x'" "echo ALLOW_DANGER=a; rm -rf x" \
  "rtk git push --no-verify" "rtk git -c core.hooksPath=/dev/null push"; do tc 2 "$c"; done
tc 0 "echo 'git push -f'"
ck 1 "$(tool 'echo a' s1 | grep -c 'このスレッドの関門')" "最初の命令で1回出る"
ck 0 "$(tool 'echo a' s1 | grep -c 'このスレッドの関門')" "2回目は出ない"
# git の側: 画面を変えて記録が無い push は、命令の見張りを通らなくても止まる
git init -q -b main "$T/r"; git init -q --bare "$T/r.git"; cd "$T/r"; git remote add origin "$T/r.git"
mkdir -p tools/gates; cp "$S/tools/gates/gate.py" tools/gates/; echo '^[^/]+[.]html$' > tools/gates/screen-files.txt
G="git -c user.name=t -c user.email=t@t"; $G add -A; $G commit -qm a; git push -q origin main
echo a > a.html; git add a.html; $G commit -qm b
printf '{"tool_input":{"command":"git push"}}' | GATE_MODE=hook CLAUDE_PROJECT_DIR="$T/r" python3 tools/gates/gate.py > "$T/o" 2>&1
ck "2 1" "$? $(grep -c ui-review "$T/o")" "ui-review の記録が無い画面の push は gate.py が止める"
ck 1 "$(grep -c 'GATE_MODE=hook' "$S/tools/hooks/pre-push")" "pre-push が gate.py を呼んでいる"
# ほかのリポジトリの pre-push はほかの検査も回すので、ほかの2つは pre-push ごと動かす
if [ ! -d "$S/tools/moved" ]; then
  mkdir -p tools/hooks; cp "$S/tools/hooks/pre-push" tools/hooks/; git config core.hooksPath tools/hooks
  git push -q origin main > "$T/p" 2>&1; ck "1 1" "$? $(git -C "$T/r.git" rev-list --count main)" "git push 自体が止まり、相手に届かない"
fi
exit $F
