#!/bin/bash
# user-settings.sh の試し(一時フォルダの中だけで動く): 登録・今ある設定が残る・壊れた見張りを登録しない・登録後に元が壊れても動く
S="$(cd "$(dirname "$0")/../.." && pwd)"; T=$(mktemp -d); F=0
export MANUAL_SEARCH_LOG="$T/manual-search.tsv"  # 本物の記録に書かない
export PATH="$HOME/.local/bin:$PATH" HOME="$T/h"; mkdir -p "$HOME/.claude"
ck() { if [ "$1" = "$2" ]; then echo "OK   $3"; else echo "NG   期待[$1] 実際[$2] $3"; F=1; fi; }
unset CLAUDE_CODE_PROJECTS_SESSION  # スレッドの中で回すと、最初の命令の知らせ(shell-gate.py)が出力に混ざる
mk() { mkdir -p "$T/w/$1/tools"; cp -R "$S/tools/rtk" "$T/w/$1/tools/"; [ -d "$S/tools/gates" ] && cp -R "$S/tools/gates" "$T/w/$1/tools/"; }
run() { python3 - "$1" <<'P'
import json, os, subprocess, sys
s = json.load(open(os.environ["HOME"] + "/.claude/settings.json"))
c = [h["command"] for e in s["hooks"]["PreToolUse"] for h in e["hooks"] if h["command"].endswith("/tools/rtk/hook.sh")]
assert len(c) == 1, c
i = json.dumps({"tool_name": "Bash", "tool_input": {"command": sys.argv[1]}})
print(subprocess.run(["sh", "-c", c[0]], input=i, text=True, capture_output=True, env={**os.environ, "CLAUDE_PROJECT_DIR": "/home/user"}).returncode)
P
}
# 命令の道具と同じ形で bash を起こす。BASH_ENV は書かれた設定から読む
tool() { local be; be=$(python3 -c 'import json,os;print(json.load(open(os.environ["HOME"]+"/.claude/settings.json"))["env"]["BASH_ENV"])')
  BASH_ENV="$be" bash -c "source $HOME/.claude/shell-snapshots/snapshot-bash-t.sh 2>/dev/null || true && { 'eval' 'case x in x) ;; esac' 2>/dev/null || :; } && eval $(python3 -c 'import shlex,sys;print(shlex.quote(sys.argv[1]))' "$1") && pwd -P >| $T/cwd" 2>&1; }
