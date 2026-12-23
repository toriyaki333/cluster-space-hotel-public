# tools/export/shoot_refs.sh を偽の node で本当に動かす試し(selftest.sh が呼ぶ)。01〜25 と 5F/6F の両方が入れ替わるか・片方撮れなければ何も変えないか
REPO=$1; T=$(mktemp -d); cd "$T" && mkdir -p tools/export docs/ref/extra && cp "$REPO/tools/export/shoot_refs.sh" tools/export/
echo old > docs/ref/01.jpg; echo old > docs/ref/extra/26.jpg
printf '#!/bin/sh\nmkdir -p "$2"; echo new > "$2/$(basename $1 .js).jpg"; echo v > "$2/version.txt"\n' > fake_node; chmod +x fake_node
SHOOT_NODE="$T/fake_node" SHOOT_TMP="$T/tmp" sh tools/export/shoot_refs.sh z >/dev/null && [ -f docs/ref/shoot_ref.jpg ] && [ -f docs/ref/extra/shoot_extra.jpg ] && [ ! -f docs/ref/01.jpg ] && [ "$(cat docs/ref/extra/26.jpg)" = old ] || exit 1
printf '#!/bin/sh\ncase "$1" in *extra*) exit 0;; esac; mkdir -p "$2"; echo n2 > "$2/a.jpg"\n' > fake_node
echo keep > docs/ref/keep.jpg; ! SHOOT_NODE="$T/fake_node" SHOOT_TMP="$T/tmp2" sh tools/export/shoot_refs.sh z >/dev/null 2>&1 && [ -f docs/ref/keep.jpg ]
