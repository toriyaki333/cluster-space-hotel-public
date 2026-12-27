# workflow の「取り込んで push」の繰り返しを、GitHub と同じ bash -e で本当に動かす試し(selftest.sh が呼ぶ)。
# 2026-12-27 [2F〜7F] 予約表(world-queue 52041512768)の書き出しの段: 1回目の push が断られた後の `git rebase --abort 2>/dev/null;` が
#   「rebase 中でない」で 128 を返し、bash -e で段ごと終わって、残りの3回を試さずに書き出しが届かなかった。全部の workflow の行を取り出して、偽の git で回す
REPO=$1; T=$(mktemp -d); cd "$T" || exit 1
cat > git <<'G'
#!/bin/sh
case "$1" in
  push) n=$(cat cnt 2>/dev/null || echo 0); n=$((n+1)); echo $n > cnt; [ $n -ge 2 ];;
  rebase) exit 128;;
  *) exit 0;;
esac
G
chmod +x git
grep -rhoE 'ok=0; for i in 1 2 3 4; do .*done' "$REPO/.github/workflows" | sort -u | sed -e 's/sleep \$((i\*3))/:/' -e 's/${{ [^}]* }}/x/g' > loops.txt
[ -s loops.txt ] || { echo "繰り返しの行が見つからない"; exit 1; }
while IFS= read -r l; do
  rm -f cnt; PATH="$T:$PATH" bash -e -c "$l"' ; [ "$ok" = 1 ]' || { echo "1回目が断られると止まる: $l" | cut -c1-200; exit 1; }
done < loops.txt