mk a; mk other
# push 前の検査(core.hooksPath)の試し用のリポジトリ: 検査あり・検査なし・別の値あり・git でない物
gi() { git init -q -b main "$T/w/$1"; git -C "$T/w/$1" -c user.name=t -c user.email=t@t commit -q --allow-empty -m a; git init -q --bare "$T/$1.git"; git -C "$T/w/$1" remote add origin "$T/$1.git"; }
hk() { mkdir -p "$T/w/$1/tools/hooks"; printf '#!/bin/sh\n[ ! -e ng ] || { echo 検査で止めた >&2; exit 1; }\n' > "$T/w/$1/tools/hooks/pre-push"; chmod +x "$T/w/$1/tools/hooks/pre-push"; }
gi hk1; hk hk1; gi hk0; gi hk2; hk hk2; git -C "$T/w/hk2" config core.hooksPath other; hk hk3
gi hk4; hk hk4; printf '#!/bin/sh\ngit lfs pre-push "$@"\n' > "$T/w/hk4/.git/hooks/pre-push"
printf 'A=1\n[ -z "$PS1" ] && return\nB=2\n' > "$HOME/.bashrc"
echo '{"model":"x","hooks":{"PreToolUse":[{"matcher":"Edit","hooks":[]}]}}' > "$HOME/.claude/settings.json"
sh "$T/w/a/tools/rtk/user-settings.sh" > /dev/null; ck 0 $? "登録できる"
sh "$T/w/a/tools/rtk/user-settings.sh" > /dev/null; ck "x 0 1" "$(python3 -c 'import json,os;s=json.load(open(os.environ["HOME"]+"/.claude/settings.json"));c=[json.dumps(e) for e in s["hooks"]["PreToolUse"]];print(s["model"],len(c)-len(set(c)),sum("hook.sh" not in x and "search_gate" not in x for x in c))')" "2回回しても1つ・今ある設定が残る"
hp() { git -C "$T/w/$1" config core.hooksPath || echo 無し; }
ck tools/hooks "$(hp hk1)" "tools/hooks があるリポジトリで core.hooksPath が設定される"
ck 無し "$(hp hk0)" "tools/hooks が無いリポジトリでは何もしない"
ck "other 1" "$(hp hk2) $(sort -u "$HOME/.claude/rtk-guard.log" | grep -c '警告 .*hk2 .*other')" "別の値は上書きせず警告を出す"
ck 無し "$(hp hk4)" "LFS の送る係が消えてしまう時は設定しない"
touch "$T/w/hk1/ng"; rtk git -C "$T/w/hk1" push origin main > "$T/push" 2>&1; ck "1 1 0" "$? $(grep -c 検査で止めた "$T/push") $(git -C "$T/hk1.git" branch | wc -l)" "検査に落ちると rtk git push が止まり、相手に届かない"
rm "$T/w/hk1/ng"; rtk git -C "$T/w/hk1" push origin main > /dev/null 2>&1; ck "0 1" "$? $(git -C "$T/hk1.git" branch | wc -l)" "検査に通ると push できる"
ck "4 1" "$(wc -l < "$HOME/.bashrc") $(grep -c '# rtk-guard$' "$HOME/.bashrc")" ".bashrc は頭の1行だけ増え、今ある中身が残る"
ck 0 "$(run 'rtk git status')" "rtk 付きは通る"
ck 2 "$(run 'python3 a.py')" "素の命令は止まる"
ck 2 "$(run 'rtk proxy cat a')" "rtk proxy の抜け道は止まる"
# 命令の側の見張り(フックが読まれないスレッド用)
tc() { O=$(tool "$2"); ck "$1" $? "命令の側 $1: $2"; }
tc 0 "rtk --version"; tc 0 "echo hi"; tc 2 "git status"; tc 2 "cat f | head"; tc 2 "rtk proxy cat f"; tc 2 "touch $T/ran; ls"; tc 7 "(exit 7)"; tc 0 "bash -c 'echo a'"
ck 無し "$([ -e "$T/ran" ] && echo 動いた || echo 無し)" "止めた時は、前半の命令も動いていない"
ck 80 "$(tool 'seq 1 300' | grep -c '^[0-9]')" "命令の側でも80行で切れる"
tool 'cd /usr' > /dev/null; ck /usr "$(cat "$T/cwd")" "cd が残る"
S0=$(date +%s); tool 'sleep 8 > /dev/null 2>&1 &' > /dev/null; [ $(($(date +%s) - S0)) -lt 5 ]; ck 0 $? "裏で動く命令を待たない"
B=$(python3 -c 'import json,os;print(os.path.dirname(json.load(open(os.environ["HOME"]+"/.claude/settings.json"))["env"]["BASH_ENV"]))')
cp "$B/check.py" "$T/keep"; echo '<<<<<<< HEAD' > "$B/check.py"; tc 0 "echo hi"; cp "$T/keep" "$B/check.py"
if [ -f "$B/../gates/search_gate.py" ]; then
  tc 2 "rtk grep x a.unity"
  cp "$B/../gates/search_gate.py" "$T/keep2"; echo '<<<<<<< HEAD' > "$B/../gates/search_gate.py"; tc 0 "echo hi"; cp "$T/keep2" "$B/../gates/search_gate.py"
fi
printf '#!/bin/sh\n<<<<<<< HEAD\n' > "$T/w/a/tools/rtk/hook.sh"
ck 0 "$(run 'rtk git status')" "登録後に元の hook.sh が壊れても命令は通る"
sh "$T/w/a/tools/rtk/user-settings.sh" > /dev/null 2>&1; ck 0 $? "壊れていたら隣のリポジトリの物を使う"
ck 2 "$(run 'python3 a.py')" "隣の物でも素の命令は止まる"
cp "$T/w/a/tools/rtk/hook.sh" "$T/w/other/tools/rtk/hook.sh"; rm "$HOME/.claude/settings.json"
sh "$T/w/a/tools/rtk/user-settings.sh" > /dev/null 2>&1; ck "1 無し" "$? $([ -e "$HOME/.claude/settings.json" ] || echo 無し)" "全部壊れていたら登録しない"
# 本物の命令の道具(claude mcp serve)で試す。claude が無い環境では飛ばす
if command -v claude > /dev/null 2>&1; then
  export HOME="$T/h2"; mkdir -p "$HOME"; mk c; sh "$T/w/c/tools/rtk/user-settings.sh" > /dev/null
  for lv in 0 3; do
    O=$(SHLVL=$lv python3 "$S/tools/rtk/real-tool.py" "$T/w" 'touch ran; cat ran' 'git log' 'rtk proxy cat ran' '[ -e ran ] && echo 動いた || echo 無し' 'rtk --version' 'rtk proxy seq 1 300')
    ck "止 止 止 通無し 通rtk 通80行" "$O" "本物の道具(SHLVL=$lv): 素は止まる・rtk 付きは通る・80行で切れる"
  done
else echo "飛ばし: claude が無いので本物の道具では試していない"; fi
[ "$F" = 0 ] && echo "全部OK" || { echo "失敗あり"; exit 1; }
