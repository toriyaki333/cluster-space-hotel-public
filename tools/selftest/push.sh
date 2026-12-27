#!/bin/sh
# 自己テストとコンパイルの確かめが両方通った時だけ push する(2026-12-14 [2F〜7F] `selftest.sh | tail -1 && git commit` で
# パイプが失敗を隠し、selftest が落ちたまま 22caaeb を push した。GitHub 側の selftest で Unity の回が止まる)。
# 使い方: sh tools/selftest/push.sh [git push に渡す引数…](既定 origin と今のブランチ)
# 2026-12-15 [2F〜7F]: 落ちた時は「失敗:」の行を先に出し、全部を /tmp/selftest_last_fail.log に残す(休んだ後の1回目だけ 12 個落ち、すぐ回すと通ることが3回あり、どれが落ちたか tail 30 行では見えなかった)
REPO=$(cd "$(dirname "$0")/../.." && pwd)
# 2026-12-23 [道具] 指示 20261223071400230 の作業中のミス(2回): git pull --rebase が食い違いで途中で止まったのに push.sh を回し、取り込み中の HEAD(= main そのもの)を「push 済」にして、自分の commit は入っていなかった。取り込み・rebase の途中なら止める
GD=$(git -C "$REPO" rev-parse --absolute-git-dir 2>/dev/null)
if [ -n "$GD" ] && { [ -d "$GD/rebase-merge" ] || [ -d "$GD/rebase-apply" ] || [ -f "$GD/MERGE_HEAD" ] || [ -f "$GD/CHERRY_PICK_HEAD" ]; }; then echo "push しない: rebase か取り込みの途中(食い違いを直して git rebase --continue してから)"; exit 1; fi
if [ $# -eq 0 ]; then set -- origin "$(git -C "$REPO" rev-parse --abbrev-ref HEAD)"; fi
# 2026-12-21 指示 20261221172900180 の作業中のミス(2 回目): 候補の push が「push しない」で止まったのに、出力を「> log; tail -1」で読んで
#   次の手(予約表の行の push)に進み、古い候補で Unity を回した。push.sh が止まったら、その push(同じ引数)が通るまで、ほかの push を止める。
#   印は git の共通の所(worktree でも同じ)の push_failed。GitHub の機械(CI)では見ない
if [ -z "$CI" ]; then
  MK="$(git -C "$REPO" rev-parse --path-format=absolute --git-common-dir)/push_failed"; PA="$*"
  if [ -f "$MK" ] && [ "$(cat "$MK")" != "$PA" ]; then echo "push しない: 前の push($(cat "$MK"))が止まったまま。先にそれを通す(やめるなら $MK を消す)"; exit 1; fi
  trap 'rc=$?; if [ "$rc" -ne 0 ]; then printf "%s" "$PA" > "$MK"; else rm -f "$MK"; fi' EXIT
fi
# 2026-12-22 [OmniRoute] 指示 20261222062500190 の作業中のミス: git-guard が環境の見張りに飛ばされ `git stash` が通った。stash の数の変化で止める
if [ -z "$CI" ]; then sh "$REPO/tools/selftest/stash_check.sh" "$REPO" check || exit 1; fi
# 2026-12-21 指示 20261221124000172(決まりの仕組み化): ワールド制作は 土曜 12:00〜日曜 8:00(日本時間)だけ(指示 20261218035200098)。
#   ほかの時間は、本人がその時に言った指示を tools/world/allow.txt に「指示番号 期限(YYYY-MM-DDTHH:MM、日本時間) 本人の言葉」で書いた時だけ push する
if [ -z "$CI" ]; then
  NW=${PUSH_NOW:-$(TZ=Asia/Tokyo date '+%u %H%M %Y-%m-%dT%H:%M')}; set -- "$@"
  DW=$(echo "$NW" | cut -d' ' -f1); HM=$(echo "$NW" | cut -d' ' -f2); TS=$(echo "$NW" | cut -d' ' -f3)
  if ! { [ "$DW" = 6 ] && [ "$HM" -ge 1200 ]; } && ! { [ "$DW" = 7 ] && [ "$HM" -lt 800 ]; }; then
    AL=${PUSH_ALLOW:-$REPO/tools/world/allow.txt}
    if ! awk -v t="$TS" '$1 ~ /^20[0-9]{15}$/ && $2 >= t {ok=1} END {exit !ok}' "$AL" 2>/dev/null; then
      echo "push しない: ワールド制作の時間(土曜 12:00〜日曜 8:00)の外で、tools/world/allow.txt に今の本人の指示が無い"; exit 1; fi
  fi
fi
# 2026-12-21 本人「RTけーつかってる？」「通さなあかんやろ」「言われるまで放置？」: RTK(コマンド出力を縮める道具、tools/rtk/install.sh)が入っていなければ push しない。
#   2026-12-22 指示 20261222060700188: 「前の push から RTK を通した命令が 1 つでも増えていれば通す」形は、ほかの命令を素の出力のまま進められた(00185 の回で 9 回だけ)。
#   命令ごとに RTK を通す見張り(.claude/settings.json の PreToolUse → tools/rtk/hook.sh)が入っていて、本当に書き換えるかを確かめる形に替えた。
#   GitHub の機械(CI)では見ない(RTK を入れていないため)
if [ -z "$CI" ]; then
  if ! command -v rtk > /dev/null 2>&1; then echo "push しない: RTK が入っていない(sh tools/rtk/install.sh)"; exit 1; fi
  if ! grep -q 'tools/rtk/hook.sh' "$REPO/.claude/settings.json" 2>/dev/null || ! grep -q '"PreToolUse"' "$REPO/.claude/settings.json"; then echo "push しない: 命令ごとに RTK を通す見張り(.claude/settings.json の PreToolUse → tools/rtk/hook.sh)が無い"; exit 1; fi
  if ! printf '{"tool_name":"Bash","tool_input":{"command":"git status"}}' | sh "$REPO/tools/rtk/hook.sh" 2>/dev/null | grep -q 'rtk git status'; then echo "push しない: tools/rtk/hook.sh が命令を RTK の形に書き換えない"; exit 1; fi
fi
# 2026-12-22 指示 20261222081800195(本人「クレジット泥棒あかんていうたよな」): フックが読まれないスレッドでも、自己テストから先の長い出力は中で rtk に通す。
#   同じ日: push.sh を「| tail -4」でつないだ(断りが隠れる形、2026-12-14 の決まり)。出力の先がパイプなら止める。
#   手前の短い確かめ(時間・RTK・見張り)の断りはそのまま出す(r68: 頭で包むと、RTK の無い道の試しが別の断りで止まった)
if [ -z "$CI" ] && [ -z "$RTK_WRAPPED" ]; then
  if [ -p /dev/stdout ]; then echo "push しない: push.sh の出力をパイプでつながない(中で rtk に通している)"; exit 1; fi
  RTK_WRAPPED=1 exec sh "$REPO/tools/rtk/out.sh" sh "$0" "$@"
fi
unset RTK_WRAPPED   # 自己テストに受け継がせない(r68: 手元だけ印が受け継がれ、GitHub と違う道で自己テストが通った)
if [ -n "$PUSH_RTK_TEST" ]; then echo "rtk の試し(push しない)"; exit 0; fi
# 2026-12-23 指示 20261223071400230 本人「機械的な再発防止しろ」「今すぐ入れろ」: 全階の点検は総点検バッチの一覧だけで行う。
#   (1) 関門(非公開側 tools/gates/search_gate.py)が止めた「手で探した」記録を docs/debug/pipeline/manual-search.tsv に写して一緒に送る(waste.py が数える)
#   (2) 見た目・当たり判定・家具の直しの commit に総点検の一覧の行か「本人の写真」が無い・一覧が古い時は止める(inspect_gate.py)。GitHub の機械(CI)では見ない
if [ -z "$CI" ]; then
  ML=${MANUAL_SEARCH_LOG:-/mnt/project-files/space-hotel/manual-search.tsv}; MT="$REPO/docs/debug/pipeline/manual-search.tsv"
  if [ -s "$ML" ]; then
    mkdir -p "$(dirname "$MT")"; [ -f "$MT" ] || printf '日時\t種類\t理由\t会話\t命令\n' > "$MT"
    N=$(python3 -c 'import sys;a=open(sys.argv[1],encoding="utf-8").read().splitlines();b=set(open(sys.argv[2],encoding="utf-8").read().splitlines());n=[l for l in a if l and l not in b];open(sys.argv[2],"a",encoding="utf-8").write("".join(l+"\n" for l in n));print(len(n))' "$ML" "$MT")
    if [ "$N" != 0 ]; then git -C "$REPO" add "$MT" && git -C "$REPO" commit -q -m "記録: 関門が止めた「手で探した」$N 回(tools/gates/search_gate.py) [skip ci]" -- "$MT" || { echo "push しない: 手で探した記録を commit できなかった"; exit 1; }; fi
  fi
  git -C "$REPO" fetch -q origin main 2>/dev/null
  # 2026-12-27 指示 20261227161100260: 「見た目は変えない」道具の直しは main へ直に送らせない(予約表の比べで変わらないと確かめてから入る)
  TOMAIN=0; for a in "$@"; do case "$a" in *:main|*:refs/heads/main) TOMAIN=1;; esac; done
  PUSH_TO_MAIN=$TOMAIN python3 "$REPO/tools/selftest/inspect_gate.py" "$REPO" origin/main || exit 1
  # 2026-12-23 [道具] 総点検を main に入れた push で、要らない unity-diag まで動き出した(止められない)。main への push で動き出す Unity の回を commit に書かせる
  case " $* " in *:main" "*|*" main "*) python3 "$REPO/tools/selftest/trigger_check.py" "$REPO" origin/main || exit 1;; esac
