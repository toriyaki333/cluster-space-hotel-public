# 本人に聞かせるページ(再生ボタン付き)を作る道具。元の候補(本人が「いいね」と言った音)より高い音・大きさ・山が上回る版と音割れのある版は
# ページに載せず、理由を出す(2026-12-22 指示 20261222125200204 本人「耳痛かったわぁ」)。載せる物が 1 つも無ければ止まる(終わりの値 1)。
# 使い方: python3 tools/bgm/page_gate.py <元の候補の音> <出力フォルダ> <ページの題> <mp3>=<見出し> ...(上から順に載せる)
#   出力: <出力フォルダ>/index.html・載せた mp3 の写し・gate.json(全部の数と、載せた/外した理由)
import html, json, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loudness import measure, ok, band_peaks, ok_band, world_bgm_ok, level_gain
ref_p, out, title = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(out, exist_ok=True)
ref = measure(ref_p); rows, res = [], {"元の候補": {"file": os.path.basename(ref_p), **ref}}
for a in sys.argv[4:]:
    liked = a.startswith("liked:"); a = a[6:] if liked else a   # liked:<mp3>=見出し は「近い」と言われた候補を比べる用に載せる(00218)。今ワールドの曲が元の物だけ
    now = a.startswith("now:"); a = a[4:] if now else a   # now:<mp3>=見出し は今ワールドに入っている曲を聞き比べ用に載せる(00214)。中身が違えば止める
    p, label = a.split("=", 1); name = os.path.splitext(os.path.basename(p))[0] + ".mp3"; dst = os.path.join(out, name)
    # ページの音は全部 -30 LUFS・一瞬の最大 -3 dBTP へ音量を下げるだけでそろえてから測る(00217 本人「音圧がでかい」「耳痛いわ」)
    m0 = measure(p); g = level_gain(m0); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-af", f"volume={g:.2f}dB", "-c:a", "libmp3lame", "-b:a", "256k", dst + ".tmp.mp3"], check=True)
    # 音割れは元の音で数える(下げた写しでは ±1 に届かず見えなくなる)
    os.replace(dst + ".tmp.mp3", dst); m = measure(dst); m["level_gain_db"] = round(g, 2); m["clip"] = m0["clip"]; m["source_lufs"] = m0["lufs"]; bad = ok(m, ref)
    if now and not world_bgm_ok(p, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))): sys.exit(f"止める: {name} は今ワールドに入っている曲と中身が違うので、聞き比べ用には載せない")
    if liked:
        sj = os.path.splitext(p)[0] + ".json"
        if not (os.path.exists(sj) and json.load(open(sj, encoding="utf-8")).get("base_world") is True): sys.exit(f"止める: {name} は今ワールドの曲が元の候補ではないので、比べる用には載せない")
        label = "比べる用(「近い」と言われた版、音量だけ下げた)：" + label
    if now: label = "今ワールドに入っている曲(比べる用、音量だけ下げた)：" + label
    elif name.startswith("ai_") and not liked:
        sj = os.path.splitext(p)[0] + ".json"; wb = os.path.exists(sj) and json.load(open(sj, encoding="utf-8")).get("base_world") is True   # 今ワールドの曲が元の候補(sea.py の SEA_WORLD_BASE、00216)
        b = band_peaks(dst); m.update(b); bad += ok_band(b, skip_presence=wb)  # 作曲AIの曲は高い音の山も見る(00212)
    res[name] = {**m, "label": label, "載せた": not bad, "外した理由": bad}
    print(("載せる " if not bad else "外す   ") + f"{name}: {m}" + (f" ← {' / '.join(bad)}" if bad else ""))
    if bad: os.remove(dst); continue
    rows.append(f'<div class="s"><h2>{html.escape(label)}</h2><audio controls preload="none" src="{html.escape(name)}"></audio></div>')
json.dump(res, open(os.path.join(out, "gate.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if not rows: sys.exit("載せられる版が無い(全部、元の候補より高い音・大きさ・山が上回るか音割れ)")
page = ('<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{html.escape(title)}</title>\n<meta name="claude:search" content="宇宙ホテルのロビーに流す曲の候補を、その場で再生して聞き比べるページ。夜空のような濃い紺の背景に、曲ごとの再生ボタンが並ぶ。">\n'
        '<style>:root{color-scheme:light dark;--bg:light-dark(#eef0f8,#0b0f24);--ink:light-dark(#141830,#eef0ff);--c:light-dark(#fff,#161b3a);--a:#c9a24a}'
        '*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 system-ui,sans-serif;padding:24px 16px;max-width:680px;margin:0 auto}'
        'h1{font-size:32px;line-height:1.1;margin:0 0 20px}.s{background:var(--c);border-radius:14px;padding:16px;margin:0 0 14px;border-left:4px solid var(--a)}'
        '.s h2{font-size:19px;margin:0 0 10px}audio{width:100%}</style></head><body>\n'
        f'<h1>{html.escape(title)}</h1>\n' + "\n".join(rows) + "\n</body></html>\n")
open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(page)
print(f"ページ: {out}/index.html に {len(rows)} 曲(外した {len(sys.argv) - 4 - len(rows)} 曲)")
