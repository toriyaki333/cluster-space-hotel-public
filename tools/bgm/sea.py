# 澄んだ作曲AIの曲に「海っぽさ」を戻す候補を作る(2026-12-23 指示 20261223051300215 本人「海っぽさ消えたなぁ」)。
#   見当: 前の曲のこもった音が水の中のように聞こえていて、澄ませた時にそれも消えた。こもらせずに(2〜4 kHz の線と 1.1 kHz のキーンの線を守って)水の感じを足す。
#   reverb: 長めの響き(aecho の 6 つの反射、最長 520 ms)と、ゆっくり揺れる重ね(chorus、約 0.13・0.19 Hz)= 水の揺らぎ
#   waves : 低い所に小さく波の音を重ねる。波の音は自分で作る(白い雑音を 500 Hz で低域通過し、約 11 秒の周期でふくらませる)ので、使う権利の問題が無い
#   つなぎ目: 響きは曲を 3 回並べて真ん中を切り出し、揺れと波の周期はループの長さで割り切れる値にして、ループの頭と終わりがつながるようにする
#   どちらも loudness の関門(元の候補より大きくない・音割れ 0・キーンの線・こもりの線)を通らなければ出さない。決めるのは本人(候補として並べるだけ)
# 使い方: python3 tools/bgm/sea.py <元の曲.ogg> <出力フォルダ> <元の候補.ogg>  → <名前>_sea_reverb / _sea_waves の ogg・m4a・json と、listen.py で mp3・index.html
import json, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loudness import measure, ok, band_peaks, ok_band
SR = 44100

def read(p):
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
    return x.reshape(-1, 2).copy()

def write_wav(p, y):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", p], input=y.astype(np.float32).tobytes(), check=True)

def finish(wav, head, ref):
    m = measure(wav); gain = min(ref["lufs"] - 2 - m["lufs"], ref["true_peak_db"] - 1.5 - m["true_peak_db"]); ogg = head + ".ogg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-af", f"volume={gain:.2f}dB", "-c:a", "libvorbis", "-q:a", "6", ogg], check=True)
    m = measure(ogg); b = band_peaks(ogg); m.update(b, gain_db=round(gain, 2)); bad = ok(m, ref) + ok_band(b)
    if bad: os.remove(ogg)
    else: subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ogg, "-c:a", "aac", "-b:a", "256k", head + ".m4a"], check=True)
    json.dump({**m, "外した理由": bad}, open(head + ".json", "w"), ensure_ascii=False, indent=1); print(os.path.basename(head), m, bad)
    return bad

def main(src, out, refp):
    os.makedirs(out, exist_ok=True); ref = measure(refp); name = os.path.splitext(os.path.basename(src))[0]
    x = read(src); n = len(x); L = n / SR; tmp = os.path.join(out, "_tmp")
    # ① 響き＋揺れ: 3 回並べて響きをかけ、真ん中を切り出す(頭にも前の回の響きが乗る)
    s1, s2 = round(L * 0.13) / L, round(L * 0.19) / L   # 揺れの速さ(Hz)。ループの長さの間にちょうど整数回まわる
    write_wav(tmp + "3.wav", np.concatenate([x, x, x]))
    af = ("aecho=0.85:0.75:60|120|190|280|390|520:0.32|0.26|0.21|0.16|0.11|0.07,"
          f"chorus=0.7:0.85:35|50:0.35|0.28:{s1:.4f}|{s2:.4f}:2|2.5")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp + "3.wav", "-af", af, "-c:a", "pcm_f32le", tmp + "r.wav"], check=True)
    y = read(tmp + "r.wav")[n:2 * n]; write_wav(tmp + "r1.wav", y); bad1 = finish(tmp + "r1.wav", os.path.join(out, name + "_sea_reverb"), ref)
    # ② 低い波: 白い雑音 → 400 Hz の低域通過(2 回)→ 約 11 秒の周期でふくらむ。頭と終わりを 3 秒重ねてループにする
    rng = np.random.default_rng(215); xf = 3 * SR
    noise = rng.standard_normal((n + xf, 2)).astype(np.float32); write_wav(tmp + "n.wav", noise * 0.1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp + "n.wav", "-af", "lowpass=f=500,lowpass=f=500,highpass=f=40", "-c:a", "pcm_f32le", tmp + "n2.wav"], check=True)
    w = read(tmp + "n2.wav"); loop = w[:n].copy(); r = np.linspace(0, 1, xf)[:, None]; loop[:xf] = loop[:xf] * r + w[n:n + xf] * (1 - r)
    k = max(1, round(L / 11)); t = np.arange(n) / SR; swell = (0.55 + 0.45 * np.sin(2 * np.pi * k * t / L)) ** 2   # ループの間に k 回の波
    wave = loop * swell[:, None]
    rms = lambda a: float(np.sqrt((a ** 2).mean()) + 1e-9)
    wave *= (rms(x) * 10 ** (-11 / 20)) / rms(wave)   # 曲より 11 dB 小さく(下に小さく。16 dB では曲のベースに埋もれて帯の数がほぼ変わらなかった)
    write_wav(tmp + "w1.wav", x + wave); bad2 = finish(tmp + "w1.wav", os.path.join(out, name + "_sea_waves"), ref)
    for f in os.listdir(out):
        if f.startswith("_tmp"): os.remove(os.path.join(out, f))
    if not (bad1 and bad2):
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "listen.py"), out, "海っぽさを戻した候補(聞く用)"], check=True, env={**os.environ, "LISTEN_BITRATE": "256k"})
    return bad1, bad2

if __name__ == "__main__":
    b1, b2 = main(*sys.argv[1:4]); sys.exit(1 if (b1 and b2) else 0)
