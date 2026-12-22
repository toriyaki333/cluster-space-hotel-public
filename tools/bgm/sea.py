# 澄んだ作曲AIの曲に「海っぽさ」を戻す候補を作る(2026-12-23 指示 20261223051300215 本人「海っぽさ消えたなぁ」)。
#   見当: 前の曲のこもった音が水の中のように聞こえていて、澄ませた時にそれも消えた。こもらせずに(2〜4 kHz の線と 1.1 kHz のキーンの線を守って)水の感じを足す。
#   reverb: 長めの響き(aecho の 6 つの反射、最長 520 ms)と、ゆっくり揺れる重ね(chorus、約 0.13・0.19 Hz)= 水の揺らぎ
#   waves : 低い所に小さく波の音を重ねる。波の音は自分で作る(白い雑音を 500 Hz で低域通過し、約 11 秒の周期でふくらませる)ので、使う権利の問題が無い
#   つなぎ目: 響きは曲を 3 回並べて真ん中を切り出し、揺れと波の周期はループの長さで割り切れる値にして、ループの頭と終わりがつながるようにする
#   どちらも loudness の関門(元の候補より大きくない・音割れ 0・キーンの線・こもりの線)を通らなければ出さない。決めるのは本人(候補として並べるだけ)
# 2026-12-23 指示 20261223062000216 本人「最初にいいねって言ったやつに対して海っぽくして」: 元を今ワールドに入っている ai_lounge にする形。
#   SEA_WORLD_BASE=1: 元が今ワールドの曲(bgm_loop.ogg と中身が同じ)の時だけ、こもりの線を見ない(元の曲が線より下)。違う曲なら止める
#   キーン(細い山)は先に山の周波数だけ Q6 のノッチで削り、上限以下にしてから足す(広く下げない)
#   SEA_WAVE_DB: 波の大きさ(曲の音量からの dB、既定 -11)。SEA_WAVE_LP: 波の低域通過(Hz、既定 500)
# 使い方: [SEA_WORLD_BASE=1 SEA_WAVE_DB=-6 SEA_WAVE_LP=900] python3 tools/bgm/sea.py <元の曲.ogg> <出力フォルダ> <元の候補.ogg>  → <名前>_sea_reverb / _sea_waves の ogg・m4a・json と、listen.py で mp3・index.html
import json, math, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loudness import measure, ok, band_peaks, ok_band, level_gain, world_bgm_ok, TONE_LIMIT
SR = 44100

def read(p):
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
    return x.reshape(-1, 2).copy()

def write_wav(p, y):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", p], input=y.astype(np.float32).tobytes(), check=True)

# 00218: SEA_ONLY=reverb で響きの版だけ作る(波など音を足す形はやめた)、SEA_CHORUS="減り|減り:深さ|深さ" で揺れを控えめに、SEA_SUFFIX で名前の後ろ
ONLY_V = os.environ.get("SEA_ONLY", ""); CHO = os.environ.get("SEA_CHORUS", "0.35|0.28:2|2.5"); SUF = os.environ.get("SEA_SUFFIX", "")
WB = bool(os.environ.get("SEA_WORLD_BASE")); WDB = float(os.environ.get("SEA_WAVE_DB", "-11")); WLP = int(os.environ.get("SEA_WAVE_LP", "500"))

def finish(wav, head, ref):
    # 足した後にも細い山を見て、上限を超えていれば山の所だけ細く削る(響きが重なると別の音 1049 Hz が山になった、00216)。4 か所まで
    for _ in range(6):
        b = band_peaks(wav)
        if b["tone_db"] <= TONE_LIMIT: break
        g = min(24, max(2, 4 * math.ceil((b["tone_db"] - TONE_LIMIT) * 3 / 4)))   # 超えた分が小さい時も 2 dB は削る(0 dB でくり返さない)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-af", f"equalizer=f={b['tone_hz']}:t=q:w=6:g=-{g}", "-c:a", "pcm_f32le", wav + ".n.wav"], check=True)
        os.replace(wav + ".n.wav", wav); print(f"キーン(足した後): {b['tone_hz']} Hz を {g} dB 細く削った")
    # -30 LUFS・-3 dBTP へ音量を下げるだけ(00217)
    m = measure(wav); gain = level_gain(m); ogg = head + ".ogg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-af", f"volume={gain:.2f}dB", "-c:a", "libvorbis", "-q:a", "6", ogg], check=True)
    m = measure(ogg); b = band_peaks(ogg); m.update(b, gain_db=round(gain, 2)); bad = ok(m, ref) + ok_band(b, skip_presence=WB); m["base_world"] = WB
    if bad: os.remove(ogg)
    else: subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ogg, "-c:a", "aac", "-b:a", "256k", head + ".m4a"], check=True)
    json.dump({**m, "外した理由": bad}, open(head + ".json", "w"), ensure_ascii=False, indent=1); print(os.path.basename(head), m, bad)
    return bad

