#!/usr/bin/env python3
"""箱から外へ出る唯一の道: 決まった1つの宛先(Gemini API の OpenAI 互換の口、Google 公式)の、決まったモデルの文の生成だけを送る。
(OmniRoute 3.8.55 の gemini 型は接続ごとの baseUrl を文の生成で使わず、直に googleapis へ出ようとした。箱の見張りで分かった。
 OpenAI 型は baseUrl を使うので、OpenAI 互換の口へこの中継から送る)
TLS の確かめは切らない。送った文・返事の中身は記録しない(道・状態・秒だけ)。
使い方: relay.py <聞く IP> <ポート> <宛先ホスト> <モデル,…> <記録ファイル>"""
import json, re, ssl, sys, time, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
ip, port, host, models, log = sys.argv[1], int(sys.argv[2]), sys.argv[3], set(sys.argv[4].split(",")), sys.argv[5]
# OmniRoute が送ってくる道 → Google の道(これ以外は送らない)
MAP_POST = {"/v1/chat/completions": "/v1beta/openai/chat/completions"}
KEEP = {"model", "messages", "temperature", "top_p", "max_tokens", "max_completion_tokens", "stream", "stream_options", "stop", "n", "response_format", "reasoning_effort", "tools", "tool_choice", "seed"}
MAP_GET = {"/v1/models": "/v1beta/openai/models"}
CTX = ssl.create_default_context()  # 証明書と名前の確かめあり
def rec(**k):
    with open(log, "a") as f: f.write(json.dumps({"t": time.time(), **k}) + "\n")
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def deny(self, code, why):
        rec(kind="relay", allowed=False, path=self.path[:120], why=why); self.send_response(code); self.end_headers(); self.wfile.write(why.encode())
    def do_GET(self):  # 送ってよい GET は、キーの確かめに使うモデルの一覧だけ
        if self.path not in MAP_GET: return self.deny(403, "決まった道でない")
        self.forward("GET", None, "list", MAP_GET[self.path])
    def do_POST(self):
        if self.path not in MAP_POST: return self.deny(403, "決まった道でない")
        n = int(self.headers.get("content-length") or 0)
        if n > 200_000: return self.deny(413, "大きすぎる")
        body = self.rfile.read(n)
        try: j = json.loads(body); model = str(j.get("model", "")).split("/")[-1]
        except Exception: return self.deny(400, "JSON でない")
        if model not in models: return self.deny(403, "決まったモデルでない")
        # Google の OpenAI 互換の口が知っている項目だけ残す(OmniRoute が足す prompt_cache_key などは Google が 400 で断るため)
        j = {k: v for k, v in j.items() if k in KEEP}; j["model"] = model; body = json.dumps(j).encode()
        self.forward("POST", body, model, MAP_POST[self.path])
    def forward(self, method, body, model, path):
        hd = {"content-type": "application/json"}
        if (self.headers.get("authorization") or "").startswith("Bearer "): hd["authorization"] = self.headers["authorization"]
        t0 = time.time(); req = urllib.request.Request(f"https://{host}{path}", data=body, headers=hd, method=method)
        try:
            with urllib.request.urlopen(req, context=CTX, timeout=70) as r: code, data, ct = r.status, r.read(), r.headers.get("content-type", "application/json")
        except urllib.error.HTTPError as e: code, data, ct = e.code, e.read(), e.headers.get("content-type", "application/json")
        except Exception as e:
            rec(kind="relay", allowed=True, host=host, model=model, status=0, sec=round(time.time() - t0, 2), err=type(e).__name__)
            self.send_response(502); self.end_headers(); return
        rec(kind="relay", allowed=True, host=host, model=model, method=method, status=code, sec=round(time.time() - t0, 2))
        self.send_response(code); self.send_header("content-type", ct); self.send_header("content-length", str(len(data))); self.end_headers(); self.wfile.write(data)
ThreadingHTTPServer((ip, port), H).serve_forever()
