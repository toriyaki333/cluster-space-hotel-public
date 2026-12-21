#!/usr/bin/env python3
"""送る前の中身の見張り: 個人情報・認証情報らしい物があれば送らない(中身はどこにも出さず、種類と件の番号だけ言う)。
ask.py が毎回呼ぶ。追加の言葉の一覧(ファイル)を渡せば、その言葉も止める(私的な名前などはリポジトリに書かず、外の一覧に置く)。"""
import re, sys
PATTERNS = {
    "メールアドレス": r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}",
    "電話番号": r"(?<!\d)(0\d{1,4}[-\s]?\d{1,4}[-\s]?\d{3,4}|\+\d{1,3}[\s\-]?\d{2,4}[\s\-]?\d{3,4}[\s\-]?\d{3,4})(?!\d)",
    "カード番号らしい数字": r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)",
    "鍵・トークン": r"(AIza[0-9A-Za-z_\-]{30,}|sk-[A-Za-z0-9_\-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|xox[abpr]-[A-Za-z0-9\-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|eyJ[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{10,}\.)",
    "パスワードの行": r"(?i)(password|passwd|パスワード|暗証)\s*[:=：]",
    "郵便番号と住所": r"〒?\d{3}-\d{4}",
    "私的な置き場所": r"(?i)(muse-data|行動記録|daily-record|/mnt/project-files|credit-log)",
}
def check(text, extra=()):
    hits = [k for k, p in PATTERNS.items() if re.search(p, text)]
    hits += ["外の一覧の言葉"] if any(w and w in text for w in extra) else []
    return hits
if __name__ == "__main__":
    extra = [l.strip() for l in open(sys.argv[1], encoding="utf-8") if l.strip() and not l.startswith("#")] if len(sys.argv) > 1 else []
    h = check(sys.stdin.read(), extra)
    print("止める: " + "・".join(h) if h else "通す"); sys.exit(1 if h else 0)
