# 作曲AI(ACE-Step 1.5 XL turbo、MIT。中の文字を読む部品 Qwen3-Embedding-0.6B は Apache 2.0)でロビーの曲を作る道具
# (2026-12-22 指示 20261222184400209 本人「君のオリジナル曲はべつにいらん」「作曲AIのがほしい」「レトロゲーみたいな音はあかんで？」)。
#   GPU の無い GitHub の機械で動かすため、先に 10 秒だけ作って 1 秒あたりの時間を測り、残り時間に入る長さに決める(3 分を目安、2 分未満にはしない)。
#   「こいつらベースに」: 音色の手本(reference_audio)に、本人が聞いた月の光の録音(フェルトピアノ・アンビエント、CC BY 3.0)を渡す。旋律は渡さない。
#   仕上げ: 頭と終わりを重ねてつなぎ目なくループ、元のピアノ候補より高い音・大きさ・山が上回らず音割れ 0(loudness.ok)。超えたら低域通過を下げて作り直す。
#   2026-12-22 本人「曲は？できましたかね」: 3 本まとめて作ると 30 分たっても 1 本も出ない。ONLY=名前 と DUR=秒 で 1 本だけ作り、出力はその名前のフォルダに分ける
#   (workflow が 1 本ずつ別の機械で同時に回し、できた物から push する)。DUR を決めた時は試しを省く
# 使い方(GitHub の機械で): [ONLY=ai_felt DUR=90] python3 tools/bgm/ai_generate.py <出力フォルダ> [予算の分 = 300]
import json, os, shutil, subprocess, sys, time
# 2026-12-22 指示 20261222184400209 の作業中のミス: GPU の無い機械で 3 本をまとめて作る形にし、30 分たっても 1 本も出ず本人を待たせた。
#   GPU が無い時は 1 本ずつ(ONLY=名前)でないと、重い部品を読む前に止まる(tools/selftest/bgm_ai_guard_test.sh が本当に動かして確かめる)
if not shutil.which("nvidia-smi") and not os.environ.get("ONLY"):
    sys.exit("止める: GPU が無いので、1 本ずつ別の機械に分けて回す(ONLY=曲の名前、workflow の matrix)。まとめて作ると 1 本目が出るまでが長すぎる")
# 2026-12-22 指示 20261222222100213 の作業中のミス: 道具(loudness.py・ai_generate.py)を直しただけの push で、もう作った曲(matrix に残った 52・46)が
#   GitHub で丸ごと作り直された(約 50 分×2 台)。作った曲(<出力>/<名前>/ai.json がある)は、FORCE=1 の時だけ作り直す。重い部品を読む前に止める
if os.environ.get("ONLY") and os.path.exists(os.path.join(sys.argv[1], os.environ["ONLY"], "ai.json")) and not os.environ.get("FORCE"):
    print(f"済み: {os.environ['ONLY']} はもう作ってある(作り直すなら FORCE=1)"); sys.exit(0)
