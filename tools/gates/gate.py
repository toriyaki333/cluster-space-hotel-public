#!/usr/bin/env python3
"""Claude Code の PreToolUse(Bash) の関門。標準入力に命令の JSON。止める時は理由を stderr に出して exit 2。
2026-12-22 指示 20261222061700189(再発防止は全部機械的な仕組みに)。置き換えた約束(promise-inventory.md の番号):
  No.7 強制push・履歴の書き換え・データ削除は先に確認 → ALLOW_DANGER=本人の言葉 が無ければ止める
  No.2 画面を直したら ui-review の結果と3幅の画像 → git push の前に docs/ui-review/*.md の必須の行を検査
  No.3 画面の要素は先に共有して「いいよ」まで push しない → 新しい画面ファイルは docs/screen-spec/<名前>.md の「承認:」の行が無ければ止める
抜け道 GATE_SKIP=理由 は ~/.claude/gate-skip.log に残る。"""
import sys, json, re, os, subprocess, glob

def deny(msg):
    sys.stderr.write(msg + "\n"); sys.exit(2)

def sh(args, cwd):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True).stdout.strip()

def main():
    raw = sys.stdin.read() or "{}"
    inp = json.loads(raw)
    # 2026-12-23 指示 20261223071400230「機械的な再発防止しろ」: 手で探す形(シーンの総なめ・撮った画の読み続け)を先に止める
    sg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "search_gate.py")
    if os.path.exists(sg):
        r = subprocess.run([sys.executable, sg], input=raw, capture_output=True, text=True)
        if r.returncode == 2: deny(r.stderr.strip())
    cmd = (inp.get("tool_input") or {}).get("command", "")
    cwd = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    # shell=命令の側(tools/gates/shell-gate.py。危険な命令だけ) / hook=git の pre-push(画面とデータの検査だけ)
    mode = os.environ.get("GATE_MODE", "")
    m = re.match(r"\s*GATE_SKIP=(\S+)", cmd)
    if m:
        log = os.path.expanduser("~/.claude/gate-skip.log"); os.makedirs(os.path.dirname(log), exist_ok=True)
        open(log, "a").write(m.group(1) + "\n"); return
    # 引用符の中・ヒアドキュメントの本文は命令として数えない
    s = re.split(r"<<-?\s*['\"]?\w+", cmd)[0]
    s = re.sub(r"'[^']*'|\"[^\"]*\"", "Q", s)
    # --- No.7 危険な命令 ---
    if mode != "hook":
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        sys.dont_write_bytecode = True
        import danger
        name = danger.find(cmd, allow_tmp=(mode == "shell"))
        if name:
            deny("危険な命令(%s)なので止めた。強制push・履歴の書き換え・データ削除は先に本人に確認する。確認が取れたらその命令の頭に ALLOW_DANGER=本人の言葉 を付ける(CLAUDE.md・No.7)" % name)
    if mode == "shell":
        return
    # --- No.2・No.3 画面の関門(git push の時だけ) ---
    if not re.search(r"\bgit\b[^;&|]*\bpush\b", s):
        return
    dc = os.path.join(cwd, "tools/gates/data-check.py")
    if os.path.exists(dc):  # No.12 データの形の検査(ほかのリポジトリ用、無ければ飛ばす)
        r = subprocess.run([sys.executable, dc, cwd], capture_output=True, text=True)
        if r.returncode != 0:
            deny(r.stderr.strip() or "データの形の検査で止めた")
    base = ""
    for b in ("origin/main", "origin/master"):
        if sh(["git", "rev-parse", "--verify", "-q", b], cwd):
            base = b; break
    if not base:
        return
    spec = os.path.join(cwd, "tools/gates/screen-files.txt")
    pats = [l.strip() for l in open(spec, encoding="utf-8") if l.strip() and not l.startswith("#")] if os.path.exists(spec) else []
    if not pats:
        return
    out = sh(["git", "diff", "--name-status", "%s...HEAD" % base], cwd)
    screens, added, reviews = [], [], []
    for line in out.splitlines():
        st, _, f = line.partition("\t")
        f = f.split("\t")[-1]
        if re.match(r"^docs/ui-review/.+\.md$", f) and st[0] in "AM":
            reviews.append(f)
        if any(re.search(p, f) for p in pats):
            screens.append(f)
            if st[0] == "A":
                added.append(f)
    if not screens:
        return
    need = [("ui-review の結果:", None), ("撮った幅:", ["390", "768", "1300"]),
            ("動かして撮った物:", None), ("初回状態で撮った物:", None)]
    ok = False; why = "docs/ui-review/<名前>.md が今回の変更に入っていない"
    for f in reviews:
        txt = open(os.path.join(cwd, f), encoding="utf-8").read()
        miss = []
        for key, nums in need:
            mm = re.search(re.escape(key) + r"[ \t]*(\S.*)", txt)
            if not mm or (nums and not all(n in mm.group(1) for n in nums)):
                miss.append(key + ("(390・768・1300 の3つ)" if nums else "(中身)"))
        if not miss:
            ok = True; break
        why = "%s に足りない行: %s" % (f, " / ".join(miss))
    if not ok:
        deny("画面ファイル(%s)を変えたのに ui-review の記録が足りないので push を止めた。%s。docs/ui-review/<名前>.md に「ui-review の結果:」「撮った幅: 390・768・1300」「動かして撮った物:」「初回状態で撮った物:」を書く(No.2)" % (", ".join(screens[:3]), why))
    for f in added:
        name = os.path.splitext(os.path.basename(f))[0]
        sp = os.path.join(cwd, "docs/screen-spec", name + ".md")
        txt = open(sp, encoding="utf-8").read() if os.path.exists(sp) else ""
        m = re.search(r"^承認:[ \t]*(\d{4}-\d{2}-\d{2})[ \t]+「([^」]{4,})」[ \t]*(cmsg_[A-Za-z0-9]{20,})", txt, re.M)
        why = ""
        if not m:
            why = "「承認: 2026-12-22 「本人の言葉(4字以上)」 cmsg_メッセージID」の形の行が無い"
        else:
            if m.group(2).strip() in ("いいよ", "OK", "ok", "承認", "承認済み"):
                why = "言葉が短すぎる。本人がその画面について書いた文をそのまま貼る"
            for other in glob.glob(os.path.join(cwd, "docs/screen-spec/*.md")):
                if os.path.abspath(other) != os.path.abspath(sp) and m.group(3) in open(other, encoding="utf-8").read():
                    why = "同じメッセージID(%s)が別の画面の承認にも使われている。画面ごとに別の発言を貼る" % os.path.basename(other)
        if why:
            deny("新しい画面 %s は、要素一覧 docs/screen-spec/%s.md と、本人の「いいよ」の行が足りないので push を止めた: %s。先に要素一覧を文字で共有し、本人本人の言葉とそのメッセージIDを貼る(No.3)" % (f, name, why))

main()
