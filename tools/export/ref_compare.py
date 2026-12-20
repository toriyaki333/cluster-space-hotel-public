# 見本(three.js)を撮り直した画を、前の撮影(git の前の版)と4項目(形・色・明るさ・物)で比べ、変わった場所だけを docs/ref/compare.md に書く
# (2026-12-20 指示 20261220120500118「cluster に上げる前のサイトで確認するやつもバッチで、クレジット消費を限界まで削減」)。
# Claude は見本をブラウザで見ない。shoot-ref(GitHub Actions)が撮ってこれを回し、読むのは compare.md の数行だけ。
# 式は SpaceHotelFloors.cs の頭と同じ考え方(形=160×90 の明るさ(log)の輪郭(Sobel)の相関、色=横4×縦3 マスの平均 RGB の差の平均、
#   明るさ=平均の明るさの差、物=横8×縦4 マスで輪郭の量が2倍以上違うマスの数)。numpy と Pillow を使う(workflow で pip で入れる)
# 使い方: python3 tools/export/ref_compare.py docs/ref [前の版(既定 HEAD)]
import io, os, subprocess, sys
import numpy as np
from PIL import Image
D = sys.argv[1]; REV = sys.argv[2] if len(sys.argv) > 2 else "HEAD"
# 変わったとみなす線(値の出どころ: 同じ見本を撮り直すと画は同じになる(three.js は時刻を止めて撮る、shoot_ref.js)。jpg の揺れだけを外す小さい線)
SHAPE, COLOR, LIGHT = 0.98, 2.0, 2.0
def lum(a): return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
def edge(img):
    g = np.log1p(lum(np.asarray(img.convert("RGB").resize((160, 90)), dtype=np.float64)))
    gx = g[1:-1, 2:] - g[1:-1, :-2]; gy = g[2:, 1:-1] - g[:-2, 1:-1]
    return np.hypot(gx, gy)
def corr(a, b):
    a = a.ravel() - a.mean(); b = b.ravel() - b.mean(); d = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / d) if d > 0 else 1.0
def grid(a, nx, ny):
    h, w = a.shape[:2]; return [a[j * h // ny:(j + 1) * h // ny, i * w // nx:(i + 1) * w // nx] for j in range(ny) for i in range(nx)]
def cmp(new, old):
    A = np.asarray(new.convert("RGB"), dtype=np.float64); B = np.asarray(old.convert("RGB").resize(new.size), dtype=np.float64)
    ea, eb = edge(new), edge(old.resize(new.size))
    col = float(np.mean([np.abs(x.reshape(-1, 3).mean(0) - y.reshape(-1, 3).mean(0)).mean() for x, y in zip(grid(A, 4, 3), grid(B, 4, 3))]))
    cells = sum(1 for x, y in zip(grid(ea, 8, 4), grid(eb, 8, 4)) if max(x.sum(), y.sum()) > 2 * max(min(x.sum(), y.sum()), 1e-9))
    return corr(ea, eb), col, float(lum(A).mean() - lum(B).mean()), cells
rows, same, new_only = [], 0, []
for f in sorted(x for x in os.listdir(D) if x.endswith(".jpg")):
    p = os.path.join(D, f)
    r = subprocess.run(["git", "show", f"{REV}:{p}"], capture_output=True)
    if r.returncode != 0: new_only.append(f); continue
    s, c, l, k = cmp(Image.open(p), Image.open(io.BytesIO(r.stdout)))
    if s < SHAPE or c > COLOR or abs(l) > LIGHT or k > 0: rows.append(f"| {f[:-4]} | {s:.3f} | {c:.1f} | {l:+.1f} | {k} |")
    else: same += 1
L = [f"見本の撮り直しの比べ(前の撮影 {REV} と): 変わった場所 {len(rows)}・同じ {same}・新しい {len(new_only)}"]
if rows: L += ["| 場所 | 形(1が同じ) | 色の差 | 明るさの差 | 物(違うマス) |", "|---|---|---|---|---|"] + rows
if new_only: L.append("新しい場所: " + "・".join(x[:-4] for x in new_only))
open(os.path.join(D, "compare.md"), "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L))
