# v43→v44: Unity の後処理前の HDR(docs/debug/ci/*/NN_hdr.f16.gz、ある場所を全部)に、見本の後処理(refpost.py)と PPv2 のにじみ(ppbloom.py)を当て、
# PPv2 の設定のうち見本の画に一番近い物を探す。使い方: python3 -I tools/postfit/fit.py docs/debug/ci/2026-12-14-431525f-r32
# 出どころ: 見本 index.html 1694行(UnrealBloomPass .6・.85・.78)・145行(ACES 露出 .66)・1696〜1699行(仕上げ)・1807行(ロビー .88)、
#          three 0.160 UnrealBloomPass.js・LuminosityHighPassShader.js・tonemapping_pars_fragment.glsl.js、
#          PPv2 3.5.4 Colors.hlsl QuadraticThreshold・Bloom.cs:164(段の数)・Bloom.cs:212(強さ = 2^(強さ/10)−1)
import sys, os, itertools, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refpost, ppbloom
# v46: ひざ(softKnee)は .1 のまま(2F〜 の後処理がひざを上書きしないので、変えると 2F〜 にも効く)。HDR のある場所を全部使う
D = sys.argv[1]; H = {}; T = {}; KNEE = [.1] if '--knee01' in sys.argv else [0., .05, .1, .2]
for v in sorted(f[:2] for f in os.listdir(D) if f.endswith('_hdr.f16.gz')):
    h = np.clip(np.nan_to_num(refpost.load(f'{D}/{v}_hdr.f16.gz')), 0, 60); H[v] = h; T[v] = refpost.ref_chain(h)[0].astype(np.float32)
def score(p):
    s = []
    for v in H:
        b, _ = ppbloom.bloom_pp(H[v], intensity=p[2], thr_lin=p[0], knee=p[1], diffusion=p[3])
        s.append(np.abs(refpost.ref_chain(H[v], bloom=b)[0].astype(np.float32) - T[v]).mean())
    return np.mean(s), s
print('今の設定(しきい値 .78・ひざ .1・強さ 4.5・広がり 7):', np.round(score((.78, .1, 4.5, 7))[1], 2))
res = sorted((score(p), p) for p in itertools.product([.74, .78, .82], KNEE, [4.5, 5, 6, 7], [9, 10]))
for (m, s), p in res[:5]: print('しきい値(線形)・ひざ・強さ・広がり', p, '平均の差', round(m, 2), np.round(s, 2))
