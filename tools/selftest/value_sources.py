# 試しに入れる値は、出どころ(URL・資料名・見本 index.html の行番号)を書いてから使う。当てずっぽうの値で撮らない
# (2026-12-13: v27 で床の金属感を 0・0.5・1 の当てずっぽう3通りで撮ろうとした。ユーザー「当てずっぽうしようとしてた？」)
# v27 から。版のメモの SPACEHOTEL_SET の値を入れる項目(mat・light・std など。sun・probe・planar・hide・ball の切り替えは除く)ごとに、
# 「値の出どころ:」の行に、その項目そのままの文字と、http の URL か「index.html NNN行」が要る。
# 使い方: python3 -I tools/selftest/value_sources.py <リポジトリ>   足りなければ 1 で終わる
import sys, os, glob, re
root = sys.argv[1]; bad = []; n = 0; FROM = 27
SWITCH = {'sun', 'probe', 'planar', 'hide', 'ball', 'hdrcheck', 'src', 'hdr', 'lightdump', 'fog'}   # ball=1 は試しの球を置くだけ・hdrcheck=1 は読み返すだけ・src=1 は元のコードを書き写すだけ・hdr=1 は後処理の前の画を書き出すだけ・lightdump=1 は光と材質を書き写すだけ・fog=0 は霧を切るだけ(値ではない)
def check(name, s, v):
    global n
    if v < FROM: return
    n += 1
    src = [l for l in s.splitlines() if '値の出どころ:' in l]
    for line in re.findall(r'SPACEHOTEL_SETS?=(\S+)', s):   # v57: SETS(| で区切った設定)も同じ
        for it in [x.strip() for x in re.split(r'[;|]', line) if '=' in x]:
            if it.split('=')[0].strip() in SWITCH: continue
            ok = any(it in l and (re.search(r'https?://', l) or re.search(r'index\.html\s*\d+\s*行', l)) for l in src)
            if not ok: bad.append(f'{name}(v{v}): 値 {it} の「値の出どころ:」(URL か index.html NNN行)が無い')
p = os.path.join(root, 'docs/muse-debug.md')
if os.path.exists(p):
    s = open(p, encoding='utf-8').read().split('# 以前の説明')[0].split('\n---\n')[0]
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
print(f'v{FROM} からの版 {n} 個を確かめた・値の出どころが無い物 {len(bad)} 個')
for b in bad: print('  ' + b)
sys.exit(1 if bad else 0)
