# 7s. workflow が作業場のファイルを書き換える(cp … Assets/ など)のに、後の push の前の git pull --rebase に --autostash が無いと失敗する
# (2026-12-14 [2F〜7F] r40: unity-floors.yml に書き出し直しの段を足したら Assets/ が変わったままになり、
#  「git pull -q --rebase」が「unstaged changes」で 4 回とも止まり、撮った結果が push されなかった)
import sys,glob,os,re
bad=[]
for p in sorted(glob.glob(os.path.join(sys.argv[1],'.github/workflows/*.yml'))):
    s=open(p,encoding='utf-8').read()
    if not re.search(r'(cp|python3 tools/export/\S+)\s[^\n]*\sAssets/',s): continue
    for m in re.finditer(r'git pull[^\n;&|]*--rebase[^\n;&|]*',s):
        if '--autostash' not in m.group(0): bad.append(f'{os.path.basename(p)}: 「{m.group(0).strip()}」')
print('Assets を書き換える workflow の pull:', '・'.join(bad) if bad else 'みな --autostash 付き')
sys.exit(1 if bad else 0)
