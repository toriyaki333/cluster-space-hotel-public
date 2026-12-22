# パブリックドメインのピアノの録音を、ピアノ＋オーケストラ(弦・ハープ・木管・ホルン)の気品ある編曲にする道具
# (2026-12-22 指示 20261222093300198 本人「月の光、いいね」「これをもっと」「ピアノ以外もつかって」「ロイヤルにしてくれ」)。
# 1) 録音を Wikimedia Commons から取り、録音の権利がパブリックドメイン・CC0 の時だけ使う(曲そのものも作曲家の没後 70 年を過ぎた物だけ)
# 2) 録音を音符に起こす(ByteDance の piano_transcription_inference、Apache-2.0)。起こした音符は <出力>/<名前>_notes.json に残し、
#    次からは起こし直さない(重い段を省く。起こし直す時はその json を消す)
# 3) 音符を役に分ける: 一番上で鳴る旋律・一番下の低音・その間の和音。間の音が細かく続く所(1 秒に 3.5 音より多い)はアルペジオ
# 4) 版ごとに楽器を割り当てて MIDI にし、FluidR3_GM(MIT、Ubuntu の fluid-soundfont-gm)で鳴らす。電子音らしい音色(シンセ・オルガン)は使わない
# 5) 広間の響き(残響 2.2 秒)を足し、音量を -16 LUFS にそろえて ogg にし、listen.py で本人が iPhone で聞ける mp3 と index.html を作る
# 6) ジャズ版(d・e、2026-12-22 指示 20261222125200204 本人「全部違う」「音がうるさく聞こえる」「キーンって感じ」「ゆったりとしたジャズ系」):
#    演奏の拍(8 分音符)を取り(librosa の beat_track)、一定のゆっくりしたテンポにそろえ、旋律はピアノ、和音は 9th を足した柔らかい形で拍の頭に、
#    ウッドベース・ブラシのドラム。仕上げに高い音を落とし、音量は伸び縮みさせず(強弱をつぶさず)そろえ、高い音・音量・音割れが線を超えたら止める
# 使い方(GitHub の機械で。手元からは Commons に届かない): python3 tools/bgm/arrange.py <名前 = clairdelune> <出力フォルダ> [版 = a,b,c(ジャズは d,e)]
import json, os, subprocess, sys, urllib.parse, urllib.request, wave
import numpy as np
import mido

NAME, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(HERE))
TMP = "/tmp/royal"; os.makedirs(TMP, exist_ok=True)
SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
SR = 44100
LABEL = {"clairdelune": "月の光"}

# ---- 2) 音符を起こす(済んでいれば json を読む) ----
NJ = os.path.join(OUT, NAME + "_notes.json")
if os.path.exists(NJ):
    src = json.load(open(NJ, encoding="utf-8")); print(f"起こした音符を読む: {NJ}(起こし直さない)")
