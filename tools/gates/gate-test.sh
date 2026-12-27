#!/bin/sh
# tools/gates/gate.py の試し: 使い捨ての git で、わざと違反して止まり(2)、直せば通る(0)ことを確かめる。1つでも違えば exit 1
G="$(cd "$(dirname "$0")" && pwd)/gate.py"
T=$(mktemp -d); F=0; cd "$T" || exit 1
git init -q --bare o.git && git init -q -b main w && cd w && git config user.email a@b && git config user.name t
git remote add origin ../o.git; mkdir -p tools/gates && printf '^[^/]+\\.html$\n' > tools/gates/screen-files.txt
echo old > page.html && git add -A && git commit -qm base && git push -q origin main
export CLAUDE_PROJECT_DIR="$PWD"
t() { # 期待 命令 説明
  J=$(python3 -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.argv[1]}}))' "$2")
  printf '%s' "$J" | python3 "$G" > /dev/null 2>&1; R=$?
  if [ "$R" = "$1" ]; then echo "OK   期待$1 実際$R: $3"; else echo "NG   期待$1 実際$R: $3"; F=1; fi
}
t 2 "git push --force origin main" "No.7 強制push"
t 2 "git push -f origin x" "No.7 強制push(-f)"
t 2 "git reset --hard HEAD~1" "No.7 reset --hard"
t 2 "rm -rf data_backup" "No.7 rm -rf"
t 0 "ALLOW_DANGER=本人が許可 git push --force origin x" "No.7 承認の印があれば通る"
t 0 "git commit -m \"git push --force の話\"" "引用符の中は数えない"
t 0 "git push origin x" "画面の変更が無ければ通る"
git checkout -q -b w1; echo new > page.html; git commit -qam edit
t 2 "git push -u origin w1" "No.2 画面を変えたのに ui-review の記録が無い"
mkdir -p docs/ui-review; printf 'ui-review の結果: 直した\n撮った幅: 390\n' > docs/ui-review/a.md; git add -A; git commit -qm r1
t 2 "git push -u origin w1" "No.2 撮った幅が3つそろっていない"
printf 'ui-review の結果: 直した\n撮った幅: 390・768・1300\n動かして撮った物: 一覧を下までスクロール\n初回状態で撮った物: トークン無しの本文\n' > docs/ui-review/a.md; git commit -qam r2
t 0 "git push -u origin w1" "No.2 記録がそろえば通る"
echo n > newscreen.html; git add -A; git commit -qm add
t 2 "git push -u origin w1" "No.3 新しい画面に要素一覧・承認が無い"
mkdir -p docs/screen-spec; printf '要素: 見出し\n承認:\n' > docs/screen-spec/newscreen.md; git add -A; git commit -qm s1
t 2 "git push -u origin w1" "No.3 承認の行が空"
printf '要素: 見出し\n承認: 2026-12-22 本人「いいよ」\n' > docs/screen-spec/newscreen.md; git commit -qam s2
t 2 "git push -u origin w1" "No.3 言葉だけでメッセージIDが無い(Claudeが自分で書ける形)"
printf '要素: 見出し\n承認: 2026-12-22 「いいよ」 cmsg_TESTTESTTESTTESTTESTTEST00\n' > docs/screen-spec/newscreen.md; git commit -qam s3
t 2 "git push -u origin w1" "No.3 言葉が短すぎる(「いいよ」だけ)"
printf '要素: 見出し\n承認: 2026-12-22 「この要素の順で作って」 cmsg_TESTTESTTESTTESTTESTTEST00\n' > docs/screen-spec/newscreen.md; git commit -qam s4
t 0 "git push -u origin w1" "No.3 言葉+メッセージIDがあれば通る"
echo n2 > other.html; printf '要素: 見出し\n承認: 2026-12-22 「この要素の順で作って」 cmsg_TESTTESTTESTTESTTESTTEST00\n' > docs/screen-spec/other.md; git add -A; git commit -qm o1
t 2 "git push -u origin w1" "No.3 同じメッセージIDを別の画面に使い回した"
cd /; rm -rf "$T"
[ "$F" = 0 ] && echo "全部OK" || { echo "失敗あり"; exit 1; }
