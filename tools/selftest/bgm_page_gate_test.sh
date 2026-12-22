#!/bin/sh
# 聞かせるページの関門(tools/bgm/page_gate.py)を本当に動かす(2026-12-22 指示 20261222125200204 本人「耳痛かったわぁ」)。
#   元の候補より ① 高い音が多い ② 大きい ③ 音割れ の版がページに載らず、静かで暗い版だけ載るか。全部だめなら止まる(終わりの値 1)か
# 使い方: sh tools/selftest/bgm_page_gate_test.sh <リポジトリ> <作業フォルダ>
R=$1; W=$2/pg; mkdir -p "$W"
mk() { ffmpeg -v error -y -f lavfi -i "$1" -t 4 -ar 44100 -ac 2 -c:a libmp3lame -b:a 128k "$W/$2.mp3"; }
mk "sine=f=300:sample_rate=44100,volume=0.25" ref
mk "sine=f=300:sample_rate=44100,volume=0.15" good
mk "aevalsrc=0.02*sin(2*PI*300*t)+0.005*sin(2*PI*6000*t):s=44100" bright   # 元より静かで、高い音だけ多い
mk "sine=f=300:sample_rate=44100,volume=0.6" loud
mk "aevalsrc=clip(1.6*sin(2*PI*300*t)\,-1\,1):s=44100" clipped
python3 "$R/tools/bgm/page_gate.py" "$W/ref.mp3" "$W/out" "試し" "$W/good.mp3=静か" "$W/bright.mp3=キーン" "$W/loud.mp3=大きい" "$W/clipped.mp3=割れ" > "$W/o.txt" 2>&1 || { cat "$W/o.txt"; exit 1; }
grep -q 'src="good.mp3"' "$W/out/index.html" || { echo "静かな版が載っていない"; exit 1; }
python3 -c "import json,sys; g=json.load(open('$W/out/gate.json')); b=g['bright.mp3']['外した理由']; sys.exit(0 if len(b)==1 and b[0].startswith('高い音') else 1)" || { echo "高い音だけ多い版を高い音の理由で外していない"; exit 1; }
for b in bright loud clipped; do if grep -q "src=\"$b.mp3\"" "$W/out/index.html"; then echo "$b が載った(止まらない)"; exit 1; fi; done
if python3 "$R/tools/bgm/page_gate.py" "$W/ref.mp3" "$W/out2" "試し" "$W/bright.mp3=キーン" > /dev/null 2>&1; then echo "全部だめでも止まらない"; exit 1; fi
