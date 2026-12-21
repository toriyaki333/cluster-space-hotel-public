#!/bin/sh
# RTK(コマンドの出力を短くして読む量を減らす道具)を、公式の配布元 https://github.com/rtk-ai/rtk のリリースの決まった版から入れる
# (2026-12-20 [予約表] 指示 20261220091000104、ユーザー「公式の配布元を確かめて、接続先を先に出してから入れて」「公式リリースのバイナリを直接取得」)。
# 接続先: github.com と release-assets.githubusercontent.com(リリースのファイル)だけ。checksums.txt の sha256 が合わなければ入れずに止まる。
# 入れた後の RTK は送る機能(telemetry)が初期で切れている(README)。ここでも RTK_TELEMETRY_DISABLED=1 で切る。llm-proxy は使わない。
# 使い方: sh tools/rtk/install.sh && export PATH="$HOME/.local/bin:$PATH" RTK_TELEMETRY_DISABLED=1
set -e
# git の見張り(stash を分けて使わない)も入れる。RTK が入っていても毎回入れ直す(2026-12-21 指示 20261221141300177 の作業中のミス)
mkdir -p "$HOME/.local/bin" && install -m755 "$(dirname "$0")/git-guard.sh" "$HOME/.local/bin/git"
V=v1.4.0; F=rtk-x86_64-unknown-linux-musl.tar.gz; B=https://github.com/rtk-ai/rtk/releases/download/$V
command -v rtk > /dev/null && rtk --version | grep -q "${V#v}" && { echo "入っている: $(rtk --version)"; exit 0; }
D=$(mktemp -d); cd "$D"
curl -sSfL -O "$B/$F" && curl -sSfL -O "$B/checksums.txt"
grep " $F\$" checksums.txt | sha256sum -c - || { echo "sha256 が合わない: 入れない"; exit 1; }
tar xzf "$F" && mkdir -p "$HOME/.local/bin" && install -m755 rtk "$HOME/.local/bin/rtk"
cd /; rm -rf "$D"; "$HOME/.local/bin/rtk" --version
