#!/bin/sh
# tools/world/pick.sh を本当に動かす(2026-12-20 指示 20261220103700111: 00110 の取り込みの段は文字の grep だけで、公開用の1回目で止まった)。
# 手元に origin(bare)を作り、main と、queue.txt が main と違う候補を置く。pick.sh の後、origin の main が「回し中」で、候補が main を含めば合格。
# わざと食い違う候補では ng になり、origin の main に「ng」が入ることも確かめる。
set -e
REPO=$1; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
g() { git -c user.name=t -c user.email=t@t "$@"; }
git init -q --bare -b main "$T/o.git"; g clone -q "$T/o.git" "$T/w" 2>/dev/null; cd "$T/w"
mkdir -p tools/world; cp "$REPO/tools/world/queue.py" "$REPO/tools/world/pick.sh" tools/world/
printf '# q\n待ち claude/a windows # m\n' > tools/world/queue.txt; echo base > f.txt
g add -A; g commit -q -m base; g push -q origin HEAD:main
g checkout -q -b c; echo cand > g.txt; printf '# q-old\n' > tools/world/queue.txt; g commit -qam c; g push -q origin HEAD:claude/a
g checkout -q main; echo main2 > h.txt; g add -A; g commit -qm m2; g push -q origin HEAD:main
GITHUB_OUTPUT="$T/out" sh tools/world/pick.sh > "$T/log" 2>&1 || { cat "$T/log"; exit 1; }
grep -q "^found=1" "$T/out"; ! grep -q "^found=0" "$T/out"
git fetch -q origin; git show origin/main:tools/world/queue.txt | grep -q "^回し中 claude/a "
git merge-base --is-ancestor origin/main~1 origin/claude/a   # 候補に main(回し始める前)が入った
# 食い違う候補: ng になる
g checkout -q -B main origin/main; printf '# q\n待ち claude/b windows # m\n' >> tools/world/queue.txt; echo X > f.txt; g commit -qam q2; g push -q origin HEAD:main
g checkout -q -b b origin/main~1; echo Y > f.txt; g commit -qam b; g push -q origin HEAD:claude/b; g checkout -q main
: > "$T/out"; GITHUB_OUTPUT="$T/out" sh tools/world/pick.sh > "$T/log" 2>&1 || { cat "$T/log"; exit 1; }
grep -q "^found=0" "$T/out"; git fetch -q origin; git show origin/main:tools/world/queue.txt | grep -q "^ng claude/b .*食い違い"
# workflow のファイルが main と違う候補: Actions からは push できないので ng になる(2026-12-20 指示 20261220110700114、公開用の3回目)
g checkout -q -B main origin/main; printf '待ち claude/w windows # m\n' >> tools/world/queue.txt; g commit -qam q3; g push -q origin HEAD:main
g checkout -q -b w origin/main; mkdir -p .github/workflows; echo x > .github/workflows/a.yml; g add -A; g commit -qm w; g push -q origin HEAD:claude/w; g checkout -q main
: > "$T/out"; GITHUB_OUTPUT="$T/out" sh tools/world/pick.sh > "$T/log" 2>&1 || { cat "$T/log"; exit 1; }
grep -q "^found=0" "$T/out"; git fetch -q origin; git show origin/main:tools/world/queue.txt | grep -q "^ng claude/w .*workflow"
# 書き出しの出力(Assets/SpaceHotel/Data など)だけが食い違う候補: 候補の側を取って進む(2026-12-20 指示 20261220223700157)
g checkout -q -B main origin/main; mkdir -p Assets/SpaceHotel/Data; mkdir -p docs/ref; echo M > Assets/SpaceHotel/Data/s.json; echo M > docs/ref/01_ロビー.jpg; printf '待ち claude/d windows # m\n' >> tools/world/queue.txt; g add -A; g commit -qm q4; g push -q origin HEAD:main
g checkout -q -b d origin/main~1; mkdir -p Assets/SpaceHotel/Data; mkdir -p docs/ref; echo C > Assets/SpaceHotel/Data/s.json; echo C > docs/ref/01_ロビー.jpg; g add -A; g commit -qm d; g push -q origin HEAD:claude/d; g checkout -q main
: > "$T/out"; GITHUB_OUTPUT="$T/out" sh tools/world/pick.sh > "$T/log" 2>&1 || { cat "$T/log"; exit 1; }
grep -q "^found=1" "$T/out"; git fetch -q origin; git show origin/claude/d:Assets/SpaceHotel/Data/s.json | grep -qx C; git show origin/claude/d:docs/ref/01_ロビー.jpg | grep -qx C; git merge-base --is-ancestor origin/main~1 origin/claude/d
# 候補の先が main に入り済み(新しい直しが無い)なら組まずに ng(2026-12-21 指示 20261221151900179、r39 で古い候補を回した)
g checkout -q -B main origin/main; printf '待ち claude/z windows # m\n' >> tools/world/queue.txt; g commit -qam q5; g push -q origin HEAD:main
g push -q origin origin/main~1:refs/heads/claude/z
: > "$T/out"; GITHUB_OUTPUT="$T/out" sh tools/world/pick.sh > "$T/log" 2>&1 || { cat "$T/log"; exit 1; }
grep -q "^found=0" "$T/out"; git fetch -q origin; git show origin/main:tools/world/queue.txt | grep -q "^ng claude/z .*入り済み"
echo "pick.sh: 候補の取り込みと食い違いの ng・workflow の違う候補の ng・main に入り済みの候補の ng が動いた"
