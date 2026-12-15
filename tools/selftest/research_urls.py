# 見た目の試し(新しい版)を Muse に渡す前に、cluster の公式資料とネットで同じ機能の作り方を調べたかを確かめる(2026-12-13。v19〜v23 で床の反射を自己流で試し、公式資料を見ていなかった)
# 決まり: docs/muse-debug.md の今の版・docs/muse-batch-vNN.md に「調べた所:」の行を置き、cluster の公式(cluster.mu)の URL 1つ以上と、ほかの URL 1つ以上を書く
# v24 から(v23 までは決まりの前に出した物なので見ない)。使い方: python3 -I tools/selftest/research_urls.py <リポジトリ>   足りなければ 1 で終わる
import sys, os, glob, re
root = sys.argv[1]; bad = []; n = 0; FROM = 24
def check(name, s, v):
    global n
    if v < FROM: return
    n += 1
    lines = [l for l in s.splitlines() if '調べた所' in l]
    urls = re.findall(r'https?://[^\s)>\]]+', '\n'.join(lines))
    if not lines: bad.append(f'{name}(v{v}): 「調べた所:」の行が無い')
    elif not any('cluster.mu' in u for u in urls): bad.append(f'{name}(v{v}): cluster の公式資料(cluster.mu)の URL が無い')
    elif not any('cluster.mu' not in u for u in urls): bad.append(f'{name}(v{v}): ネットで調べた URL(cluster 以外)が無い')
p = os.path.join(root, 'docs/muse-debug.md')
if os.path.exists(p):
    s = open(p, encoding='utf-8').read().split('# 以前の説明')[0]
    m = re.search(r'版:\s*v(\d+)', s)
    if m: check('docs/muse-debug.md', s, int(m.group(1)))
for p in sorted(glob.glob(os.path.join(root, 'docs/muse-batch-v*.md'))):
    m = re.search(r'muse-batch-v(\d+)', p)
    if m: check(os.path.relpath(p, root), open(p, encoding='utf-8').read(), int(m.group(1)))
p = os.path.join(root, 'tools/ci/diag.env')   # 2026-12-13〜 試しは GameCI(この版のメモ)
if os.path.exists(p):
    s = open(p, encoding='utf-8').read()
    m = re.search(r'#\s*版:\s*v(\d+)', s)
    if m: check('tools/ci/diag.env', s, int(m.group(1)))
print(f'v{FROM} からの版 {n} 個を確かめた・調べた URL が足りない物 {len(bad)} 個')
for b in bad: print('  ' + b)
sys.exit(1 if bad else 0)
