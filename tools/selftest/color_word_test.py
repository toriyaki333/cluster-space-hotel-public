# color_check.py の言葉: 彩度が低い色を「青」と言わない(2026-12-27 本人「これが青？」)
import sys; sys.path.insert(0, sys.argv[1] + "/tools/models"); from color_check import color_word
T = [((233, .32, .60), "灰色がかった青"), ((230, .08, .85), "白"), ((230, .08, .5), "灰"), ((225, .72, .75), "青"), ((55, .7, .8), "黄"),
     ((262, .45, .6), "青紫"), ((281, .4, .6), "紫"), ((320, .5, .6), "赤紫"), ((230, .6, .1), "黒")]
bad = [f"{a} → {color_word(*a)}(思っていたのは {w})" for a, w in T if color_word(*a) != w]
print("色の言葉: " + ("ok" if not bad else "だめ " + " / ".join(bad))); sys.exit(1 if bad else 0)
