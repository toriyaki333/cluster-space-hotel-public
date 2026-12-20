#!/usr/bin/env python3
# 公開用の写しで「前に見張り(privacy_guard --public)を通した中身」を覚え、同じ中身は洗い直さない(2026-12-15 指示 20261215141000094
#   ユーザー「送り込みと洗い直しに時間がかかるのは仕方ないことで、改善できないの？」「そういうことを言われなくてもやるべきなの」)。
# 覚える物: ファイルごとの sha256 と、見張り privacy_guard.py 自体の sha256(見張りが変われば全部洗い直す)。中身の文は持たない。
# 置き場: リポジトリの外 /mnt/project-files/space-hotel/publish-verified.json(PUBLISH_VERIFIED で変えられる)。
import os, sys, json, hashlib
REC = os.environ.get("PUBLISH_VERIFIED", "/mnt/project-files/space-hotel/publish-verified.json")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
def tree_hashes(root):
    return {os.path.relpath(os.path.join(d, n), root): sha(os.path.join(d, n)) for d, ds, ns in os.walk(root) if "/.git" not in d + "/" for n in ns if ".git" not in d.split(os.sep)}
def tree_id(H): return hashlib.sha256("".join(f"{p}\0{H[p]}\n" for p in sorted(H)).encode()).hexdigest()
def to_scan(H, rec, guard_sha):
    """洗うファイル。見張りが前と同じなら、前に通った sha と違う物だけ。"""
    if not rec or rec.get("guard") != guard_sha: return sorted(H)
    old = rec.get("files", {}); return sorted(p for p in H if old.get(p) != H[p])
def load(path=REC):
    try: return json.load(open(path))
    except (OSError, ValueError): return None
def save(H, guard_sha, path=REC):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump({"guard": guard_sha, "tree": tree_id(H), "files": H}, open(path, "w"))
if __name__ == "__main__" and "--selftest" in sys.argv:
    H = {"a.md": "1", "b.cs": "2"}; rec = {"guard": "g", "files": dict(H)}
    ok = to_scan(H, rec, "g") == [] and to_scan(dict(H, **{"b.cs": "3"}), rec, "g") == ["b.cs"] \
        and to_scan(dict(H, **{"c.md": "4"}), rec, "g") == ["c.md"] and to_scan(H, rec, "g2") == ["a.md", "b.cs"] and to_scan(H, None, "g") == ["a.md", "b.cs"]
    print("同じ中身は洗い直さない:", "ok" if ok else "ng"); sys.exit(0 if ok else 1)
