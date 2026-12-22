# パブリックドメインのピアノの録音を、ピアノ＋オーケストラ(弦・ハープ・木管・ホルン)の気品ある編曲にする道具
# (2026-12-22 指示 20261222093300198 本人「月の光、いいね」「これをもっと」「ピアノ以外もつかって」「ロイヤルにしてくれ」)。
# 1) 録音を Wikimedia Commons から取り、録音の権利がパブリックドメイン・CC0 の時だけ使う(曲そのものも作曲家の没後 70 年を過ぎた物だけ)
# 2) 録音を音符に起こす(ByteDance の piano_transcription_inference、Apache-2.0)。起こした音符は <出力>/<名前>_notes.json に残し、
#    次からは起こし直さない(重い段を省く。起こし直す時はその json を消す)
# 3) 音符を役に分ける: 一番上で鳴る旋律・一番下の低音・その間の和音。間の音が細かく続く所(1 秒に 3.5 音より多い)はアルペジオ
# 4) 版ごとに楽器を割り当てて MIDI にし、FluidR3_GM(MIT、Ubuntu の fluid-soundfont-gm)で鳴らす。電子音らしい音色(シンセ・オルガン)は使わない
# 5) 広間の響き(残響 2.2 秒)を足し、音量を -16 LUFS にそろえて ogg にし、listen.py で本人が iPhone で聞ける mp3 と index.html を作る
# 使い方(GitHub の機械で。手元からは Commons に届かない): python3 tools/bgm/arrange.py <名前 = clairdelune> <出力フォルダ>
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
      "harp": (46, 34, 104), "flute": (73, 56, 84), "clarinet": (71, 74, 80), "horn": (60, 82, 78)}
GM_NAME = {0: "ピアノ", 48: "バイオリン(弦の合奏)", 49: "ビオラ(ゆっくりした弦の合奏)", 42: "チェロ", 43: "コントラバス", 46: "ハープ", 73: "フルート", 71: "クラリネット", 60: "ホルン"}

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

VARIANTS = {"a": "ピアノ＋弦＋ハープ", "b": "ピアノ＋弦＋ハープ＋フルート・クラリネット・ホルン", "c": "ピアノなし(ハープと弦が伴奏、フルート・クラリネット・ホルン入り)"}
TPS = 1920   # 1 秒の刻み(960 刻み/拍・120 拍/分)

def write_midi(P, path, pedal):
    ev = []
    for ci, (k, ns) in enumerate(P.items()):
        ch = ci if ci < 9 else ci + 1   # 10 番(打楽器)を避ける
        prog, pan, vol = CH[k]
        ev += [(0, 0, mido.Message("program_change", channel=ch, program=prog)), (0, 0, mido.Message("control_change", channel=ch, control=7, value=vol)),
               (0, 0, mido.Message("control_change", channel=ch, control=10, value=pan)), (0, 0, mido.Message("control_change", channel=ch, control=91, value=0)),
               (0, 0, mido.Message("control_change", channel=ch, control=93, value=0))]
        last = {}
        for a, b, p, v in sorted(ns):
            p = int(p)
            if p in last and last[p][1] > a: last[p][1] = a - 0.005   # 同じ高さを弾き直す前に前の音を止める
            last[p] = [a, b]
            ev.append([a, 2, mido.Message("note_on", channel=ch, note=p, velocity=int(v))]); ev.append([b, 1, ("off", ch, p, last[p])])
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

def hall_ir(rt60=2.2, n=int(2.4 * SR)):
    # 広間の響き: 2.2 秒で 60 dB 減る雑音を、時間がたつほど高い音から弱める(暗めの響き)。左右は別の雑音
    rng = np.random.default_rng(198); t = np.arange(n) / SR; ir = np.zeros((n, 2))
    for c in range(2):
        x = rng.standard_normal(n) * np.exp(-6.91 * t / rt60)
        y = np.empty(n); s = 0.0
        for k in range(0, n, 2048):   # 前 → 後で 1 極の低域通過を強めていく
            a = 0.25 + 0.6 * min(1, k / n * 2); seg = x[k:k + 2048]; o = np.empty(len(seg))
            for j, v in enumerate(seg): s = a * s + (1 - a) * v; o[j] = s
            y[k:k + len(seg)] = o
        y[:int(0.02 * SR)] = 0; ir[:, c] = y / np.sqrt((y ** 2).sum())
    return ir

