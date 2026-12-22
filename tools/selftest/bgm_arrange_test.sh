#!/bin/sh
# 編曲の道具(tools/bgm/arrange.py)の MIDI を書く所を本当に動かす(2026-12-22 [ロイヤルBGM] 指示 20261222093300198 の作業中のミス:
#   録音の最初の音より前にペダルを踏んでいて、頭をそろえた後にペダルの時刻が負になり、MIDI を書く所で止まって GitHub の 1 回目(約 7 分)をむだにした。
#   手元の試しの音符に「最初の音より前のペダル」が無かった)。最初の音より前のペダル・同じ高さの重なり・低い音と高い音のある音符で、3 版の MIDI が書けて読めるかを見る
# 使い方: sh tools/selftest/bgm_arrange_test.sh <リポジトリ> <作業フォルダ>
R=$1; W=$2/arr; mkdir -p "$W"
python3 -c "import mido, numpy" 2>/dev/null || { echo "mido・numpy が無い"; exit 1; }
python3 - "$W" <<'PY'
import json, sys
n = []; t = 1.0
for b in range(12):
    n += [[t, t + 1.6, 72 + b % 5, 70], [t, t + 1.5, 65, 50], [t + .5, t + 1.2, 65, 50], [t, t + .4, 41 + b % 5, 60]]
    if b > 5: n += [[t + k * .2, t + k * .2 + .15, 48 + k * 3, 55] for k in range(8)]
    t += 2
json.dump({"source": "test", "license": "Public domain", "notes": n, "pedals": [[0.2, 0.9]] + [[1 + 2 * b, 2.9 + 2 * b] for b in range(12)]}, open(sys.argv[1] + "/clairdelune_notes.json", "w"))
PY
ARRANGE_MIDI_ONLY=1 python3 "$R/tools/bgm/arrange.py" clairdelune "$W" > "$W/o.txt" 2>&1 || { tail -3 "$W/o.txt"; exit 1; }
python3 - "$W" <<'PY'
import mido, sys
for v in "abc":
    m = mido.MidiFile(f"{sys.argv[1]}/clairdelune_royal_{v}.mid")
    ons = [x for x in m.tracks[0] if x.type == "note_on"]; offs = [x for x in m.tracks[0] if x.type == "note_off"]
    assert ons and len(ons) == len(offs) and all(x.time >= 0 for x in m.tracks[0]), v
PY