def main(src, out, refp):
    os.makedirs(out, exist_ok=True); ref = measure(refp); name = os.path.splitext(os.path.basename(src))[0]
    # 00219: 今の曲と同じ指示文に楽器を足して作った素の音(作曲AIの道具の ai.json に like1 がある物)も、今の曲と同じ扱いでこもりの線を見ない
    sj = os.path.join(os.path.dirname(os.path.abspath(src)), "ai.json")
    like1 = os.path.exists(sj) and any(isinstance(v, dict) and v.get("like1") for v in json.load(open(sj, encoding="utf-8")).values())
    if WB and not like1 and not world_bgm_ok(src, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))): sys.exit(f"止める: {src} は今ワールドに入っている曲と中身が違う(SEA_WORLD_BASE は今の曲か、同じ指示文に楽器を足した曲だけ)")
    tmp = os.path.join(out, "_tmp"); b0 = band_peaks(src)
    if b0["tone_db"] > TONE_LIMIT:   # キーンは山の周波数だけ細く削る(soften.py と同じ深さの決め方)
        for g in range(min(24, 4 * -(-int((b0["tone_db"] - TONE_LIMIT) * 3) // 4)), 25, 4):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", f"equalizer=f={b0['tone_hz']}:t=q:w=6:g=-{g}", "-ar", str(SR), "-c:a", "pcm_f32le", tmp + "notch.wav"], check=True)
            if band_peaks(tmp + "notch.wav")["tone_db"] <= TONE_LIMIT: break
        print(f"キーン: {b0['tone_hz']} Hz を {g} dB 細く削った"); src2 = tmp + "notch.wav"
    else: src2 = src
    x = read(src2); n = len(x); L = n / SR
    # ① 響き＋揺れ: 3 回並べて響きをかけ、真ん中を切り出す(頭にも前の回の響きが乗る)
    s1, s2 = round(L * 0.13) / L, round(L * 0.19) / L   # 揺れの速さ(Hz)。ループの長さの間にちょうど整数回まわる
    write_wav(tmp + "3.wav", np.concatenate([x, x, x]))
    af = ("aecho=0.85:0.75:60|120|190|280|390|520:0.32|0.26|0.21|0.16|0.11|0.07,"
          f"chorus=0.7:0.85:35|50:{CHO.split(':')[0]}:{s1:.4f}|{s2:.4f}:{CHO.split(':')[1]}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp + "3.wav", "-af", af, "-c:a", "pcm_f32le", tmp + "r.wav"], check=True)
    y = read(tmp + "r.wav")[n:2 * n]; write_wav(tmp + "r1.wav", y); bad1 = finish(tmp + "r1.wav", os.path.join(out, name + "_sea_reverb" + SUF), ref)
    if ONLY_V == "reverb":
        for f in os.listdir(out):
            if f.startswith("_tmp"): os.remove(os.path.join(out, f))
        if not bad1: subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "listen.py"), out, "海っぽさの候補(聞く用)"], check=True, env={**os.environ, "LISTEN_BITRATE": "256k"})
        return bad1, bad1
    # ② 低い波: 白い雑音 → 400 Hz の低域通過(2 回)→ 約 11 秒の周期でふくらむ。頭と終わりを 3 秒重ねてループにする
    rng = np.random.default_rng(215); xf = 3 * SR
    noise = rng.standard_normal((n + xf, 2)).astype(np.float32); write_wav(tmp + "n.wav", noise * 0.1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp + "n.wav", "-af", f"lowpass=f={WLP},lowpass=f={WLP},highpass=f=40", "-c:a", "pcm_f32le", tmp + "n2.wav"], check=True)
    w = read(tmp + "n2.wav"); loop = w[:n].copy(); r = np.linspace(0, 1, xf)[:, None]; loop[:xf] = loop[:xf] * r + w[n:n + xf] * (1 - r)
    k = max(1, round(L / 11)); t = np.arange(n) / SR; swell = (0.55 + 0.45 * np.sin(2 * np.pi * k * t / L)) ** 2   # ループの間に k 回の波
    wave = loop * swell[:, None]
    rms = lambda a: float(np.sqrt((a ** 2).mean()) + 1e-9)
    wave *= (rms(x) * 10 ** (WDB / 20)) / rms(wave)   # 曲より 11 dB 小さく(下に小さく。16 dB では曲のベースに埋もれて帯の数がほぼ変わらなかった)
    write_wav(tmp + "w1.wav", x + wave); bad2 = finish(tmp + "w1.wav", os.path.join(out, name + "_sea_waves"), ref)
    for f in os.listdir(out):
        if f.startswith("_tmp"): os.remove(os.path.join(out, f))
    if not (bad1 and bad2):
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "listen.py"), out, "海っぽさを戻した候補(聞く用)"], check=True, env={**os.environ, "LISTEN_BITRATE": "256k"})
    return bad1, bad2

if __name__ == "__main__":
    b1, b2 = main(*sys.argv[1:4]); sys.exit(1 if (b1 and b2) else 0)
