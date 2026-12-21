# render_bgm.js が作った見本の音から、くり返しても継ぎ目が出ない 64 秒を切り出し ogg にする(2026-12-15 [色]、指示 20261215081600066)。
# 切る所: 32〜96 秒。見本のパッド(和音)は 8 秒ごとに 4 つの和音を回すので 32 秒で一回り(script.js startAudio の CH と setTimeout(pad,8000))。
#   32 秒からは鳴り始めの立ち上がりが終わっていて、96 秒は 32 秒と同じ和音の頭になる。継ぎ目は 96〜100 秒(続きの音と残響)を頭の 4 秒に重ねて消す。
# 音量は変えない(見本の master .8 のまま。大きさを合わせ直すと見本と違う音量になる)。
# 使い方: python3 -I tools/export/bgm_loop.py <bgm_raw.f32 のフォルダ> <出す ogg>
import sys, json, os, subprocess, numpy as np
src, dst = sys.argv[1], sys.argv[2]
info = json.load(open(os.path.join(src, 'bgm_info.json'))); sr = info['sr']
a = np.fromfile(os.path.join(src, 'bgm_raw.f32'), dtype='<f4').reshape(-1, 2)
A, B, X = 32 * sr, 96 * sr, 4 * sr
assert len(a) >= B + X, f'長さが足りない {len(a)/sr:.1f} 秒'
out = a[A:B].copy()
w = (np.arange(X) / X)[:, None]
out[:X] = a[A:A + X] * np.sin(w * np.pi / 2) + a[B:B + X] * np.cos(w * np.pi / 2)
pk = float(np.abs(out).max()); rms = float(np.sqrt((out ** 2).mean()))
jump = float(np.abs(out[0] - out[-1]).max())
wav = dst + '.wav'
import wave
with wave.open(wav, 'wb') as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(sr)
    f.writeframes((np.clip(out, -1, 1) * 32767).round().astype('<i2').tobytes())
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-c:a', 'libvorbis', '-q:a', '4', dst], check=True); os.remove(wav)
# 本人に聞かせる用の mp3 と index.html(指示 20261222081900197)。Assets の中には置かない
od = os.path.dirname(os.path.abspath(dst)); subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../bgm/listen.py"), od, 'ワールドの BGM(聞く用)', 'docs/debug/bgm/listen' if 'Assets' in od else od], check=True)
r = {'sec': len(out) / sr, 'sr': sr, 'peak': pk, 'peak_db': 20 * np.log10(pk + 1e-12), 'rms_db': 20 * np.log10(rms + 1e-12),
     'loop_jump': jump, 'bytes': os.path.getsize(dst), 'cut': '32-96 秒、頭 4 秒に 96-100 秒を重ねた', 'render': info}
print(json.dumps(r, ensure_ascii=False, indent=1)); json.dump(r, open(dst + '.json', 'w'), ensure_ascii=False, indent=1)
if pk >= 1.0: sys.exit('音が割れている(peak 1 以上)')
