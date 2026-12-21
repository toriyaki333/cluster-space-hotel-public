#!/bin/sh
# 予約表(queue.py pick)が、同じ指示の直しが2回「捨てる」になった後の3回目を「見直し:」無しでは回さないかを本当に動かす(2026-12-21)
R=$1; T=$(mktemp -d)
printf '%s\n' 'ng b windows check,floors # 00167 椅子 / 捨てる: x' 'ng b windows check,floors # 00167 軽く / 捨てる: y' 'ng b windows check,floors # 00170 / 候補が workflow のファイルを変えている' 'ng b windows check,floors # 00170 / 捨てる: z' '待ち b windows check,floors # 00167 三度目' > "$T/q.txt"
python3 -I "$R/tools/world/queue.py" pick "$T/q.txt" > "$T/o1"; grep -q found=0 "$T/o1" && grep -q "^ng .*00167 三度目 / 同じ指示の直しが 2 回" "$T/q.txt" || { echo "3回目が止まらない"; exit 1; }
echo '待ち b windows check,floors # 00167 見直し: 形を変えた' >> "$T/q.txt"; python3 -I "$R/tools/world/queue.py" pick "$T/q.txt" > "$T/o2"; grep -q found=1 "$T/o2" || { echo "見直し: があるのに回らない"; exit 1; }
echo '待ち b windows check,floors # 00170 二度目' >> "$T/q.txt"; sed -i 's/^回し中/済/' "$T/q.txt"; python3 -I "$R/tools/world/queue.py" pick "$T/q.txt" > "$T/o3"; grep -q found=1 "$T/o3" || { echo "捨てるが1回の指示まで止まった"; exit 1; }
rm -rf "$T"; echo "queue_redo: 3 つとも合う"
