# 見本の後処理(three 0.160: UnrealBloomPass .6/.85/.78 → OutputPass ACES 露出.66 → sRGB → gradeP)を Unity の HDR に当てる
import sys, gzip, numpy as np
from PIL import Image
def load(fn, W=800, H=450):
    a = np.frombuffer(gzip.open(fn).read(), dtype='<f2').astype(np.float32).reshape(H, W, 3)
    return a[::-1].copy()   # 下の行から → 上から
def down(x, h, w):
    H, W, _ = x.shape
    ys = (np.arange(h) + .5) * H / h - .5; xs = (np.arange(w) + .5) * W / w - .5
    def lin(n, c):
        c = np.clip(c, 0, n - 1); i0 = np.floor(c).astype(int); i1 = np.minimum(i0 + 1, n - 1); return i0, i1, c - i0
    y0, y1, fy = lin(H, ys); x0, x1, fx = lin(W, xs)
    r = x[y0] * (1 - fy)[:, None, None] + x[y1] * fy[:, None, None]
    return r[:, x0] * (1 - fx)[None, :, None] + r[:, x1] * fx[None, :, None]
def blur1(x, k, axis):
    w = np.array([np.exp(-.5 * i * i / (k * k)) for i in range(k)]); w = np.concatenate([w[:0:-1], w]); w /= w.sum()
    pad = [(0, 0)] * 3; pad[axis] = (k - 1, k - 1); p = np.pad(x, pad, mode='edge'); n = x.shape[axis]
    return sum(w[j] * np.take(p, range(j, j + n), axis=axis) for j in range(len(w)))
def bloom_three(hdr, strength=.6, radius=.85, thr=.78):
    H, W, _ = hdr.shape
    l = hdr @ np.array([.299, .587, .114]); t = np.clip((l - thr) / .01, 0, 1); a = t * t * (3 - 2 * t)
    inp = hdr * a[..., None]; mips = []
    for i, k in enumerate([3, 5, 7, 9, 11]):
        h, w = round(H / 2 ** (i + 1)), round(W / 2 ** (i + 1))
        inp = blur1(blur1(down(inp, h, w), k, 1), k, 0); mips.append(inp)
    h0, w0 = mips[0].shape[:2]
    comp = sum((f + (1.2 - 2 * f) * radius) * down(m, h0, w0) for f, m in zip([1, .8, .6, .4, .2], mips)) * strength
    return down(comp, H, W)
IN = np.array([[.59719, .35458, .04823], [.07600, .90834, .01566], [.02840, .13383, .83777]])
OUT = np.array([[1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]])
def aces(c, expo=.66):
    c = c * (expo / .6) @ IN.T; a = c * (c + .0245786) - .000090537; b = c * (.983729 * c + .4329510) + .238081
    return np.clip((a / b) @ OUT.T, 0, 1)
def srgb(c): return np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-9), 1 / 2.4) - .055)
def grade(c, expo=.88):
    H, W, _ = c.shape; c = c * expo; l = (c @ np.array([.299, .587, .114]))[..., None]
    c = np.maximum(l + (c - l) * 1.3, 0); c = np.power(c, 1.4) * 1.72 * np.array([.84, .8, .82])
    v = (np.arange(H)[:, None] + .5) / H; u = (np.arange(W)[None, :] + .5) / W   # vUv: y は下から。対称なので同じ
    q = np.sqrt((u - .5) ** 2 + ((v - .5) * 1.2) ** 2); t = np.clip((q - .85) / (.25 - .85), 0, 1); s = t * t * (3 - 2 * t)
    return np.clip(c * (.68 + .32 * s)[..., None], 0, 1)
def ref_chain(hdr, bloom=None):
    hdr = np.clip(np.nan_to_num(hdr), 0, 60)
    b = bloom_three(hdr) if bloom is None else bloom
    return (grade(srgb(aces(hdr + b))) * 255 + .5).astype(np.uint8), b
if __name__ == '__main__':
    hdr = load(sys.argv[1]); img, b = ref_chain(hdr)
    Image.fromarray(img).save(sys.argv[2], quality=92)
    print('HDR 平均', hdr.mean((0, 1)).round(3), '最大', hdr.max().round(2), ' にじみの平均', b.mean((0, 1)).round(4))
