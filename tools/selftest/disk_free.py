# Unity の像(unityci/editor)を docker run する job は、先に「場所を空ける」(rm -rf /usr/local/lib/android …)段を持つ(2026-12-15 [色])。
# 起きたこと: cluster-upload の register・upload の job を足した時、build の job にだけある「場所を空ける」を写し忘れ、
#   r2 の登録が残り 73 MB で Unity の準備ができずに止まった(上げる前・ワールドの登録もしていない)。
# 使い方: python3 -I tools/selftest/disk_free.py <リポジトリ>
import sys, re, glob, os
root = sys.argv[1]; bad = []; n = 0
for wf in sorted(glob.glob(os.path.join(root, '.github/workflows/*.yml'))):
    t = open(wf, encoding='utf-8').read()
    if 'unityci/editor' not in t: continue
    jobs = re.split(r'\n  (?=[\w-]+:\n)', t.split('\njobs:\n', 1)[1] if '\njobs:\n' in t else '')
    for j in jobs:
        name = j.split(':', 1)[0].strip()
        if 'docker run' not in j: continue
        n += 1
        d, r = j.find('docker run'), j.find('rm -rf /usr/local/lib/android')
        if r < 0 or r > d: bad.append(f'{os.path.basename(wf)} の job {name}: Unity を docker run する前に「場所を空ける」段が無い')
for b in bad: print(b)
print(f'Unity を docker run する job {n} 個・場所を空けない物 {len(bad)} 個')
sys.exit(1 if bad else 0)
