#!/bin/sh
# 作曲AIの曲の高い音の見張りの試し(2026-12-22 指示 20261222213500212「耳が痛いゾ」・20261222222100213「おんしつわるい」「古いスピーカーから出た音」)
# 1) 本人が「キーン」「音質悪い」と言った元の ai_lounge が、細い山とこもりの両方で止まる 2) 高い帯を広く下げた版(「古いスピーカー」)がこもりで止まる
# 3) 削る道具は山の所だけ細く削り(広く下げる highshelf・lowpass を使わない)、ai_lounge の山を上限以下にする
# 4) 作曲AIの道具は暗い手本を渡す前に止まり、出力は必ず削る道具を通す。ページの関門は作曲AIの曲を必ず見る
set -e
R=$(cd "$(dirname "$0")/../.." && pwd); cd "$R"
T=$(mktemp -d)
python3 -c "
import sys; sys.path.insert(0,'tools/bgm'); from loudness import band_peaks, ok_band
b = band_peaks('docs/bgm/ai/ai_lounge/ai_lounge.ogg'); bad = ok_band(b)
assert any('キーン' in x for x in bad) and any('こもり' in x for x in bad), ('元の ai_lounge が止まらない', b, bad)
b = band_peaks('docs/bgm/ai/quiet/ai_lounge_quiet.ogg'); bad = ok_band(b)
assert any('こもり' in x for x in bad), ('高い帯を広く下げた版が止まらない', b, bad)
b = band_peaks('docs/bgm/candidates/clairdelune.ogg'); assert not [x for x in ok_band(b) if 'こもり' in x], ('本人が「いいね」と言った月の光がこもりで止まる', b)
print('元の ai_lounge・広く下げた版は止まり、月の光は通る')"
# 00217 本人「音圧がでかい」「耳痛いわ」: 大きすぎる曲(今の ai_lounge -17.5 LUFS)と強弱の潰れた曲(作り直し E 2.8 LU)が大きさの関門で止まり、
#   そろえる道具は下げるだけ(持ち上げない)で -23 LUFS・-3 dBTP 以下になる
python3 -c "
import sys; sys.path.insert(0,'tools/bgm'); from loudness import measure, ok, level_gain, TARGET_PEAK
r = measure('docs/bgm/candidates/clairdelune.ogg')
m = measure('docs/bgm/ai/ai_lounge/ai_lounge.ogg'); bad = ok(m, r); assert any('大きさ' in x for x in bad), ('大きすぎる ai_lounge が止まらない', m, bad)
assert level_gain(m) < 0 and level_gain({'lufs': -40.0, 'true_peak_db': -10.0}) == 0, '音量のそろえ方が持ち上げている'
from loudness import TONE_LIMIT, TONE_MAX, ok_band; assert TONE_LIMIT <= TONE_MAX - 3 and ok_band({'tone_db': TONE_MAX - 1, 'tone_hz': 1100, 'presence_db': -20}), 'キーンの線ぎりぎりを通してしまう'
m = measure('docs/bgm/ai/ai_clear_e/ai_clear_e.ogg'); bad = ok(m, r); assert any('強弱' in x for x in bad), ('強弱の潰れた E が止まらない', m, bad)
print('大きすぎる ai_lounge と強弱の潰れた E は止まる')"
python3 -c "
import sys; sys.path.insert(0,'tools/bgm'); from loudness import LUFS_MAX, TARGET_LUFS, ok
assert TARGET_LUFS <= -30 and LUFS_MAX <= -26, ('既定・上限が大きい', TARGET_LUFS, LUFS_MAX)
r = {'hi2k_pct': 1}; assert any('大きさ' in x for x in ok({'hi2k_pct': 0, 'lufs': -25.0, 'lra': 8, 'true_peak_db': -10, 'clip': 0}, r)), '-25 LUFS を通してしまう'
print('既定 -30・上限 -26 LUFS')"
# 時間の上限のため、細い山がいちばん大きい所の前後 20 秒だけで削る道具を試す
ffmpeg -v error -y -ss 30 -t 20 -i docs/bgm/ai/ai_lounge/ai_lounge.ogg "$T/cut.wav"
SOFTEN_FAST=1 python3 tools/bgm/soften.py "$T/cut.wav" "$T/s" docs/bgm/candidates/clairdelune.ogg > "$T/log" || true
python3 -c "
import json,sys; sys.path.insert(0,'tools/bgm'); from loudness import TONE_LIMIT
m=json.load(open('$T/s.json')); assert m['tone_db'] <= TONE_LIMIT and m['notch_db'] > 0, ('削る道具が山を上限まで下げない', m)
print('削った山', m['tone_hz'], 'Hz', m['tone_db'], 'dB(削り', m['notch_db'], 'dB)')"
if grep -v "^#" tools/bgm/soften.py | grep -q "highshelf\|lowpass="; then echo "失敗: 削る道具が高い帯を広く下げている(こもる)"; exit 1; fi
grep -q "^from soften import soften" tools/bgm/ai_generate.py || { echo "失敗: 作曲AIの道具が soften を通していない"; exit 1; }
grep -q "m, bad = soften(raw" tools/bgm/ai_generate.py || { echo "失敗: 作曲AIの出力を soften に通さず測っている"; exit 1; }
grep -q "音色の手本 .* がこもっている" tools/bgm/ai_generate.py || { echo "失敗: 作曲AIの道具が暗い手本を止めない"; exit 1; }
grep -q 'b = band_peaks(dst); m.update(b); bad += ok_band(b' tools/bgm/page_gate.py || { echo "失敗: ページの関門が作曲AIの曲を見ていない"; exit 1; }
python3 -c "
import sys; sys.path.insert(0,'tools/bgm'); from loudness import world_bgm_ok
assert not world_bgm_ok('docs/bgm/ai/quiet/ai_lounge_quiet.mp3', '.'), '今ワールドに無い曲を聞き比べ用に通してしまう'" || exit 1
grep -q 'if now and not world_bgm_ok' tools/bgm/page_gate.py || { echo "失敗: ページの関門が聞き比べ用の曲をワールドの曲と照らしていない"; exit 1; }
rm -rf "$T"; echo "合格: 作曲AIの曲の高い音の見張り"
