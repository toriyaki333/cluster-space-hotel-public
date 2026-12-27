# GitHub の試しが、ほかの試しも書き込むフォルダを丸ごと消していないかを見る。
# 2026-12-14 [2F〜7F]: shoot-extra.yml が「rm -rf docs/ref/extra」してから撮り、撮るのに失敗しても always() で push したので、
#   同じフォルダの light_contrib.txt・walk_heights.json・5F/6F の見本 26〜29 が main から消えた(b85a1ad)。
# ルール: workflow の「rm -rf docs/…」のフォルダに、ほかの workflow や tools/export のスクリプトが書き込んでいたら失敗。
import re, sys, os, glob
repo = sys.argv[1]
# .yaml も workflow なので両方見る(12/27 #71 の約束3の確かめで .yaml を見ていなかった)
wf = {p: open(p, encoding='utf-8').read() for p in glob.glob(os.path.join(repo, '.github/workflows/*.yml')) + glob.glob(os.path.join(repo, '.github/workflows/*.yaml'))}
bad = []
for p, t in wf.items():
    for d in re.findall(r'rm -rf (docs/[^\s&;|]+)', t):
        d = d.rstrip('/')
        for q, u in wf.items():
            if q != p and re.search(re.escape(d) + r'(/|\s|$)', u):
                bad.append(f'{os.path.basename(p)} が {d} を丸ごと消す。{os.path.basename(q)} も {d} に書く')
print('\n'.join(bad) if bad else 'ほかの試しも書くフォルダを丸ごと消す workflow は無い')
sys.exit(1 if bad else 0)
