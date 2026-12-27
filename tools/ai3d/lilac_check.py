# AI に渡した画(lilac_input)と、食卓に置いて撮った画の近く(shots/01_*_近く.jpg)で、ライラック色(色相 250〜300 度・彩度 .2 以上・明るさ .15 以上)の点の割合と、
# その点の平均の色相を出す。撮った画では、元の画(shots/00_前_近く.jpg)から増えた分を花の分とみる(見当)。ライラックに見えるかの数の目安
import sys, glob, os, numpy as np
from PIL import Image
D = sys.argv[1]
def st(p, base=None):
    a = np.asarray(Image.open(p).convert("RGB").resize((400, 225 if "shots" in p else 400)), float) / 255
    mx, mn = a.max(2), a.min(2); d = mx - mn + 1e-6; l = (mx + mn) / 2; s = d / (1 - np.abs(2 * l - 1) + 1e-6)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    m = (h >= 250) & (h <= 300) & (s >= .2) & (mx >= .15)
    return m.mean(), float(h[m].mean()) if m.any() else 0
inp = glob.glob(os.path.join(D, "lilac_input.*"))
if inp: f, hh = st(inp[0]); print(f"AI に渡した画: ライラック色の点 {f*100:.1f}%・平均の色相 {hh:.0f} 度")
for p in sorted(glob.glob(os.path.join(D, "shots", "*_近く.jpg"))):
    f, hh = st(p); print(f"{os.path.basename(p)}: ライラック色の点 {f*100:.1f}%・平均の色相 {hh:.0f} 度")
