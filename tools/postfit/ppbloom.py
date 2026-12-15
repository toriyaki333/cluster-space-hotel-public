# PPv2 3.x の Bloom(Bloom.cs・Bloom.shader・Colors.hlsl QuadraticThreshold)の近い写し
import numpy as np
from refpost import down
def tent(x, s):
    # 3×3 テント(1,2,1)、間隔 s テクセル(双線形で読む)
    def sh(a, d, ax):
        n = a.shape[ax]; c = np.arange(n) + d; c = np.clip(c, 0, n - 1); i0 = np.floor(c).astype(int); i1 = np.minimum(i0 + 1, n - 1); f = c - i0
        sl = [slice(None)] * 3
        A = np.take(a, i0, axis=ax); B = np.take(a, i1, axis=ax); fs = [None] * 3; fs[ax] = slice(None)
        return A * (1 - f)[tuple(fs)] + B * f[tuple(fs)]
    y = (sh(x, -s, 0) + 2 * x + sh(x, s, 0)) / 4
    return (sh(y, -s, 1) + 2 * y + sh(y, s, 1)) / 4
def ds13(x, h, w):
    # 13 タップの縮小 ≈ 半分に縮めて軽くぼかす
    return tent(down(x, h, w), .5)
def bloom_pp(hdr, intensity=4.5, thr_lin=.78, knee=.1, diffusion=7, clampv=65472.):
    H, W, _ = hdr.shape; tw, th = W // 2, H // 2
    s = max(tw, th); logh = np.log2(s) + min(diffusion, 10) - 10; li = int(np.floor(logh)); it = max(1, min(li, 16)); ss = .5 + logh - li
    kn = thr_lin * knee + 1e-5; cx, cy, cz = thr_lin - kn, kn * 2, .25 / kn
    pre = np.minimum(ds13(hdr, th, tw), clampv)
    br = pre.max(2); rq = np.clip(br - cx, 0, cy); rq = cz * rq * rq
    pre = pre * (np.maximum(rq, br - thr_lin) / np.maximum(br, 1e-4))[..., None]
    mips = [pre]
    for i in range(1, it):
        h, w = mips[-1].shape[:2]; mips.append(ds13(mips[-1], max(1, h // 2), max(1, w // 2)))
    up = mips[-1]
    for i in range(it - 2, -1, -1):
        h, w = mips[i].shape[:2]; up = tent(down(up, h, w), ss) + mips[i]
    b = tent(down(up, H, W), ss)   # Uber の UpsampleTent(縮尺は近い写し)
    return b * (2 ** (intensity / 10) - 1), dict(iterations=it, sampleScale=round(ss, 2))
