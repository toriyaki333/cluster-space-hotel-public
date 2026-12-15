# GitHub の Unity の試し(tools/ci/*.env)が、本番の Builder(環境変数なし)と見た目の違う設定で回っていないかを見る。
# 2026-12-14 [色] v50・v51: diag.env の SPACEHOTEL_FALLOFF=1(v12 の自作の弱まり方)で、本番には無い形で 1F を測り続けていた。
#   その形では近くの光がほとんど効かず(r09 の机の赤 134→10)、にじみの値もその形に合わせていた。
# 見た目を変える切り替え(Builder で == "1" の時だけ効く SUN・FALLOFF)を env に書くなら、「# 本番と違う設定:」の行で理由を書く。
# 2026-12-14 [色] v67: SPACEHOTEL_CELL=8(光を受ける物を 8m の升目に分ける、本番の既定は 0 = 分けない)も v12 から diag.env に残っていた。数の切り替え(0 以外で効く)も見る。
import re, sys
LOOK = ['SPACEHOTEL_SUN', 'SPACEHOTEL_FALLOFF', 'SPACEHOTEL_NOFOLD', 'SPACEHOTEL_NOSKYBOX']
builder, envs = sys.argv[1], sys.argv[2:]
b = open(builder, encoding='utf-8').read()
bad = []
for k in LOOK:
    if not re.search(r'GetEnvironmentVariable\("%s"\) == "1"' % k, b):
        bad.append(f'{k}: Builder の既定が「なし」でなくなった(この確かめを直す)')
for p in envs:
    t = open(p, encoding='utf-8').read()
    why = re.search(r'^# 本番と違う設定:\s*\S', t, re.M)
    for k in LOOK:
        m = re.search(r'^%s=(\S*)' % k, t, re.M)
        if m and m.group(1) == '1' and not why:
            bad.append(f'{p}: {k}=1 は本番(Builder の既定)と見た目が違う。「# 本番と違う設定:」の行が無い')
NUM = ['SPACEHOTEL_CELL']
for k in NUM:
    if not re.search(r'GetEnvironmentVariable\("%s"\)[^;]*: 0;' % k, b):
        bad.append(f'{k}: Builder の既定が 0 でなくなった(この確かめを直す)')
for p in envs:
    t = open(p, encoding='utf-8').read()
    why = re.search(r'^# 本番と違う設定:\s*\S', t, re.M)
    for k in NUM:
        m = re.search(r'^%s=(\S*)' % k, t, re.M)
        if m and m.group(1) not in ('', '0') and not why:
            bad.append(f'{p}: {k}={m.group(1)} は本番(Builder の既定 0)と形が違う。「# 本番と違う設定:」の行が無い')
print('\n'.join(bad) if bad else f'本番と同じ設定で撮る({len(envs)} ファイル)')
sys.exit(1 if bad else 0)
