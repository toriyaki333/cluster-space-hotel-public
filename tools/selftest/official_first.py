# 公式のやり方が見つかったら、まずその形そのままで1回確かめる。自作の式(.shader)を変える版は、版のメモに「公式の形で試した版:」の行(版と結果)を書く
# (2026-12-13: v24 で cluster 公式の作り方(Standard・焼いた箱)を見つけたのに、自作の鏡の式を直して試した。ユーザー「自己流の式をいじる？なんでそんなことを」)
# v26 から。使い方: python3 -I tools/selftest/official_first.py <リポジトリ>   足りなければ 1 で終わる
import sys, os, glob, re
root = sys.argv[1]; bad = []; n = 0; FROM = 26
def check(name, s, v):
    global n
    if v < FROM: return
    n += 1
    part = s.split('git が使えない時は')[0]          # 「変わったファイル」の所
    own = [f for f in re.findall(r'Assets/SpaceHotel/Shaders/([\w]+)\.shader', part) if not f.startswith('G')]
    if own and not re.search(r'公式の形で試した版:\s*v\d+.*\S', s): bad.append(f'{name}(v{v}): 自作の式 {own} を変えるのに「公式の形で試した版: vNN と結果」の行が無い')
p = os.path.join(root, 'docs/muse-debug.md')
if os.path.exists(p):
    s = open(p, encoding='utf-8').read().split('# 以前の説明')[0].split('\n---\n')[0]
    m = re.search(r'版:\s*v(\d+)', s)
    if m: check('docs/muse-debug.md', s, int(m.group(1)))
for p in sorted(glob.glob(os.path.join(root, 'docs/muse-batch-v*.md'))):
    m = re.search(r'muse-batch-v(\d+)', p)
    if m: check(os.path.relpath(p, root), open(p, encoding='utf-8').read(), int(m.group(1)))
# 2026-12-13〜 試しは GameCI(tools/ci/diag.env が版のメモ)。v37 から: 自作の .shader を変える回(git の変更)はこのメモに行が要る
p = os.path.join(root, 'tools/ci/diag.env')
if os.path.exists(p):
    import subprocess
    s = open(p, encoding='utf-8').read(); m = re.search(r'#\s*版:\s*v(\d+)', s)
    def names(*a):
        try: return subprocess.run(['git', '-C', root, 'diff', '--name-only', *a], capture_output=True, text=True).stdout.split()
        except Exception: return []
    ch = names('HEAD') or names('HEAD~1', 'HEAD')
    if m and int(m.group(1)) >= 37: check('tools/ci/diag.env', s + '\n' + '\n'.join(ch), int(m.group(1)))
print(f'v{FROM} からの版 {n} 個を確かめた・公式の形の行が足りない物 {len(bad)} 個')
for b in bad: print('  ' + b)
sys.exit(1 if bad else 0)
