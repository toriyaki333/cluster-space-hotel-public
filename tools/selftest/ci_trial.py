# 試しは GameCI(GitHub の Unity)だけで回す。Muse は使わない(2026-12-13 ユーザー「もうミューズつかいたくない」)
# 決まり: 今の版のメモは tools/ci/diag.env の「# 版: vNN」。Muse の手順(docs/muse-debug.md の今の版・docs/muse-batch-vNN.md)は v28 より新しい版を作らない。
#   docs/muse-debug.md の頭に「Muse は使わない」がある。
# 使い方: python3 -I tools/selftest/ci_trial.py <リポジトリ>   守れていなければ 1 で終わる
import sys, os, glob, re
root = sys.argv[1]; bad = []; LAST_MUSE = 28
p = os.path.join(root, 'tools/ci/diag.env')
s = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
m = re.search(r'#\s*版:\s*v(\d+)', s)
if not m: bad.append('tools/ci/diag.env に「# 版: vNN」の行が無い')
ci = int(m.group(1)) if m else 0
p = os.path.join(root, 'docs/muse-debug.md')
if os.path.exists(p):
    t = open(p, encoding='utf-8').read()
    if 'Muse は使わない' not in t[:600]: bad.append('docs/muse-debug.md の頭に「Muse は使わない」が無い')
    mm = re.search(r'版:\s*v(\d+)', t.split('# 以前の説明')[0])
    if mm and int(mm.group(1)) > LAST_MUSE: bad.append(f'docs/muse-debug.md に Muse 向けの新しい版 v{mm.group(1)} がある(試しは tools/ci/diag.env で)')
for q in glob.glob(os.path.join(root, 'docs/muse-batch-v*.md')):
    mb = re.search(r'muse-batch-v(\d+)', q)
    if mb and int(mb.group(1)) > LAST_MUSE: bad.append(f'{os.path.relpath(q, root)}: Muse 向けの新しい版(試しは tools/ci/diag.env で)')
print(f'GameCI の版 v{ci}・Muse 向けの新しい版 {len(bad)} 個の問題')
for b in bad: print('  ' + b)
sys.exit(1 if bad else 0)
