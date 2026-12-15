# 短い試しの種類(names・offs・ons)の数がそろっていて、頭の文字が重ならないかを確かめる(2026-12-13 v24 準備で S が重なりかけた)
import re, sys
p = sys.argv[1]; s = open(p, encoding='utf-8').read()
i = s.index('var names = new[]'); names = re.findall(r'"([A-Z0-9])_', s[i:s.index('};', i)])
j = s.index('var offs = new Action[]'); k = s.index('var ons = new Action[]'); l = s.index('// v15: 何も描かない画', k)
if '// v57(' in s[k:l]: l = s.index('// v57(', k)   # v57: SETS で足す撮る物(小文字)は数えない
no, nn = s[j:k].count('() =>'), s[k:l].count('() =>')
dup = sorted({c for c in names if names.count(c) > 1})
print(f'試しの種類 {len(names)}・消す {no}・戻す {nn}・重なる頭の文字 {dup or "なし"}')
sys.exit(0 if len(names) == no == nn and not dup else 1)
