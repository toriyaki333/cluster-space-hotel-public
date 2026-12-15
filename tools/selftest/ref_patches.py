# 見本のシェーダー差し替え(onBeforeCompile)が、すべて docs/ref-patches.txt に書かれているかを確かめる
# 使い方: python3 -I tools/selftest/ref_patches.py <リポジトリ>   一覧に無い物があれば 1 で終わる
import re, sys, zipfile, os
root = sys.argv[1]
z = zipfile.ZipFile(os.path.join(root, 'docs/handoff/SpaceHotel_handoff.zip'))
src = z.read('SpaceHotel_handoff/preview/index.html').decode('utf-8')
found = []
for m in re.finditer(r'([A-Za-z0-9_.]+)\.onBeforeCompile=', src):
    w = re.search(r"#include <([a-z_]+)>", src[m.end():m.end() + 300])
    found.append((m.group(1), w.group(1) if w else '?'))
listed = set()
for ln in open(os.path.join(root, 'docs/ref-patches.txt'), encoding='utf-8'):
    if ln.startswith('#') or not ln.strip(): continue
    p = ln.rstrip('\n').split('\t')
    if len(p) >= 3 and p[2].strip(): listed.add((p[0], p[1]))
miss = [f for f in found if f not in listed]
print(f"見本の差し替え {len(found)} 個・一覧にある {len(found) - len(miss)} 個")
for n, w in miss: print(f"  一覧に無い: {n}.onBeforeCompile({w})。docs/ref-patches.txt に Unity での扱いを書く")
sys.exit(1 if miss or not found else 0)
