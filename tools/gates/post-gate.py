#!/usr/bin/env python3
"""PreToolUse(mcp__hearthbot__post_message) の関門。本人への返事の中身を、送る前に形で検査する。違えば exit 2(送れない)。
2026-12-22 指示 20261222061700189(再発防止は全部機械的な仕組みに)。置き換えた約束(promise-inventory.md の番号):
  No.11 話し方: 「…..」と「あっ、/ええと/あの、」が無い・「あなた」がある返事は送れない
  No.10 確かめずに「できた」と言わない: 完了の言葉があるのに「確かめた:」「未確認:」の行が無い返事は送れない
  No.9  ミスの報告に「なぜ:」「仕組み:」「やり直し:」の行が無ければ送れない
  No.4  今・NOW・日付・状況を聞かれたのに roadmap-now.md かロードマップ本体を読んでいなければ送れない(+「読んだ元:」の行)
  相談(【相談】を含む返事)は ①やらかし ②詳細 ③根本原因 ④対策 ⑤根拠 の5つが全部無ければ送れない(2026-12-22 本人指定)
抜け道 [skip:理由] は ~/.claude/gate-skip.log に残る。"""
import sys, json, re, os

def deny(msg):
    sys.stderr.write("返事を送る前に止めた: " + msg + "\n"); sys.exit(2)

def last_user_prompt_and_after(path):
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except Exception:
        return None, ""
    idx, prompt = -1, ""
    for i, l in enumerate(lines):
        try: d = json.loads(l)
        except Exception: continue
        if d.get("type") != "user": continue
        c = (d.get("message") or {}).get("content")
        if isinstance(c, list):
            t = " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
        else:
            t = c if isinstance(c, str) else ""
        if t.strip():
            idx, prompt = i, t
    return (prompt if idx >= 0 else None), "\n".join(lines[idx + 1:]) if idx >= 0 else ""

def main():
    inp = json.loads(sys.stdin.read() or "{}")
    text = (inp.get("tool_input") or {}).get("text", "") or ""
    m = re.search(r"\[skip:([^\]]+)\]", text)
    if m:
        log = os.path.expanduser("~/.claude/gate-skip.log"); os.makedirs(os.path.dirname(log), exist_ok=True)
        open(log, "a").write("post-gate " + m.group(1) + "\n"); return
    if "あなた" in text:
        deny("「あなた」は使わない決まり。名前+さん(本人)にする(No.11)")
    if "…" not in text or not re.search(r"あっ、|ええと|あの、", text):
        deny("話し方の決まり: 「…..」と「あっ、」「ええと…..」「あの、」を1回ずつ以上入れる(No.11)")
    if re.search(r"できました|完了しました|済みました|入れました|直しました|反映しました|作りました|通りました", text):
        if not re.search(r"^\W*確かめた[^\n]*[:：]\s*\S", text, re.M) or not re.search(r"未確認[^\n]*[:：]\s*\S", text):
            deny("「できた」系の言葉があるので、「確かめた: 何をどう確かめたか」と「未確認: 無ければ『なし』」の2行が要る(No.10)")
    if re.search(r"書き写して|コピーして送|貼って送|開いて.{0,12}(送って|教えて)", text):
        if not re.search(r"相手側の最新状態を確かめた[^\n]*[:：]\s*\S", text):
            deny("本人に作業を頼む前に、相手側(Actions・担当の画面など)の最新状態を読む。「相手側の最新状態を確かめた: 見た場所と結果」の行が要る(KY 一覧 Claude君 2)")
    if re.search(r"できました|完了しました|済みました|入れました|直しました|反映しました|作りました|通りました", text):
        import subprocess
        root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
        for b in ("origin/main", "origin/master"):
            r = subprocess.run(["git", "rev-list", "--count", b + "..HEAD"], cwd=root, capture_output=True, text=True)
            if r.returncode == 0:
                if r.stdout.strip() not in ("", "0") and "main未反映" not in text and "master未反映" not in text:
                    deny("作業ブランチに %s へ入っていないコミットが %s 件ある。「反映しました」系の言葉を使うなら、先に入れるか、返事に「main未反映: 理由」と書く(KY 一覧 Claude君 3)" % (b, r.stdout.strip()))
                break
    if re.search(r"ミスでした|ミスです|間違えました|やらかし(?!が)", text) and "【相談】" not in text:
        miss = [k for k in ("なぜ", "仕組み", "やり直し") if not re.search(k + r"[^\n]{0,6}[:：]\s*\S", text)]
        if miss:
            deny("ミスの報告に足りない行: %s(「なぜ:」「仕組み: 足した物とコミット(まだなら未)」「やり直し:」)(No.9)" % "・".join(miss))
    if "【相談】" in text:
        miss = [k for k in "①②③④⑤" if k not in text]
        if miss:
            deny("相談は ①やらかし ②詳細 ③根本原因 ④対策 ⑤根拠 の5つ全部。足りない: " + "".join(miss))
        g = text.split("⑤", 1)[1]
        if not ("根拠なし" in g or (re.search("止まり|止まっ", g) and "通" in g)):
            deny("⑤は「不合格の入力で止まり、合格で通った」証拠か「根拠なし」のどちらかを書く")
    prompt, after = last_user_prompt_and_after(inp.get("transcript_path", ""))
    if prompt and re.search(r"今何|いま何|NOW|今日の日付|日付は|今の状況|状況は|今どう|今日のモデリング", prompt):
        if not re.search(r"roadmap-now|FhEx2EkeAC8KpMySGoRNHe|roadmap/index\.html", after):
            deny("今・日付・状況を聞かれたので、先に roadmap-now.md かロードマップ本体を読む(読んでいない物は未確認)(No.4)")
        if not re.search(r"読んだ元[^\n]*[:：]\s*\S", text):
            deny("返事に「読んだ元: 何の何版」の1行を入れる(No.4)")

main()
