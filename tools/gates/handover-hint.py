#!/usr/bin/env python3
"""UserPromptSubmit フック: 会話が15往復を超えた・要約が入った時に、新しいスレッドへの案内を返事の頭に出すよう Claude へ自動で伝える。
2026-12-22 指示 20261222061700189(No.6 長いスレッドは言われる前に新スレッドへ。12/11・12/12 に2回忘れた)。標準入力は Claude Code のフックの JSON。"""
import sys, json
LIMIT = 15
d = json.loads(sys.stdin.read() or "{}")
n, summ = 0, False
try:
    for line in open(d.get("transcript_path", ""), encoding="utf-8"):
        try: e = json.loads(line)
        except Exception: continue
        if e.get("isCompactSummary") or e.get("subtype") == "compact_boundary" or e.get("type") == "summary":
            summ = True
        if e.get("type") == "user":
            c = (e.get("message") or {}).get("content")
            if isinstance(c, str) or (isinstance(c, list) and any(isinstance(x, dict) and x.get("type") == "text" for x in c)):
                n += 1
except OSError:
    pass
if n >= LIMIT or summ:
    msg = "【自動】この会話は%s。返事の最初に「新しいスレッドに移りましょう」と伝え、引き継ぎ文(目的・決まったこと・残り・場所)を書いてコーディネーターへ渡すこと(thread-handover の決まり)。" % ("要約が入った" if summ else "%d往復を超えた" % n)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": msg}}, ensure_ascii=False))
