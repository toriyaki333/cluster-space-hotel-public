# 作曲AIの曲のキーン(細い高い山)だけを細く削る(2026-12-22 指示 20261222213500212「高い音抑えてくれない？」・20261222222100213)。
# 00212 で入れた広く下げる形(highshelf 900Hz -12dB・lowpass 3000Hz)は、音がこもって「古いスピーカーから出た音」になったのでやめた。
# 削り方: loudness.band_peaks が見つけた山の周波数だけを、幅の狭い(Q 6、約 1/4 オクターブ)ノッチで 4 dB ずつ深く削り、上限(TONE_MAX)以下で止める。
#   ほかの帯には触らない。最後に元の候補(月の光)より 2 dB 小さく、山 1.5 dB 下にそろえる。こもった曲は削っても通らない(こもりの線で止まる)。
# 使い方: python3 tools/bgm/soften.py 元の音 出力の頭(拡張子なし) 元の候補.ogg  → 頭.ogg / .m4a と、listen.py で .mp3・index.html。通らなければ exit 1
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loudness import measure, ok, band_peaks, ok_band, TONE_MAX

def soften(src, head, ref):
    b0 = band_peaks(src); hz = b0["tone_hz"]; tmp = head + ".tmp.wav"
    # 始めの深さ: 上限を超えた分の約 3 倍(ai_lounge は 3.2 dB 超えに 12 dB 要った)を 4 dB 刻みに。足りなければ 4 dB ずつ深く、24 dB まで
    g0 = 0 if b0["tone_db"] <= TONE_MAX else min(24, 4 * -(-int((b0["tone_db"] - TONE_MAX) * 3) // 4))
    for g in range(g0, 25, 4):
        af = f"equalizer=f={hz}:t=q:w=6:g=-{g}" if g else "anull"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", af, "-ar", "44100", "-c:a", "pcm_f32le", tmp], check=True)
        m = measure(tmp); gain = min(ref["lufs"] - 2 - m["lufs"], ref["true_peak_db"] - 1.5 - m["true_peak_db"])
        ogg = head + ".ogg"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"volume={gain:.2f}dB", "-c:a", "libvorbis", "-q:a", "6", ogg], check=True)
        m = measure(ogg); b = band_peaks(ogg); m.update(b, notch_hz=hz, notch_db=g, gain_db=round(gain, 2)); bad = ok(m, ref) + ok_band(b)
        print(os.path.basename(head), g, m, bad)
        if b["tone_db"] <= TONE_MAX or not bad: break
    os.remove(tmp)
    if bad: os.remove(ogg)   # 関門で止まった曲の音は残さない(聞く用の mp3 も無いまま push され、自己テストの聞く用の見張りで止まった、00213)。記録は ai.json に残る
    if not bad and not os.environ.get("SOFTEN_FAST"):   # 自己テストは ogg だけ(時間の上限 60 秒)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ogg, "-c:a", "aac", "-b:a", "256k", head + ".m4a"], check=True)
    return m, bad

if __name__ == "__main__":
    m, bad = soften(sys.argv[1], sys.argv[2], measure(sys.argv[3]))
    json.dump({**m, "外した理由": bad}, open(sys.argv[2] + ".json", "w"), ensure_ascii=False, indent=1)
    if not bad and not os.environ.get("SOFTEN_FAST"):   # 聞く用の mp3 と index.html(iPhone は ogg を鳴らせない、00197)
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "listen.py"), os.path.dirname(os.path.abspath(sys.argv[2])), "作曲AIの曲(聞く用)"], check=True, env={**os.environ, "LISTEN_BITRATE": "256k"})
    sys.exit(1 if bad else 0)
