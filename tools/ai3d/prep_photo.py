# 写真の背景を消し(rembg、MIT)、花瓶とライラックを真ん中に寄せて 512×512 の灰色の背景に置く(TripoSR の例と同じ置き方: 物が画の 85%)
import sys, os, numpy as np
from PIL import Image
from rembg import remove
O = sys.argv[1]; im = Image.open(os.path.join(O, "photo.jpg")).convert("RGB")
a = remove(im); a.save(os.path.join(O, "photo_cut.png"))
al = np.asarray(a)[..., 3]; ys, xs = np.where(al > 20)
c = a.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)); s = int(max(c.size) / .85)
bg = Image.new("RGBA", (s, s), (127, 127, 127, 255)); bg.alpha_composite(c, ((s - c.width) // 2, (s - c.height) // 2))
bg.convert("RGB").resize((512, 512)).save(os.path.join(O, "lilac_input.png")); print("物の大きさ", c.size)
