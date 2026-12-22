#!/bin/sh
# 高い音の山の関門の試し(2026-12-22 指示 20261222213500212 本人「耳が痛いゾ」「高い音抑えてくれない？」)
# 1) 本人が「キーン」と言った元の ai_lounge が関門で止まる 2) 下げる道具を通すと通る 3) 作曲AIの道具とページの関門が必ずそれを通す
set -e
R=$(cd "$(dirname "$0")/../.." && pwd); cd "$R"
T=$(mktemp -d)
python3 -c "
import sys; sys.path.insert(0,'tools/bgm'); from loudness import band_peaks, ok_band
b = band_peaks('docs/bgm/ai/ai_lounge/ai_lounge.ogg'); bad = ok_band(b)
assert bad, ('元の ai_lounge が高い音の関門を通ってしまう', b)
print('元の ai_lounge は止まる:', ' / '.join(bad))"
# 時間の上限のため、1〜2 kHz の山がいちばん大きい所の前後 20 秒だけで下げる道具を試す
python3 -c "
import sys,subprocess,numpy as np; sys.path.insert(0,'tools/bgm'); from loudness import SR
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','docs/bgm/ai/ai_lounge/ai_lounge.ogg','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32)
n=4096;w=x[:len(x)//n*n].reshape(-1,n);P=np.abs(np.fft.rfft(w*np.hanning(n),axis=1))**2;fr=np.fft.rfftfreq(n,1/SR)
t=int(np.argmax(P[:,(fr>=1000)&(fr<2000)].sum(1)))*n/SR;print(max(0,t-10))" > "$T/t"
ffmpeg -v error -y -ss "$(cat "$T/t")" -t 20 -i docs/bgm/ai/ai_lounge/ai_lounge.ogg "$T/cut.wav"
SOFTEN_FAST=1 python3 tools/bgm/soften.py "$T/cut.wav" "$T/s" docs/bgm/candidates/clairdelune.ogg > "$T/log" || { echo "失敗: 下げた ai_lounge が関門を通らない"; tail -2 "$T/log"; exit 1; }
grep -q "^from soften import soften" tools/bgm/ai_generate.py || { echo "失敗: 作曲AIの道具が soften を通していない"; exit 1; }
grep -q "m, bad = soften(raw" tools/bgm/ai_generate.py || { echo "失敗: 作曲AIの出力を soften に通さず測っている"; exit 1; }
grep -q 'startswith("ai_"): b = band_peaks(p)' tools/bgm/page_gate.py || { echo "失敗: ページの関門が作曲AIの曲の高い音の山を見ていない"; exit 1; }
rm -rf "$T"; echo "合格: 高い音の山の関門"
