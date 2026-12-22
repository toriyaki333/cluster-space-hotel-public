# BGM のうるささと高い音を測る物差し(2026-12-22 指示 20261222125200204 本人「キーンって感じ」「耳痛かったわぁ」:
#   月の光 ロイヤル A・B・C を、本人が「いいね」と言った元のピアノ候補と高い音・山で比べずに渡した。2 kHz 以上 9.7%(元 0.33%)・音割れ 30〜47)。
# measure: 全体の大きさ(LUFS)・強弱の幅(LRA)・山(true peak dB)・2 kHz と 5 kHz 以上の割合(%)・音割れ(±1 に張り付いた数)
# ok: 元の候補(ref)より高い音(2 kHz 以上)・大きさ・山が上回らず、音割れが 0 の時だけ通す。通らない理由を返す
import re, subprocess
# 作曲AIの曲の高い音の見張り(2026-12-22 指示 20261222213500212「耳が痛いゾ」「高音でキーン」・20261222222100213「おんしつわるい」「古いスピーカーから出た音」)
#   キーン = 細い山: 長い平均のスペクトルで 1〜10 kHz の 1 本の山が、前後 81 本(約 440 Hz)の中央値よりどれだけ高いか(tone_db)。
#     上限 22.7 は本人が「いいね」と言った月の光(docs/bgm/candidates/clairdelune.ogg)の値。元の ai_lounge は 25.8(1108 Hz、高いピアノの連打)。
#   こもり(「古いスピーカー」) = 2〜4 kHz の帯の平均が、ピアノの中の帯 500 Hz〜1 kHz の平均より何 dB 低いか(presence_db)。
#     下限 -33.0 は、本人が「いいね」と言った月の光(-28.2)と、「音質悪い」と言われた ai_lounge(-37.8)のまん中。広く下げた ai_lounge_quiet は -44.8。
#   最初の線(4〜8 kHz・8〜16 kHz を 20〜500 Hz と比べる)は、ウッドベースのあるトリオほど低い帯が大きく出て暗いと出る形で、
#     中の帯と比べると高い帯が月の光と同じ(4〜8 kHz -48.0、月の光 -46.8)の作り直し B を止めてしまった(2026-12-22 00213 の作業中のミス)ので替えた。
TONE_MAX, PRESENCE_MIN = 22.7, -33.0
import numpy as np
SR = 44100

def measure(path):
    o = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    g = lambda k: float(re.findall(k + r":\s+(-?[\d.]+)", o)[-1])
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
    n = 4096; w = x[:len(x) // n * n].reshape(-1, n); P = (np.abs(np.fft.rfft(w * np.hanning(n), axis=1)) ** 2).sum(0); fr = np.fft.rfftfreq(n, 1 / SR)
    return {"lufs": g("I"), "lra": g("LRA"), "true_peak_db": g("Peak"), "hi2k_pct": round(float(P[fr > 2000].sum() / P.sum() * 100), 3),
            "hi5k_pct": round(float(P[fr > 5000].sum() / P.sum() * 100), 4), "clip": int((np.abs(x) >= 0.999).sum())}

def _mono(path):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)

def band_peaks(path):
    x = _mono(path)
    n = 8192; w = x[:len(x) // n * n].reshape(-1, n); P = np.abs(np.fft.rfft(w * np.hanning(n), axis=1)) ** 2; fr = np.fft.rfftfreq(n, 1 / SR)
    S = 10 * np.log10(P.mean(0) + 1e-15); k = 81
    med = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(S, k // 2, mode="edge"), k), axis=1)
    sel = (fr > 1000) & (fr < 10000); r = (S - med)[sel]; i = int(np.argmax(r))
    n = 4096; w = x[:len(x) // n * n].reshape(-1, n); P = np.abs(np.fft.rfft(w * np.hanning(n), axis=1)) ** 2; fr = np.fft.rfftfreq(n, 1 / SR)
    e = P.sum(1); A = P[e > e.max() * 1e-4].mean(0); db = lambda a, b: 10 * np.log10(A[(fr >= a) & (fr < b)].mean() + 1e-20)
    return {"tone_db": round(float(r[i]), 1), "tone_hz": int(np.fft.rfftfreq(8192, 1 / SR)[sel][i]), "presence_db": round(float(db(2000, 4000) - db(500, 1000)), 1)}

def ok_band(b):
    bad = []
    if b["tone_db"] > TONE_MAX: bad.append(f"細い高い山(キーン) {b['tone_hz']} Hz {b['tone_db']} dB > 上限 {TONE_MAX}")
    if b["presence_db"] < PRESENCE_MIN: bad.append(f"こもり 2〜4 kHz {b['presence_db']} dB < 下限 {PRESENCE_MIN}")
    return bad

def world_bgm_ok(path, repo):
    """聞き比べ用に、関門を通らない元の曲をページに載せてよいか: 今ワールドに入っている曲(Assets/SpaceHotel/Audio/bgm_loop.ogg)と同じ中身の時だけ
    (2026-12-22 指示 20261222222400214 本人「1から作ったやつと比べたい」)。mp3 なら隣の ogg で比べる"""
    import hashlib, os
    h = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
    ogg = os.path.splitext(path)[0] + ".ogg"; w = os.path.join(repo, "Assets/SpaceHotel/Audio/bgm_loop.ogg")
    return os.path.exists(ogg) and os.path.exists(w) and h(ogg) == h(w)

def ok(m, ref):
    bad = []
    if m["hi2k_pct"] > ref["hi2k_pct"]: bad.append(f"高い音(2 kHz 以上) {m['hi2k_pct']}% > 元 {ref['hi2k_pct']}%")
    if m["lufs"] > ref["lufs"]: bad.append(f"大きさ {m['lufs']} LUFS > 元 {ref['lufs']}")
    if m["true_peak_db"] > ref["true_peak_db"]: bad.append(f"山 {m['true_peak_db']} dB > 元 {ref['true_peak_db']}")
    if m["clip"]: bad.append(f"音割れ {m['clip']} か所")
    return bad
