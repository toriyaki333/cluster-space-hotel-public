#!/usr/bin/env python3
"""箱の名前の受け口: 箱の中の名前の問い合わせ(ホスト名)を全部記録し、どれにも答えない(NXDOMAIN)。
node でも組み込みの TLS 道具でも、名前を引けば必ずここに来る。使い方: dnslog.py <聞く IP> <記録ファイル>"""
import json, socket, sys, time
ip, log = sys.argv[1], sys.argv[2]
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind((ip, 53))
def qname(b):
    i, parts = 12, []
    while i < len(b) and b[i]:
        n = b[i]; parts.append(b[i + 1:i + 1 + n].decode("ascii", "replace")); i += 1 + n
    return ".".join(parts).lower(), i + 5
while True:
    b, a = s.recvfrom(2048)
    if len(b) < 13: continue
    name, end = qname(b)
    with open(log, "a") as f: f.write(json.dumps({"t": time.time(), "kind": "dns", "host": name}) + "\n")
    # 答え: 同じ ID・問いをそのまま返し、RCODE=3(その名前は無い)
    s.sendto(b[:2] + bytes([0x81, 0x83]) + b[4:6] + b"\x00\x00\x00\x00\x00\x00" + b[12:end], a)
