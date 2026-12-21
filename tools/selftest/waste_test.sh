#!/bin/sh
# 無駄を見つける道具(tools/world/waste.py)を、わざと作った段の時間で本当に動かす(2026-12-21 指示 20261221125000174)
R=$1; T=$(mktemp -d); mkdir -p "$T/docs/debug/pipeline"
j() { printf '{"jobs":[{"name":"ref / shoot","started_at":"2026-12-21T03:00:00Z","completed_at":"2026-12-21T03:%s:00Z","run_attempt":%s},{"name":"floors / diag","started_at":"2026-12-21T03:00:00Z","completed_at":"2026-12-21T03:06:00Z","run_attempt":1}]}' "$1" "$2" > "$T/j.json"; }
j 10 1; python3 -I "$R/tools/world/waste.py" "$T" --run 1 --branch b --steps ,ref,floors, --sha a1 --out "$T/o1" --jobs "$T/j.json" > /dev/null
grep -q "無駄: なし" "$T/o1/waste.md" || { echo "1回目に無駄が出た"; exit 1; }
j 30 2; python3 -I "$R/tools/world/waste.py" "$T" --run 2 --branch b --steps ,ref,floors, --sha a1 --out "$T/o2" --jobs "$T/j.json" > /dev/null
grep -q "ref: 30.0 分" "$T/o2/waste.md" && grep -q "やり直し 2 回目" "$T/o2/waste.md" && grep -q "同じ候補" "$T/o2/waste.md" && [ -f "$T/o2/STOP" ] || { echo "長くなった段・やり直し・同じ確かめの2回目が出ない、または止まらない"; cat "$T/o2/waste.md"; exit 1; }
[ "$(wc -l < "$T/docs/debug/pipeline/stages.tsv")" = 5 ] || { echo "stages.tsv の行の数が違う"; exit 1; }
rm -rf "$T"; echo "waste: 合う"
