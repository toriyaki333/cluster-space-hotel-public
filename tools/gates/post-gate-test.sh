#!/bin/sh
# post-gate.py の試し: わざと違反して止まり(2)、直せば通る(0)ことを確かめる。1つでも違えば exit 1
G="$(cd "$(dirname "$0")" && pwd)/post-gate.py"; T=$(mktemp -d); F=0
j() { python3 -c 'import json,sys;print(json.dumps({"tool_input":{"text":sys.argv[1]},"transcript_path":sys.argv[2]}))' "$1" "$2"; }
t() { j "$2" "${4:-}" | python3 "$G" >/dev/null 2>&1; R=$?; if [ "$R" = "$1" ]; then echo "OK   期待$1 実際$R: $3"; else echo "NG   期待$1 実際$R: $3"; F=1; fi; }
OKT="あっ、見ました…..。"
t 2 "見ました。" "No.11 …..も あっ、も無い"
t 2 "あっ、あなたの分です…..。" "No.11 「あなた」"
t 0 "$OKT" "No.11 形がそろえば通る"
t 2 "${OKT}直しました。" "No.10 確かめた/未確認の行が無い"
t 0 "${OKT}直しました。
確かめた: 試しを回し3件とも止まった
未確認: なし" "No.10 2行があれば通る"
t 2 "${OKT}ミスでした。" "No.9 なぜ/仕組み/やり直しが無い"
t 0 "${OKT}ミスでした。
なぜ: 確認の道が無かった
仕組み: gate.py(未)
やり直し: 今やる" "No.9 3行があれば通る"
t 2 "${OKT}【相談】①やらかし ②詳細 ③根本原因 ④対策" "相談 ⑤が無い"
t 2 "${OKT}【相談】①a ②b ③c ④d ⑤ 無し" "相談 ⑤に証拠も根拠なしも無い"
t 0 "${OKT}【相談】①a ②b ③c ④d ⑤根拠なし" "相談 5つそろい根拠なし"
t 0 "${OKT}【相談】①a ②b ③c ④d ⑤不合格で止まり、合格で通った" "相談 証拠あり"
printf '%s\n' '{"type":"user","message":{"content":"今何やる？"}}' '{"type":"assistant","message":{"content":[{"type":"text","text":"x"}]}}' > $T/t1.jsonl
printf '%s\n' '{"type":"user","message":{"content":"今何やる？"}}' '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Read","input":{"file_path":"/x/roadmap-now.md"}}]}}' > $T/t2.jsonl
t 2 "${OKT}読んだ元: なし" "No.4 今何と聞かれたのに読んでいない" "$T/t1.jsonl"
t 2 "${OKT}です。" "No.4 読んだが「読んだ元:」の行が無い" "$T/t2.jsonl"
t 0 "${OKT}読んだ元: roadmap-now.md 5b819f9" "No.4 読んで元を書けば通る" "$T/t2.jsonl"
t 2 "${OKT}Actionsのエラーを書き写して送ってください" "KY2 相手側の最新状態を確かめずに頼む"
t 0 "${OKT}Actionsのエラーを書き写して送ってください
相手側の最新状態を確かめた: Actions画面で12/21から星側実行と確認" "KY2 確かめた行があれば通る"
G0=$(mktemp -d); ( cd $G0 && git init -q -b main . && git config user.email a@b && git config user.name t && git commit -q --allow-empty -m a && git update-ref refs/remotes/origin/main HEAD && git commit -q --allow-empty -m b )
export CLAUDE_PROJECT_DIR=$G0
t 2 "${OKT}直しました。
確かめた: x
未確認: なし" "KY3 mainに入っていないコミットがあるのに「直しました」"
t 0 "${OKT}直しました。main未反映: 試し中
確かめた: x
未確認: なし" "KY3 「main未反映:」と書けば通る"
unset CLAUDE_PROJECT_DIR; rm -rf "$G0"
rm -rf "$T"; [ "$F" = 0 ] && echo "全部OK" || { echo "失敗あり"; exit 1; }
