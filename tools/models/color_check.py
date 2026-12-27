# 色を言う時は測った数で言う(2026-12-27 本人「これが青？」: 灰色がかった白の飲み物を「青白」と言った)。
# 画の中の箱(tools/models/table_set.js が書く *_箱.json の drink など)の真ん中(横 5 割・縦 6 割、まわりの机や空を入れないため)の点の
# 色相・彩度(HSV)・明るさの中央値を出し、color_word で言葉にする。彩度が .15 より低ければ白・灰・黒、.35 より低ければ「灰色がかった〜」と言う
# 使い方: python3 color_check.py 画.jpg 箱.json [名前]   /   import して color_word(色相, 彩度, 明るさ)
import sys, json, colorsys
def color_word(h, s, v):
    if v < .15: return "黒"
    if s < .15: return "白" if v >= .7 else "灰"
    n = ("赤" if h < 15 or h >= 335 else "橙" if h < 45 else "黄" if h < 70 else "緑" if h < 160 else "水色" if h < 200 else "青" if h < 250
         else "青紫" if h < 270 else "紫" if h < 300 else "赤紫")
    return ("灰色がかった" + n) if s < .35 else n
def measure(img, box):
    from PIL import Image
    im = Image.open(img).convert("RGB"); x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
    c = im.crop((int(x0 + w * .25), int(y0 + h * .2), max(int(x0 + w * .25) + 1, int(x1 - w * .25)), max(int(y0 + h * .2) + 1, int(y1 - h * .2))))
    b = c.tobytes(); px = [colorsys.rgb_to_hsv(b[i] / 255, b[i + 1] / 255, b[i + 2] / 255) for i in range(0, len(b), 3)]
    px = [p for p in px if p[2] >= .2] or px
    med = lambda a: sorted(a)[len(a) // 2]
    # 色相は 0/360 をまたぐので、彩度のある点の色相を 0〜360 で中央値(赤の近くは見当)
    hh = med([p[0] * 360 for p in px]); ss = med([p[1] for p in px]); vv = med([p[2] for p in px])
    return round(hh), round(ss, 2), round(vv, 2), len(px)
if __name__ == "__main__":
    img, bj = sys.argv[1], sys.argv[2]; nm = sys.argv[3] if len(sys.argv) > 3 else "飲み物"
    boxes = json.load(open(bj, encoding="utf-8")); boxes = boxes.get("drink", []) if isinstance(boxes, dict) else boxes
    if not boxes: print(f"{nm}: 画に写っていない"); sys.exit(1)
    for k, b in enumerate(boxes[:2]):
        h, s, v, n = measure(img, b)
        print(f"{nm}{k + 1}(箱 {b}): 色相 {h} 度・彩度 {s}・明るさ {v}・点 {n} → {color_word(h, s, v)}")