fi
OUT=$(mktemp)
if ! sh "$REPO/tools/selftest/selftest.sh" > "$OUT" 2>&1; then grep "失敗:" "$OUT"; cp "$OUT" /tmp/selftest_last_fail.log; tail -n 30 "$OUT"; echo "push しない: 自己テストが失敗"; exit 1; fi
tail -n 1 "$OUT"
if ! sh "$REPO/tools/compile-check/check.sh" > "$OUT" 2>&1; then tail -n 20 "$OUT"; echo "push しない: コンパイルの確かめが失敗"; exit 1; fi
rm -f "$OUT"
# 2026-12-21 指示 20261221120300170: 予約表の候補(claude/ のブランチ)に workflow の変更を入れて積み、予約表が「Actions からは push できない」で ng にした。
#   候補へ push する時、main に無い .github/workflows の変更があれば止める(先に main へ入れてから候補に main を取り込む)
case "$*" in *:claude/*) git -C "$REPO" fetch -q origin main 2>/dev/null
  W=$(git -C "$REPO" diff --name-only FETCH_HEAD HEAD -- .github/workflows 2>/dev/null)
  if [ -n "$W" ]; then echo "$W"; echo "push しない: 候補に main と違う workflow がある(予約表の Actions は workflow を push できない)。先に main へ入れる"; exit 1; fi;; esac
# 2026-12-14 [2F〜7F]: `push.sh | tail -1` で git push の断り(non-fast-forward)が隠れ、credit-log の行が main に入らなかった。
#   最後の行に必ず「push 済」か「push 失敗」を出す(tail -1 でも分かるように)
# 2026-12-27 [道具]: 自己テスト(約 50 秒)の間に main が進み、push が「fetch first」で2回断られ、自己テストを2回やり直した(無駄)。
#   main 向けで断られたら取り込み直し、入ってきた変更が記録(docs/ と tools/world/queue.txt・allow.txt)だけなら自己テストを回し直さず push し直す(3回まで)。
#   コード(Assets/・tools/ のほか・.github)が入ってきたら、そのまま止める(自己テストを回し直す)
ok=0; PUSH_SELFTEST_TREE=$(git -C "$REPO" rev-parse 'HEAD^{tree}') sh "$REPO/tools/selftest/push_retry.sh" "$REPO" "$@" && ok=1
WHY=$(tail -n 1 "$(git -C "$REPO" rev-parse --absolute-git-dir)/push_retry.log" 2>/dev/null)
if [ $ok = 1 ]; then echo "push 済: $*"; [ -n "$CI" ] || sh "$REPO/tools/selftest/stash_check.sh" "$REPO" record; else echo "push 失敗: $* (${WHY:-取り込み直してからやり直す})"; exit 1; fi
