# workflow で動かす Python が標準に無い物(numpy など)を使うなら、同じ workflow で入れて、入ったかを同じ呼び方で確かめる(2026-12-15 [色] render-bgm)。
# 起きたこと: bgm_loop.py は手元(numpy あり)でだけ試し、GitHub の機械に numpy が無く 1 回目が止まった。2 回目は pip で入れたが
#   「python3 -I」で動かしたため、pip が入れた numpy が見えず(-I は利用者の site-packages を見ない)また止まった。
# 決まり: workflow の run の中で「python3 [-I] tools/....py」を呼び、その .py が LIBS の物を import するなら
#   ① その workflow に「pip install … その名前」がある ② その .py を -I で呼ばない
# 使い方: python3 -I tools/selftest/workflow_py_libs.py <リポジトリ>
import sys, os, re, glob
root = sys.argv[1]; LIBS = ['numpy', 'scipy', 'PIL', 'cv2', 'pandas', 'imageio']
bad = []
for wf in sorted(glob.glob(os.path.join(root, '.github/workflows/*.yml'))):
    t = open(wf, encoding='utf-8').read(); name = os.path.basename(wf)
    for m in re.finditer(r'python3((?:\s+-\w+)*)\s+(tools/[\w/.-]+\.py)', t):
        flags, py = m.group(1).split(), m.group(2); p = os.path.join(root, py)
        if not os.path.exists(p): continue
        src = open(p, encoding='utf-8').read()
        used = [l for l in LIBS if re.search(rf'^\s*(import|from)\s+[^#\n]*\b{l}\b', src, re.M) or re.search(rf'^\s*import [^#\n]*,\s*{l}\b', src, re.M)]
        for l in used:
            pip = 'pillow' if l == 'PIL' else ('opencv' if l == 'cv2' else l)
            if not re.search(rf'pip3? install[^\n]*\b{pip}', t, re.I) and not re.search(rf'apt-get install[^\n]*python3-{pip}', t):
                bad.append(f'{name}: {py} は {l} を使うのに、この workflow で入れていない')
            if '-I' in flags:
                bad.append(f'{name}: {py} は {l} を使うのに python3 -I で呼んでいる(pip が入れた物が見えない)')
for b in bad: print(b)
print(f'workflow の Python の入れ忘れ: {"なし" if not bad else str(len(bad)) + " 件"}')
sys.exit(1 if bad else 0)