else:
    title = next(l.split("|", 1)[1].strip() for l in open(os.path.join(HERE, "candidates.txt"), encoding="utf-8") if l.split("|")[0].strip() == NAME)
    UA = {"User-Agent": "space-hotel-bgm/1.0 (world build tool)"}
    q = urllib.parse.urlencode({"action": "query", "titles": title, "prop": "imageinfo", "iiprop": "url|extmetadata", "format": "json"})
    info = next(iter(json.load(urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + q, headers=UA), timeout=60))["query"]["pages"].values()))["imageinfo"][0]
    lic = info["extmetadata"].get("LicenseShortName", {}).get("value", "")
    if lic.lower() not in ("public domain", "cc0"): sys.exit(f"録音の権利がパブリックドメインでない: {lic}")
    raw = os.path.join(TMP, "src" + os.path.splitext(info["url"])[1])
    open(raw, "wb").write(urllib.request.urlopen(urllib.request.Request(info["url"], headers=UA), timeout=300).read())
    from piano_transcription_inference import PianoTranscription, sample_rate
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", raw, "-ac", "1", "-ar", str(sample_rate), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, dtype=np.float32).copy()
    d = PianoTranscription(device="cpu", checkpoint_path=None).transcribe(audio, os.path.join(TMP, "transcribed.mid"))
    g = lambda e, k, i: float(e[k] if isinstance(e, dict) else e[i])
    notes = [[round(g(e, "onset_time", 0), 4), round(g(e, "offset_time", 1), 4), int(g(e, "midi_note", 2)), int(g(e, "velocity", 3))] for e in d["est_note_events"]]
    peds = [[round(g(e, "onset_time", 0), 4), round(g(e, "offset_time", 1), 4)] for e in d["est_pedal_events"]]
    src = {"source": title, "license": lic, "url": info["url"], "transcriber": "piano_transcription_inference (ByteDance, Apache-2.0)",
           "format": "notes = [始まり秒, 離した秒(ペダルを除く), 音の高さ(MIDI), 強さ]、pedals = [踏んだ秒, 離した秒]", "notes": notes, "pedals": peds}
    json.dump(src, open(NJ, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"音符を起こした: {len(notes)} 音・ペダル {len(peds)} 回")

notes = sorted([list(n) for n in src["notes"] if n[1] > n[0]], key=lambda n: (n[0], n[2]))
peds = sorted(src["pedals"])
t0 = notes[0][0] - 0.5   # 頭の無音を 0.5 秒にそろえる
for n in notes: n[0] -= t0; n[1] -= t0
peds = [[a - t0, b - t0] for a, b in peds]
END = max(n[1] for n in notes)

def sounding_off(on, off):
    # ペダルを踏んでいる間に離した音は、ペダルを離すまで鳴る(弦・ハープの長さに使う)
    for a, b in peds:
        if a <= off < b: return max(off, b)
    return off

# ---- 3) 役に分ける ----
N = len(notes); on = np.array([n[0] for n in notes]); off = np.array([n[1] for n in notes]); pit = np.array([n[2] for n in notes]); vel = np.array([n[3] for n in notes], float)
snd = np.array([sounding_off(a, b) for a, b in zip(on, off)])
melody = np.zeros(N, bool); bass = np.zeros(N, bool)
for i in range(N):
    near = np.abs(on - on[i]) < 0.04
    held = (on < on[i] - 0.03) & (off > on[i] + 0.05)   # 指で押さえたまま鳴っている音(ペダルは除く)
    if pit[i] >= 60 and pit[i] >= pit[near].max() and not (held & (pit > pit[i])).any(): melody[i] = True
    if pit[i] <= 52 and pit[i] <= pit[near].min() and not (held & (pit < pit[i])).any(): bass[i] = True
inner = ~melody & ~bass
acc_on = on[~melody]
dens = np.array([np.count_nonzero(np.abs(acc_on - t) <= 1.0) / 2.0 for t in on])   # 伴奏の 1 秒あたりの音の数
arp = dens > 3.5
loud = np.array([vel[np.abs(on - t) <= 2.0].mean() for t in on])                # 前後 2 秒の強さの平均

# ---- 4) 版ごとに楽器を割り当てる ----
# チャンネル: (GM の音色番号, 左右 0〜127, 音量 0〜127)。ピアノ以外は録音の弾き方(強さ・ゆれ)をそのまま写す
CH = {"piano": (0, 64, 112), "violins": (48, 44, 100), "violas": (49, 70, 84), "cello": (42, 86, 96), "bass": (43, 96, 84),
      "harp": (46, 34, 104), "flute": (73, 56, 84), "clarinet": (71, 74, 80), "horn": (60, 82, 78),
      "jpiano": (0, 58, 100), "ep": (4, 72, 56), "abass": (32, 66, 104), "drums": (40, 64, 76)}   # ジャズ版(drums は 10 番のチャンネル、40 = ブラシの組)
GM_NAME = {0: "ピアノ", 48: "バイオリン(弦の合奏)", 49: "ビオラ(ゆっくりした弦の合奏)", 42: "チェロ", 43: "コントラバス", 46: "ハープ", 73: "フルート", 71: "クラリネット", 60: "ホルン", 4: "エレピ(ごく薄く)", 32: "ウッドベース", 40: "ブラシのドラム"}

def legato(idx, gap=0.7, cap=4.0):
    # 旋律を弦でつなげて弾く: 次の旋律の音まで 0.7 秒より近ければそこまで伸ばす
    idx = list(idx); out = []
    for k, i in enumerate(idx):
        e = snd[i]
        if k + 1 < len(idx):
            nx = on[idx[k + 1]]
            if nx - off[i] < gap: e = nx + 0.04
        out.append((on[i], min(e, on[i] + cap)))
    return out

def parts(variant):
    P = {k: [] for k in CH}
    mel = np.flatnonzero(melody); vmel = lambda i, s, b=0: int(np.clip(vel[i] * s + b, 1, 127))
    if variant in ("a", "b"):
        for i in range(N): P["piano"].append((on[i], off[i], pit[i], vmel(i, 0.8)))
    for (a, b), i in zip(legato(mel), mel):
        P["violins"].append((a, b, pit[i], vmel(i, 0.75 if variant != "c" else 0.95, 8)))
    for i in np.flatnonzero(inner & ~arp):
        if snd[i] - on[i] >= 0.6: P["violas"].append((on[i], min(snd[i], on[i] + 5), pit[i], vmel(i, 0.55)))
    for i in np.flatnonzero(bass):
        P["cello"].append((on[i], min(snd[i], on[i] + 6), pit[i], vmel(i, 0.8)))
        if pit[i] - 12 >= 28 and vel[i] >= 45: P["bass"].append((on[i], min(snd[i], on[i] + 6), pit[i] - 12, vmel(i, 0.7)))
    harp = (inner | bass) & (arp if variant != "c" else np.ones(N, bool))
    for i in np.flatnonzero(harp): P["harp"].append((on[i], snd[i], pit[i], vmel(i, 0.85 if variant != "c" else 0.95)))
    if variant in ("b", "c"):
        for (a, b), i in zip(legato(mel), mel):
            if pit[i] >= 70 and loud[i] >= 55: P["flute"].append((a, b, pit[i], vmel(i, 0.7)))
            elif loud[i] < 55 and pit[i] - 12 >= 50: P["clarinet"].append((a, b, pit[i] - 12, vmel(i, 0.7)))
        for i in np.flatnonzero(bass & (loud >= 70)):
            if 41 <= pit[i] + 12 <= 65: P["horn"].append((on[i], min(snd[i], on[i] + 5), pit[i] + 12, vmel(i, 0.6)))
    return {k: v for k, v in P.items() if v}

VARIANTS = {"a": "ピアノ＋弦＋ハープ", "b": "ピアノ＋弦＋ハープ＋フルート・クラリネット・ホルン", "c": "ピアノなし(ハープと弦が伴奏、フルート・クラリネット・ホルン入り)",
            "d": "ラウンジ・ジャズ(ピアノ＋ウッドベース＋ブラシのドラム＋ごく薄いエレピ)", "e": "ラウンジ・ジャズ 静かめ(ピアノ＋ウッドベース＋ブラシ、音数少なめ)"}
RUN = (sys.argv[3] if len(sys.argv) > 3 else "a,b,c").split(",")
TPS = 1920   # 1 秒の刻み(960 刻み/拍・120 拍/分)
E8 = 0.48    # ジャズ版の 8 分音符 1 つの長さ(秒): 元の演奏の中央 0.45 秒より 7% ゆっくり
# 仕上げの線(2026-12-22 00204): 元のピアノ候補は 2 kHz 以上 0.33%・5 kHz 以上 0.003%、A は 9.7%・0.51% で「キーン」と言われた
GATE = {"hi2k_pct": 3.0, "hi5k_pct": 0.05, "true_peak_db": -2.5, "lufs": (-19.5, -16.5)}

def beats():
    # 演奏の 8 分音符の位置を取る: 音の出だしを強さで重ねた波から、librosa の beat_track(8 分音符の見込み 133/分)
    import librosa
    fs = 100; env = np.zeros(int(END * fs) + 300)
    for a, v in zip(on, vel): env[int(a * fs)] += v / 127
    env = np.convolve(env, np.hanning(7), "same")
    _, b = librosa.beat.beat_track(onset_envelope=env, sr=fs, hop_length=1, start_bpm=133, tightness=100)
    return np.asarray(b, float) / fs

def jazz(variant):
    bt = beats(); K = np.arange(len(bt))
    def ix(t):   # 時刻 → 何拍目(端は端の間隔で伸ばす)
        t = np.asarray(t, float); r = np.interp(t, bt, K)
        r = np.where(t < bt[0], (t - bt[0]) / (bt[1] - bt[0]), r); return np.where(t > bt[-1], K[-1] + (t - bt[-1]) / (bt[-1] - bt[-2]), r)
    i_on, i_off, i_snd = ix(on), ix(off), ix(snd); i0 = i_on.min()
    W = lambda i: 0.5 + (i - i0) * E8   # 拍 → そろえた時刻
    fit = float(np.mean(np.abs(i_on - np.round(i_on)) < 0.15))
    ph = int(np.argmax([np.sum(np.round(i_on[bass]).astype(int) % 3 == k) for k in range(3)]))   # 付点 4 分(3 拍)の頭: 低音が多く乗る位置
    quiet = variant == "e"; P = {"jpiano": [], "abass": [], "drums": []}
    if not quiet: P["ep"] = []
    # 旋律: 強さを弱く狭く(強い所を抑える)、次の旋律の音までつなぐ
    mel = np.flatnonzero(melody)
    for k, i in enumerate(mel):
        e = min(i_snd[i], i_on[mel[k + 1]] + 0.15) if k + 1 < len(mel) else i_snd[i]
        v = (26 + 0.4 * vel[i]) if quiet else (30 + 0.45 * vel[i]); P["jpiano"].append((W(i_on[i]), W(max(e, i_on[i] + 0.5)), pit[i], int(min(v, 72 if quiet else 82))))
    # 付点 4 分ごとの和音: 鳴っている音の高さ(12 音)を重さで集め、いちばん低い音を根の音に。根を抜いた形＋9th(根の半音上が無い時)
    g0 = int(np.floor((i0 - ph) / 3)); g1 = int(np.ceil((i_snd.max() - ph) / 3)); prev, prev_root, chords = None, None, []
    for g in range(g0, g1 + 1):
        s = ph + 3 * g; inn = (i_on < s + 3) & (i_snd > s)
        if not inn.any(): chords.append((g, None, None)); continue
        w = np.zeros(12)
        for i in np.flatnonzero(inn): w[pit[i] % 12] += vel[i] * (min(i_snd[i], s + 3) - max(i_on[i], s))
        low = np.flatnonzero(inn & (i_on >= s - 0.3)); root = int(pit[low[np.argmin(pit[low])]] % 12) if len(low) and pit[low].min() <= 55 else (prev_root if prev_root is not None else int(np.argmax(w)))
        pcs = [int(p) for p in np.argsort(-w) if w[p] > 0.15 * w.max() and p != root][:4]
        if (root + 1) % 12 not in pcs and (root + 2) % 12 not in pcs: pcs.append((root + 2) % 12)
        voic = tuple(sorted(52 + ((p - 52) % 12) for p in pcs)); chords.append((g, root, voic)); prev_root = root
    for n_, (g, root, voic) in enumerate(chords):
        if voic is None: continue
        s = ph + 3 * g; t = W(s); nxt = chords[n_ + 1] if n_ + 1 < len(chords) else (g + 1, None, None)
        same = n_ > 0 and chords[n_ - 1][2] == voic
        loud_g = vel[(i_on >= s - 1) & (i_on < s + 4)].mean() if ((i_on >= s - 1) & (i_on < s + 4)).any() else 50
        if not (quiet and same):   # 静かめは和音が変わった所だけ弾く
            ln = 3 if not quiet else next((m for m in range(1, 5) if n_ + m >= len(chords) or chords[n_ + m][2] != voic), 4) * 3
            for p in voic: P["jpiano"].append((t + 0.03, W(s + ln - 0.3), p, int((24 if quiet else 30) + loud_g * 0.12)))
            if not quiet: [P["ep"].append((t, W(s + ln), p, 26)) for p in voic]
        b = 33 + (root - 33) % 12   # ウッドベース: A1〜G#2
        if not (quiet and same and root == chords[n_ - 1][1]):
            P["abass"].append((t, W(s + (2.7 if not quiet else 3 * (1 if nxt[2] != voic else 2) - 0.3)), b, 46 if quiet else 54))
        if not quiet and nxt[1] is not None and nxt[1] != root:   # 次で根が変わる時は 3 拍目に半音上からつなぐ
            nb = 33 + (nxt[1] - 33) % 12; P["abass"].append((W(s + 2), W(s + 2.9), nb + 1 if nb + 1 <= 45 else nb - 1, 40))
        # ブラシ: 40 = こする(付点 4 分ずっと)、38 = 軽く打つ(1 拍目と 3 拍目でゆれ)
        P["drums"].append((t, W(s + 3), 40, 20 if quiet else 28))
        if not quiet: P["drums"] += [(t, t + 0.1, 38, 32), (W(s + 2), W(s + 2) + 0.1, 38, 20)]
        elif g % 2 == 0: P["drums"].append((t, t + 0.1, 38, 16))
    return {k: v for k, v in P.items() if v}, {"beat_fit": round(fit, 3), "beats": len(bt), "eighth_s": E8, "phase": ph, "chords": sum(1 for c in chords if c[2])}

def write_midi(P, path, pedal):
    ev = []
    for ci, (k, ns) in enumerate(P.items()):
        ch = 9 if k == "drums" else (ci if ci < 9 else ci + 1)   # 10 番(打楽器)はドラムだけ
        prog, pan, vol = CH[k]
        ev += [(0, 0, mido.Message("program_change", channel=ch, program=prog)), (0, 0, mido.Message("control_change", channel=ch, control=7, value=vol)),
               (0, 0, mido.Message("control_change", channel=ch, control=10, value=pan)), (0, 0, mido.Message("control_change", channel=ch, control=91, value=0)),
               (0, 0, mido.Message("control_change", channel=ch, control=93, value=0))]
        last = {}
        for a, b, p, v in sorted(ns):
            p = int(p)
            if p in last and last[p][1] > a: last[p][1] = a - 0.005   # 同じ高さを弾き直す前に前の音を止める
            last[p] = [a, b]
            ev.append([a, 2, mido.Message("note_on", channel=ch, note=p, velocity=int(max(1, min(127, v))))]); ev.append([b, 1, ("off", ch, p, last[p])])
        if k == "piano" and pedal:
            for a, b in peds: ev += [(a, 1.5, mido.Message("control_change", channel=ch, control=64, value=127)), (b, 0.5, mido.Message("control_change", channel=ch, control=64, value=0))]
    res = []
    for t, o, m in ev:
        if isinstance(m, tuple): _, ch, p, ref = m; t = max(ref[1], ref[0] + 0.01); m = mido.Message("note_off", channel=ch, note=p, velocity=0)
        res.append((max(0, int(round(t * TPS))), o, m))   # 最初の音より前のペダルは 0 秒に寄せる(1回目、負の時刻で止まった)
    res.sort(key=lambda x: (x[0], x[1]))
    mf = mido.MidiFile(type=0, ticks_per_beat=960); tr = mido.MidiTrack(); mf.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=500000)); cur = 0
    for tk, _, m in res: tr.append(m.copy(time=tk - cur)); cur = tk
    tr.append(mido.MetaMessage("end_of_track", time=TPS * 3)); mf.save(path)

