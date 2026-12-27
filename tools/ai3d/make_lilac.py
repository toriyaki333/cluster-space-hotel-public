# 花瓶のライラックを、無料で登録の要らない AI で作る(2026-12-27 指示 20261227115600258 本人「ライラックも改善しろ」・00229「AIと3ディーモデルでネットで探していいやつ作らせてや」「君が1から作る！のはやめとき」)。
# ① 画: FLUX.1-schnell(Apache-2.0、https://huggingface.co/black-forest-labs/FLUX.1-schnell)の Hugging Face の公開 Space で、白い背景の花瓶のライラックの画を作る
# ② 形: TRELLIS(MIT、https://github.com/microsoft/TRELLIS)の公開 Space(trellis-community/TRELLIS)で、その画から glb を作る
# どちらもログインもお金も使わない(gradio_client で公開 Space を呼ぶだけ)。Space の受け口が変わっても止まって分かるよう、受け口の一覧(view_api)を残す
# 使い方: python3 tools/ai3d/make_lilac.py 出力フォルダ
import os, sys, shutil, json, traceback
from gradio_client import Client, handle_file
O = sys.argv[1]; os.makedirs(O, exist_ok=True); log = open(os.path.join(O, "ai_log.txt"), "w", encoding="utf-8")
def L(*a): print(*a); print(*a, file=log); log.flush()
PROMPT = os.environ.get("LILAC_PROMPT", "a small bouquet of purple lilac flowers (Syringa vulgaris), dense cone-shaped clusters of tiny four-petal lavender blossoms with a few green heart-shaped leaves, in a small clear glass vase, single object centered, isolated on plain white background, studio product photo, soft even light")
L("画の文:", PROMPT)
fx = Client("black-forest-labs/FLUX.1-schnell")
try: L("FLUX の受け口:", fx.view_api(return_format="str", print_info=False)[:1500])
except Exception as e: L("FLUX view_api:", e)
img, seed = fx.predict(PROMPT, 7, False, 1024, 1024, 4, api_name="/infer")
shutil.copy(img, os.path.join(O, "lilac_input.webp")); L("画:", img, "seed", seed)
tr = Client("trellis-community/TRELLIS")
api = tr.view_api(return_format="dict", print_info=False); names = list(api.get("named_endpoints", {}).keys()); L("TRELLIS の受け口:", names)
try:
    if "/start_session" in names: tr.predict(api_name="/start_session")
    src = handle_file(os.path.join(O, "lilac_input.webp"))
    if "/preprocess_image" in names: src = handle_file(tr.predict(src, api_name="/preprocess_image"))
    p = api["named_endpoints"]["/image_to_3d"]["parameters"]; L("image_to_3d の引数:", [x.get("parameter_name") for x in p])
    kw = {"image": src}
    for x in p:
        n = x.get("parameter_name")
        if n in ("multiimages",): kw[n] = []
        elif n == "seed": kw[n] = 1
        elif n == "randomize_seed": kw[n] = False
        elif n not in kw and x.get("parameter_has_default"): continue
    r = tr.predict(**kw, api_name="/image_to_3d"); L("image_to_3d:", str(r)[:300])
    q = api["named_endpoints"]["/extract_glb"]["parameters"]; L("extract_glb の引数:", [x.get("parameter_name") for x in q])
    g = tr.predict(**({"mesh_simplify": 0.95, "texture_size": 1024}), api_name="/extract_glb"); L("extract_glb:", str(g)[:300])
    gl = g[1] if isinstance(g, (list, tuple)) else g
    gl = gl.get("value", gl) if isinstance(gl, dict) else gl
    shutil.copy(gl, os.path.join(O, "lilac_ai.glb")); L("glb:", os.path.getsize(os.path.join(O, "lilac_ai.glb")) // 1024, "KB")
except Exception:
    L("止まった:\n" + traceback.format_exc()); sys.exit(1)
