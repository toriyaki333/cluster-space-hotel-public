# Muse に渡す手順(docs/muse-debug.md の今の版・docs/muse-batch-*.md)に、結果を push する手順があるかを確かめる
# 使い方: python3 -I tools/selftest/muse_paste.py <リポジトリ>   無ければ 1 で終わる
import sys, os, glob, re
root = sys.argv[1]; bad = []; n = 0
docs = [os.path.join(root, 'docs/muse-debug.md')] + sorted(glob.glob(os.path.join(root, 'docs/muse-batch-*.md')))
for p in docs:
    if not os.path.exists(p): continue
    s = open(p, encoding='utf-8').read()
    if p.endswith('muse-debug.md'): s = s.split('# 以前の説明')[0]   # 今の版だけ
    n += 1
    name = os.path.relpath(p, root)
    if not re.search(r'push', s): bad.append(f'{name}: push の手順が無い')
    elif re.search(r'push\s*(は)?\s*しない|push\s*なし|push\s*せず', s): bad.append(f'{name}: 「push しない」と書いてある')
    elif 'docs/debug' not in s: bad.append(f'{name}: 結果の置き場 docs/debug が無い')
print(f'Muse への手順 {n} 個を確かめた・足りない物 {len(bad)} 個')
for b in bad: print('  ' + b)
sys.exit(1 if bad or n == 0 else 0)