import numpy as np, torch, soundfile as sf
from diffusers import AceStepPipeline
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); R = os.path.dirname(os.path.dirname(HERE))
from loudness import measure, ok, band_peaks, PRESENCE_MIN
from soften import soften
OUT = sys.argv[1]; BUDGET = float(sys.argv[2]) * 60 if len(sys.argv) > 2 else 300 * 60; os.makedirs(OUT, exist_ok=True); T0 = time.time()
MODEL = "ACE-Step/acestep-v15-xl-turbo-diffusers"
NEG = "no vocals, no singing, no synthesizer, no electronic sounds, no chiptune, no drum machine"
SONGS = [
    {"name": "ai_felt", "title": "作曲AI 1:フェルトピアノ(やわらかい生のピアノ)", "ref": "docs/bgm/use/felted.mp3", "bpm": 62, "key": "Db major", "sig": "3", "seed": 2091,
     "prompt": "solo acoustic grand piano with felt, soft and intimate, slow and calm, gentle impressionist harmony, elegant luxury hotel lobby, warm close-miked live recording, " + NEG},
    {"name": "ai_ambient", "title": "作曲AI 2:アンビエントのピアノ(響きに包まれる)", "ref": "docs/bgm/use/ambient.mp3", "bpm": 56, "key": "Eb major", "sig": "4", "seed": 2092,
     "prompt": "ambient neoclassical solo piano with long natural reverb, slow and floating, peaceful and refined, quiet hotel lounge at night, live acoustic piano recording, " + NEG},
    {"name": "ai_lounge", "title": "作曲AI 3:ラウンジのピアノトリオ(ブラシとウッドベース)", "ref": "docs/bgm/use/felted.mp3", "bpm": 68, "key": "F major", "sig": "4", "seed": 2093,
     "prompt": "slow lounge jazz piano trio, mellow acoustic grand piano, upright bass, soft brushed drums, relaxed and elegant hotel bar, live acoustic recording, " + NEG},
    # 2026-12-22 指示 20261222202700210 本人「2本目めっちゃいい」「2本目の方向性でもっとゆったりできる？」: ラウンジ(68)より遅く、音数を減らし間を広く、ブラシをさらに柔らかく。
    #   音色の手本は本人が気に入った ai_lounge(作曲AI の出力)
    {"name": "ai_lounge_slow", "title": "作曲AI 4:ゆったりラウンジ(テンポ 52、間を広く)", "ref": "docs/bgm/ai/ai_lounge/ai_lounge.mp3", "bpm": 52, "key": "F major", "sig": "4", "seed": 2101,
     "prompt": "slow lounge jazz piano trio ballad at 52 bpm, sparse and spacious, long pauses between phrases, mellow acoustic grand piano, upright bass with long soft notes, very soft brushed snare swishes, relaxed and elegant late-night hotel lounge, live acoustic recording, " + NEG},
    {"name": "ai_lounge_slower", "title": "作曲AI 5:もっとゆったりラウンジ(テンポ 46、音少なめ)", "ref": "docs/bgm/ai/ai_lounge/ai_lounge.mp3", "bpm": 46, "key": "Db major", "sig": "4", "seed": 2102,
     "prompt": "very slow jazz ballad piano trio at 46 bpm, few notes, gentle and dreamy, warm soft acoustic piano chords, soft upright bass, barely audible brush sweeps, quiet luxury hotel lobby at night, intimate live recording, " + NEG},
    # 2026-12-22 指示 20261222222100213 本人「なーんかおんしつわるいなぁ」「古いスピーカーから出た音」: 1〜5 は音色の手本に、こもったフェルトピアノの録音
    #   (またはそれを写した ai_lounge)を渡し、作曲AIがその暗い帯の形を写した見当。手本は渡さず、指示文で澄んだ高音質を頼む。
    #   段数は公式の turbo の推奨 8 のまま(diffusers の資料「The turbo model is designed for 8 steps」)。
    {"name": "ai_clear_a", "title": "作り直し A:澄んだ音のラウンジ(テンポ 52、手本なし)", "ref": None, "bpm": 52, "key": "F major", "sig": "4", "seed": 2111,
     "prompt": "slow lounge jazz piano trio ballad at 52 bpm, high fidelity studio recording, crisp clear grand piano with natural bright tone, warm upright bass, soft brushed drums, wide stereo, spacious and relaxed, elegant luxury hotel lobby at night, " + NEG},
    {"name": "ai_clear_b", "title": "作り直し B:澄んだ音のラウンジ(テンポ 54、手本なし)", "ref": None, "bpm": 54, "key": "Bb major", "sig": "4", "seed": 2112,
     "prompt": "smooth jazz piano trio at 54 bpm, studio quality, pristine clear acoustic piano, airy open sound, wide stereo image, mellow double bass, gentle brushes on snare, calm and sophisticated hotel lounge, " + NEG},

    # 00213: A は 2〜4 kHz が -38.9 dB(元の ai_lounge -37.8 よりこもる)で関門が止めた。通った B の指示文で、テンポ 52・別の種で作り直す
    {"name": "ai_clear_c", "title": "作り直し C:澄んだ音のラウンジ(テンポ 52、B の指示文)", "ref": None, "bpm": 52, "key": "F major", "sig": "4", "seed": 2113,
     "prompt": "smooth jazz piano trio at 52 bpm, studio quality, pristine clear acoustic piano, airy open sound, wide stereo image, mellow double bass, gentle brushes on snare, calm and sophisticated hotel lounge, " + NEG},
    # 00213: C も 2〜4 kHz -36.3 dB で関門が止めた(通ったのは B だけ)。B の指示文で種を変え、もう 2 本を別の機械で同時に
    {"name": "ai_clear_d", "title": "作り直し D:澄んだ音のラウンジ(テンポ 54、B の指示文)", "ref": None, "bpm": 54, "key": "Bb major", "sig": "4", "seed": 2114,
     "prompt": "smooth jazz piano trio at 54 bpm, studio quality, pristine clear acoustic piano, airy open sound, wide stereo image, mellow double bass, gentle brushes on snare, calm and sophisticated hotel lounge, " + NEG},
    {"name": "ai_clear_e", "title": "作り直し E:澄んだ音のラウンジ(テンポ 52、B の指示文)", "ref": None, "bpm": 52, "key": "Eb major", "sig": "4", "seed": 2115,
     "prompt": "smooth jazz piano trio at 52 bpm, studio quality, pristine clear acoustic piano, airy open sound, wide stereo image, mellow double bass, gentle brushes on snare, calm and sophisticated hotel lounge, " + NEG},
    # 2026-12-23 指示 20261223063500219 本人「①を少しクラシックっぽくして 使う音を増やすとかして」「静か目でたのむわ」:
    #   元の ai_lounge から作り変える形(cover)は、diffusers の turbo の重みに音の符号化の部品が無く止まった(「requires the registered audio_tokenizer」)。
    #   楽器を足す形(lego・complete)は公式資料で base の重みだけ(INFERENCE.md「Complete (Base Model Only)」)。なので ai_lounge と同じ指示文・テンポ・調に
    #   楽器を足して作り直す(コーディネーターの指示の「できなければ」の形)。like1: ①(こもった元に響き)が「近い」と言われたので、こもりの線は見ず、
    #   素の音を flac で残して ① と同じ響きと揺れを手元で足す
    {"name": "ai_classic_a", "title": "クラシック A:ラウンジのピアノトリオに弦を薄く(テンポ 68)", "ref": None, "like1": True,
     "bpm": 68, "key": "F major", "sig": "4", "seed": 2093,
     "prompt": "slow lounge jazz piano trio, mellow acoustic grand piano, upright bass, soft brushed drums, relaxed and elegant hotel bar, live acoustic recording, quiet soft gentle pianissimo playing, plus a soft string quartet with long sustained chords in the background, warm cello and viola, classical elegance, " + NEG},
    {"name": "ai_classic_b", "title": "クラシック B:ラウンジのピアノトリオに弦とハープを薄く(テンポ 68)", "ref": None, "like1": True,
     "bpm": 68, "key": "F major", "sig": "4", "seed": 2093,
     "prompt": "slow lounge jazz piano trio, mellow acoustic grand piano, upright bass, soft brushed drums, relaxed and elegant hotel bar, live acoustic recording, quiet soft gentle pianissimo playing, soft sustained strings in the background, delicate harp arpeggios, faint celesta, classical elegance, " + NEG},
]
ONLY, FIX = os.environ.get("ONLY"), float(os.environ.get("DUR", "0"))
if ONLY: SONGS = [x for x in SONGS if x["name"] == ONLY]; OUT = os.path.join(OUT, ONLY); os.makedirs(OUT, exist_ok=True)
for s_ in SONGS:   # 00219 の作業中のミス: turbo の重みで作り変え(cover)を回し、音の符号化の部品が無いと GitHub で止まった。重い部品を読む前に止める
    if s_.get("src") and "turbo" in MODEL: sys.exit(f"止める: {s_['name']} の作り変え(cover)は {MODEL} では動かない(音の符号化の部品 audio_tokenizer が無い)。楽器を足す lego・complete も base の重みだけ")
