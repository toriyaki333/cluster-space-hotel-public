# 作曲AIの曲の高い音を下げる(2026-12-22 指示 20261222213500212 本人「高い音抑えてくれない？」)。
# 下げる形: highshelf 900Hz -12dB・lowpass 3000Hz・acompressor(-30dB 3:1)。1〜2 kHz の山が上限(loudness.BAND12_MAX)を
#   超える間は 1.1 kHz(高いピアノの連打の所)を 1 オクターブ幅で 3 dB ずつ深く削る。最後に元の候補(月の光)より 2 dB 小さく、山 1.5 dB 下にそろえる。
# 使い方: python3 tools/bgm/soften.py 元の音 出力の頭(拡張子なし) 元の候補.ogg  → 頭.ogg / .m4a / .mp3 と測った数を出す。通らなければ exit 1
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loudness import measure, ok, band_peaks, ok_band

BASE = "highshelf=f=900:g=-12,lowpass=f=3000,acompressor=threshold=-30dB:ratio=3:attack=20:release=250"

def soften(src, head, ref):
    for cut in (0, 3, 6, 9, 12, 15):
        af = BASE + (f",equalizer=f=1100:t=o:w=1:g=-{cut}" if cut else "")
        tmp = head + ".tmp.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", af, "-ar", "44100", "-c:a", "pcm_f32le", tmp], check=True)
        m = measure(tmp); gain = min(ref["lufs"] - 2 - m["lufs"], ref["true_peak_db"] - 1.5 - m["true_peak_db"])
        ogg = head + ".ogg"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"volume={gain:.2f}dB", "-c:a", "libvorbis", "-q:a", "6", ogg], check=True)
        m = measure(ogg); b = band_peaks(ogg); m.update(b, cut_1100_db=cut, gain_db=round(gain, 2)); bad = ok(m, ref) + ok_band(b)
        print(os.path.basename(head), cut, m, bad)
        if not bad: break
    os.remove(tmp)
    if bad: return m, bad
    for ext, a in ((".m4a", ["-c:a", "aac", "-b:a", "256k"]), (".mp3", ["-c:a", "libmp3lame", "-b:a", "256k"])):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ogg] + a + [head + ext], check=True)
    return m, bad

if __name__ == "__main__":
    m, bad = soften(sys.argv[1], sys.argv[2], measure(sys.argv[3]))
    json.dump({**m, "外した理由": bad}, open(sys.argv[2] + ".json", "w"), ensure_ascii=False, indent=1)
    sys.exit(1 if bad else 0)
