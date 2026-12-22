#!/bin/sh
# 2026-12-22 指示 20261222081800195 の作業中(本人「クレジット泥棒あかんていうたよな」): スレッドが /home/user で始まると
#   .claude/settings.json のフック(命令ごとに rtk へ書き換える)が読まれず、道具の長い出力が素のまま Claude に届いた。
#   フックの有無によらず、道具が自分の出力を中で rtk に通す。使い方: sh tools/rtk/out.sh 命令 [引数…](終了コードは命令のまま)
#   RTK が無ければ動かさず止める(鉄則 20261220110800115)。GitHub の機械(CI)では rtk を入れていないのでそのまま流す
if [ -n "$CI" ]; then exec "$@"; fi
if ! command -v rtk > /dev/null 2>&1; then echo "止める: RTK が入っていない(sh tools/rtk/install.sh)。道具の出力を素のまま出さない" >&2; exit 3; fi
RC=$(mktemp)
{ "$@" 2>&1; echo $? > "$RC"; } | rtk log
r=$(cat "$RC"); rm -f "$RC"; exit "${r:-1}"
