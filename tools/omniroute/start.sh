#!/bin/sh
# OmniRoute の安全な起動(これ以外で起動しない。素の omniroute serve は check.py が止める)。指示 20261222062500190
#   1) 外に出られない箱(ネットワーク名前空間)を作る。箱から届くのは名前の受け口(全部「無い」と答えて記録)だけ
#   2) 中継を開ける前に箱の中で一度起こし、出ようとした先(名前・IP)を全部数える
#   3) 許した先・known-hosts.txt に無い先が1つでもあれば、本番を起こさずに止まる(終わりのコード 3)
#   4) 中継(Gemini API の決まった道だけ、TLS の確かめあり)を開け、箱の中で本番を起こし、Gemini を1つだけつなぐ
#   5) 全部のつなぎ先の proxy_enabled=0・つなぎ先が gemini だけ・aihorde が無い、を DB で確かめる
# 使い方(root で): sh start.sh up <入れた場所> <作業の場所>   /   sh start.sh down <作業の場所>
# GEMINI_API_KEY が無い時は 3) までやって「キー待ち」で終わる(終わりのコード 4)
set -eu
HERE=$(cd "$(dirname "$0")" && pwd); . "$HERE/config.env"
CMD=${1:?up か down}; 
if [ "$CMD" = down ]; then
  W=${2:?作業の場所}
  for p in "$W"/*.pid; do [ -f "$p" ] && kill "$(cat "$p")" 2>/dev/null || true; done
  ip netns pids "$NS" 2>/dev/null | xargs -r kill 2>/dev/null || true; pkill -f "DATA_DIR=$W/data" 2>/dev/null || true; sleep 1
  ip netns del "$NS" 2>/dev/null || true; ip link del omni-h 2>/dev/null || true
  iptables -D INPUT -i omni-h -j OMNI 2>/dev/null || true; iptables -D FORWARD -i omni-h -j DROP 2>/dev/null || true
  iptables -F OMNI 2>/dev/null || true; iptables -X OMNI 2>/dev/null || true
  python3 -I "$HERE/hosts_report.py" "$W" final > "$W/hosts-final.md" || true; exit 0
fi
OM=${2:?入れた場所}; W=${3:?作業の場所}; mkdir -p "$W"; chmod 755 "$W"
RUN_AS=${RUN_AS:-${SUDO_USER:-root}}; NODE=$(command -v node)
[ "$(id -u)" = 0 ] || { echo "止める: root で動かす(箱を作るため)"; exit 1; }
[ -x "$OM/node_modules/.bin/omniroute" ] || { echo "止める: $OM に omniroute が無い(install.sh)"; exit 1; }
# 1) 箱
ip netns add "$NS"; ip link add omni-h type veth peer name omni-n; ip link set omni-n netns "$NS"
ip addr add "$HOST_IP/30" dev omni-h; ip link set omni-h up
ip netns exec "$NS" ip addr add "$NS_IP/30" dev omni-n; ip netns exec "$NS" ip link set omni-n up; ip netns exec "$NS" ip link set lo up
ip netns exec "$NS" ip route add default via "$HOST_IP"   # 外向きの包みを全部外側の口に来させて記録する(転送はしない)
ip netns exec "$NS" sysctl -qw net.ipv6.conf.all.disable_ipv6=1 || true
mkdir -p "/etc/netns/$NS"; echo "nameserver $HOST_IP" > "/etc/netns/$NS/resolv.conf"; printf '127.0.0.1 localhost\n::1 localhost\n' > "/etc/netns/$NS/hosts"
iptables -N OMNI; iptables -A OMNI -p udp --dport 53 -j ACCEPT; iptables -A OMNI -j DROP
iptables -I INPUT -i omni-h -j OMNI; iptables -I FORWARD -i omni-h -j DROP   # 箱から先へは転送しない
python3 -I "$HERE/dnslog.py" "$HOST_IP" "$W/dns.log" > "$W/dnslog.out" 2>&1 & echo $! > "$W/dnslog.pid"
python3 -I "$HERE/sniff.py" omni-h "$NS_IP" "$W/ip.log" > "$W/sniff.out" 2>&1 & echo $! > "$W/sniff.pid"
: > "$W/dns.log"; : > "$W/ip.log"; : > "$W/netguard.log"; : > "$W/relay.log"; chmod 666 "$W"/*.log
D="$W/data"; mkdir -p "$D/home" "$D/data"; chown -R "$RUN_AS" "$D"
box() { # 箱の中で、決まった環境の値だけを持って動かす
  ip netns exec "$NS" runuser -u "$RUN_AS" -- env -i PATH="$(dirname "$NODE"):/usr/bin:/bin" HOME="$D/home" DATA_DIR="$D/data" \
    NODE_OPTIONS="--import $HERE/net-guard.mjs" NETGUARD_LOG="$W/netguard.log" NETGUARD_ALLOW="$HOST_IP" \
    OMNIROUTE_PROXY_ECHO_URL="http://127.0.0.1:9/" OMNIROUTE_DISABLE_BACKGROUND_SERVICES=true NO_UPDATE_NOTIFIER=1 OMNIROUTE_NO_UPDATE_NOTIFIER=1 \
    AIHORDE_CATALOG_BACKGROUND_REFRESH_ENABLED=false OMNIROUTE_HEADLESS=1 OMNIROUTE_SERVER_HOST=127.0.0.1 PORT="$OMNI_PORT" "$@"
}
wait_up() { i=0; while [ $i -lt 90 ]; do box "$NODE" -e "require('http').get('http://127.0.0.1:$OMNI_PORT/v1/models',r=>process.exit(0)).on('error',()=>process.exit(1))" 2>/dev/null && return 0; i=$((i+1)); sleep 1; done; return 1; }
# 2) 中継を開ける前の起動で、出ようとした先を数える
box "$NODE" "$OM/node_modules/omniroute/bin/omniroute.mjs" serve --headless --no-open --port "$OMNI_PORT" > "$W/probe.log" 2>&1 & echo $! > "$W/probe.pid"
T0=$(date +%s); wait_up || { tail -20 "$W/probe.log"; echo "止める: 箱の中で起きない"; exit 1; }; echo "probe_start_sec=$(( $(date +%s) - T0 ))" > "$W/times.env"
sleep "${PROBE_IDLE_SEC:-20}"; kill "$(cat "$W/probe.pid")" 2>/dev/null || true; ip netns pids "$NS" | xargs -r kill 2>/dev/null || true; sleep 2; rm -f "$W/probe.pid"
# 3) 知らない先があれば止める
if ! python3 -I "$HERE/hosts_report.py" "$W" probe > "$W/hosts-probe.md"; then cat "$W/hosts-probe.md"; echo "止める: 知らない送信先がある。本番は起こさない"; exit 3; fi
cat "$W/hosts-probe.md"
[ -n "${GEMINI_API_KEY:-}" ] || { echo "キー待ち: GEMINI_API_KEY が無いので、本番は起こさない"; exit 4; }
# 4) 中継を開けて本番
iptables -I OMNI 1 -p tcp -d "$HOST_IP" --dport "$RELAY_PORT" -j ACCEPT
runuser -u "$RUN_AS" -- python3 -I "$HERE/relay.py" "$HOST_IP" "$RELAY_PORT" "$UPSTREAM_HOST" "$UPSTREAM_MODELS" "$W/relay.log" > "$W/relay.out" 2>&1 & echo $! > "$W/relay.pid"
box "$NODE" "$OM/node_modules/omniroute/bin/omniroute.mjs" serve --headless --no-open --port "$OMNI_PORT" > "$W/serve.log" 2>&1 & echo $! > "$W/serve.pid"
T0=$(date +%s); wait_up || { tail -20 "$W/serve.log"; echo "止める: 本番が起きない"; exit 1; }; echo "serve_start_sec=$(( $(date +%s) - T0 ))" >> "$W/times.env"
printf '%s' "$GEMINI_API_KEY" | box python3 -I "$HERE/register.py" "$OMNI_PORT" "$OMNI_PROVIDER" "$OMNI_MODEL" "http://$HOST_IP:$RELAY_PORT/v1" "$D/data/storage.sqlite"
echo "起きた: 箱の中 127.0.0.1:$OMNI_PORT、中継 $HOST_IP:$RELAY_PORT → $UPSTREAM_HOST"
