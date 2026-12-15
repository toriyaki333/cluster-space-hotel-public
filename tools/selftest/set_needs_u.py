# SPACEHOTEL_SET は撮る物 U(設定どおり)の時だけ効く。SET を書いたのに DIAG に U が無ければ失敗する
# (2026-12-13 v40 r27 adf9284: SET=hdrcheck=1 を書いたのに DIAG=A で、確かめが走らず1回むだにした)
# 使い方: python3 -I tools/selftest/set_needs_u.py tools/ci/diag.env
import sys, re
s = open(sys.argv[1], encoding='utf-8').read()
get = lambda k: (re.search(rf'^{k}=(.*)$', s, re.M) or [None, ''])[1].strip()
st, dg = get('SPACEHOTEL_SET'), get('SPACEHOTEL_DIAG')
print(f'SET={st or "(空)"}・DIAG={dg or "(空)"}')
if st and 'U' not in dg:
    print('SPACEHOTEL_SET があるのに SPACEHOTEL_DIAG に U が無い(SET は U の時だけ効く)'); sys.exit(1)
# v57: SPACEHOTEL_SETS(| で区切った設定)は撮る物 a・b・c… で撮る。設定の数だけ小文字が要る
ss = [x for x in get('SPACEHOTEL_SETS').split('|') if x.strip()]
need = ''.join(chr(97 + k) for k in range(len(ss)))
if ss and any(c not in dg for c in need):
    print(f'SPACEHOTEL_SETS が {len(ss)} 個あるのに SPACEHOTEL_DIAG に {need} がそろっていない(SETS は小文字の撮る物の時だけ効く)'); sys.exit(1)
