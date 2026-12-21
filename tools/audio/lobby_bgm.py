# ホテルのロビーらしい BGM を、楽譜(和音の並び)からスクリプトだけで作る(2026-12-20 指示 20261220150600134「もっとホテルのロビーみたいにならんか？」「今はフリー音源すぎる」)。
# 既存の曲はまねない。和音の並び・音の作り(ピアノ風の倍音・ベース・ブラシ)・響きはこのファイルの数字で決まり、同じ数字なら毎回同じ音になる。
# 次のワールドでも使えるように、曲の中身は SONG(テンポ・小節数・和音の並び)だけを変えればよい形にした。
# 使い方: python3 tools/audio/lobby_bgm.py 出力.ogg [出力.wav]   (numpy と ffmpeg が要る)
# くり返しのつなぎ目: 同じ1周を3回続けて鳴らし、真ん中の1周だけを切り出す(前の周の余韻が頭に入り、次の周の頭へ自然につながる)
import json, subprocess, sys, numpy as np

SR = 32000                      # 標本化の速さ(Hz)。BGM なので 32 kHz で足りる(容量を抑える)
SONG = {
    "bpm": 75, "beats": 4,      # ゆったりしたバラード(1小節 3.2 秒)
    # 20 小節 = 64 秒(前の bgm_loop.ogg と同じ長さ)。最後の Ab13 が頭の Dbmaj9 へ戻る
    "chords": ["Dbmaj9", "Cm9", "Bbm9", "Eb13", "Abmaj9", "Dbmaj9", "Gm7b5", "C7b9", "Fm9", "Bb9",
               "Ebmaj9", "Ab13", "Dbmaj9", "Gb13", "Fm9", "Bb13", "Ebm9", "Ab13", "Dbmaj9", "Ab13"],
}
NOTE = {"C": 0, "Db": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "Gb": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}
KIND = {  # 根音からの半音(左手は 3・7 度、右手は 9・13 などの上の音。どれも元の曲から取っていない、ごく普通の和音の形)
    "maj9": ([4, 11], [14, 16, 19]), "m9": ([3, 10], [14, 15, 19]), "9": ([4, 10], [14, 16, 19]),
    "13": ([4, 10], [14, 16, 21]), "m7b5": ([3, 10], [6, 13, 15]), "7b9": ([4, 10], [13, 16, 19]),
}
def parse(c):
    r = c[:2] if len(c) > 1 and c[1] == "b" else c[:1]
    return NOTE[r], c[len(r):]
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)

def piano(f, dur, vel, rng):
    """ピアノ風の音: 倍音を少しずらして重ね(弦の固さ)、高い倍音ほど早く消える。打つ瞬間に少しだけ雑音"""
    n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for k in range(1, 9):
        fk = f * k * (1 + 0.0004 * k * k)
        if fk > SR / 2.2: break
        amp = vel / k ** 1.4; dec = 3.2 / (1 + 0.45 * k) * (220 / max(f, 110)) ** 0.3
        y += amp * np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28)) * np.exp(-t / dec)
    y *= np.minimum(1, t / 0.004)                               # 立ち上がり 4 ms
    y[: int(0.01 * SR)] += rng.normal(0, 0.02 * vel, int(0.01 * SR)) * np.linspace(1, 0, int(0.01 * SR))
    return y

def bass(f, dur, vel):
    """やわらかいベース(指で弾いた低い音): 基音と2倍音、ゆっくり消える"""
    n = int(dur * SR); t = np.arange(n) / SR
    y = vel * (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t)) * np.exp(-t / 1.6)
    return y * np.minimum(1, t / 0.012)

def brush(dur, vel, rng):
    """ブラシ(小さなこする音): 雑音を高い所だけ残して、短く消す"""
    n = int(dur * SR); x = rng.normal(0, 1, n); x = np.diff(np.concatenate([[0], x]))   # 高い所を残す
    return vel * x * np.exp(-np.arange(n) / SR / 0.09)