def hall_ir(rt60=2.2, n=None, dark=0.6):
    # 広間の響き: rt60 秒で 60 dB 減る雑音を、時間がたつほど高い音から弱める(暗めの響き)。左右は別の雑音
    n = n or int((rt60 + 0.2) * SR); rng = np.random.default_rng(198); t = np.arange(n) / SR; ir = np.zeros((n, 2))
    for c in range(2):
        x = rng.standard_normal(n) * np.exp(-6.91 * t / rt60)
        y = np.empty(n); s = 0.0
        for k in range(0, n, 2048):   # 前 → 後で 1 極の低域通過を強めていく
            a = 0.25 + dark * min(1, k / n * 2); seg = x[k:k + 2048]; o = np.empty(len(seg))
            for j, v in enumerate(seg): s = a * s + (1 - a) * v; o[j] = s
            y[k:k + len(seg)] = o
        y[:int(0.02 * SR)] = 0; ir[:, c] = y / np.sqrt((y ** 2).sum())
    return ir

def read_wav(p):
    w = wave.open(p); a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768; return a.reshape(-1, w.getnchannels())

def measure(path):
    # うるささと高い音: 全体の大きさ(LUFS)・強弱の幅(LRA)・山(true peak)・2 kHz と 5 kHz 以上の割合・音割れ(±1 に張り付いた数)
    import re
    o = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    g = lambda k: float(re.findall(k + r":\s+(-?[\d.]+)", o)[-1])
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
    n = 4096; w = x[:len(x) // n * n].reshape(-1, n); Pw = (np.abs(np.fft.rfft(w * np.hanning(n), axis=1)) ** 2).sum(0); fr = np.fft.rfftfreq(n, 1 / SR)
    return {"lufs": g("I"), "lra": g("LRA"), "true_peak_db": g("Peak"), "hi2k_pct": round(float(Pw[fr > 2000].sum() / Pw.sum() * 100), 3),
            "hi5k_pct": round(float(Pw[fr > 5000].sum() / Pw.sum() * 100), 4), "clip": int((np.abs(x) >= 0.999).sum())}

def passes(m): return m["hi2k_pct"] <= GATE["hi2k_pct"] and m["hi5k_pct"] <= GATE["hi5k_pct"] and m["true_peak_db"] <= GATE["true_peak_db"] and GATE["lufs"][0] <= m["lufs"] <= GATE["lufs"][1] and m["clip"] == 0

def finish_soft(mix, base, L):
    # ジャズ版の仕上げ: 高い音を落とし(低域通過＋2.5 kHz から上を -4 dB)、音量は伸び縮みさせず 1 つの倍率で -18 LUFS・山 -3 dB 以下に。
    # 線を超えたら低域通過を下げて作り直す(5000 → 2600 Hz)。最後まで超えたら止める
    raw = os.path.join(TMP, base + "_raw.wav"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", raw], input=mix.tobytes(), check=True)
    for cut in (5000, 4000, 3200, 2600):
        eq = os.path.join(TMP, base + "_eq.wav"); af = f"lowpass=f={cut},lowpass=f={cut},treble=g=-4:f=2500"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", af, "-c:a", "pcm_f32le", eq], check=True)
        m = measure(eq); gain = min(-18 - m["lufs"], -3 - m["true_peak_db"])
        ogg = os.path.join(TMP, base + ".ogg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", eq, "-af", f"volume={gain:.2f}dB,afade=t=out:st={L / SR - 4:.2f}:d=4", "-ar", str(SR), "-c:a", "libvorbis", "-q:a", "5", ogg], check=True)
        m = measure(ogg); m["lowpass_hz"] = cut; print(f"  {base} 低域通過 {cut} Hz: {m}")
        if passes(m): return m
    sys.exit(f"{base}: 高い音・音量・音割れの線(GATE {GATE})を超えたまま")

summary_path = os.path.join(OUT, "arrangement.json")
summary = json.load(open(summary_path, encoding="utf-8")) if os.path.exists(summary_path) else {}
summary.update({"source": src["source"], "license": src["license"], "soundfont": "FluidR3_GM (MIT)"}); summary.setdefault("variants", {})
rows = []
for v in RUN:
    desc = VARIANTS[v]; base = f"{NAME}_royal_{v}"; mid = os.path.join(OUT, base + ".mid"); wav = os.path.join(TMP, base + ".wav")
    if v in "de": P, info = jazz(v)
    else: P, info = parts(v), {}
    write_midi(P, mid, pedal=v not in "de")
    if os.environ.get("ARRANGE_MIDI_ONLY"): print(f"{base}.mid を書いた(MIDI だけの試し)"); continue   # selftest の bgm_arrange_test.sh が使う
    subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.3", "-o", "synth.polyphony=1024", "-r", str(SR), "-F", wav, SF2, mid], check=True)
    dry = read_wav(wav); clip_dry = int((np.abs(dry) >= 32766 / 32768).sum())
    IR = hall_ir(2.2) if v not in "de" else hall_ir(2.6, dark=0.7); wet_amt = 0.3
    L = len(dry) + len(IR); nf = 1 << (L - 1).bit_length(); wet = np.zeros((L, 2))
    for c in range(2): wet[:, c] = np.fft.irfft(np.fft.rfft(dry[:, c], nf) * np.fft.rfft(IR[:, c], nf), nf)[:L]
    mix = np.zeros((L, 2)); mix[:len(dry)] += dry; mix += wet_amt * wet
    mix /= max(1e-9, np.abs(mix).max()) / 0.9
    ogg = os.path.join(TMP, base + ".ogg")
    if v in "de": meas = finish_soft(mix, base, L)
    else:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=out:st=%.2f:d=3" % (L / SR - 3),
                        "-ar", str(SR), "-c:a", "libvorbis", "-q:a", "5", ogg], input=mix.astype(np.float64).tobytes(), check=True); meas = measure(ogg)
    meas["clip_in_synth"] = clip_dry
    if not passes(meas): sys.exit(f"{base}: 高い音・音量・音割れの線(GATE {GATE})を超えた {meas}")   # A・B・C(2 kHz 以上 9.7%・音割れ 47)を線なしで渡した(00204)
    inst = {GM_NAME[CH[k][0]]: len(ns) for k, ns in P.items()}
    summary["variants"][base] = {"desc": desc, "seconds": round(L / SR, 1), "instruments_notes": inst, "measure": meas, **info}
    kind = "ジャズ" if v in "de" else "ロイヤル"
    rows.append((base, f"{LABEL.get(NAME, NAME)} {kind} {v.upper()}:{desc}(約 {int(L / SR) // 60} 分 {int(L / SR) % 60} 秒)"))
    print(f"{base}: {L / SR:.0f} 秒・" + "・".join(f"{k} {n} 音" for k, n in inst.items()) + f"・{info}")