def read_wav(p):
    w = wave.open(p); a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768; return a.reshape(-1, w.getnchannels())

IR = hall_ir(); summary = {"source": src["source"], "license": src["license"], "soundfont": "FluidR3_GM (MIT)", "reverb_s": 2.2, "variants": {}}
readme = [f"# {LABEL.get(NAME, NAME)}のロイヤルな編曲(聞く用、指示 20261222093300198)\n", f"録音: {src['source']}(権利 {src['license']})を音符に起こして編曲。音源 FluidR3_GM(MIT)、広間の響き 2.2 秒。\n",
          "| 名前 | 中身 |", "|---|---|"]
for v, desc in VARIANTS.items():
    P = parts(v); base = f"{NAME}_royal_{v}"; mid = os.path.join(OUT, base + ".mid"); wav = os.path.join(TMP, base + ".wav")
    write_midi(P, mid, pedal=True)
    if os.environ.get("ARRANGE_MIDI_ONLY"): print(f"{base}.mid を書いた(MIDI だけの試し)"); continue   # selftest の bgm_arrange_test.sh が使う
    subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.3", "-o", "synth.polyphony=1024", "-r", str(SR), "-F", wav, SF2, mid], check=True)
    dry = read_wav(wav); L = len(dry) + len(IR); nf = 1 << (L - 1).bit_length(); wet = np.zeros((L, 2))
    for c in range(2): wet[:, c] = np.fft.irfft(np.fft.rfft(dry[:, c], nf) * np.fft.rfft(IR[:, c], nf), nf)[:L]
    mix = np.zeros((L, 2)); mix[:len(dry)] += dry; mix += 0.3 * wet
    mix /= max(1e-9, np.abs(mix).max()) / 0.9
    ogg = os.path.join(TMP, base + ".ogg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=out:st=%.2f:d=3" % (L / SR - 3),
                    "-ar", str(SR), "-c:a", "libvorbis", "-q:a", "5", ogg], input=mix.astype(np.float64).tobytes(), check=True)
    inst = {GM_NAME[CH[k][0]]: len(ns) for k, ns in P.items()}
    summary["variants"][base] = {"desc": desc, "seconds": round(L / SR, 1), "instruments_notes": inst}
    label = f"{LABEL.get(NAME, NAME)} ロイヤル {v.upper()}:{desc}(約 {int(L / SR) // 60} 分 {int(L / SR) % 60} 秒)"
    readme.append(f"| {base} | {label} |")
    print(f"{base}: {L / SR:.0f} 秒・" + "・".join(f"{k} {n} 音" for k, n in inst.items()))
if os.environ.get("ARRANGE_MIDI_ONLY"): sys.exit(0)
summary["roles"] = {"melody": int(melody.sum()), "bass": int(bass.sum()), "inner": int(inner.sum()), "arpeggio_notes": int(arp.sum()), "all": N}
open(os.path.join(TMP, "README.md"), "w", encoding="utf-8").write("\n".join(readme) + "\n")
open(os.path.join(OUT, "README.md"), "w", encoding="utf-8").write("\n".join(readme) + "\n")
json.dump(summary, open(os.path.join(OUT, "arrangement.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# 本人に聞かせる用の mp3 と index.html(指示 20261222081900197、iPhone の Claude Duet は ogg を鳴らせない)。ogg は選ばれるまで /tmp に置き、リポジトリには入れない
subprocess.run([sys.executable, os.path.join(HERE, "listen.py"), TMP, f"{LABEL.get(NAME, NAME)}のロイヤルな編曲(聞く用)", OUT], check=True)
print(json.dumps(summary, ensure_ascii=False))
