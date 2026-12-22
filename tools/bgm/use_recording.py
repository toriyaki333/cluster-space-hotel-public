# 見つけた本物の演奏の録音を全曲取り、本人が「いいね」と言った元のピアノ候補(docs/bgm/candidates/clairdelune.ogg)より
# 高い音・大きさ・山が上回らず音割れの無い形に仕上げる道具(2026-12-22 指示 20261222135700205)。
#   音量は伸び縮みさせず 1 つの倍率で元より 2 dB 小さく・山は元より 1.5 dB 下に。高い音が元より多ければ低域通過を下げて作り直す(なし → 1500 Hz)。
#   出力: <出力>/<名前>.mp3(256k、聞く用)・README.md(出典と作者の表記、変えた所、数)。ogg(ワールド用)は選ばれるまで /tmp に置く
# 使い方(GitHub の機械で): python3 tools/bgm/use_recording.py tools/bgm/use.txt <出力フォルダ>
import json, os, subprocess, sys, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); R = os.path.dirname(os.path.dirname(HERE))
from loudness import measure, ok
LST, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); TMP = "/tmp/use"; os.makedirs(TMP, exist_ok=True)
REFM = measure(os.path.join(R, "docs/bgm/candidates/clairdelune.ogg")); UA = {"User-Agent": "space-hotel-bgm/1.0 (world build tool)"}
rows, res = [], {"元のピアノ候補": REFM}
for l in open(LST, encoding="utf-8"):
    if not l.strip() or l.startswith("#"): continue
    name, url, lic, label, credit = [x.strip() for x in l.split("|", 4)]
    raw = os.path.join(TMP, name + ".src"); open(raw, "wb").write(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300).read())
    wav = os.path.join(TMP, name + ".wav"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-ar", "44100", "-ac", "2", "-c:a", "pcm_f32le", wav], check=True)
    for cut in (None, 6000, 4500, 3500, 2800, 2200, 1800, 1500):
        af = "" if cut is None else f"lowpass=f={cut},lowpass=f={cut},"
        eq = os.path.join(TMP, name + "_eq.wav"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-af", (af or "anull,").rstrip(","), "-c:a", "pcm_f32le", eq], check=True)
        m = measure(eq); gain = min(REFM["lufs"] - 2 - m["lufs"], REFM["true_peak_db"] - 1.5 - m["true_peak_db"])
        ogg = os.path.join(TMP, name + ".ogg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", eq, "-af", f"volume={gain:.2f}dB", "-c:a", "libvorbis", "-q:a", "7", ogg], check=True)
        m = measure(ogg); m["lowpass_hz"] = cut; m["gain_db"] = round(gain, 2); bad = ok(m, REFM); print(name, cut, m, bad)
        if not bad: break
    res[name] = {**m, "label": label, "license": lic, "credit": credit, "外した理由": bad}
    if not bad: rows.append((name, label, lic, credit, m))
json.dump(res, open(os.path.join(OUT, "use.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
md = ["# 本物の演奏の録音(聞く用、指示 20261222135700205)\n", "| 名前 | 中身 |", "|---|---|"] + [f"| {n} | {lb} |" for n, lb, *_ in rows]
md += ["", "## 出典と作者の表記(CC BY は表記が要る)", ""] + [f"- {n}: {c}。変えた所: 音量を {m['gain_db']} dB" + (f"、{m['lowpass_hz']} Hz より上を弱めた" if m["lowpass_hz"] else "") for n, lb, lic, c, m in rows]
md += ["", "## うるささと高い音(元のピアノ候補と比べる)", "", "| 物 | LUFS | 山 dB | 2 kHz 以上 % | 音割れ |", "|---|---|---|---|---|"] + [f"| {k} | {v['lufs']} | {v['true_peak_db']} | {v['hi2k_pct']} | {v['clip']} |" for k, v in res.items()]
open(os.path.join(TMP, "README.md"), "w", encoding="utf-8").write("\n".join(md[:3 + len(rows)]) + "\n"); open(os.path.join(OUT, "README.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
print("\n".join(md))
if not rows: sys.exit("元の候補以下に仕上げられた録音が無い")
# 本人に聞かせる用の mp3(256k)と index.html(指示 20261222081900197)
os.environ["LISTEN_BITRATE"] = "256k"; subprocess.run([sys.executable, os.path.join(HERE, "listen.py"), TMP, "月の光 本物の演奏(聞く用)", OUT], check=True)
