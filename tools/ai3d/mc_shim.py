# TripoSR の torchmcubes の代わり(r4: torchmcubes が GitHub の機械で組めず止まった「KeyError: '__version__'」)。
# scikit-image の marching_cubes(BSD)で同じ形を作る。torchmcubes は頂点を (最後の次元, 真ん中, 最初の次元) の順で返すので、並びを逆にして合わせる
import numpy as np, torch
from skimage.measure import marching_cubes as _mc
def marching_cubes(vol, thr):
    v, f, _, _ = _mc(vol.detach().cpu().numpy(), thr)
    return torch.from_numpy(np.ascontiguousarray(v[:, ::-1])).float(), torch.from_numpy(np.ascontiguousarray(f[:, ::-1])).long()
