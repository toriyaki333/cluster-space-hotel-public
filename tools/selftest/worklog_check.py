# いつ何をしたかの記録 docs/worklog.md(2026-12-13 ユーザー「いつ何したかのログはとっててね」)
# 決まり: Assets/ か tools/ を変えたコミット(または手元の変更)は、docs/worklog.md に1行以上足す。消す・書き換えるのは駄目(追記だけ)。
#   1行の形: 「- YYYY-MM-DD HH:MM(JST) [スレッド名] 何をした・結果・コミット」((JST) は書いても書かなくてもよい)
# 使い方: python3 -I tools/selftest/worklog_check.py <リポジトリ> [比べる元]
#   比べる元が無ければ: 手元に未コミットの変更があれば HEAD と、無ければ HEAD~1 と比べる(HEAD~1 が無い時は形だけ見る)
import re, sys, os, subprocess
root = sys.argv[1]; base = sys.argv[2] if len(sys.argv) > 2 else ''
def git(*a): return subprocess.run(['git', '-C', root] + list(a), capture_output=True, text=True)
LINE = re.compile(r'^- \d{4}-\d{2}-\d{2} \d{2}:\d{2}(\(JST\))? \[[^\]]+\] \S')
bad = []
p = os.path.join(root, 'docs/worklog.md')
if not os.path.exists(p): bad.append('docs/worklog.md が無い')
else:
    for i, l in enumerate(open(p, encoding='utf-8').read().splitlines(), 1):
        if l.startswith('- ') and not LINE.match(l): bad.append(f'docs/worklog.md {i}行: 形が違う(- YYYY-MM-DD HH:MM [スレッド名] 何をした)')
if not base:
    if git('status', '--porcelain', '--', 'Assets', 'tools', 'docs/worklog.md').stdout.strip(): base = 'HEAD'
    elif git('rev-parse', '-q', '--verify', 'HEAD~1').returncode == 0: base = 'HEAD~1'
how = '形だけ(比べる元のコミットが無い)'
if base:
    args = ['diff', '--name-only', base] + ([] if base == 'HEAD' else ['HEAD'])
    names = git(*args).stdout.split()
    code = [n for n in names if n.startswith('Assets/') or n.startswith('tools/')]
    d = git(*(['diff', '-U0', base] + ([] if base == 'HEAD' else ['HEAD']) + ['--', 'docs/worklog.md'])).stdout.splitlines()
    added = [l for l in d if l.startswith('+- ')]
    if base == 'HEAD' and git('ls-files', '--error-unmatch', 'docs/worklog.md').returncode != 0 and os.path.exists(p):
        added = ['+' + l for l in open(p, encoding='utf-8').read().splitlines() if l.startswith('- ')]   # まだ git に無い(初めて作った)
    removed = [l for l in d if l.startswith('-') and not l.startswith('---') and l.strip() != '-' and not re.match(r'^-(<<<<<<< |=======$|>>>>>>> )', l)]   # 取り込みの印を消すのは書き換えでない
    # 2026-12-15 [道具] 指示 20261215125900090: 公開しない物(額・使用率・呼び名)を [額]・[使用率]・ユーザー に置き換える書き換えだけは認める
    def tok(l): return re.sub(r'\[額\]|\[使用率\]|ユーザー', '', l)
    def old(l):
        l = re.sub('\u3093\u304a(さん)?|ユーザー', '', l); l = re.sub(r'(週|5\s*時間)\s*\d+(\.\d+)?\s*%', '', l)
        return re.sub(r'\$\s?[\d,]+(\.\d+)?', '', l)
    plus = {tok(l[1:]) for l in d if l.startswith('+') and not l.startswith('+++')}
    removed = [l for l in removed if old(l[1:]) not in plus]
    if removed: bad.append(f'docs/worklog.md の行を消した・書き換えた({len(removed)} 行)。追記だけにする')
    if code and not added: bad.append(f'Assets/ か tools/ を変えた({len(code)} 個、例 {code[0]})のに docs/worklog.md に行が増えていない')
    how = f'{base} と比べた・変えたコード {len(code)} 個・足した記録 {len(added)} 行'
# 2026-12-13 [2F〜7F] 取り込み(merge)の食い違いの印を残したまま commit した(4288caf)。印が残っていれば失敗する
if os.path.exists(p) and any(re.match(r'^(<<<<<<< |=======$|>>>>>>> )', l) for l in open(p, encoding='utf-8').read().splitlines()):
    bad.append('docs/worklog.md に取り込みの食い違いの印(<<<<<<< ・======= ・>>>>>>> )が残っている。両方の行を残して印だけ消す')
print('記録: ' + how)
for b in bad: print('  ' + b)
sys.exit(1 if bad else 0)
