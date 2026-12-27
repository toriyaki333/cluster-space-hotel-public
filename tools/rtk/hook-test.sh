#!/bin/bash
# tools/rtk/hook.sh の試し: 違反した命令が止まり(exit 2)、正しい命令が通り(exit 0)、出力が切れて記録に残ることを確かめる。1つでも違えば exit 1
# 使い方: bash tools/rtk/hook-test.sh(記録などは一時フォルダに書く)
D="$(cd "$(dirname "$0")" && pwd)"; F=0
export PATH="$HOME/.local/bin:$PATH"
T=$(mktemp -d); export HOME="$T/home"; mkdir -p "$HOME"
# 2026-12-27 ミス: 自己テストでこの試しを裏で先に回したら、GitHub の機械(RTK が入っていない)で落ちた。前は自己テストの途中で RTK を入れた後に回っていて、
#   その順番に寄りかかっていた。試しは自分で RTK をそろえる(無ければ公式の入れ方で入れ、入らなければ失敗)
command -v rtk > /dev/null 2>&1 || { sh "$D/install.sh" > /dev/null 2>&1; export PATH="$PATH:$HOME/.local/bin"; }; command -v rtk > /dev/null 2>&1 || { echo "NG   RTK が無く、入れられない"; exit 1; }
js() { python3 -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.argv[1]}}))' "$1"; }
ck() { if [ "$1" = "$2" ]; then echo "OK   $3"; else echo "NG   期待[$1] 実際[$2] $3"; F=1; fi; }
t() { js "$2" | sh "$D/hook.sh" > /dev/null 2>&1; ck "$1" $? "$1: $2"; }
wrap() { js "$1" | sh "$D/hook.sh" | python3 -c 'import sys,json;print(json.load(sys.stdin)["hookSpecificOutput"]["updatedInput"]["command"])'; }
t 0 "git status"
t 0 "ls -la"
t 0 "cat a.txt"
t 0 "echo hi 2>&1"
t 0 "rtk proxy python3 x.py"
t 0 'rtk git commit -m "cat | head ; ls"'
t 0 $'rtk proxy python3 - <<\'E\'\ncat = 1\nE\necho ok'
t 0 "rtk gh api repos/o/r/pulls --jq '.[].number'"
t 2 "cat a.txt | head -5"
t 2 "python3 x.py"
t 2 "/usr/bin/python3 x.py"
t 2 "timeout 5 node a.js"
t 2 "sh -c 'node a.js'"
t 2 'echo "$(python3 x.py)"'
t 2 'for f in *; do python3 $f; done'
t 2 $'echo <<E\nx\nE\npython3 x.py'
t 2 "RTK_RAW=理由 python3 x.py"
# 短くなる形がある命令は、素通し(proxy・run)を付けても止まる
for c in "git log" "cat f" "/bin/cat f" "grep x f" "ls -la" "head -5 f" "sed -n 1,400p f" "egrep x f" "less f" "timeout 5 cat f" "pytest" "python3 -m pytest" "find . -name a"; do t 2 "rtk proxy $c"; done
t 2 "rtk -v proxy cat f"
t 2 "rtk proxy sh -c 'cat f'"
t 2 "rtk run cat f"
t 2 "rtk run --shell sh 'cat f'"
t 2 "sed -n 1,400p f"
t 0 "rtk proxy sed -i s/a/b/ f"
t 0 "rtk proxy awk 1 f"
t 0 "rtk proxy node a.js"
t 2 "rtk gh api repos/o/r/pulls"
t 2 "gh api repos/o/r/pulls"
# 出力の切り詰め・記録・終了コード・cd・裏で動く命令
O=$(bash -c "$(wrap 'seq 1 300')"); ck 80 "$(printf '%s\n' "$O" | grep -c '^[0-9]')" "300行は80行で切れる"
O=$(bash -c "$(wrap 'rtk proxy seq 1 300')"); ck 80 "$(printf '%s\n' "$O" | grep -c '^[0-9]')" "rtk proxy の出力も80行で切れる"
O=$(bash -c "$(wrap 'printf %020000d 7')"); ck 5000 "$(printf '%s' "$O" | head -1 | tr -d '\n' | wc -c)" "2万バイトは5000で切れる"
ck 3 "$(grep -c '"cut": true' "$HOME/.claude/rtk-output.log")" "切れた3件が記録に残る"
ck 4 "$(bash "$D/over-limit.sh" | wc -l)" "一覧に合計と3件が出る"
O=$(bash -c "$(wrap 'echo a; exit 3')"); R=$?; ck "a 3" "$O $R" "exit しても出力と終了コードが残る"
ck "/usr" "$(bash -c "$(wrap 'cd /usr')
pwd")" "cd が残る"
S=$(date +%s); bash -c "$(wrap 'sleep 8 > /dev/null 2>&1 &')"; [ $(($(date +%s) - S)) -lt 5 ]; ck 0 $? "裏で動く命令を待たない"
# RTK が無く、導入も失敗する環境: install.sh 以外は全部止まる
mkdir -p "$T/rtk"; cp "$D"/*.sh "$D"/*.py "$T/rtk/"; echo 'exit 1' > "$T/rtk/install.sh"
n() { js "$2" | env PATH=/usr/bin:/bin sh "$T/rtk/hook.sh" > /dev/null 2>&1; ck "$1" $? "rtk無し $1: $2"; }
n 2 "echo hi"
n 2 "RTK_RAW=理由 git status"
n 2 "sh tools/rtk/install.sh; cat f"
n 0 "sh tools/rtk/install.sh"
[ "$F" = 0 ] && echo "全部OK" || { echo "失敗あり"; exit 1; }
