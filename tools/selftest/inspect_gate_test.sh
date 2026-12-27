#!/bin/sh
# tools/selftest/inspect_gate.py の試し(2026-12-23 指示 20261223071400230 本人「機械的な再発防止しろ」)。使い捨ての git で、わざと違反して止まる(1)・正しく書けば通る(0)
G="$(cd "$(dirname "$0")" && pwd)/inspect_gate.py"; T=$(mktemp -d); F=0; cd "$T" || exit 1
git init -q --bare o.git && git init -q -b main w && cd w && git config user.email a@b && git config user.name t
mkdir -p Assets/SpaceHotel/Data tools && echo a > Assets/SpaceHotel/Data/x.json && echo t > tools/t.py && git add -A && git commit -qm base && git remote add origin ../o.git && git push -q origin main && git fetch -q origin
B0=$(git rev-parse --short HEAD)
t() { python3 "$G" . origin/main > /dev/null 2>&1; R=$?; if [ "$R" = "$1" ]; then echo "OK   期待$1 実際$R: $2"; else echo "NG   期待$1 実際$R: $2"; F=1; fi; }
echo t2 > tools/t.py && git commit -qam "道具だけ"; t 0 "直しのファイルを変えない commit は通る"
echo b > Assets/SpaceHotel/Data/x.json && git commit -qam "床を直した"; t 1 "直しに総点検の行も本人の写真も無い(一覧がまだ無い)"
git commit -q --amend -m "床を直した(本人の写真 12/23 1F)"; t 0 "本人の写真と書けば一覧が無くても通る"
git reset -q --soft HEAD~1 && git commit -qm "床を直した 総点検: docs/debug/inspect/2026-12-23-$B0-r1/inspect.md#L5"; t 1 "一覧が木に無い"
D="docs/debug/inspect/2026-12-23-$B0-r1"; mkdir -p "$D" && printf '1\n2\n3\n4\n5 床の傷\n' > "$D/inspect.md" && git add -A && git commit -q --amend --no-edit; t 0 "一覧の行があれば通る"
git reset -q --soft HEAD~1 && git commit -qm "床を直した 総点検: $D/inspect.md#L9"; t 1 "一覧に無い行"
git reset -q --hard origin/main 2>/dev/null || git checkout -q -f origin/main -B main
echo c > Assets/SpaceHotel/Data/x.json && git commit -qam "ほかのスレッドの直し(本人の写真)" && git push -q origin main && git fetch -q origin
mkdir -p "$D" && printf '1\n2\n3\n4\n5 床の傷\n' > "$D/inspect.md" && echo d > Assets/SpaceHotel/Data/x.json && git add -A && git commit -qm "床を直した 総点検: $D/inspect.md#L5"; t 1 "一覧の後に main で直しのファイルが変わった(古い一覧)"
# trigger_check.py: main への push で動き出す Unity の回が commit に書かれていなければ止める
C="$(dirname "$G")/trigger_check.py"; mkdir -p .github/workflows && printf 'on:\n  push:\n    branches: [main]\n    paths:\n      - Assets/SpaceHotel/**\njobs:\n  a:\n    steps:\n      - run: echo unityci/editor\n' > .github/workflows/u.yml && git add -A && git commit -qm wf && git push -q origin HEAD:main 2>/dev/null; git fetch -q origin
echo e > Assets/SpaceHotel/Data/y.json && git add -A && git commit -qm "直し(本人の写真)"
python3 "$C" . origin/main > /dev/null 2>&1; [ $? = 1 ] && echo "OK   動き出す Unity の回が書かれていないと止める" || { echo "NG   動き出す Unity の回を止めない"; F=1; }
git commit -q --amend -m "直し(本人の写真) 回す: u"; python3 "$C" . origin/main > /dev/null 2>&1; [ $? = 0 ] && echo "OK   回す: と書けば通る" || { echo "NG   回す: と書いても止まる"; F=1; }
# push.sh: rebase の途中なら止める(本物の push.sh を、時間・RTK の確かめを飛ばす印で回す)
echo s > Assets/SpaceHotel/Data/y.json && git add -A && git commit -qm "Builder の切り替え 道具の直し(宇宙ホテルの見た目は変えない)"
PUSH_TO_MAIN=1 t 1 "「見た目は変えない」道具の直しを main へ直に送ると止める"; t 0 "「見た目は変えない」道具の直しは候補のブランチへは送れる(予約表で比べる)"
git reset -q --hard HEAD~1
mkdir -p tools/world && echo WORLD_ID=test-room > tools/world/world.env && echo w > Assets/SpaceHotel/Data/x.json && git add -A && git commit -qm "新しいワールドの床"; t 0 "新しいワールド(WORLD_ID が space-hotel でない)の直しは止めない"
echo WORLD_ID=space-hotel > tools/world/world.env && git commit -qam "戻す"; t 1 "宇宙ホテルに戻すと、一覧の無い直しはまた止める"
git reset -q --hard HEAD~2
mkdir -p "$(git rev-parse --absolute-git-dir)/rebase-merge" tools/selftest; cp "$(dirname "$G")/push.sh" tools/selftest/push.sh
O=$(sh tools/selftest/push.sh origin HEAD:main 2>&1); case "$O" in *"rebase か取り込みの途中"*) echo "OK   rebase の途中の push を止める";; *) echo "NG   rebase の途中の push を止めない: $O" | head -3; F=1;; esac
rmdir "$(git rev-parse --absolute-git-dir)/rebase-merge"
# push_retry.sh: main が進んだ時、記録だけなら push し直し、コードなら止める
PR="$(cd "$(dirname "$G")" && pwd)/push_retry.sh"; T2=$(mktemp -d)
( cd "$T2" && git init -q --bare -b main r.git && git init -q -b main a && cd a && git config user.email t@t && git config user.name t && git remote add origin ../r.git && echo x > f && git add f && git commit -qm 1 && git push -q origin HEAD:main
  git clone -q ../r.git ../b && cd ../b && git config user.email t@t && git config user.name t && mkdir -p docs && echo d > docs/w.md && git add -A && git commit -qm d && git push -q origin HEAD:main
  cd ../a && echo y > g && git add g && git commit -qm 2 ) > /dev/null 2>&1
