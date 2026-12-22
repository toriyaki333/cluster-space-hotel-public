#!/bin/sh
# 書き出しの元が前の書き出しから変わっていない時は、書き出し直した Data(scene.json.gz・geo.bin・Tex)を前のままに戻し、シェーダー(G*.shader)だけを残す。
# 2026-12-22 指示 20261222081800195 の作業中のミス: gen_shaders.py だけを直して書き出しの段を回し、動きの記録(クラゲの泳ぐ道)が回ごとに少しずれ、
#   06 バーの天井のクラゲの色の差が 4.8→6.2 になった。まとめ方の直しのせいと読み違え、3 回(r53〜r55)切り分けに使った。
# 使い方: sh tools/export/keep_data.sh <前の書き出しのコミット>(export_log.txt の1行目の「コミット」)。書き出しの後、commit の前に呼ぶ
S=$1; IN="tools/export/export.js tools/export/make_site.py tools/export/to_unity.py docs/handoff"
# 2026-12-23 [2F〜7F] 指示 20261223070500223 の作業中のミス: 扉の階表示の板(tools/export/liftlabels.js)だけを直して書き出したが、上の4つに無いので
#   「元が変わっていない」と読み、書き出し直した Data を前のままに戻した(予約表 r85、板の描く順が変わらないまま「採る」になった)。
#   見本のページに入る物は make_site.py が os.path.join(R, '…') で写す物すべてなので、そこから読んで足す(写す物が増えても漏れない)
[ -f tools/export/make_site.py ] && IN="$IN $(sed -n "s/.*os\.path\.join(R, '\([^']*\)').*/\1/p" tools/export/make_site.py | sort -u | tr '\n' ' ')"
[ -n "$S" ] || { echo "前の書き出しのコミットが分からないので、Data は書き出し直した物を使う"; exit 0; }
git cat-file -e "$S^{commit}" 2>/dev/null || git fetch -q --depth=1 origin "$S" 2>/dev/null || { echo "前の書き出しのコミット $S を取れないので、Data は書き出し直した物を使う"; exit 0; }
if git diff --quiet "$S" HEAD -- $IN; then
  git checkout HEAD -- Assets/SpaceHotel/Data && git clean -fdq -- Assets/SpaceHotel/Data && echo "書き出しの元は $S から変わっていない: Data は前のまま(動きの記録は回ごとにずれるため)、シェーダーだけ書き出し直した物"
else echo "書き出しの元が $S から変わった: Data も書き出し直した物"; fi