for s_ in SONGS:   # 暗い(こもった)音色の手本は渡さない(00213)。重い部品を読む前に止める
    if s_["ref"]:
        b = band_peaks(os.path.join(R, s_["ref"]))
        if b["presence_db"] < PRESENCE_MIN: sys.exit(f"止める: 音色の手本 {s_['ref']} がこもっている(2〜4 kHz {b['presence_db']} dB)。手本を外すか明るい録音にする")
torch.set_num_threads(os.cpu_count() or 4)
pipe = AceStepPipeline.from_pretrained(MODEL, torch_dtype=torch.bfloat16).to("cpu"); print(f"読み込み {time.time() - T0:.0f} 秒")
def load_ref(p):
    if p is None: return None
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(R, p), "-ac", "2", "-ar", str(pipe.sample_rate), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
    return torch.from_numpy(x.reshape(-1, 2).T.copy())
def gen(s, dur):
    g = torch.Generator("cpu").manual_seed(s["seed"])
    kw = {}
    if s.get("src"):   # 00219: 今ワールドの曲(本人が「いいね」と言った ai_lounge)を元に作り変える(diffusers の task_type="cover"・src_audio)
        x = load_ref(s["src"]); kw = dict(task_type="cover", src_audio=x, audio_cover_strength=s["cover"]); dur = x.shape[1] / pipe.sample_rate
    a = pipe(prompt=s["prompt"], lyrics="[Instrumental]", audio_duration=dur, num_inference_steps=8, bpm=s["bpm"], keyscale=s["key"], timesignature=s["sig"],
             reference_audio=load_ref(s["ref"]), generator=g, **kw).audios
    return a[0].float().cpu().numpy().T   # [samples, 2]