O=$(PUSH_SELFTEST_TREE=$(git -C "$T2/a" rev-parse 'HEAD^{tree}') sh "$PR" "$T2/a" origin HEAD:main 2>&1); case "$O" in *"取り込み直した"*) [ "$(git -C "$T2/r.git" log --oneline main | wc -l)" = 3 ] && echo "OK   main が記録だけ進んだら push し直す" || { echo "NG   push し直しが main に入らない: $O"; F=1; };; *) { echo "NG   記録だけ進んだのに push し直さない: $O"; F=1; };; esac
( cd "$T2/b" && git pull -q --rebase origin main && mkdir -p Assets && echo c > Assets/c.cs && git add -A && git commit -qm c && git push -q origin HEAD:main; cd ../a && echo z > h && git add h && git commit -qm 3 ) > /dev/null 2>&1
O=$(PUSH_SELFTEST_TREE=$(git -C "$T2/a" rev-parse 'HEAD^{tree}') sh "$PR" "$T2/a" origin HEAD:main 2>&1); case "$O" in *"記録でない変更"*) echo "OK   main にコードが入ったら止める";; *) { echo "NG   main にコードが入っても止めない: $O"; F=1; };; esac
O=$(sh "$PR" "$T2/a" origin HEAD:main 2>&1); case "$O" in *"直に回さない"*) echo "OK   push_retry.sh を直に回すと止める(自己テストを飛ばす抜け道)";; *) { echo "NG   push_retry.sh を直に回しても止めない: $O"; F=1; };; esac
rm -rf "$T2"
cd /; rm -rf "$T"; [ "$F" = 0 ] && echo "全部OK" || { echo "失敗あり"; exit 1; }
