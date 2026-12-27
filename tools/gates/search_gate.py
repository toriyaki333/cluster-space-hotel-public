#!/usr/bin/env python3
"""手で探す形を止める関門(2026-12-23 指示 20261223071400230 本人「機械的な再発防止しろ」「今すぐ入れろ」)。
全階の点検は総点検バッチ(公開用リポジトリの .github/workflows/inspect.yml、一覧 docs/debug/inspect/<最新>/inspect.md)の一覧だけで行う。
止める物:
  1) Bash: シーン・プレハブ(.unity・.prefab)を grep・find・cat・sed・python などで総なめする命令
  2) Read: 同じ会話で、撮った画(jpg・png・exr)を 60 分に 3 枚目から(本人が送った写真 uploads/ は数えない)
止めた時は理由を stderr に出して exit 2、記録を MANUAL_SEARCH_LOG(既定 /mnt/project-files/space-hotel/manual-search.tsv)に1行足す
(公開用の push.sh がこの記録を docs/debug/pipeline/manual-search.tsv に写し、waste.py が「バッチがあるのに手で探した」に数える)。
使い方: PreToolUse の標準入力の JSON(tool_name・tool_input・session_id)。--cmd "<命令>" でも試せる"""
import sys, json, re, os, time

MSG = ("手で探す形なので止めた({why})。全階の点検は総点検バッチの一覧だけで行う: 公開用リポジトリで "
       "tools/inspect/run.env を書き換えて push(または Actions の inspect を回す)→ docs/debug/inspect/<最新>/inspect.md を読む。"
       "直す時は commit に「総点検: docs/debug/inspect/…/inspect.md#L行」か「本人の写真」を書く(push.sh が見る)")
IMG = re.compile(r"\.(jpe?g|png|exr|hdr|tga|bmp)$", re.I)
SCENE = re.compile(r"\.(unity|prefab)\b", re.I)
READERS = r"(grep|rg|ag|ack|find|cat|head|tail|less|more|sed|awk|python3?|node|strings|xxd|wc|ls)"
LIMIT, WINDOW = 3, 3600

def log(kind, why, sid, what):
    p = os.environ.get("MANUAL_SEARCH_LOG") or "/mnt/project-files/space-hotel/manual-search.tsv"
    if not os.path.isdir(os.path.dirname(p)): p = os.path.expanduser("~/.claude/manual-search.tsv")
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            f.write("\t".join([time.strftime("%Y-%m-%dT%H:%M:%S%z"), kind, why, sid[:16], what.replace("\t", " ").replace("\n", " ")[:120]]) + "\n")
    except OSError:
        pass

def deny(kind, why, sid, what):
    log(kind, why, sid, what); sys.stderr.write(MSG.format(why=why) + "\n"); sys.exit(2)

def check_bash(cmd, sid):
    for part in re.split(r"[;&|]+|\n", cmd):
        p = part.strip()
        if not p: continue
        if re.search(r"(^|\s|/)" + READERS + r"(\s|$)", p) and SCENE.search(p):
            deny("scene", "シーン・プレハブを命令で総なめ", sid, p)

def check_read(path, sid):
    if not IMG.search(path or ""): return
    if re.search(r"/uploads/", path): return   # 本人が送った写真は数えない
    st = os.environ.get("SEARCH_GATE_STATE") or os.path.expanduser("~/.claude/search-gate-images.json")
    try: s = json.load(open(st))
    except (OSError, ValueError): s = {}
    now = time.time(); seen = [t for t in s.get(sid, []) if now - t < WINDOW]
    if len(seen) >= LIMIT - 1:
        deny("image", "同じ会話で撮った画を %d 枚目" % (len(seen) + 1), sid, path)
    s[sid] = seen + [now]
    try:
        os.makedirs(os.path.dirname(st), exist_ok=True); json.dump(s, open(st, "w"))
    except OSError:
        pass

def main():
    if "--cmd" in sys.argv:
        check_bash(sys.argv[sys.argv.index("--cmd") + 1], os.environ.get("SEARCH_GATE_SID", "shell")); return
    try: inp = json.loads(sys.stdin.read() or "{}")
    except ValueError: return
    sid = str(inp.get("session_id") or "?"); ti = inp.get("tool_input") or {}
    tool = inp.get("tool_name", "")
    if tool == "Bash": check_bash(ti.get("command", ""), sid)
    elif tool == "Read": check_read(ti.get("file_path", ""), sid)

if __name__ == "__main__":
    main()
