# ライラックの色と明るさを数で比べる(見当)。
# ① 色: 置いた所の点(置く前の画との差が大きい所)のうち色のある点(彩度 .15 以上)の色相の中央値と彩度の中央値。目安はライラックの薄紫(色相 270〜285 度・彩度 .25〜.45、
#    Wikipedia「Lilac (color)」の #C8A2C8 は色相 300 度・彩度 .31、写真の房は 270〜285 度)
# ② 明るさ: 置いた所の点の明るさの平均と、置く前の画の食卓の上の物(夜空のケーキ・星の飲み物、画の中の明るい点の上 10%)の明るさの平均の差(0〜1)
import sys, glob, os, numpy as np
from PIL import Image
D = sys.argv[1]
def ld(p): return np.asarray(Image.open(p).convert("RGB").resize((400, 225)), float) / 255
def hsl(a):
    mx, mn = a.max(-1), a.min(-1); d = mx - mn + 1e-6; l = (mx + mn) / 2; s = d / (1 - np.abs(2 * l - 1) + 1e-6)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, s, l
S = os.path.join(D, "shots"); b0 = ld(os.path.join(S, "00_前_近く.jpg")); _, _, l0 = hsl(b0)
ring = np.sort(l0.ravel())[-int(l0.size * .1):].mean()
print(f"周りの食卓の物の明るさ(置く前の画の明るい点の上 10%): {ring:.2f}")
for p in sorted(glob.glob(os.path.join(S, "0[1-9]_*_近く.jpg"))):
    a = ld(p); m = np.abs(a - b0).max(-1) > .12
    bj = p.replace("_近く.jpg", "_箱.json")
    if os.path.exists(bj):  # 置いた物(TRY_)の箱の中だけ(飲み物の色を変えた版でも、飲み物の変わりを数えない)。箱は 800×450、ここの画は 400×225
        import json as _j; bx = _j.load(open(bj, encoding="utf-8")).get("put", []); k = np.zeros_like(m)
        for x0, y0, x1, y1 in bx: k[y0 // 2:y1 // 2 + 1, x0 // 2:x1 // 2 + 1] = True
        if bx: m &= k
    if m.sum() < 20: print(os.path.basename(p), "置いた所が見えない"); continue
    h, s, l = hsl(a); c = m & (s >= .15)
    hh = float(np.median(h[c])) if c.any() else 0; ss = float(np.median(s[c])) if c.any() else 0
    print(f"{os.path.basename(p)}: 色のある点の色相 {hh:.0f} 度・彩度 {ss:.2f}・明るさ {l[m].mean():.2f}(周りとの差 {l[m].mean()-ring:+.2f})・点 {int(m.sum())}")
# 飲み物の液の色(table_set.js が書く *_箱.json の drink があれば)。色は測った数と color_check.color_word の言葉で言う(2026-12-27 本人「これが青？」)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models")); import json; from color_check import measure, color_word
for bj in sorted(glob.glob(os.path.join(S, "*_箱.json"))):
    im = bj.replace("_箱.json", "_近く.jpg"); bx = json.load(open(bj, encoding="utf-8")).get("drink", [])
    for k, b in enumerate(bx[:2]):
        h, s_, v, n = measure(im, b); print(f"{os.path.basename(im)} 飲み物{k + 1}: 色相 {h} 度・彩度 {s_}・明るさ {v} → {color_word(h, s_, v)}")
