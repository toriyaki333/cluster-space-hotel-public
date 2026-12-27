#!/bin/sh
# handover-hint.py の試し: 往復が少なければ何も出ず、15往復・要約があれば案内が出ることを確かめる
H="$(cd "$(dirname "$0")" && pwd)/handover-hint.py"; T=$(mktemp -d); F=0
mk() { python3 - "$1" "$2" "$T/t.jsonl" <<'PY'
import sys, json
n, summ, p = int(sys.argv[1]), sys.argv[2] == "1", sys.argv[3]
with open(p, "w") as f:
    if summ: f.write(json.dumps({"type": "summary"}) + "\n")
    for i in range(n): f.write(json.dumps({"type": "user", "message": {"content": "q%d" % i}}) + "\n")
PY
}
t() { mk "$2" "$3"; O=$(printf '{"transcript_path":"%s/t.jsonl"}' "$T" | python3 "$H"); 
  if [ "$1" = "出る" ] && [ -n "$O" ]; then echo "OK   出る: $4"; elif [ "$1" = "出ない" ] && [ -z "$O" ]; then echo "OK   出ない: $4"; else echo "NG   期待$1: $4"; F=1; fi; }
t 出ない 3 0 "3往復"
t 出ない 14 0 "14往復"
t 出る 15 0 "15往復"
t 出る 2 1 "要約が入った"
rm -rf "$T"; [ "$F" = 0 ] && echo "全部OK" || { echo "失敗あり"; exit 1; }