ETA_MIN = None
def eta(per, dur):
    # 10 秒の試しで測った速さから、本番が終わる時刻の見当を出し、作業のブランチに先に push する(終わるまで GitHub の記録が見えないため)
    # 2026-12-22 指示 20261222202700210 の作業中のミス: 10 秒の試しの速さを長さにそのまま掛けて「8 分・20:40」と出したが、実際は 22.3 分(2.9 倍)かかった。
    #   長い曲ほど 1 秒あたりが重く、読み込み・仕上げの時間も入る。これまでの曲の「実際の分 ÷ 見込みの分」の一番大きい値(無ければ 3)を掛けて出す
    import glob
    rs = [v["gen_minutes"] / v["eta_minutes"] for f in glob.glob(os.path.join(R, "docs/bgm/ai/*/ai.json")) for v in json.load(open(f, encoding="utf-8")).values()
          if isinstance(v, dict) and v.get("eta_minutes")]
    k = max(rs + [3.0]); global ETA_MIN, ETA_K; ETA_MIN = per * dur / 60; ETA_K = k
    end = time.time() + per * dur * k; msg = f"{SONGS[0]['name']}: 試しで 1 秒の曲に {per:.1f} 秒、これまでの外れ {k:.1f} 倍を掛けて {dur:.0f} 秒の曲は約 {per * dur * k / 60:.0f} 分、終わる見込み {time.strftime('%H:%M', time.gmtime(end + 9 * 3600))} (日本時間の見当)"
    print(msg); open(os.path.join(OUT, "eta.txt"), "w", encoding="utf-8").write(msg + "\n")
    if os.environ.get("CI"):
        b = os.environ.get("GITHUB_REF_NAME", "")
        subprocess.run(f'git config user.name "bgm-ai (GitHub Actions)" && git config user.email "41898282+github-actions[bot]@users.noreply.github.com" && git add "{OUT}/eta.txt" && git commit -q -m "作曲AI の終わる見込み [skip ci]" && for i in 1 2 3; do git pull -q --rebase --autostash origin "{b}" && git push -q origin "HEAD:{b}" && break; git rebase --abort 2>/dev/null; sleep 3; done', shell=True)
if FIX:
    t = time.time(); gen(SONGS[0], 10.0); per = (time.time() - t) / 10.0; eta(per, FIX); dur, n = FIX, len(SONGS)
    # 2026-12-23 指示 20261223074700231 の作業中: クラシック A・B の機械が、10 秒の試しに 56 分(1 秒の曲に 335 秒、いつもは 2 秒)かかり、
    #   残り時間で終わらない見込みのまま本番に進んで、上限の 150 分まで回り続けた。見込みが予算を超えたら本番に進まず止める(別の機械で回し直す)
    #   見込みは知らせる行(eta.txt)と同じ倍率 ETA_K で出す(3 倍で見ると 163 分の見込みの機械が本番に進んだ)
    if per * FIX * ETA_K / 60 > BUDGET / 60 - (time.time() - T0) / 60:
        sys.exit(f"止める: この機械は遅い(1 秒の曲に {per:.0f} 秒、{FIX:.0f} 秒の曲に約 {per * FIX * ETA_K / 60:.0f} 分の見込みで、残りの予算に入らない)。回し直す")
else:
    t = time.time(); gen(SONGS[0], 10.0); per = (time.time() - t) / 10.0; print(f"試し: 10 秒の曲に {per * 10:.0f} 秒(1 秒あたり {per:.1f} 秒)")
    left = BUDGET - (time.time() - T0) - 15 * 60; dur = float(np.clip(left / len(SONGS) / max(per, 1e-3), 0, 180))
    n = len(SONGS)
    while dur < 120 and n > 1: n -= 1; dur = float(np.clip(left / n / per, 0, 180))
    if dur < 60: sys.exit(f"時間に入らない: 1 秒あたり {per:.1f} 秒、残り {left / 60:.0f} 分")
    eta(per, dur * n)
