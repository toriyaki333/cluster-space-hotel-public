# 7l. Diag が書き出す物は、tools/ci/unity_diag.sh と .github/workflows/unity-diag.yml の両方が docs/debug/ci まで届ける
# (2026-12-13 v43 r31 01cbcfc: HDR を書き出したが unity_diag.sh が .jpg しか写さず、1回むだにした)
import re, sys
diag, sh, yml = (open(p, encoding='utf-8').read() for p in sys.argv[1:4])
names = set()
for m in re.finditer(r'Path\.Combine\(OutDir,([^;]*?)\)\s*[,;)]', diag):
    lits = re.findall(r'"([^"]*)"', m.group(1))
    if lits: names.add(lits[-1])
bad = []
for n in sorted(names):
    pat = n if '.' in n.split('_')[0] or not n.startswith(('_', '.')) else '*' + n
    for fn, txt in (('unity_diag.sh', sh), ('unity-diag.yml', yml)):
        if n not in txt and pat not in txt: bad.append(f'{n} を {fn} が届けていない')
print('書き出す物: ' + ', '.join(sorted(names)))
if bad: print('\n'.join(bad)); sys.exit(1)
