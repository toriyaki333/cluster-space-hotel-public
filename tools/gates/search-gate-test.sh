#!/bin/sh
# tools/gates/search_gate.py の試し(2026-12-23 指示 20261223071400230「機械的な再発防止しろ」)。わざと手で探して止まる(2)・ふつうの命令は通る(0)を確かめる
D="$(cd "$(dirname "$0")/../.." && pwd)"; G="$D/tools/gates"; T=$(mktemp -d); F=0
export MANUAL_SEARCH_LOG="$T/ms.tsv" SEARCH_GATE_STATE="$T/st.json"
j() { python3 -c 'import json,sys;print(json.dumps({"tool_name":sys.argv[1],"session_id":"s1","tool_input":({"command":sys.argv[2]} if sys.argv[1]=="Bash" else {"file_path":sys.argv[2]})}))' "$1" "$2"; }
t() { # 期待 道具 中身 説明 [入口]
  printf '%s' "$(j "$2" "$3")" | CLAUDE_PROJECT_DIR="$D" python3 "${5:-$G/search_gate.py}" > /dev/null 2>&1; R=$?
  if [ "$R" = "$1" ]; then echo "OK   期待$1 実際$R: $4"; else echo "NG   期待$1 実際$R: $4"; F=1; fi
}
t 2 Bash "rtk grep LiftDoor Assets/SpaceHotel_1F.unity" "シーンを grep で総なめ"
t 2 Bash "find . -name '*.prefab'" "プレハブを find で探す"
t 2 Bash "python3 -c 'print(1)' Assets/a.unity" "シーンを python で読む"
t 2 Bash "rtk grep LiftDoor Assets/SpaceHotel_1F.unity" "gate.py(フックの入口)からも止まる" "$G/gate.py"
t 0 Bash "rtk git status" "ふつうの命令は通る"
t 0 Read "/mnt/user-data/uploads/a.jpg" "本人の写真は数えない(1)"
t 0 Read "/mnt/user-data/uploads/b.jpg" "本人の写真は数えない(2)"
t 0 Read "/mnt/user-data/uploads/c.jpg" "本人の写真は数えない(3)"
t 0 Read "/x/docs/debug/floors/a/01.jpg" "撮った画 1 枚目"
t 0 Read "/x/docs/debug/floors/a/02.jpg" "撮った画 2 枚目"
t 2 Read "/x/docs/debug/floors/a/03.jpg" "撮った画 3 枚目で止まる"
t 0 Read "/x/docs/a.md" "文は数えない"
[ "$(grep -c . "$T/ms.tsv")" = 5 ] && echo "OK   止めた5回が記録に残る" || { echo "NG   記録の行の数 $(grep -c . "$T/ms.tsv")"; F=1; }
S=$(BASH_ENV="$D/tools/rtk/bash-env.sh" bash -c "source /x/shell-snapshots/snapshot-bash-1.sh 2>/dev/null || true && rtk grep x Assets/b.unity; echo 通った" 2>&1)
case "$S" in *手で探す形*) echo "OK   命令の側(bash-env.sh)でも止まる";; *) echo "NG   命令の側(bash-env.sh)で止まらない: $S"; F=1;; esac
rm -rf "$T"; [ "$F" = 0 ] && echo "全部OK" || { echo "失敗あり"; exit 1; }
