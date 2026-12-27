#!/bin/sh
# 道具が自分の出力を本当に rtk に通すかを、にせの rtk・gh で動かして確かめる(文字の grep だけで見張らない)。
#   2026-12-22 指示 20261222081800195(本人「クレジット泥棒あかんていうたよな」)
REPO=$(cd "$(dirname "$0")/../.." && pwd); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir "$T/bin"
RR=$(command -v rtk)   # log だけにせにし、ほかは本物へ渡す(push.sh の見張りの確かめは本物の rtk hook を使う)
printf '#!/bin/sh\nif [ "$1" = log ]; then touch "%s/used"; cat; else exec "%s" "$@"; fi\n' "$T" "$RR" > "$T/bin/rtk"
printf '#!/bin/sh\necho "completed success"\n' > "$T/bin/gh"
chmod +x "$T/bin/rtk" "$T/bin/gh"
ng=0
unset CI RTK_WRAPPED
# push.sh は本物のリポジトリで動かさない(push_failed の印を消し書きするため)。写しの git で動かす
SB="$T/sb"; mkdir -p "$SB/tools/selftest" "$SB/tools/rtk" "$SB/.claude"; git -C "$SB" init -q
cp "$REPO/tools/selftest/push.sh" "$REPO/tools/selftest/stash_check.sh" "$SB/tools/selftest/"; cp "$REPO/tools/rtk/hook.sh" "$REPO/tools/rtk/out.sh" "$REPO/tools/rtk/check.py" "$REPO/tools/rtk/cap.py" "$SB/tools/rtk/"; cp "$REPO/.claude/settings.json" "$SB/.claude/"  # 見張りは check.py・cap.py も使う(12/27 非公開側の見張りを入れた)
export PUSH_NOW="6 1300 2026-12-26T13:00"
# 1. push.sh: 出力が rtk を通る
rm -f "$T/used"; PATH="$T/bin:$PATH" PUSH_RTK_TEST=1 sh "$SB/tools/selftest/push.sh" origin x > "$T/o" 2>&1; o=$(cat "$T/o")
{ [ -f "$T/used" ] && echo "$o" | grep -q "rtk の試し"; } || { echo "失敗: push.sh の出力が rtk を通らない"; ng=1; }
# 1b. push.sh をパイプでつなぐと止まる
PATH="$T/bin:$PATH" PUSH_RTK_TEST=1 sh "$SB/tools/selftest/push.sh" origin x 2>&1 | cat > "$T/p"; grep -q "パイプでつながない" "$T/p" || { echo "失敗: push.sh をパイプでつないでも止まらない"; ng=1; }
# 2. wait.sh: 要約が rtk を通る
rm -f "$T/used"; o=$(PATH="$T/bin:$PATH" WAIT_NOFETCH=1 WAIT_REF=HEAD sh "$REPO/tools/world/wait.sh" 1 2>&1)
{ [ -f "$T/used" ] && echo "$o" | grep -q "^回: completed"; } || { echo "失敗: wait.sh の出力が rtk を通らない: $o"; ng=1; }
# 3. RTK が無ければ止まる(終了コード 3)
mkdir "$T/norl"; for c in sh cat grep mktemp rm echo git head tail touch; do p=$(command -v $c) && ln -s "$p" "$T/norl/$c"; done
PATH="$T/norl" sh "$REPO/tools/rtk/out.sh" echo x > /dev/null 2>&1; [ $? -eq 3 ] || { echo "失敗: RTK が無いのに out.sh が止まらない"; ng=1; }
# 4. 終了コードは命令のまま
PATH="$T/bin:$PATH" sh "$REPO/tools/rtk/out.sh" sh -c 'exit 7' > /dev/null; [ $? -eq 7 ] || { echo "失敗: out.sh が命令の終了コードを返さない"; ng=1; }
# 5. 自己テストの所で RTK_WRAPPED を受け継がせない
grep -q '^unset RTK_WRAPPED' "$REPO/tools/selftest/push.sh" || { echo "失敗: push.sh が RTK_WRAPPED を自己テストに受け継がせる"; ng=1; }
[ $ng -eq 0 ] && echo "rtk_out ok"
exit $ng
