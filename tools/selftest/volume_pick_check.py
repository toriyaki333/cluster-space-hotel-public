# 後処理(PostProcessVolume)を探すコードが、全体(isGlobal)か場所ごとかを選んでいるかを見る(2026-12-13 2F〜7F のスレッド)。
# 2F〜7F の場所ごとの後処理(BuildUpperPost)を足したら、色のスレッドの Diag が先頭の1つを拾って「周辺減光が無い」と止まった(v35 の1回目 3078fb9 r21)。
# 1つだけを取る探し方(FindObjectOfType・GetComponentInChildren・FirstOrDefault()/First() が条件なし)は失敗にする。
import re, sys, pathlib
root = pathlib.Path(sys.argv[1]); bad = []
pat = re.compile(r'(FindObjectOfType|FindFirstObjectByType|FindAnyObjectByType|GetComponentInChildren|GetComponent)\s*<[\w.]*PostProcessVolume>')
many = re.compile(r'(FindObjectsOfType|FindObjectsByType|GetComponentsInChildren)\s*<[\w.]*PostProcessVolume>.*?\.(FirstOrDefault|First|Last|LastOrDefault)\s*\(\s*\)')
idx = re.compile(r'(FindObjectsOfType|FindObjectsByType|GetComponentsInChildren)\s*<[\w.]*PostProcessVolume>[^;]*\)\s*\[\s*0\s*\]')
for f in sorted((root / 'Assets').rglob('*.cs')):
    for i, l in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
        s = l.split('//')[0]
        if pat.search(s) or many.search(s) or idx.search(s):
            bad.append(f'{f.relative_to(root)}:{i}: {l.strip()[:120]}')
if bad:
    print('後処理を1つだけ取る探し方がある(全体か場所ごとかを isGlobal で選ぶ):'); print('\n'.join(bad)); sys.exit(1)
print('後処理の探し方: すべて isGlobal などで選んでいる')
