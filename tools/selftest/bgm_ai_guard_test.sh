#!/bin/sh
# 作曲AI の道具の見張りを本当に動かす(2026-12-22 指示 20261222184400209 の作業中のミス: GPU の無い機械で 3 本まとめて作る形にし、30 分たっても 1 本も出なかった)。
#   ① GPU が無く ONLY(1 本だけ)も無いと、重い部品を読む前に「止める」で終わる ② workflow が 1 本ずつ別の機械に分ける(matrix で ONLY を渡す)
#   ③ 本番の前に 10 秒の試しで終わる時刻の見当を出す(eta)
# 使い方: sh tools/selftest/bgm_ai_guard_test.sh <リポジトリ> <作業フォルダ>
R=$1; W=$2/aig; mkdir -p "$W"
if env -u ONLY PATH=/usr/bin:/bin python3 "$R/tools/bgm/ai_generate.py" "$W/out" > "$W/o.txt" 2>&1; then echo "GPU 無しでまとめて作る形が止まらない"; exit 1; fi
grep -q "止める: GPU が無い" "$W/o.txt" || { cat "$W/o.txt" | head -3; echo "止める理由が出ていない"; exit 1; }
grep -q "matrix:" "$R/.github/workflows/bgm-ai.yml" && grep -q 'ONLY: ${{ matrix.song }}' "$R/.github/workflows/bgm-ai.yml" || { echo "workflow が 1 本ずつ別の機械に分けていない"; exit 1; }
grep -q "eta(per, FIX)" "$R/tools/bgm/ai_generate.py" && grep -q "eta(per, dur \* n)" "$R/tools/bgm/ai_generate.py" || { echo "本番の前に終わる見込みを出していない"; exit 1; }
# ④ 見込みは 10 秒の試しをそのまま伸ばさず、これまでの「実際 ÷ 見込み」の一番大きい倍率(無ければ 3)を掛ける(2026-12-22 00210: 8 分の見込みが 22.3 分)
grep -q 'v\["gen_minutes"\] / v\["eta_minutes"\]' "$R/tools/bgm/ai_generate.py" && grep -q 'max(rs + \[3.0\])' "$R/tools/bgm/ai_generate.py" && grep -q '"eta_minutes": round(ETA_MIN' "$R/tools/bgm/ai_generate.py" || { echo "見込みがこれまでの外れを掛けていない"; exit 1; }
# (5) 00213: 作った曲は FORCE=1 でなければ作り直さない(重い部品を読む前に止まる。torch の無い所でも通る)
O=$(ONLY=ai_lounge python3 "$R/tools/bgm/ai_generate.py" "$R/docs/bgm/ai" 2>&1) || { echo "失敗: 作った曲の作り直しを止めずに進んだ: $O"; exit 1; }
echo "$O" | grep -q "済み: ai_lounge" || { echo "失敗: 作った曲を作り直そうとした: $O"; exit 1; }
# (6) 00213: 済んだ方向の重い workflow(ロイヤル編曲・録音探し・録音の取り込み)は push で走らない
for w in bgm-royal bgm-find bgm-use; do if grep -q "^  push:" "$R/.github/workflows/$w.yml"; then echo "失敗: $w.yml が push で重い作り直しを走らせる"; exit 1; fi; done
# (7) 00219: turbo の重みで作り変え(cover)を回す形は、重い部品を読む前に止まる(GitHub で 1 回止まった)
grep -q 'if s_.get("src") and "turbo" in MODEL: sys.exit' "$R/tools/bgm/ai_generate.py" || { echo "失敗: turbo で作り変えを回す形を止めていない"; exit 1; }
# (8) 00217: ffmpeg を使う BGM の自己テストがある間は、selftest.sh が GitHub で ffmpeg を入れる(workflow ごとに入れずに 7 つの workflow で落ちた)
grep -q 'install -y -q --no-install-recommends ffmpeg' "$R/tools/selftest/selftest.sh" || { echo "失敗: selftest.sh が GitHub で ffmpeg を入れていない(自己テストを回す workflow 全部で BGM の自己テストが落ちる)"; exit 1; }
grep -q 'HOME=/nonexistent python3 -c "import mido, numpy"' "$R/tools/selftest/selftest.sh" || { echo "失敗: selftest.sh が GitHub で mido・numpy を入れていない(編曲の自己テストが落ちる)"; exit 1; }
# (9) 00231: 10 秒の試しが遅すぎて予算に入らない見込みなら、本番に進まず止まる(150 分の上限まで回り続けた)
grep -q 'if per \* FIX \* ETA_K / 60 > BUDGET' "$R/tools/bgm/ai_generate.py" || { echo "失敗: 遅い機械で本番に進む形を止めていない"; exit 1; }