if os.environ.get("ARRANGE_MIDI_ONLY"): sys.exit(0)
summary["roles"] = {"melody": int(melody.sum()), "bass": int(bass.sum()), "inner": int(inner.sum()), "arpeggio_notes": int(arp.sum()), "all": N}
# 比べる相手: 元のピアノ候補(docs/bgm/candidates/clairdelune.ogg、本人が「いいね」と言った物)と、前に作った版の mp3
cmp = {}
refp = os.path.join(R, "docs/bgm/candidates", NAME + ".ogg")
if os.path.exists(refp): cmp["元のピアノ候補"] = measure(refp)
for f in sorted(os.listdir(OUT)):
    b = f[:-4]
    if f.endswith(".mp3") and b not in [r[0] for r in rows]: cmp[b] = measure(os.path.join(OUT, f))
for b, _ in rows: cmp[b] = summary["variants"][b]["measure"]
summary["compare"] = cmp
old = [l for l in open(os.path.join(OUT, "README.md"), encoding="utf-8")] if os.path.exists(os.path.join(OUT, "README.md")) else []
keep = [l.rstrip("\n") for l in old if l.startswith(f"| {NAME}_royal_") and l.split("|")[1].strip() not in [r[0] for r in rows]]
readme = [f"# {LABEL.get(NAME, NAME)}の編曲(聞く用、指示 20261222093300198・20261222125200204)\n", f"録音: {src['source']}(権利 {src['license']})を音符に起こして編曲。音源 FluidR3_GM(MIT)。\n",
          "| 名前 | 中身 |", "|---|---|"] + keep + [f"| {b} | {d} |" for b, d in rows]
