#!/bin/sh
# 予約表(queue.py pick)が、同じ指示の直しが2回「捨てる」になった後の3回目を「見直し:」無しでは回さないかを本当に動かす(2026-12-21)
R=$1; T=$(mktemp -d)
printf '%s\n' 'ng b windows check,floors # 00167 椅子 / 捨てる: x' 'ng b windows check,floors # 00167 軽く / 捨てる: y' 'ng b windows check,floors # 00170 / 候補が workflow のファイルを変えている' 'ng b windows check,floors # 00170 / 捨てる: z' '待ち b windows check,floors # 00167 三度目' > "$T/q.txt"
python3 -I "$R/tools/world/queue.py" pick "$T/q.txt" > "$T/o1"; grep -q found=0 "$T/o1" && grep -q "^ng .*00167 三度目 / 同じ指示の直しが 2 回" "$T/q.txt" || { echo "3回目が止まらない"; exit 1; }
echo '待ち b windows check,floors # 00167 見直し: 形を変えた' >> "$T/q.txt"; python3 -I "$R/tools/world/queue.py" pick "$T/q.txt" > "$T/o2"; grep -q found=1 "$T/o2" || { echo "見直し: があるのに回らない"; exit 1; }
echo '待ち b windows check,floors # 00170 二度目' >> "$T/q.txt"; sed -i 's/^回し中/済/' "$T/q.txt"; python3 -I "$R/tools/world/queue.py" pick "$T/q.txt" > "$T/o3"; grep -q found=1 "$T/o3" || { echo "捨てるが1回の指示まで止まった"; exit 1; }
printf '%s\n' '済 b android check # 00183 すじ 試しだけ:20261221192600183' '済 b android check # 00183 すじ2 試しだけ:20261221192600183' '待ち b android check # 00183 すじ3 試しだけ:20261221192600183' > "$T/q2.txt"
python3 -I "$R/tools/world/queue.py" pick "$T/q2.txt" > "$T/o4"; grep -q found=0 "$T/o4" && grep -q "^ng .*すじ3 .*同じ試しが 2 回済" "$T/q2.txt" || { echo "同じ試しの 3 回目が止まらない"; exit 1; }
echo '待ち b android check # 00183 すじ4 試しだけ:20261221192600183 見直し: 形を変えた 前の結果: docs/debug/ci/x' >> "$T/q2.txt"; python3 -I "$R/tools/world/queue.py" pick "$T/q2.txt" > "$T/o5"; grep -q found=1 "$T/o5" || { echo "見直し: と前の結果: があるのに試しが回らない"; exit 1; }
rm -rf "$T"; echo "queue_redo: 5 つとも合う"
