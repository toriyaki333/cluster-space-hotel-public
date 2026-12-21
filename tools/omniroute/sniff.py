#!/usr/bin/env python3
"""箱の出口の見張り: 箱(ns 側の IP)から出る IPv4 の送り先(IP・ポート)を全部記録する。
名前を引かずに IP へ直に出ようとした物もここで分かる。使い方: sniff.py <箱の外側の口> <箱の IP> <記録ファイル>"""
import json, socket, struct, sys, time
dev, src, log = sys.argv[1], sys.argv[2], sys.argv[3]
s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.ntohs(0x0800)); s.bind((dev, 0))
seen = set()
while True:
    p = s.recv(65535)
    if len(p) < 34 or p[12:14] != b"\x08\x00": continue
    ihl = (p[14] & 15) * 4; proto = p[23]; sip = socket.inet_ntoa(p[26:30]); dip = socket.inet_ntoa(p[30:34])
    if sip != src: continue
    port = struct.unpack("!H", p[14 + ihl + 2:14 + ihl + 4])[0] if proto in (6, 17) else None
    syn = proto == 6 and bool(p[14 + ihl + 13] & 2) and not (p[14 + ihl + 13] & 16)
    if proto == 6 and not syn: continue
    k = (proto, dip, port)
    if k in seen: continue
    seen.add(k)
    with open(log, "a") as f: f.write(json.dumps({"t": time.time(), "kind": "ip", "proto": {6: "tcp", 17: "udp", 1: "icmp"}.get(proto, proto), "host": dip, "port": port}) + "\n")