def render(song, seed=7):
    rng = np.random.default_rng(seed)
    bar = 60 / song["bpm"] * song["beats"]; beat = bar / song["beats"]; L = bar * len(song["chords"])
    N = int(3 * L * SR) + SR * 4; mix = np.zeros((2, N))
    def add(y, t0, pan):                                       # pan: -1 左 … +1 右
        i = int(t0 * SR); j = min(N, i + len(y)); a = (1 - pan) / 2; b = (1 + pan) / 2
        mix[0, i:j] += y[: j - i] * np.sqrt(a); mix[1, i:j] += y[: j - i] * np.sqrt(b)
    for cyc in range(3):
        for bi, c in enumerate(song["chords"]):
            t = cyc * L + bi * bar; r, k = parse(c); lo, hi = KIND[k]
            root = 36 + (r - 1) % 12 + 1 if r else 36           # ベースは C2〜B2 のあたり
            add(bass(hz(root), bar * .55, .5), t, 0)
            add(bass(hz(root + 7 if bi % 2 else root + 12), bar * .45, .32), t + 2 * beat, 0)
            # 左手(3・7 度)と右手(上の音)をすこしずらして弾く(ばらして鳴らす)
            for q, m in enumerate(lo): add(piano(hz(48 + r + m if r + m < 12 else 36 + r + m), bar * 1.1, .30, rng), t + q * .018, -0.25)
            for q, m in enumerate(hi): add(piano(hz(60 + r + m - (12 if r + m > 22 else 0)), bar * 1.1, .22, rng), t + .05 + q * .03, 0.2 + .1 * q)
            add(piano(hz(60 + r + hi[-1] - (12 if r + hi[-1] > 22 else 0)), bar * .6, .12, rng), t + 2.5 * beat, 0.3)   # 3 拍目の裏でそっと鳴らし直す
            # 右手の短い飾り(和音の上の音から、偶数小節だけ・控えめ)
            if bi % 2 == 0:
                tones = sorted(set((r + m) % 12 for m in lo + hi)); seq = rng.choice(tones, 3)
                for q, p in enumerate(seq): add(piano(hz(72 + p), beat * 1.5, .10, rng), t + (1.5 + q * .5) * beat, 0.45)
            for b in (1, 3): add(brush(beat * .5, .010, rng), t + b * beat, 0.1)
    # 小さな空間の響き: 2.0 秒で消える雑音を響きの形にして、FFT で重ねる(響きは 18%)
    ir_n = int(2.0 * SR); ir = rng.normal(0, 1, (2, ir_n)) * np.exp(-np.arange(ir_n) / SR / 0.45); ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
    M = 1 << int(np.ceil(np.log2(N + ir_n)))
    wet = np.stack([np.fft.irfft(np.fft.rfft(mix[c], M) * np.fft.rfft(ir[c], M), M)[:N] for c in range(2)])
    out = mix + 0.18 * wet / (np.abs(wet).max() / max(np.abs(mix).max(), 1e-9))
    i0, i1 = int(L * SR), int(2 * L * SR); loop = out[:, i0:i1]                   # 真ん中の1周
    loop *= 10 ** (-3 / 20) / np.abs(loop).max()                                # 一番大きい所を -3 dB に
    return loop, L

if __name__ == "__main__":
    out = sys.argv[1]; wav = sys.argv[2] if len(sys.argv) > 2 else out.rsplit(".", 1)[0] + ".wav"
    loop, L = render(SONG)
    pcm = (np.clip(loop.T, -1, 1) * 32767).astype("<i2").tobytes()
    import wave
    with wave.open(wav, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-b:a", "64k", out], check=True)
    # 本人に聞かせる用の mp3 と index.html(指示 20261222081900197)。Assets の中には置かない(Unity が音として読み込むため)
    import os; od = os.path.dirname(os.path.abspath(out)); subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../bgm/listen.py"), od, "ワールドの BGM(聞く用)", "docs/debug/bgm/listen" if "Assets" in od else od], check=True)
    seam = float(np.abs(loop[:, 0] - loop[:, -1]).max()); rms = float(20 * np.log10(np.sqrt((loop ** 2).mean())))
    info = {"seconds": round(L, 2), "sr": SR, "kb": round(__import__("os").path.getsize(out) / 1024), "seam_jump": round(seam, 4), "rms_db": round(rms, 1), "song": SONG}
    json.dump(info, open(out + ".json", "w"), ensure_ascii=False, indent=1); print(json.dumps(info, ensure_ascii=False))
