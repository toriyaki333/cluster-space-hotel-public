# 行の途中に「// 説明」を差し込み、その後ろのコードがコメントに飲まれた形を見つける(2026-12-20: sit.js・SpaceHotelTexImport.cs・add_model.js で3回。
#   直しを1行の真ん中に足す書き方で、後ろの設定や判定が黙って消えた。node --check や mcs は通ってしまう)
# 使い方: python3 tools/selftest/comment_swallow.py リポジトリ [ファイル ...]  見つかれば 1
import re, sys, pathlib
CODE = re.compile(r";\s*(const|let|var|if|for|await|return|[A-Za-z_$][\w$.\[\]]*\s*(=[^=]|\())")
def strip_strings(l):
    return re.sub(r"(\"([^\"\\]|\\.)*\"|'([^'\\]|\\.)*'|`([^`\\]|\\.)*`)", '""', l)
def scan(p):
    bad = []
    for i, l in enumerate(open(p, encoding='utf-8', errors='replace'), 1):
        t = strip_strings(l)
        k = t.find('//')
        while k >= 0 and k > 0 and t[k-1] == ':':  # http:// など
            k = t.find('//', k + 2)
        if k < 0 or not t[:k].strip():
            continue
        if CODE.search(t[k + 2:]):
            bad.append(f"{p}:{i}: {l.strip()[:120]}")
    return bad
root = pathlib.Path(sys.argv[1])
files = [pathlib.Path(f) for f in sys.argv[2:]] or [f for g in ('tools/**/*.js', 'templates/**/*.js', 'Assets/SpaceHotel/**/*.cs', 'tools/ci/*.cs') for f in root.glob(g)]
bad = [b for f in files for b in scan(f)]
print('\n'.join(bad) or 'コメントに飲まれたコードは無い')
sys.exit(1 if bad else 0)
