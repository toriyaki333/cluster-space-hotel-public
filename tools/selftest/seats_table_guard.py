# 座る所の書き出し(seats.js)が全部の席を机で確かめ(tableCheck)、外れた席があれば seats.json を書く前に止まる(process.exit(1))かを見る
# (2026-12-21 指示 20261221120300170「机に背を向けておくなんておかしいやろ」)
import sys
s = open(sys.argv[1], encoding="utf-8").read()
i = s.find("tableCheck(TB"); j = s.find("process.exit(1)}", i); k = s.find("fs.writeFileSync(OUT")
sys.exit(0 if 0 < i < j < k else 1)
