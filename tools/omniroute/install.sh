#!/bin/sh
# OmniRoute を入れる: 決まった版の tarball を取り、npm の印(sha512)と repository を確かめてから、
# install の後処理(postinstall)を走らせずに入れる。違えば止まる(指示 20261222062500190)
# 使い方: sh tools/omniroute/install.sh <入れる場所>
set -eu
HERE=$(cd "$(dirname "$0")" && pwd); . "$HERE/config.env"
DEST=${1:?入れる場所}
mkdir -p "$DEST"; DL=$(mktemp -d)
( cd "$DL" && npm pack "omniroute@$OMNI_VERSION" --silent > /dev/null )
TGZ="$DL/omniroute-$OMNI_VERSION.tgz"
GOT="sha512-$(openssl dgst -sha512 -binary "$TGZ" | base64 -w0)"
if [ "$GOT" != "$OMNI_INTEGRITY" ]; then echo "止める: tarball の印が違う ($GOT)"; exit 1; fi
REPO=$(tar xzf "$TGZ" -O package/package.json | python3 -I -c 'import json,sys;r=json.load(sys.stdin).get("repository");print(r.get("url") if isinstance(r,dict) else r)')
case "$REPO" in "$OMNI_REPOSITORY"|"git+$OMNI_REPOSITORY.git") ;; *) echo "止める: repository が違う ($REPO)"; exit 1;; esac
if [ -x "$DEST/node_modules/.bin/omniroute" ] && [ "$(cat "$DEST/.omni-integrity" 2>/dev/null)" = "$OMNI_INTEGRITY" ]; then echo "入れ済み(印が同じ): $DEST"; exit 0; fi
[ -f "$DEST/package.json" ] || echo '{"private":true}' > "$DEST/package.json"
( cd "$DEST" && npm install "$TGZ" --ignore-scripts --no-audit --no-fund --loglevel=error )
echo "$OMNI_INTEGRITY" > "$DEST/.omni-integrity"
echo "入れた: omniroute $OMNI_VERSION ($REPO) → $DEST"
