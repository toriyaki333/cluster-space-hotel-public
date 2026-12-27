#!/bin/sh
# 見本の画を全部撮り直す: shoot_ref.js(01〜25)と shoot_extra.js(5F・6F の 26〜29)を続けて撮り、両方撮れた時だけ docs/ref と docs/ref/extra を入れ替える。
# 2026-12-23 [2F〜7F] 指示 20261223070500223 の作業中のミス: 予約表の「見本の撮り直し」(shoot-ref.yml)が 01〜25 しか撮らず、見本を直した回(r95、丸い水槽の小魚)で
#   5F の 26・27 の見本の画が直す前のまま残り、Unity(直った形)と古い見本を比べて「捨てる」になった。撮り直しは全部の場所をこの1本で撮る。
# 使い方: python3 tools/export/make_site.py <zip> のあと sh tools/export/shoot_refs.sh <zip>。SHOOT_NODE・SHOOT_TMP は自己テスト用
set -e
N=${SHOOT_NODE:-node}; Z=${1:-docs/handoff/SpaceHotel_handoff.zip}; T=${SHOOT_TMP:-/tmp}
rm -rf "$T/shot" "$T/extra_out"
$N tools/export/shoot_ref.js "$T/shot" 800 450 "$Z"
# 2026-12-27 指示 20261227161100260: 雛形から作った新しいワールドの見本(script.js が無い)には 5F・6F の場所が無い。01〜 だけ撮る(r121 で script.js が無くて止まった)
if [ -f /tmp/sh/site/script.js ] || [ -n "$SHOOT_NODE" ]; then X=1; $N tools/export/shoot_extra.js "$T/extra_out" "$Z"; else X=0; fi
n=$(ls "$T"/shot/*.jpg 2>/dev/null | wc -l); e=$(ls "$T"/extra_out/*.jpg 2>/dev/null | wc -l)
[ "$n" -gt 0 ] && { [ "$e" -gt 0 ] || [ "$X" = 0 ]; } || { echo "::error::撮れなかった(01〜25 $n 枚・5F/6F $e 枚)。docs/ref は変えない"; exit 1; }
mkdir -p docs/ref && rm -f docs/ref/*.jpg && cp "$T"/shot/*.jpg "$T/shot/version.txt" docs/ref/
if [ "$X" = 1 ]; then mkdir -p docs/ref/extra && cp "$T"/extra_out/*.jpg "$T/extra_out/version.txt" docs/ref/extra/; fi
echo "見本の画を撮り直した: 01〜25 $n 枚・5F/6F $e 枚"
