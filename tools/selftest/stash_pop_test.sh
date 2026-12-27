# stash を作ってすぐ pop で戻しても、push の前の確かめ(stash_check.sh)が止まるか(selftest.sh が呼ぶ)。2026-12-27 [2F〜7F] の5回目は数が変わらず見つからなかった
REPO=$1; T=$(mktemp -d); G="/usr/bin/git -c user.name=s -c user.email=s@example.invalid"
$G init -q "$T/r" && cd "$T/r" && $G commit -q --allow-empty -m a && echo x > f && $G add f && $G commit -qm b || exit 1
sh "$REPO/tools/selftest/stash_check.sh" . record && sh "$REPO/tools/selftest/stash_check.sh" . check >/dev/null || exit 1
echo y > f && $G stash -q && $G stash pop -q && ! sh "$REPO/tools/selftest/stash_check.sh" . check >/dev/null