print(f"長さ {dur:.0f} 秒 × {n} 曲(見込み {dur * per * n / 60:.0f} 分)")
REFM = measure(os.path.join(R, "docs/bgm/candidates/clairdelune.ogg")); res = {"model": MODEL, "license": "MIT(text_encoder は Apache 2.0)", "元のピアノ候補": REFM}; rows = []
for s in SONGS[:n]:
    t = time.time(); y = gen(s, dur); took = time.time() - t; sr = pipe.sample_rate; print(f"{s['name']}: {dur:.0f} 秒の曲に {took / 60:.1f} 分")
    xf = int(3 * sr); y = y.astype(np.float32); loop = y[:-xf].copy(); w = np.linspace(0, 1, xf)[:, None]; loop[:xf] = loop[:xf] * w + y[-xf:] * (1 - w)   # 終わり 3 秒を頭に重ねてループ
    raw = f"/tmp/{s['name']}.wav"; sf.write(raw, loop, sr, subtype="FLOAT")
    if s.get("like1"): subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-c:a", "flac", os.path.join(OUT, s["name"] + "_raw.flac")], check=True)   # 素の音(響きを足す仕上げは手元で)
    m, bad = soften(raw, os.path.join(OUT, s["name"]), REFM, skip_presence=bool(s.get("like1"))); ogg = os.path.join(OUT, s["name"] + ".ogg")   # 高い音は必ず下げてから測る(00212、tools/bgm/soften.py)
    res[s["name"]] = {**{k: s[k] for k in ("title", "prompt", "bpm", "key", "sig", "seed", "ref")}, "like1": bool(s.get("like1")), "seconds": round(len(loop) / sr, 1), "gen_minutes": round(took / 60, 1), "eta_minutes": round(ETA_MIN, 1) if ETA_MIN else None, "measure": m, "外した理由": bad}
    if bad: continue
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ogg, "-c:a", "aac", "-b:a", "256k", os.path.join(OUT, s["name"] + ".m4a")], check=True)
    rows.append((s["name"], f"{s['title']}(約 {int(len(loop) / sr) // 60} 分 {int(len(loop) / sr) % 60} 秒・ループ)"))
res["sec_per_audio_sec"] = round(per, 2)
json.dump(res, open(os.path.join(OUT, "ai.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
md = ["# 作曲AI の曲(指示 20261222184400209)\n", "| 名前 | 中身 |", "|---|---|"] + [f"| {a} | {b} |" for a, b in rows]
md += ["", f"作曲AI: {MODEL}(ACE-Step 1.5 XL turbo、MIT。文字を読む部品 Qwen3-Embedding-0.6B は Apache 2.0)。GPU なしの GitHub の機械で、1 秒の曲に {per:.1f} 秒。",
       "音色の手本: 月の光の録音 Felted Classics「Clair de Lune (Debussy)」・Toby Darling「Claire de Lune Ambient」(どちらも CC BY 3.0、旋律は渡していない)。", "", "| 名前 | 指示文 | 種 | 作る時間(分) | LUFS | 山 dB | 2 kHz 以上 % | 音割れ |", "|---|---|---|---|---|---|---|---|"]
md += [f"| {k} | {v['prompt']} | {v['seed']} | {v['gen_minutes']} | {v['measure']['lufs']} | {v['measure']['true_peak_db']} | {v['measure']['hi2k_pct']} | {v['measure']['clip']} |" for k, v in res.items() if isinstance(v, dict) and "prompt" in v]
md += [f"| 元のピアノ候補 | | | | {REFM['lufs']} | {REFM['true_peak_db']} | {REFM['hi2k_pct']} | {REFM['clip']} |"]
open(os.path.join(OUT, "README.md"), "w", encoding="utf-8").write("\n".join(md) + "\n"); print("\n".join(md))
if not rows: sys.exit("関門を通った曲が無い")
os.environ["LISTEN_BITRATE"] = "256k"; subprocess.run([sys.executable, os.path.join(HERE, "listen.py"), OUT, "作曲AI の曲(聞く用)"], check=True)
