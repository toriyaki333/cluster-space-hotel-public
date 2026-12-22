# BGM のうるささと高い音を測る物差し(2026-12-22 指示 20261222125200204 本人「キーンって感じ」「耳痛かったわぁ」:
#   月の光 ロイヤル A・B・C を、本人が「いいね」と言った元のピアノ候補と高い音・山で比べずに渡した。2 kHz 以上 9.7%(元 0.33%)・音割れ 30〜47)。
# measure: 全体の大きさ(LUFS)・強弱の幅(LRA)・山(true peak dB)・2 kHz と 5 kHz 以上の割合(%)・音割れ(±1 に張り付いた数)
# ok: 元の候補(ref)より高い音(2 kHz 以上)・大きさ・山が上回らず、音割れが 0 の時だけ通す。通らない理由を返す
import re, subprocess
import numpy as np
SR = 44100

def measure(path):
    o = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    g = lambda k: float(re.findall(k + r":\s+(-?[\d.]+)", o)[-1])
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
    n = 4096; w = x[:len(x) // n * n].reshape(-1, n); P = (np.abs(np.fft.rfft(w * np.hanning(n), axis=1)) ** 2).sum(0); fr = np.fft.rfftfreq(n, 1 / SR)
    return {"lufs": g("I"), "lra": g("LRA"), "true_peak_db": g("Peak"), "hi2k_pct": round(float(P[fr > 2000].sum() / P.sum() * 100), 3),
            "hi5k_pct": round(float(P[fr > 5000].sum() / P.sum() * 100), 4), "clip": int((np.abs(x) >= 0.999).sum())}

def ok(m, ref):
    bad = []
    if m["hi2k_pct"] > ref["hi2k_pct"]: bad.append(f"高い音(2 kHz 以上) {m['hi2k_pct']}% > 元 {ref['hi2k_pct']}%")
    if m["lufs"] > ref["lufs"]: bad.append(f"大きさ {m['lufs']} LUFS > 元 {ref['lufs']}")
    if m["true_peak_db"] > ref["true_peak_db"]: bad.append(f"山 {m['true_peak_db']} dB > 元 {ref['true_peak_db']}")
    if m["clip"]: bad.append(f"音割れ {m['clip']} か所")
    return bad
