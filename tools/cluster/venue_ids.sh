#!/bin/sh
# 新しいワールドの cluster の ID(VENUE・GROUP)を、公開用のリポジトリに鍵をかけて置く・開く(2026-12-27 指示 20261227161100260 の ④)。
#   ID は公開しない(指示 20261215125900090)。鍵は Secrets の CLUSTER_ACCESS_TOKEN から作る(人が Secrets を足さずに済む)。
#   鍵をかけた物 tools/cluster/venues/<WORLD_ID>.enc は、cluster-upload の登録の段がこの手順で作ったワールドの印でもある(既存のワールドには上げない)。
# 使い方: TK=<トークン> sh venue_ids.sh seal <VENUE> <GROUP>   → 鍵をかけた1行(base64)を出す
#         TK=<トークン> BLOB=<その1行> sh venue_ids.sh open      → VENUE=… と GROUP=… の2行を出す(開けなければ 1)
[ -n "$TK" ] || { echo "鍵(TK)が無い" >&2; exit 1; }
K=$(printf 'cluster-venue-ids:%s' "$TK" | sha256sum | cut -c1-64); export K
case "$1" in
  seal) [ -n "$2" ] && [ -n "$3" ] || exit 1; printf 'VENUE=%s\nGROUP=%s\n' "$2" "$3" | openssl enc -aes-256-cbc -pbkdf2 -iter 100000 -salt -pass env:K -a -A ;;
  open) [ -n "$BLOB" ] || exit 1; printf '%s\n' "$BLOB" | openssl enc -d -aes-256-cbc -pbkdf2 -iter 100000 -pass env:K -a -A 2>/dev/null | grep -E '^(VENUE|GROUP)=[^ ]+$' || { echo "鍵をかけた ID を開けない(トークンが変わった?)。新しく登録し直さず止める(同じワールドが2つになる)" >&2; exit 1; } ;;
  *) exit 1 ;;
esac