readme += ["", "## うるささと高い音(数)", "", "| 物 | LUFS | 強弱の幅 LRA | 山 dB | 2 kHz 以上 % | 5 kHz 以上 % | 音割れ |", "|---|---|---|---|---|---|---|"]
readme += [f"| {k} | {m['lufs']} | {m['lra']} | {m['true_peak_db']} | {m['hi2k_pct']} | {m['hi5k_pct']} | {m['clip']} |" for k, m in cmp.items()]
open(os.path.join(TMP, "README.md"), "w", encoding="utf-8").write("\n".join(readme[:4] + [f"| {b} | {d} |" for b, d in rows]) + "\n")
open(os.path.join(OUT, "README.md"), "w", encoding="utf-8").write("\n".join(readme) + "\n")
json.dump(summary, open(summary_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n".join(readme))
# 本人に聞かせる用の mp3 と index.html(指示 20261222081900197、iPhone の Claude Duet は ogg を鳴らせない)。ogg は選ばれるまで /tmp に置き、リポジトリには入れない
for f in os.listdir(TMP):
    if f.endswith(".ogg") and f[:-4] not in [r[0] for r in rows] and f != "src.ogg": os.remove(os.path.join(TMP, f))
subprocess.run([sys.executable, os.path.join(HERE, "listen.py"), TMP, f"{LABEL.get(NAME, NAME)}の編曲(聞く用)", OUT], check=True)
