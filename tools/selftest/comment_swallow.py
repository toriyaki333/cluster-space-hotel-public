# 行の途中に「// 説明」を差し込み、その後ろのコードがコメントに飲まれた形を見つける(2026-12-20: sit.js・SpaceHotelTexImport.cs・add_model.js で3回。
#   直しを1行の真ん中に足す書き方で、後ろの設定や判定が黙って消えた。node --check や mcs は通ってしまう)
# 使い方: python3 tools/selftest/comment_swallow.py リポジトリ [ファイル ...]  見つかれば 1
import re, sys, pathlib
CODE = re.compile(r";\s*(const|let|var|if|for|await|return|[A-Za-z_$][\w$.\[\]]*\s*(=[^=]|\())")
def strip_strings(l):
    return re.sub(r"(\"([^\"\\]|\\.)*\"|'([^'\\]|\\.)*'|`([^`\\]|\\.)*`)", '""', l)
# 2026-12-20 指示 20261220223700157: pick.sh で「U=...   # 説明; [ -n "$U" ] ...」と書き、食い違いの見分けが黙って消えた(シェルも見る)
SHCODE = re.compile(r"(;|&&|\|\|)\s*(\[ |if |then|else|fi\b|git |python3 |echo |return |[A-Za-z_]\w*=)")
def scan_sh(p):
    bad = []
    for i, l in enumerate(open(p, encoding='utf-8', errors='replace'), 1):
        t = strip_strings(l); m = re.search(r"\s#", t)
        if m and t[:m.start()].strip() and SHCODE.search(t[m.end():]):
            bad.append(f"{p}:{i}: {l.strip()[:120]}")
    return bad
# 2026-12-23 指示 20261223062000217 の作業中: Python でも sea.py で「gain = …   # 説明; ogg = …」と書き、ogg の代入が飲まれた。
#   同じ時に arrange.py の import の行の説明の後ろへ名前を足して飲ませた(置き換えの道具の正規表現が行の終わりに足した)。Python も見る
PYCODE = re.compile(r"(;\s*[A-Za-z_][\w.\[\]\"']*\s*(=|\()|,\s*[A-Z_][A-Z0-9_]+\s*(,|$))")
def scan_py(p):
    bad = []
    for i, l in enumerate(open(p, encoding='utf-8', errors='replace'), 1):
        t = strip_strings(l); m = re.search(r"\s#", t)
        if l.lstrip().startswith('#'): continue
        if m and t[:m.start()].strip() and PYCODE.search(t[m.end():]):
            bad.append(f"{p}:{i}: {l.strip()[:120]}")
    return bad
def scan(p):
    if str(p).endswith('.sh'): return scan_sh(p)
    if str(p).endswith('.py'): return scan_py(p)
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
files = [pathlib.Path(f) for f in sys.argv[2:]] or [f for g in ('tools/**/*.js', 'templates/**/*.js', 'Assets/SpaceHotel/**/*.cs', 'tools/ci/*.cs', 'tools/**/*.sh', 'tools/**/*.py') for f in root.glob(g)]
bad = [b for f in files for b in scan(f)]
print('\n'.join(bad) or 'コメントに飲まれたコードは無い')
sys.exit(1 if bad else 0)
