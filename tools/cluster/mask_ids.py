# 公開用のリポジトリで、上げた回の結果のファイルに出た cluster の ID を、sha256 の頭 12 桁(公開用の写しと同じ形)に置き換える
# (2026-12-20 指示 20261220120500117「あげてみて」。ID は公開しない: 2026-12-15 指示 20261215125900090)。
# 使い方: python3 -I tools/cluster/mask_ids.py フォルダ ID ...
import hashlib, os, sys
D, ids = sys.argv[1], [i for i in sys.argv[2:] if i]
rep = {i: i.split("_")[0] + "#" + hashlib.sha256(i.encode()).hexdigest()[:12] for i in ids}
for r, _, fs in os.walk(D):
    for f in fs:
        p = os.path.join(r, f)
        try: s = open(p, encoding="utf-8", errors="surrogateescape").read()
        except OSError: continue
        t = s
        for a, b in rep.items(): t = t.replace(a, b)
        if t != s: open(p, "w", encoding="utf-8", errors="surrogateescape").write(t)
