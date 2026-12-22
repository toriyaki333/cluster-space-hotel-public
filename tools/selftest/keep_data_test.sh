# 2026-12-22 指示 20261222081800195: tools/export/keep_data.sh を本当に動かす試し(selftest.sh が呼ぶ)
# selftest と同じ試し: 元が変わらなければ Data を戻し、変われば残す
REPO=$1; T=$(mktemp -d); cd "$T" && git init -q && git config user.email t@t && git config user.name t
mkdir -p tools/export Assets/SpaceHotel/Data docs/handoff && echo a > tools/export/export.js && echo d0 > Assets/SpaceHotel/Data/scene.json.gz && git add -A && git commit -qm s && S=$(git rev-parse HEAD)
echo d1 > Assets/SpaceHotel/Data/scene.json.gz && echo new > Assets/SpaceHotel/Data/x.png && sh "$REPO/tools/export/keep_data.sh" "$S" >/dev/null && [ "$(cat Assets/SpaceHotel/Data/scene.json.gz)" = d0 ] && [ ! -e Assets/SpaceHotel/Data/x.png ] || exit 1
echo b > tools/export/export.js && git commit -qam e && echo d2 > Assets/SpaceHotel/Data/scene.json.gz && sh "$REPO/tools/export/keep_data.sh" "$S" >/dev/null && [ "$(cat Assets/SpaceHotel/Data/scene.json.gz)" = d2 ] || exit 1
# 2026-12-23: make_site.py が写す物(os.path.join(R, …))だけを変えても書き出し直した物を残す(liftlabels.js だけ直して Data が戻った r85)
printf "x = os.path.join(R, 'tools/export/liftlabels.js')\n" > tools/export/make_site.py && echo l0 > tools/export/liftlabels.js && git add -A && git commit -qm m && S2=$(git rev-parse HEAD)
echo l1 > tools/export/liftlabels.js && git commit -qam l && echo d3 > Assets/SpaceHotel/Data/scene.json.gz && sh "$REPO/tools/export/keep_data.sh" "$S2" >/dev/null && [ "$(cat Assets/SpaceHotel/Data/scene.json.gz)" = d3 ]
