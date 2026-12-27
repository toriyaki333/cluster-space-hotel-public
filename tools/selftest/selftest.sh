#!/bin/sh
# 宇宙ホテル: Muse に渡す仕組み(tools/muse/run.sh・keep_unity.sh)を、偽の Unity でわざと失敗させて確かめる(2026-12-13)。
# 本物の Unity も Muse の機械も使わない。どこでも 30〜60 秒で終わる。1つでも失敗なら終わりのコードが 1。
# 使い方: sh tools/selftest/selftest.sh   (GitHub Actions でも毎回動く: .github/workflows/selftest.yml)
# 確かめること: 同時に Unity は1つまで / 残っていれば起こさない / 3回すぐ閉じたら止まる / 2つ目の keep_unity は止まる /
#   時間の行が出る / 全体は数字が出るまで / push は裏 / 変わっていなければ取り込みは問い合わせ1回
set -u
REPO=$(cd "$(dirname "$0")/../.." && pwd)
W=$(mktemp -d); FAKE="$REPO/tools/selftest/fake_unity.sh"
# 2026-12-27 [色] r119: 予約表の採否の段は JUDGE_BRANCH などを env に置いたまま取り込み後の自己テストを回し、自己テストの中の judge.py まで
#   候補のブランチ(origin/claude/view-00224a)の撮り直しを見て「同じ回どうしは採る」が落ち、採るになった直しが main に入らなかった。自己テストは採否の env を持ち込まない
unset JUDGE_BRANCH JUDGE_FLOORS JUDGE_GROW JUDGE_GROW_MB JUDGE_LOOK BASE GO_BASE   # BASE: 予約表の workflow の env(world/test-room の r134 で pick の試しが積む先を枝と読み落ちた)
# 2026-12-23 00217 の作業中のミス: BGM の自己テストは ffmpeg で音を測るのに、自己テストを回す GitHub の workflow 7 つが ffmpeg を入れておらず、
#   main の selftest と cluster へ上げる段の確かめが落ちた。workflow ごとに足すと抜けるので、ここ(全部が通る所)で、無い時だけ入れる(時間の線の前)
if ! command -v ffmpeg >/dev/null 2>&1 && [ -n "${CI:-}" ]; then
  { sudo apt-get update -q && sudo apt-get install -y -q --no-install-recommends ffmpeg; } >/dev/null 2>&1 || echo "ffmpeg を入れられなかった(BGM の自己テストが落ちる)"
fi
#   同じく編曲の自己テスト(bgm_arrange_test.sh)の mido・numpy も、無い時だけ入れる(selftest.yml の pip で入れた物が見えず main で落ちていた)
#   見えるかは HOME を替えた形で確かめる(selftest.yml の pip が家のフォルダに入れた物は、ここでは見えても後で HOME を替えると見えない)
if ! HOME=/nonexistent python3 -c "import mido, numpy" >/dev/null 2>&1 && [ -n "${CI:-}" ]; then
  # sudo 無しの pip は家のフォルダ(~/.local)に入り、自己テストの中で HOME を替える所から見えない。全体の場所に入れる
  sudo python3 -m pip install -q --break-system-packages mido numpy >/dev/null 2>&1 || echo "mido・numpy を入れられなかった(編曲の自己テストが落ちる)"
fi
# 2026-12-21: 一番長い pick_test.sh(約 7.7 秒、git の取り込みと push を本当に動かす)を始めから裏で回し、ほかのチェックと重ねる(全体が 45 秒の線に近づいて push が 2 回止まった)
( sh "$REPO/tools/selftest/pick_test.sh" "$REPO" > "$W/pick_bg.txt" 2>&1; echo $? > "$W/pick_bg.rc" ) &
# 2026-12-27: 自己テストが 60 秒を越えた(64 秒)。リポジトリを読むだけの見張り privacy_guard(3 回で約 6 秒)を裏で先に回す。
#   (最初は RTK の見張りの試しを裏にしたが、それは途中で RTK を入れた後でしか動かず、GitHub で落ちた r135・r137。読むだけで前の段に寄りかからない物だけを裏にする)
( python3 -I "$REPO/tools/selftest/privacy_guard.py" "$REPO" > "$W/pg.txt" 2>&1; echo $? > "$W/pg_bg.rc" ) &
( python3 -I "$REPO/tools/selftest/privacy_guard.py" "$REPO" --public > "$W/pgp.txt" 2>&1; echo $? > "$W/pgp_bg.rc" ) &
# 2026-12-23 指示 20261223071400230: inspect_gate_test.sh(約 13 秒、git で本当に commit・push する)も始めから裏で回す(自己テストが 60 秒の線を越えた)
( sh "$REPO/tools/selftest/inspect_gate_test.sh" > "$W/ig.txt" 2>&1; echo $? > "$W/ig_bg.rc" ) &
# 2026-12-21 指示 20261221192500187: 自己テストが 49 秒になり 45 秒の線で push が止まった。重い pipeline_first.py の 3 回(約 9 秒)を始めから裏で回して重ねる
( WP="$W/wp2"; mkdir -p "$WP/.github/workflows"; cp "$REPO"/.github/workflows/*.yml "$WP/.github/workflows/"; cp "$REPO/CLAUDE.md" "$WP/"; printf 'jobs:\n  a:\n    steps:\n      - run: npx playwright install\n' > "$WP/.github/workflows/new-shoot.yml"
  GI="$W/gi"; mkdir -p "$GI"; cp -r "$REPO/.github" "$REPO/CLAUDE.md" "$GI/"; grep -v "^!docs/debug/pipeline/runs.log" "$REPO/.gitignore" > "$GI/.gitignore"; git -C "$GI" init -q
  python3 -I "$REPO/tools/selftest/pipeline_first.py" "$REPO" > "$W/pf_bg.txt" 2>&1; a=$?
  python3 -I "$REPO/tools/selftest/pipeline_first.py" "$WP" > /dev/null 2>&1; b=$?
  python3 -I "$REPO/tools/selftest/pipeline_first.py" "$GI" > /dev/null 2>&1; c=$?
  echo "$a $b $c" > "$W/pf_bg.rc" ) &
# 2026-12-21 指示 20261221192500187「椅子の向きは全部治った？」: 組み立てに入るデータで全部の席が机を向くか(seat_face.py、約 1.2 秒)と、わざと 1 席を逆にすると見つかるかを裏で回す
( python3 -I "$REPO/tools/world/seat_face.py" "$REPO" > "$W/seat_bg.txt" 2>&1; r1=$?
  python3 -I -c 'import json,sys;d=json.load(open(sys.argv[1]));q=next(q for q in d["seats"] if q["f"]==2 and q["k"]=="dining");q["fw"]=[-q["fw"][0],-q["fw"][1]];json.dump(d,open(sys.argv[2],"w"))' "$REPO/Assets/SpaceHotel/Data/seats.json" "$W/seats_flip.json"
  python3 -I "$REPO/tools/world/seat_face.py" "$REPO" "$W/seats_flip.json" > /dev/null 2>&1; r2=$?
  echo "$r1 $r2" > "$W/seat_bg.rc" ) &
# 2026-12-22 指示 20261222062500190 [OmniRoute]: OmniRoute の決まり(check.py)・中身の見張り・stash の数の確かめを始めから裏で回して重ねる(45 秒の線)
( OW=$(mktemp -d); python3 -I "$REPO/tools/omniroute/check.py" "$REPO" > "$OW/omni.txt" 2>&1; o1=$?   # 作業の場所は $W の外(中に置くと後の確かめが遅くなった)
  mkdir -p "$OW/om/tools" && cp -r "$REPO/tools/omniroute" "$OW/om/tools/" && echo 'npx omniroute serve' > "$OW/om/tools/x.sh"; python3 -I "$REPO/tools/omniroute/check.py" "$OW/om" > /dev/null 2>&1; o2=$?
  echo "a@b.example を要約" | python3 -I "$REPO/tools/omniroute/content_guard.py" > /dev/null; o3=$?
  echo "床を黒くした、を要約" | python3 -I "$REPO/tools/omniroute/content_guard.py" > /dev/null; o4=$?
  SG="$OW/sg"; git init -q "$SG" && git -C "$SG" -c user.name=s -c user.email=s@example.invalid commit -q --allow-empty -m a && echo x > "$SG/f" && git -C "$SG" add f && sh "$REPO/tools/selftest/stash_check.sh" "$SG" record && /usr/bin/git -C "$SG" -c user.name=s -c user.email=s@example.invalid stash -q 2>/dev/null; sh "$REPO/tools/selftest/stash_check.sh" "$SG" check > /dev/null 2>&1; o5=$?
  echo "$o1 $o2 $o3 $o4 $o5" > "$W/omni_bg.rc" ) &
export HOME="$W" GIT_AUTHOR_NAME=selftest GIT_AUTHOR_EMAIL=selftest@example.invalid GIT_COMMITTER_NAME=selftest GIT_COMMITTER_EMAIL=selftest@example.invalid
export SPACEHOTEL_SS="$W/ss" FAKE_LOG="$W/fake.log" UNITY_BIN="$FAKE"
P="$W/proj"; mkdir -p "$P/Assets/SpaceHotel/Editor" "$W/ss"; : > "$FAKE_LOG"
echo "// dummy" > "$P/Assets/SpaceHotel/Editor/SpaceHotelTrigger.cs"
# 偽のリポジトリ(run.sh と最小の Assets)と、push 先の空のリポジトリ
git init -q --bare "$W/remote.git"; git -C "$W/remote.git" symbolic-ref HEAD refs/heads/main
R="$W/repo"; mkdir -p "$R/tools/muse" "$R/Assets/SpaceHotel/Editor" "$R/Assets/SpaceHotel/Data"
cp "$REPO/tools/muse/run.sh" "$REPO/tools/muse/keep_unity.sh" "$R/tools/muse/"
echo "// dummy" > "$R/Assets/SpaceHotel/Editor/SpaceHotelTrigger.cs"; echo v1 > "$R/Assets/SpaceHotel/Data/source_version.txt"
git -C "$R" init -q -b main; git -C "$R" add -A; git -C "$R" commit -q -m seed
git -C "$R" remote add origin "$W/remote.git"; git -C "$R" push -q -u origin main
PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "  合格: $1"; }
ng() { FAIL=$((FAIL+1)); echo "  失敗: $1"; }
chk() { if eval "$2"; then ok "$1"; else ng "$1"; fi; }
# 2026-12-27 指示 20261227161100260(0 から完成まで): 新しいワールド(world/名前 の枝)では、宇宙ホテルの中身(見本の zip・席・BGM・過去の回)に結びついた見張りを飛ばす。tools/world/world.env の WORLD_ID で見分ける
WID=$(sed -n "s/^WORLD_ID=//p" "$REPO/tools/world/world.env" 2>/dev/null); hchk() { if [ "$WID" = space-hotel ]; then chk "$@"; else ok "飛ばし(宇宙ホテルだけ): $1"; fi; }
starts() { grep -c '^start' "$FAKE_LOG"; }
maxc() { sed -n 's/.*count=//p' "$FAKE_LOG" | sort -n | tail -1; }
leftovers() { pgrep -f -- "-projectPath $P" | wc -l; }
cleanup() { pkill -f -- "-projectPath $P" 2>/dev/null; sleep .3; }
runsh() { (cd "$R" && UNITY_PROJECT=${1-$P} timeout 60 sh tools/muse/run.sh v0 A) > "$W/out.txt" 2>&1; echo $?; }
t0=$(date +%s.%N)

echo "1. run.sh の守り"
chk "UNITY_PROJECT が無ければ起こさない" '[ "$(runsh "")" != 0 ] && [ "$(starts)" = 0 ]'

# 2026-12-23 [2F〜7F]: 0.5 秒待つだけだと、重い時に偽の Unity が出る前・start を書く前に次へ進み、この行が時々落ちた(push.sh が3回止まった)。両方そろうまで最大 5 秒待つ
FAKE_MODE=hang "$FAKE" -batchmode -projectPath "$P" >/dev/null 2>&1 & for i in $(seq 50); do pgrep -f -- "-projectPath $P" >/dev/null 2>&1 && grep -q "^start" "$FAKE_LOG" && break; sleep .1; done   # 偽の Unity が自分の start を記録に書いてから記録を空にする(書く前に空にすると starts が 1 になる)
: > "$FAKE_LOG"
chk "同じプロジェクトの Unity が残っていれば起こさない" '[ "$(runsh)" != 0 ] && [ "$(starts)" = 0 ] && grep -q "残っています" "$W/out.txt"'
cleanup

echo "2. run.sh の普通の1回(偽の Unity が撮って閉じる)"
: > "$FAKE_LOG"; rc=$(runsh)
chk "終わりのコードが 0" '[ "$rc" = 0 ]'
chk "Unity を起こしたのは1回" '[ "$(starts)" = 1 ]'
chk "同時に Unity は1つまで" '[ "$(maxc)" -le 1 ]'
chk "時間の行が出る" 'grep -q "^時間" "$W/out.txt"'
chk "全体は取り込み〜数字まで(push を含まない)" 'grep -q "全体(取り込み〜数字)" "$W/out.txt" && grep -q "push は裏で" "$W/out.txt"'
i=0; while [ $i -lt 30 ] && ! grep -q "^push:" "$W/ss/push.log" 2>/dev/null; do sleep .5; i=$((i+1)); done
chk "裏の push が終わり、数字と画像が push 先にある" 'git -C "$W/remote.git" ls-tree -r --name-only main | grep -q "docs/debug/.*-v0/diag_report.txt" && git -C "$W/remote.git" ls-tree -r --name-only main | grep -q "docs/debug/.*-v0/04_A.jpg"'
chk "push のあと印(lock)が残らない" '[ ! -d "$R/.git/spacehotel_push.lock" ]'

echo "3. 変わっていない時の取り込み"
: > "$FAKE_LOG"; t=$(date +%s.%N); rc=$(runsh); tp=$(sed -n 's/^SPACEHOTEL_T_PULL=//p' "$W/ss/run_diag.txt")
chk "2回目も 0・取り込み ${tp} 秒(3秒未満。ここは手元の偽の push 先なので速さの目安だけ)" '[ "$rc" = 0 ] && awk -v x="$tp" "BEGIN{exit !(x<3)}"'
i=0; while [ $i -lt 30 ] && [ -d "$R/.git/spacehotel_push.lock" ]; do sleep .5; i=$((i+1)); done

echo "3b. 作る段(約32秒)を起こすか"
bd() { mkdir -p "$R/$(dirname "$1")"; echo "// $2" > "$R/$1"; git -C "$R" add -A; git -C "$R" commit -q -m "$1"; git -C "$R" push -q origin main; runsh >/dev/null; i=0; while [ $i -lt 30 ] && [ -d "$R/.git/spacehotel_push.lock" ]; do sleep .5; i=$((i+1)); done; sed -n 's/^BUILD=//p' "$W/ss/run_diag.txt"; }
chk "Mirror.shader だけ変わった回は作らない" '[ "$(bd Assets/SpaceHotel/Shaders/Mirror.shader a)" = 0 ]'
chk "ほかのシェーダーが変わった回は作る" '[ "$(bd Assets/SpaceHotel/Shaders/G1.shader b)" = 1 ]'
chk "前と同じ中身で push する物が無くても、印(lock)が残らない(残ると次の回が30秒待つ)" '[ ! -d "$R/.git/spacehotel_push.lock" ]'

echo "4. run.sh: 閉じたのに別の物を残す Unity"
: > "$FAKE_LOG"; rc=$(FAKE_MODE=detach runsh)
chk "終わりの印が無いので止まり、残りを知らせる" '[ "$rc" != 0 ] && grep -q "残っています" "$W/out.txt"'
rc=$(runsh)
chk "次の回は残りがあるので起こさない(起こしたのは合わせて1回)" '[ "$rc" != 0 ] && [ "$(starts)" = 1 ]'
cleanup

echo "5. keep_unity.sh(今は止めてある。わざと失敗させて止まるかだけ確かめる)"
kp() { (cd "$R" && KEEP_UNITY_FORCE=1 UNITY_PROJECT=$P KEEP_POLL=.2 KEEP_GAP=.2 timeout 40 sh tools/muse/keep_unity.sh) > "$W/keep$1.txt" 2>&1; echo $?; }
chk "KEEP_UNITY_FORCE が無ければ動かない" '(cd "$R" && UNITY_PROJECT=$P sh tools/muse/keep_unity.sh) >/dev/null 2>&1; [ $? != 0 ]'
: > "$FAKE_LOG"; rc=$(FAKE_MODE=early kp a)
chk "すぐ閉じるのが3回続くと止まる(起こしたのは3回)" '[ "$rc" = 1 ] && [ "$(starts)" = 3 ] && grep -q "3回続いた" "$W/keepa.txt"'
chk "その間も同時に Unity は1つまで" '[ "$(maxc)" -le 1 ]'
: > "$FAKE_LOG"; rc=$(FAKE_MODE=detach kp b)
chk "閉じたのに別の物が残ると、開き直さずに止まる(起こしたのは1回)" '[ "$rc" = 1 ] && [ "$(starts)" = 1 ]'
cleanup
: > "$FAKE_LOG"; FAKE_MODE=hang kp c >/dev/null & sleep 2
rc=$(FAKE_MODE=hang kp d)
chk "2つ目の keep_unity.sh は止まる(Unity は1つのまま)" '[ "$rc" = 1 ] && grep -q "もう動いています" "$W/keepd.txt" && [ "$(starts)" = 1 ]'
pkill -f "keep_unity_run" 2>/dev/null; cleanup; wait 2>/dev/null

echo "6. 見本のシェーダー差し替え(v19: 太陽を外す差し替えを見落として v14〜v18 の床に白い筋。一覧に無い差し替えがあれば失敗)"
hchk "見本の差し替えが全部 docs/ref-patches.txt に書いてある" 'python3 -I "$REPO/tools/selftest/ref_patches.py" "$REPO" > "$W/patch.txt" 2>&1'
cat "$W/patch.txt"
mkdir -p "$W/pt/docs/handoff" "$W/pt/tools/selftest"; cp "$REPO/docs/handoff/SpaceHotel_handoff.zip" "$W/pt/docs/handoff/"; grep -v "^m	" "$REPO/docs/ref-patches.txt" > "$W/pt/docs/ref-patches.txt"
hchk "わざと1行消すと失敗する(太陽を外す差し替えが無い一覧)" '! python3 -I "$REPO/tools/selftest/ref_patches.py" "$W/pt" > "$W/patch2.txt" 2>&1 && grep -q "一覧に無い: m" "$W/patch2.txt"'

echo "7. 試しは GameCI だけで回し、Muse は使わない(2026-12-13 ユーザー「もうミューズつかいたくない」。結果は main の push で docs/debug/ci/ に届く)"
chk "tools/ci/diag.env に今の版があり、Muse 向けの新しい版が無い" 'python3 -I "$REPO/tools/selftest/ci_trial.py" "$REPO" > "$W/ct.txt" 2>&1'
cat "$W/ct.txt"
mkdir -p "$W/ct/docs" "$W/ct/tools/ci"; printf '# Muse は使わない\n**版: v28**\n' > "$W/ct/docs/muse-debug.md"; printf 'SPACEHOTEL_DIAG=U\n' > "$W/ct/tools/ci/diag.env"
chk "わざと diag.env の版を無くすと失敗する" '! python3 -I "$REPO/tools/selftest/ci_trial.py" "$W/ct" > "$W/ct2.txt" 2>&1 && grep -q "版: vNN" "$W/ct2.txt"'
printf '# 版: v29\nSPACEHOTEL_DIAG=U\n' > "$W/ct/tools/ci/diag.env"; printf '# 版\n' > "$W/ct/docs/muse-batch-v29.md"
chk "わざと Muse 向けの v29 を作ると失敗する" '! python3 -I "$REPO/tools/selftest/ci_trial.py" "$W/ct" > "$W/ct3.txt" 2>&1 && grep -q "muse-batch-v29" "$W/ct3.txt"'
rm "$W/ct/docs/muse-batch-v29.md"
chk "Muse 向けの新しい版が無ければ通る" 'python3 -I "$REPO/tools/selftest/ci_trial.py" "$W/ct" > "$W/ct4.txt" 2>&1'

echo "7h. いつ何をしたかの記録 docs/worklog.md(2026-12-13 ユーザー「いつ何したかのログはとっててね」。Assets/・tools/ を変えたら1行足す、追記だけ)"
chk "Assets/ か tools/ を変えたら docs/worklog.md に行が増えている・形どおり" 'python3 -I "$REPO/tools/selftest/worklog_check.py" "$REPO" > "$W/wl.txt" 2>&1'
cat "$W/wl.txt"
WL="$W/wl"; mkdir -p "$WL/docs" "$WL/tools"; git -C "$WL" init -q; git -C "$WL" config user.email t@t; git -C "$WL" config user.name t
printf -- '- 2026-12-13 20:00 [試し] 始め\n' > "$WL/docs/worklog.md"; echo a > "$WL/tools/a"; git -C "$WL" add -A; git -C "$WL" commit -qm 1
echo b > "$WL/tools/a"; git -C "$WL" commit -qam 2
chk "わざと記録なしで tools/ を変えると失敗する" '! python3 -I "$REPO/tools/selftest/worklog_check.py" "$WL" > "$W/wl2.txt" 2>&1 && grep -q "行が増えていない" "$W/wl2.txt"'
printf -- '- 2026-12-13 20:05 [試し] a を b に\n' >> "$WL/docs/worklog.md"; echo c > "$WL/tools/a"; git -C "$WL" commit -qam 3
chk "記録を1行足せば通る" 'python3 -I "$REPO/tools/selftest/worklog_check.py" "$WL" > "$W/wl3.txt" 2>&1'
printf -- '- 2026-12-13 20:09 [試し] 書き換えた\n' > "$WL/docs/worklog.md"; git -C "$WL" commit -qam 4
chk "わざと前の行を消すと失敗する(追記だけ)" '! python3 -I "$REPO/tools/selftest/worklog_check.py" "$WL" > "$W/wl4.txt" 2>&1 && grep -q "追記だけ" "$W/wl4.txt"'
printf -- '<<<<<<< HEAD\n- 2026-12-13 20:10 [試し] 片方\n=======\n- 2026-12-13 20:11 [試し] もう片方\n>>>>>>> origin/main\n' >> "$WL/docs/worklog.md"
chk "わざと取り込みの食い違いの印を残すと失敗する(2026-12-13 4288caf)" '! python3 -I "$REPO/tools/selftest/worklog_check.py" "$WL" > "$W/wl5.txt" 2>&1 && grep -q "食い違いの印" "$W/wl5.txt"'

echo "7i. 見本との比べは4項目(形・色・明るさ・物)の列がそろう(2026-12-13 ユーザー「比べるのは何 ひかりかただけ？」「うっかりやん」)"
chk "SpaceHotelFloors.cs と docs/debug/floors の報告に4項目の表がそろう" 'python3 -I "$REPO/tools/selftest/compare4_check.py" "$REPO" > "$W/c4.txt" 2>&1'
cat "$W/c4.txt"
C4="$W/c4"; mkdir -p "$C4/Assets/SpaceHotel/Editor" "$C4/docs/debug/floors/2099-01-01-x-r1"; cp "$REPO/Assets/SpaceHotel/Editor/SpaceHotelFloors.cs" "$C4/Assets/SpaceHotel/Editor/"
printf '4項目の表\n| 場所 | 階 | 名前 | 形 | 色 | 明るさ | 物 |\n| 03 | 2F | 天球儀 | 形 0.611 | 色 23.1 | 明るさ -18.2 | 物 ずれ(0,5)・違うマス 3/32 |\n' > "$C4/docs/debug/floors/2099-01-01-x-r1/floors_report.txt"
chk "4列そろった報告なら通る" 'python3 -I "$REPO/tools/selftest/compare4_check.py" "$C4" > "$W/c42.txt" 2>&1'
sed -i 's/ 物 ずれ(0,5)・違うマス 3\/32 |/|/; s/ 明るさ | 物 |/ 明るさ |/' "$C4/docs/debug/floors/2099-01-01-x-r1/floors_report.txt"
chk "わざと報告の「物」の列を消すと失敗する" '! python3 -I "$REPO/tools/selftest/compare4_check.py" "$C4" > "$W/c43.txt" 2>&1 && grep -q "4項目の表が無い" "$W/c43.txt"'
sed -i 's/色 {s.c4.color:0.0} | //' "$C4/Assets/SpaceHotel/Editor/SpaceHotelFloors.cs"
chk "わざと SpaceHotelFloors.cs の「色」の列を消すと失敗する" '! python3 -I "$REPO/tools/selftest/compare4_check.py" "$C4" > "$W/c44.txt" 2>&1 && grep -q "「色」の列が無い" "$W/c44.txt"'

echo "7j. 後処理(PostProcessVolume)を探す所は全体か場所ごとかを選ぶ(2026-12-13 2F〜7F の場所ごとの後処理を足して、Diag が違う方を拾い v35 の1回目が止まった)"
chk "Assets の C# に後処理を1つだけ取る探し方が無い" 'python3 -I "$REPO/tools/selftest/volume_pick_check.py" "$REPO" > "$W/vp.txt" 2>&1'
VP="$W/vp"; mkdir -p "$VP/Assets"; printf 'class A{ void F(){ var v = Object.FindObjectOfType<UnityEngine.Rendering.PostProcessing.PostProcessVolume>(); } }\n' > "$VP/Assets/A.cs"
chk "わざと FindObjectOfType<PostProcessVolume>() を書くと失敗する" '! python3 -I "$REPO/tools/selftest/volume_pick_check.py" "$VP" > "$W/vp2.txt" 2>&1 && grep -q "1つだけ取る" "$W/vp2.txt"'

echo "7m. 2F〜7F の撮る的は 16bit 小数が既定(2026-12-14 [2F〜7F] ARGB32 の的で明るさが 1 で切れ、r12〜r18 のにじみの試しが本番と違う条件だった)"
chk "SpaceHotelFloors.cs の撮る的が既定で ARGBHalf" 'grep -q "rt32 ? RenderTextureFormat.ARGB32 : RenderTextureFormat.ARGBHalf" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelFloors.cs"'
sed 's/rt32 ? RenderTextureFormat.ARGB32 : RenderTextureFormat.ARGBHalf/RenderTextureFormat.ARGB32/' "$REPO/Assets/SpaceHotel/Editor/SpaceHotelFloors.cs" > "$W/rt.cs"
chk "わざと的を ARGB32 だけにすると失敗する" '! grep -q "rt32 ? RenderTextureFormat.ARGB32 : RenderTextureFormat.ARGBHalf" "$W/rt.cs"'

echo "7o. ほかの試しも書くフォルダを丸ごと消さない(2026-12-14 [2F〜7F] shoot-extra.yml が docs/ref/extra を rm -rf して失敗のまま push し、light_contrib・walk_heights・5F/6F の見本が消えた b85a1ad)"
chk "workflow の rm -rf docs/… に、ほかの workflow が書いていない" 'python3 -I "$REPO/tools/selftest/shared_dirs.py" "$REPO" > "$W/sd.txt" 2>&1'
cat "$W/sd.txt"
mkdir -p "$W/sd/.github/workflows" && cp "$REPO"/.github/workflows/*.yml "$W/sd/.github/workflows/" && printf 'steps:\n  - run: rm -rf docs/ref/extra && echo\n' > "$W/sd/.github/workflows/zz.yml"
chk "わざと docs/ref/extra を丸ごと消す workflow を足すと失敗する" '! python3 -I "$REPO/tools/selftest/shared_dirs.py" "$W/sd" > "$W/sd2.txt" 2>&1 && grep -q "丸ごと消す" "$W/sd2.txt"'

echo "7s. 作業場を書き換える workflow は pull に --autostash を付ける(2026-12-14 [2F〜7F] r40: 書き出し直しで Assets/ が変わったままで pull が止まり、結果が push されなかった)"
chk "Assets/ を書き換える workflow の git pull --rebase に --autostash がある" 'python3 -I "$REPO/tools/selftest/dirty_pull.py" "$REPO" > "$W/dp.txt" 2>&1'
cat "$W/dp.txt"
mkdir -p "$W/dp/.github/workflows" && printf 'steps:\n  - run: cp a Assets/b\n  - run: git pull -q --rebase origin x\n' > "$W/dp/.github/workflows/zz.yml"
chk "わざと --autostash の無い pull を足すと失敗する" '! python3 -I "$REPO/tools/selftest/dirty_pull.py" "$W/dp" > "$W/dp2.txt" 2>&1'

echo "7t. 取り込んで push する繰り返しは、食い違ったら戻し、push できなければ失敗にする(2026-12-15 [色] r59: runs.log の食い違いで結果が消えたのに unity-diag は成功になった)"
chk "workflow の push の繰り返しに rebase --abort と失敗の終わりがあり、記録は merge=union" 'python3 -I "$REPO/tools/selftest/push_loops.py" "$REPO" > "$W/pl.txt" 2>&1'
cat "$W/pl.txt"
mkdir -p "$W/pl/.github/workflows" && cp "$REPO/.gitattributes" "$W/pl/" && printf 'steps:\n  - run: |\n      for i in 1 2 3 4; do git pull -q --rebase origin x && git push -q origin HEAD:x && break; sleep 3; done\n' > "$W/pl/.github/workflows/zz.yml"
chk "わざと元の繰り返し(r59 の形)に戻すと失敗する" '! python3 -I "$REPO/tools/selftest/push_loops.py" "$W/pl" > "$W/pl2.txt" 2>&1'

echo "7u. 数え上げる見積もりは、上位の物を名前付きで、桁外れの物を外して書き出す(2026-12-15 [色] v69: 空と地球まで数えて面積 1 億 m2 超を出した)"
chk "見積もりの関数が上位と桁外れを書き出す" 'python3 -I "$REPO/tools/selftest/est_top.py" "$REPO" > "$W/et.txt" 2>&1'
cat "$W/et.txt"
mkdir -p "$W/et/Assets/SpaceHotel/Editor" && printf '        static string X()\n        {\n            var s = "見積もり: 面積";\n            return s;\n        }\n' > "$W/et/Assets/SpaceHotel/Editor/Z.cs"
chk "わざと上位も桁外れも書かない見積もり(v69 の形)を置くと失敗する" '! python3 -I "$REPO/tools/selftest/est_top.py" "$W/et" > "$W/et2.txt" 2>&1'

echo "7v. 場所ごとの設定(箱・範囲の後処理)の決めごとには、範囲に入る撮る場所を全部並べて場所ごとの数字を書く(2026-12-15 [色] v71: r07・r08 だけで強さ 9 を決め、r06 などを見ていなかった)"
chk "look-decisions の範囲の決めごとに範囲内の場所と数字がある" 'python3 -I "$REPO/tools/selftest/range_views.py" "$REPO" > "$W/rv.txt" 2>&1'
cat "$W/rv.txt"
mkdir -p "$W/rv/docs" && printf -- '- 2026-12-15 07:00 [試し] バーの箱: 1F r07・r08 の明るさで 9 → あり / 2F〜7F 外 → なし / 決め: 置く\n' > "$W/rv/docs/look-decisions.md"
chk "わざと範囲内の場所の無い箱の決めごと(v71 の形)を書くと失敗する" '! python3 -I "$REPO/tools/selftest/range_views.py" "$W/rv" > "$W/rv2.txt" 2>&1'

echo "7w. workflow の Python が numpy などを使うなら、同じ workflow で入れ、-I で呼ばない(2026-12-15 [色] render-bgm: 手元でだけ試して1回目、python3 -I で pip の numpy が見えず2回目が止まった)"
chk "workflow の Python の入れ忘れ・-I が無い" 'python3 -I "$REPO/tools/selftest/workflow_py_libs.py" "$REPO" > "$W/wp.txt" 2>&1'
cat "$W/wp.txt"
mkdir -p "$W/wp/.github/workflows" "$W/wp/tools/x" && printf 'import sys, numpy as np\n' > "$W/wp/tools/x/a.py" && printf 'jobs:\n  a:\n    steps:\n      - run: python3 -I tools/x/a.py\n' > "$W/wp/.github/workflows/a.yml"
chk "わざと numpy を入れずに -I で呼ぶ workflow(render-bgm 1回目の形)を書くと失敗する" '! python3 -I "$REPO/tools/selftest/workflow_py_libs.py" "$W/wp" > "$W/wp2.txt" 2>&1 && grep -q "入れていない" "$W/wp2.txt" && grep -q "python3 -I" "$W/wp2.txt"'

echo "7x. 「入れた・入った」は確かめた結果が出てから書く(2026-12-15 [色] BGM を足しただけで「入れた」と書き、実は GitHub の Unity に写っていなかった)"
chk "worklog の「入れた・入った・置いた」の行に「確かめ:」と結果がある" 'python3 -I "$REPO/tools/selftest/claim_check.py" "$REPO" > "$W/cc.txt" 2>&1'
cat "$W/cc.txt"
mkdir -p "$W/cc/docs" && printf -- '- 2026-12-15 09:30 [試し] Builder に BGM を入れた\n' > "$W/cc/docs/worklog.md"
chk "わざと確かめなしで「入れた」と書くと失敗する" '! python3 -I "$REPO/tools/selftest/claim_check.py" "$W/cc" > "$W/cc2.txt" 2>&1'
printf -- '- 2026-12-15 09:30 [試し] BGM が入った 確かめ: docs/debug/ci/x/cluster_report.txt の「音: BGM」1 行\n' > "$W/cc/docs/worklog.md"
chk "確かめと結果の場所があれば通る" 'python3 -I "$REPO/tools/selftest/claim_check.py" "$W/cc" > "$W/cc3.txt" 2>&1'

echo "7y. Unity を docker run する job は先に場所を空ける(2026-12-15 [色] cluster-upload r2 の登録が残り 73 MB で止まった)"
chk "Unity を docker run する job に「場所を空ける」段がある" 'python3 -I "$REPO/tools/selftest/disk_free.py" "$REPO" > "$W/df.txt" 2>&1'
cat "$W/df.txt"
mkdir -p "$W/df/.github/workflows" && printf 'env: { I: unityci/editor:x }\njobs:\n  a:\n    steps:\n      - run: docker run x\n' > "$W/df/.github/workflows/a.yml"
chk "わざと場所を空けない job を書くと失敗する" '! python3 -I "$REPO/tools/selftest/disk_free.py" "$W/df" > "$W/df2.txt" 2>&1'

echo "7p. 無料枠の記録(リポジトリの外 /mnt/project-files/space-hotel/credit-log.md。2026-12-14 ユーザー「無料枠が使えるのか使えないのか判断しながらかいはつしてくれる？」。額が増えないのに進め、5時間枠を使い切った)"
chk "外の無料枠の記録があり(GitHub の機械では見ない)、行が形どおり・増えていない「後」に止めたがある" 'python3 -I "$REPO/tools/selftest/credit_log.py" "$REPO" > "$W/cl.txt" 2>&1'
cat "$W/cl.txt"
mkdir -p "$W/cl/docs" && printf -- '- 2026-12-14 06:20 [試し] 前 $100 週10%% a\n- 2026-12-14 06:30 [試し] 後 $100 週11%% b\n' > "$W/cl/docs/credit-log.md"
chk "わざと額が増えず週%% が上がった「後」を止めずに書くと失敗する" '! python3 -I "$REPO/tools/selftest/credit_log.py" "$W/cl" > "$W/cl2.txt" 2>&1 && grep -q "プランに付いている" "$W/cl2.txt"'
printf -- '- 2026-12-14 06:20 [試し] 前 $100 週10%% a\n- 2026-12-14 06:30 [試し] 後 $100 b\n' > "$W/cl/docs/credit-log.md"
chk "わざと額が増えない「後」に週%% を書かないと失敗する" '! python3 -I "$REPO/tools/selftest/credit_log.py" "$W/cl" > "$W/cl4.txt" 2>&1 && grep -q "週% を書いていない" "$W/cl4.txt"'
printf -- '- 2026-12-14 06:20 [試し] 前 $100 週10%% a\n- 2026-12-14 06:30 [試し] 後 $100 週10%% b\n' > "$W/cl/docs/credit-log.md"
chk "額が増えなくても週%% が同じなら止めない(06:55 の間違った止め)" 'python3 -I "$REPO/tools/selftest/credit_log.py" "$W/cl" > "$W/cl5.txt" 2>&1'
chk "決まりに「線に届きそうなら止める」と書いていない(2026-12-15 [2F〜7F] 67 ドルで早すぎる止め)" '! grep -n "届きそうなら止め\|届きそうなら、手の前に止め" "$REPO/CLAUDE.md" "$REPO/tools/selftest/credit_log.py"'
printf -- '- 2026/12/14 [試し] 266\n' > "$W/cl/docs/credit-log.md"
chk "わざと形の違う行を書くと失敗する" '! python3 -I "$REPO/tools/selftest/credit_log.py" "$W/cl" > "$W/cl3.txt" 2>&1 && grep -q "形が違う" "$W/cl3.txt"'

echo "7q. 見た目の設定を決めた記録 docs/look-decisions.md に階ごとの結果があり、階で向きが逆なら見本のコードの行がある(2026-12-14 霧を 29 か所の平均 1 つで全体なしに決めたミス。見本は 1F だけ霧)"
chk "docs/look-decisions.md の各行に階ごとの「→」が2つ以上・決め:・逆なら見本の行" 'python3 -I "$REPO/tools/selftest/look_decisions.py" "$REPO" > "$W/ld.txt" 2>&1'
cat "$W/ld.txt"
mkdir -p "$W/ld/docs" && printf -- '- 2026-12-14 07:00 [試し] 霧: 1F あり 5.1・なし 6.3 → あり / 2F〜7F あり 7.5・なし 6.4 → なし / 決め: 平均でなし\n' > "$W/ld/docs/look-decisions.md"
chk "わざと階で逆なのに見本の行なしで決めると失敗する" '! python3 -I "$REPO/tools/selftest/look_decisions.py" "$W/ld" > "$W/ld2.txt" 2>&1 && grep -q "見本のコードの行" "$W/ld2.txt"'

echo "7r. worklog のミス・間違いの行に、なぜ・記録・仕組み・やり直しがある(2026-12-14 指示 20261214070500061「聞いてなくてもこたえて」)"
chk "docs/worklog.md の 07:05 からのミスの行に4つそろう" 'python3 -I "$REPO/tools/selftest/mistake_lines.py" "$REPO" > "$W/ml.txt" 2>&1'
cat "$W/ml.txt"
mkdir -p "$W/ml/docs" && printf -- '- 2026-12-14 07:10 [試し] 霧を全体で切ったのはミス\n' > "$W/ml/docs/worklog.md"
chk "わざと4つの無いミスの行を書くと失敗する" '! python3 -I "$REPO/tools/selftest/mistake_lines.py" "$W/ml" > "$W/ml2.txt" 2>&1 && grep -q "やり直し が無い" "$W/ml2.txt"'

echo "7b. 短い試しの種類の数がそろい、頭の文字が重ならない(2026-12-13 v24 準備で S と X が重なりかけた。重なると別の試しが撮られる)"
chk "SpaceHotelDiag.cs の names・offs・ons の数が同じで、頭の文字が重ならない" 'python3 -I "$REPO/tools/selftest/diag_variants.py" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelDiag.cs" > "$W/dv.txt" 2>&1'
cat "$W/dv.txt"
sed 's/"U_設定どおり/"S_設定どおり/' "$REPO/Assets/SpaceHotel/Editor/SpaceHotelDiag.cs" > "$W/dv.cs"
chk "わざと頭の文字を重ねると失敗する" '! python3 -I "$REPO/tools/selftest/diag_variants.py" "$W/dv.cs" > "$W/dv2.txt" 2>&1 && grep -q "重なる頭の文字 \[" "$W/dv2.txt"'

echo "7k. SPACEHOTEL_SET を書いたら撮る物に U を入れる(2026-12-13 v40 r27 で SET=hdrcheck=1・DIAG=A にし、確かめが走らなかった)"
chk "diag.env の SET があれば DIAG に U がある" 'python3 -I "$REPO/tools/selftest/set_needs_u.py" "$REPO/tools/ci/diag.env" > "$W/su.txt" 2>&1'
printf 'SPACEHOTEL_DIAG=A\nSPACEHOTEL_SET=hdrcheck=1\n' > "$W/su.env"
chk "わざと SET あり・DIAG=A にすると失敗する" '! python3 -I "$REPO/tools/selftest/set_needs_u.py" "$W/su.env" > "$W/su2.txt" 2>&1 && grep -q "U が無い" "$W/su2.txt"'
printf 'SPACEHOTEL_DIAG=Aa\nSPACEHOTEL_SETS=pp=Bloom.intensity=0|pp=Bloom.intensity=0\n' > "$W/su3.env"
chk "わざと SETS が2つ・DIAG=Aa にすると失敗する(v57)" '! python3 -I "$REPO/tools/selftest/set_needs_u.py" "$W/su3.env" > "$W/su4.txt" 2>&1 && grep -q "そろっていない" "$W/su4.txt"'

echo "7l. Diag が書き出す物は unity_diag.sh と workflow の両方が届ける(2026-12-13 v43 r31 で HDR を書き出したが unity_diag.sh が .jpg しか写さず、1回むだにした)"
chk "Diag の書き出す物を、unity_diag.sh と unity-diag.yml が両方とも写す" 'python3 -I "$REPO/tools/selftest/outputs_delivered.py" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelDiag.cs" "$REPO/tools/ci/unity_diag.sh" "$REPO/.github/workflows/unity-diag.yml" > "$W/od.txt" 2>&1'
grep -v "_hdr.f16.gz" "$REPO/tools/ci/unity_diag.sh" > "$W/od.sh"
chk "わざと unity_diag.sh から HDR を写す行を抜くと失敗する" '! python3 -I "$REPO/tools/selftest/outputs_delivered.py" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelDiag.cs" "$W/od.sh" "$REPO/.github/workflows/unity-diag.yml" > "$W/od2.txt" 2>&1 && grep -q "届けていない" "$W/od2.txt"'

echo "7n. GitHub の Unity の試しは本番(Builder の既定)と同じ見た目の設定で回す(2026-12-14 [色] v50・v51: diag.env の FALLOFF=1 で本番に無い形を測り続け、近くの光が効かない形ににじみを合わせていた)"
chk "tools/ci の env に、理由なしの見た目の違う切り替え(SUN・FALLOFF=1)が無い" 'python3 -I "$REPO/tools/selftest/same_as_prod.py" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs" "$REPO"/tools/ci/*.env > "$W/sp.txt" 2>&1'
printf 'SPACEHOTEL_FALLOFF=1\n' > "$W/sp.env"
chk "わざと FALLOFF=1 を理由なしで書くと失敗する" '! python3 -I "$REPO/tools/selftest/same_as_prod.py" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs" "$W/sp.env" > "$W/sp2.txt" 2>&1 && grep -q "本番と違う設定" "$W/sp2.txt"'
printf 'SPACEHOTEL_CELL=8\n' > "$W/sp4.env"
chk "わざと CELL=8 を理由なしで書くと失敗する(2026-12-14 v67: v12 から diag.env に残り、本番の既定 0 と違う形で撮っていた)" '! python3 -I "$REPO/tools/selftest/same_as_prod.py" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs" "$W/sp4.env" > "$W/sp5.txt" 2>&1 && grep -q "本番と違う設定" "$W/sp5.txt"'
printf '# 本番と違う設定: 試しのため\nSPACEHOTEL_FALLOFF=1\n' > "$W/sp3.env"
chk "理由の行があれば通る" 'python3 -I "$REPO/tools/selftest/same_as_prod.py" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs" "$W/sp3.env" > "$W/sp4.txt" 2>&1'

echo "7c. 新しい版の前に調べた URL がある(2026-12-13: v19〜v23 で床の反射を自己流で試し、cluster の公式資料とネットを見ていなかった)"
chk "v24 からの版に、cluster の公式資料とネットの「調べた所:」URL がある" 'python3 -I "$REPO/tools/selftest/research_urls.py" "$REPO" > "$W/ru.txt" 2>&1'
cat "$W/ru.txt"
mkdir -p "$W/ru/docs"; printf '# 今\n**版: v99**\n結果は docs/debug に push\n' > "$W/ru/docs/muse-debug.md"
chk "わざと「調べた所:」を無くすと失敗する" '! python3 -I "$REPO/tools/selftest/research_urls.py" "$W/ru" > "$W/ru2.txt" 2>&1 && grep -q "調べた所:」の行が無い" "$W/ru2.txt"'
printf '# 今\n**版: v99**\n- 調べた所: https://example.com/a\n' > "$W/ru/docs/muse-debug.md"
chk "わざと cluster の公式資料の URL を無くすと失敗する" '! python3 -I "$REPO/tools/selftest/research_urls.py" "$W/ru" > "$W/ru3.txt" 2>&1 && grep -q "cluster の公式資料" "$W/ru3.txt"'

echo "7d. 自作の式を変える版は、先に公式の形で試した版を書く(2026-12-13 v24: 公式の作り方を見つけたのに自作の鏡の式を直した)"
chk "v26 からの版で、自作の .shader を変えるなら「公式の形で試した版:」の行がある" 'python3 -I "$REPO/tools/selftest/official_first.py" "$REPO" > "$W/of.txt" 2>&1'
cat "$W/of.txt"
mkdir -p "$W/of/docs"; printf '# 今\n**版: v99**\n変わったファイル:\n- `Assets/SpaceHotel/Shaders/Mirror.shader`\ngit が使えない時は\n結果は docs/debug に push\n' > "$W/of/docs/muse-debug.md"
chk "わざと行を無くして自作の式を変えると失敗する" '! python3 -I "$REPO/tools/selftest/official_first.py" "$W/of" > "$W/of2.txt" 2>&1 && grep -q "公式の形で試した版" "$W/of2.txt"'
printf '# 今\n**版: v99**\n変わったファイル:\n- `Assets/SpaceHotel/Shaders/Mirror.shader`\ngit が使えない時は\n- 公式の形で試した版: v26(Standard でも黒)\n' > "$W/of/docs/muse-debug.md"
chk "行があれば通る" 'python3 -I "$REPO/tools/selftest/official_first.py" "$W/of" > "$W/of3.txt" 2>&1'

echo "7e. 進み具合は docs/progress.md から数える(2026-12-13: 見本は7階なのに「建物は済・半分」と記憶で答えた)"
hchk "見本の階の数と表の階の行の数、全体の割合が合う" 'python3 -I "$REPO/tools/selftest/progress_floors.py" "$REPO" > "$W/pf.txt" 2>&1'
cat "$W/pf.txt"
mkdir -p "$W/pf/docs"; grep -v "^| 7F" "$REPO/docs/progress.md" > "$W/pf/docs/progress.md"
hchk "わざと 7F の行を消すと失敗する" '! python3 -I "$REPO/tools/selftest/progress_floors.py" "$W/pf" "$REPO/docs/handoff/SpaceHotel_handoff.zip" > "$W/pf2.txt" 2>&1 && grep -q "階の数が合わない" "$W/pf2.txt"'
sed 's/全体: [0-9]*%/全体: 50%/' "$REPO/docs/progress.md" > "$W/pf/docs/progress.md"
hchk "わざと全体を 50% にすると失敗する" '! python3 -I "$REPO/tools/selftest/progress_floors.py" "$W/pf" "$REPO/docs/handoff/SpaceHotel_handoff.zip" > "$W/pf3.txt" 2>&1 && grep -q "全体の割合が表と合わない" "$W/pf3.txt"'

echo "7f. 試しの値には出どころを書く(2026-12-13: v27 で床の金属感を当てずっぽう3通りで撮ろうとした)"
chk "v27 からの版で、SPACEHOTEL_SET の値ごとに「値の出どころ:」(URL か index.html NNN行)がある" 'python3 -I "$REPO/tools/selftest/value_sources.py" "$REPO" > "$W/vs.txt" 2>&1'
cat "$W/vs.txt"
mkdir -p "$W/vs/docs"; printf '# 今\n**版: v99**\nSPACEHOTEL_SET=sun=0;mat=Floor_Mirror:_Metallic=0.5\n' > "$W/vs/docs/muse-debug.md"
chk "わざと出どころを無くすと失敗する" '! python3 -I "$REPO/tools/selftest/value_sources.py" "$W/vs" > "$W/vs2.txt" 2>&1 && grep -q "値の出どころ" "$W/vs2.txt"'
printf '# 今\n**版: v99**\nSPACEHOTEL_SET=sun=0;mat=Floor_Mirror:_Metallic=0.5\n- 値の出どころ: mat=Floor_Mirror:_Metallic=0.5 ← index.html 278行\n' > "$W/vs/docs/muse-debug.md"
chk "出どころがあれば通る" 'python3 -I "$REPO/tools/selftest/value_sources.py" "$W/vs" > "$W/vs3.txt" 2>&1'
printf '# 今\n**版: v99**\nSPACEHOTEL_SET=sun=0;mat=Floor_Mirror:_Metallic=0.5\n- 値の出どころ: mat=Floor_Mirror:_Metallic=0.5 ← たぶんこのくらい\n' > "$W/vs/docs/muse-debug.md"
chk "わざと URL も行番号も無い出どころにすると失敗する" '! python3 -I "$REPO/tools/selftest/value_sources.py" "$W/vs" > "$W/vs4.txt" 2>&1'

echo "7g. GitHub の Unity(tools/ci/unity_diag.sh。偽の Unity と偽のライセンスで)"
CW="$W/ci"; mkdir -p "$CW"
ci() { # $1=名前 残りは環境変数。結果のコードを返す
  n=$1; shift; rm -rf "$CW/out$n"; mkdir -p "$CW/out$n" "$CW/ss$n"
  env -u UNITY_EMAIL -u UNITY_PASSWORD -u UNITY_LICENSE -u CI_MANIFEST -u CI_EXTRA_CS -u CI_RESULT -u CI_REPORT -u CI_OK_GREP -u CI_UNITY_TIMEOUT -u CI_BUILD_TARGET -u CI_METHOD -u CI_NO_QUIT HOME="$CW/home" CI_REPO="$REPO" CI_PROJECT="$CW/proj" CI_OUT="$CW/out$n" \
    UNITY_CMD="$REPO/tools/selftest/fake_ci_unity.sh" LIC_CMD="$REPO/tools/selftest/fake_lic.sh" CI_SKIP_APT=1 SPACEHOTEL_SS="$CW/ss$n" "$@" \
    sh "$REPO/tools/ci/unity_diag.sh" > "$CW/log$n.txt" 2>&1; echo $?
}
# 2026-12-27 指示 20261227161100260: 予約表の待ちが組に1つしか残らず、world/test-room の待ちの回(r126)が main の回に取り消された
chk "予約表(world-queue)は待ちを全部残す(queue: max)" 'grep -q "^concurrency: { group: \"world-pipeline\${{ github.ref_name != .main. && format(.-{0}., github.ref_name) || .. }}\", cancel-in-progress: false, queue: max }" "$REPO/.github/workflows/world-queue.yml"'
chk "Unity を回すワークフローは全部 queue: max で、組は2つまで(1席は同時に2台まで)" 'python3 -I "$REPO/tools/selftest/unity_groups.py" "$REPO" > "$CW/ug.txt" 2>&1'
cat "$CW/ug.txt"
mkdir -p "$CW/wf/.github/workflows"; for n in a b c; do printf 'env: { IMAGE: unityci/editor:x }\nconcurrency: { group: u%s, cancel-in-progress: false, queue: max }\n' $n > "$CW/wf/.github/workflows/$n.yml"; done
chk "わざと組を3つにすると失敗する" '! python3 -I "$REPO/tools/selftest/unity_groups.py" "$CW/wf" > "$CW/ug2.txt" 2>&1 && grep -q "組が 3 個" "$CW/ug2.txt"'
rm "$CW/wf/.github/workflows/c.yml"; printf 'env: { IMAGE: unityci/editor:x }\nconcurrency: { group: ub, cancel-in-progress: false }\n' > "$CW/wf/.github/workflows/b.yml"
chk "わざと queue: max を無くすと失敗する" '! python3 -I "$REPO/tools/selftest/unity_groups.py" "$CW/wf" > "$CW/ug3.txt" 2>&1 && grep -q "queue: max が無い: b.yml" "$CW/ug3.txt"'
SEC="UNITY_EMAIL=ci-user@example.invalid UNITY_PASSWORD=Pw-Secret-123"
: > "$FAKE_LOG"
chk "秘密が無ければ Unity を起こさずに止まる" '[ "$(ci a)" = 3 ] && [ ! -s "$FAKE_LOG" ] && grep -q "秘密がありません" "$CW/outa/status.txt"'
rc=$(eval ci b $SEC)
chk "普通の1回: 撮った物・時間・設定を置き、ライセンスを返す" '[ "$rc" = 0 ] && [ -f "$CW/outb/diag_report.txt" ] && [ -f "$CW/outb/04_A.jpg" ] && grep -q "Unity で撮る" "$CW/outb/ci_times.txt" && grep -q "返した" "$CW/outb/ci_times.txt" && grep -q -- "-returnlicense" "$FAKE_LOG"'
chk "Assets/SpaceHotel の下のフォルダ(Built・Cache を除く)は全部 Unity のプロジェクトに写る(2026-12-15 [色] Audio が写らず曲が入らなかった)" '(for m in $(cd "$REPO/Assets/SpaceHotel" && ls -d */ | tr -d /); do case "$m" in Built|Cache) continue;; esac; [ -d "$CW/proj/Assets/SpaceHotel/$m" ] || { echo "写らない: $m"; exit 1; }; done)'
chk "撮る物は tools/ci/diag.env のとおり(FAST・VIEWS・DIAG・SET)" 'grep -qx "SPACEHOTEL_FAST=1" "$CW/outb/run_diag.txt" && grep -qx "$(grep "^SPACEHOTEL_VIEWS=" "$REPO/tools/ci/diag.env")" "$CW/outb/run_diag.txt" && grep -qx "$(grep "^SPACEHOTEL_DIAG=" "$REPO/tools/ci/diag.env")" "$CW/outb/run_diag.txt" && { S=$(grep "^SPACEHOTEL_SET=." "$REPO/tools/ci/diag.env"); [ -z "$S" ] || grep -qxF "$S" "$CW/outb/run_diag.txt"; }'
chk "結果のどこにもパスワードとメールが残らない(Unity がログに書いても消す)" '! grep -rqF "Pw-Secret-123" "$CW/outb" && ! grep -rqF "ci-user@example.invalid" "$CW/outb" && [ -f "$CW/outb/unity_tail.txt" ]'
chk "初回だけ色空間の準備をする(1回目で1回)" '[ "$(grep -c "SpaceHotelCi.Prepare" "$FAKE_LOG")" = 1 ]'
rc=$(eval ci c $SEC CI_DIAG=MZ)
chk "2回目は準備を省く・この回だけ撮る物を変えられる" '[ "$rc" = 0 ] && [ "$(grep -c "SpaceHotelCi.Prepare" "$FAKE_LOG")" = 1 ] && grep -qx "SPACEHOTEL_DIAG=MZ" "$CW/outc/run_diag.txt"'
: > "$FAKE_LOG"; rc=$(eval ci d $SEC FAKE_MODE=fail)
chk "Unity が撮れずに閉じても止まり、ライセンスは返す" '[ "$rc" = 6 ] && grep -q -- "-returnlicense" "$FAKE_LOG"'
: > "$FAKE_LOG"; rc=$(eval ci e $SEC FAKE_LIC=bad)
chk "ライセンスが取れなければ Unity を起こさない(失敗の文からもメールを消す)" '[ "$rc" = 4 ] && [ ! -s "$FAKE_LOG" ] && [ -f "$CW/oute/license_try.txt" ] && ! grep -rqF "ci-user@example.invalid" "$CW/oute"'
: > "$FAKE_LOG"; rc=$(eval ci f $SEC CI_METHOD=SpaceHotel.SpaceHotelFloors.RunCi CI_RESULT=Unity_floors CI_REPORT=floors_report.txt)
chk "階ごとの比べの入口でも回り、報告と画像を置く(unity-floors.yml)" '[ "$rc" = 0 ] && grep -q "SpaceHotelFloors.RunCi" "$FAKE_LOG" && [ -f "$CW/outf/floors_report.txt" ] && [ -f "$CW/outf/03_2F_a.jpg" ] && grep -qx ok "$CW/outf/status.txt"'
: > "$FAKE_LOG"; rc=$(eval ci g $SEC CI_MANIFEST=tools/ci/cluster/manifest.json CI_EXTRA_CS=tools/ci/SpaceHotelCluster.cs CI_BUILD_TARGET=Win CI_METHOD=SpaceHotel.SpaceHotelCluster.Check CI_RESULT=Unity_cluster CI_REPORT=cluster_report.txt "CI_OK_GREP='結果: ok'" CLUSTER_PLATFORM=windows)
chk "cluster の確かめ: CCK 入りの manifest・足す .cs・-buildTarget で回る(cluster-check.yml)" '[ "$rc" = 0 ] && grep -q "mu.cluster.cluster-creator-kit" "$CW/proj/Packages/manifest.json" && [ -f "$CW/proj/Assets/Editor/SpaceHotelCluster.cs" ] && grep -q -- "-buildTarget Win" "$FAKE_LOG" && grep -qx ok "$CW/outg/status.txt"'
rc=$(eval ci h $SEC CI_MANIFEST=tools/ci/cluster/manifest.json CI_EXTRA_CS=tools/ci/SpaceHotelCluster.cs CI_METHOD=SpaceHotel.SpaceHotelCluster.Check CI_RESULT=Unity_cluster CI_REPORT=cluster_report.txt "CI_OK_GREP='結果: ok'" FAKE_MODE=ng)
chk "cluster の確かめ: 報告が ok でなければ失敗(7)にする" '[ "$rc" = 7 ] && grep -q "^ng" "$CW/outh/status.txt"'
chk "cluster の確かめの workflow は run.env か手で押した時だけ回り、cluster のトークンを読まない(上げない)" '[ "$(sed -n "/^ *push:/,/^ *workflow_dispatch:/p" "$REPO/.github/workflows/cluster-check.yml" | grep -c "paths: \[tools/cluster/run.env\]")" = 1 ] && grep -q "^PLATFORMS=" "$REPO/tools/cluster/run.env" && ! grep -q "CLUSTER_ACCESS_TOKEN" "$REPO/.github/workflows/cluster-check.yml" "$REPO/tools/ci/SpaceHotelCluster.cs" && ! grep -q "UploadVenueService\|PostRegisterNewVenue" "$REPO/tools/ci/SpaceHotelCluster.cs"'
: > "$FAKE_LOG"; rc=$(eval ci i $SEC CLUSTER_ACCESS_TOKEN=Cl-Tok-98765 CI_NO_QUIT=1 CI_MANIFEST=tools/ci/cluster/manifest.json "CI_EXTRA_CS='tools/ci/SpaceHotelCluster.cs tools/ci/SpaceHotelClusterUpload.cs'" CI_METHOD=SpaceHotel.SpaceHotelClusterUpload.Register CI_RESULT=Unity_cluster CI_REPORT=cluster_report.txt)
chk "cluster の登録: -quit なしで起こし、cluster のトークンは結果のどこにも残さない" '[ "$rc" = 0 ] && grep "ClusterUpload.Register" "$FAKE_LOG" | grep -qv -- " -quit " && ! grep -rqF "Cl-Tok-98765" "$CW/outi" && [ -f "$CW/outi/cluster_ids.txt" ]'
hchk "cluster に上げる所: 決めた CCK の関数だけ・本番の上げ・upload.env の push だけ・UPLOAD=1 には「上げて」の指示の行" 'python3 -I "$REPO/tools/selftest/cluster_upload_guard.py" "$REPO"'
CG="$W/cg"; mkdir -p "$CG/tools/ci" "$CG/tools/cluster" "$CG/.github/workflows"; cp "$REPO/tools/ci/SpaceHotelClusterUpload.cs" "$CG/tools/ci/"; cp "$REPO/.github/workflows/cluster-upload.yml" "$CG/.github/workflows/"; cp "$REPO/tools/cluster/thumbnail.jpg" "$CG/tools/cluster/"; printf '# 指示: (まだ無い)\nUPLOAD=1\n' > "$CG/tools/cluster/upload.env"
chk "わざと「上げて」の指示なしで UPLOAD=1 にすると失敗する" '! python3 -I "$REPO/tools/selftest/cluster_upload_guard.py" "$CG" > /dev/null'
printf '# 指示: 20261215090000070 「上げて」\nUPLOAD=1\n' > "$CG/tools/cluster/upload.env"; sed -i "s/\"GetGroupVenues\"/\"PatchVenue\"/" "$CG/tools/ci/SpaceHotelClusterUpload.cs"
chk "わざと公開の設定などを変える関数(PatchVenue)を呼ぶと失敗する" '! python3 -I "$REPO/tools/selftest/cluster_upload_guard.py" "$CG" > /dev/null'
cp "$REPO/tools/ci/SpaceHotelClusterUpload.cs" "$CG/tools/ci/"; sed -i "s/IndexOf(\"Preview\"/IndexOf(\"Name\"/" "$CG/tools/ci/SpaceHotelClusterUpload.cs"
chk "わざとテスト用の上げで引数の名前(Preview)を確かめないと失敗する(指示 20261221141300177)" '! python3 -I "$REPO/tools/selftest/cluster_upload_guard.py" "$CG" > /dev/null'
chk "knowhow の「cluster の仕様」の行は全部、公式の出どころ(https)付き(00165 の訂正: 公式ガイドを読まずに「限定公開の道は無い」と答えた)" 'python3 -I "$REPO/tools/selftest/cluster_spec_check.py" "$REPO" > /dev/null'
mkdir -p "$W/cs/docs" && printf "## 7. cluster の仕様\n- 限定公開は無い\n" > "$W/cs/docs/knowhow.md"
chk "わざと出どころの無い cluster の仕様の行を書くと見つかる" '! python3 -I "$REPO/tools/selftest/cluster_spec_check.py" "$W/cs" > /dev/null'
mkdir -p "$W/gg" && cp "$REPO/tools/rtk/git-guard.sh" "$W/gg/git" && chmod +x "$W/gg/git"
chk "git の見張り: stash(pop など)を止め、stash list とほかの git は通す(2026-12-21 stash を分けて使ったミス)" '! PATH="$W/gg:$PATH" git stash pop 2>/dev/null && ! PATH="$W/gg:$PATH" git -C "$REPO" stash 2>/dev/null && PATH="$W/gg:$PATH" git -C "$REPO" stash list > /dev/null && PATH="$W/gg:$PATH" git --version > /dev/null && grep -q "git-guard.sh" "$REPO/tools/rtk/install.sh"'
cp "$REPO/tools/ci/SpaceHotelClusterUpload.cs" "$CG/tools/ci/"; sed -i 's/Prop(venue, "Name"), Prop(venue, "Description"), urls/"別の名前", Prop(venue, "Description"), urls/' "$CG/tools/ci/SpaceHotelClusterUpload.cs"
chk "わざとサムネイルを付ける時にワールドの名前を変えると失敗する" '! python3 -I "$REPO/tools/selftest/cluster_upload_guard.py" "$CG" > /dev/null'
printf '# 指示: 20261215090000070 「上げて」\nUPLOAD=1\n' > "$CG/tools/cluster/upload.env"; sed -i 's/if (has) {/if (true) {/; s/PatchVenueSettingService/XPatch/g' "$CG/tools/ci/SpaceHotelClusterUpload.cs"
chk "わざとサムネイルを確かめずに上げると失敗する(CCK の上げる前の前提、2026-12-15 r3)" '! python3 -I "$REPO/tools/selftest/cluster_upload_guard.py" "$CG" > /dev/null'
cp "$REPO/tools/ci/SpaceHotelClusterUpload.cs" "$CG/tools/ci/"; printf '# 指示: 20261215090000070 「上げて」\nREUSE_RUN=1\nUPLOAD=1\n' > "$CG/tools/cluster/upload.env"
chk "わざと上げ直し(REUSE_RUN)に REUSE_SHA・VENUE・GROUP を書かないと失敗する" '! python3 -I "$REPO/tools/selftest/cluster_upload_guard.py" "$CG" > /dev/null'
printf '# 指示: 20261215090000070 「上げて」\nVENUE=venue_xxxx_not_ours\nGROUP=group_x\nUPLOAD=1\n' > "$CG/tools/cluster/upload.env"
chk "わざとこの手順で登録していないワールド(VENUE)に上げると失敗する(既存のワールドは触らない、2026-12-15 指示 00070)" '! python3 -I "$REPO/tools/selftest/cluster_upload_guard.py" "$CG" > /dev/null'

hchk "cluster のカメラの描く範囲が見本(script.js のカメラ)以上(2026-12-15 星・太陽が消えた、指示 00073)" 'python3 -I "$REPO/tools/selftest/cluster_camera_guard.py" "$REPO"'
CC="$W/cc"; mkdir -p "$CC/tools/ci" "$CC/docs/handoff"; cp "$REPO/docs/handoff/SpaceHotel_handoff.zip" "$CC/docs/handoff/"; sed 's/FAR = 6000f/FAR = 1000f/' "$REPO/tools/ci/SpaceHotelCluster.cs" > "$CC/tools/ci/SpaceHotelCluster.cs"
chk "わざと描く範囲を cluster の既定 1000 m にすると失敗する" '! python3 -I "$REPO/tools/selftest/cluster_camera_guard.py" "$CC" > /dev/null'

chk "空はスカイボックス・far の外に形を置かない(2026-12-15 指示 00086)" 'python3 -I "$REPO/tools/selftest/sky_guard.py" "$REPO"'
SG="$W/sg"; mkdir -p "$SG/Assets/SpaceHotel/Editor"; cp -r "$REPO/tools" "$REPO/CLAUDE.md" "$SG/"; cp "$REPO"/Assets/SpaceHotel/Editor/*.cs "$SG/Assets/SpaceHotel/Editor/"; sed -i 's/if (!NOSKYBOX) SkyToSkybox(root);/\/\/ 空は形のまま/' "$SG/Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs"
chk "わざと空を形のまま置くと失敗する" '! python3 -I "$REPO/tools/selftest/sky_guard.py" "$SG" > /dev/null'

# 2026-12-15 [道具] 指示 20261215122900083: くり返す作業は流れ(world-pipeline)に入れてから。要約は 60 行まで・欠けた行と悪くなった所を拾う
chk "ブラウザ・Unity の手順は流れから呼ばれるか「流れの外」に理由付き・CLAUDE.md に決まり" 'while [ ! -f "$W/pf_bg.rc" ]; do sleep .2; done; [ "$(cut -d" " -f1 "$W/pf_bg.rc")" = 0 ]'
chk "わざと流れに入れないブラウザの手順を足すと失敗する" '[ "$(cut -d" " -f2 "$W/pf_bg.rc")" != 0 ]'
chk "わざと要約の記録 runs.log を .gitignore で外すと失敗する(world-pipeline 回1 の形)" '[ "$(cut -d" " -f3 "$W/pf_bg.rc")" != 0 ]'
# 2026-12-15 [道具] 指示 20261215125900090: 公開してよいのはワールドの話だけ。クレジット額・プランの使用率・呼び名・claude.ai の URL はリポジトリに入れない
#   (額の記録はリポジトリの外の CREDIT_LOG)。公開用の写し(tools/publish/snapshot.py)は cluster の ID も置き換え、--public で確かめる
chk "リポジトリにクレジット額・使用率・呼び名・claude.ai の URL が無い" '(while [ ! -f "$W/pg_bg.rc" ]; do sleep .2; done; [ "$(cat "$W/pg_bg.rc")" = 0 ]) || { cat "$W/pg.txt"; false; }'
PG="$W/pg"; mkdir -p "$PG/docs"; git -C "$PG" init -q; printf 'ok\n' > "$PG/docs/a.md"; git -C "$PG" add -A
chk "写しの見張り: 何も無ければ通る" 'python3 -I "$REPO/tools/selftest/privacy_guard.py" "$PG" > /dev/null'
printf '\343\202\223\343\201\212\343\201\225\343\202\223\n' > "$PG/docs/b.md"; git -C "$PG" add -A
chk "わざと呼び名を資料に書くと失敗する" '! python3 -I "$REPO/tools/selftest/privacy_guard.py" "$PG" > /dev/null'
rm "$PG/docs/b.md"; printf '前 %s465 週%s47\n' '$' '' > "$PG/docs/b.md"; git -C "$PG" add -A
chk "わざとクレジット額を資料に書くと失敗する" '! python3 -I "$REPO/tools/selftest/privacy_guard.py" "$PG" > /dev/null'
git -C "$PG" rm -q -f docs/b.md; printf 'x\n' > "$PG/docs/credit-log.md"; git -C "$PG" add -A
chk "わざと docs/credit-log.md をリポジトリに入れると失敗する" '! python3 -I "$REPO/tools/selftest/privacy_guard.py" "$PG" > /dev/null'
PP="$W/pp"; mkdir -p "$PP"; printf 'VENUE=venue_%s\n' "$(printf '%032d' 7 | tr 0 e)" > "$PP/upload.env"
chk "公開用の写しで、わざと cluster の ID を残すと失敗する(--public)" '! python3 -I "$REPO/tools/selftest/privacy_guard.py" "$PP" --public > /dev/null'
chk "作業用(非公開)では cluster の ID は見ない(上げる道に要る)" 'python3 -I "$REPO/tools/selftest/privacy_guard.py" "$PP" > /dev/null'
# 2026-12-15 指示 20261215141000092: 公開用のリポジトリ(印 tools/publish/PUBLIC)では cluster の ID も見る。上げるのは止まる。写しは回せる形(workflows を残す)で、最初の push は [skip ci]
if [ -f "$REPO/tools/publish/PUBLIC" ]; then chk "公開用: cluster の ID も無い(--public)" '(while [ ! -f "$W/pgp_bg.rc" ]; do sleep .2; done; [ "$(cat "$W/pgp_bg.rc")" = 0 ])'; fi
# 2026-12-20 指示 20261220120500117: 公開用でも上げる。ID はファイルに置かず Secrets から、結果の ID は push の前に置き換える
chk "公開用の cluster-upload は ID を Secrets から読み、結果の ID を置き換える" 'grep -q "secrets.CLUSTER_VENUE" "$REPO/.github/workflows/cluster-upload.yml" && grep -q "mask_ids.py" "$REPO/.github/workflows/cluster-upload.yml"'
MI="$W/mi"; mkdir -p "$MI"; printf 'venue_abc123 group_xyz\n' > "$MI/r.txt"; python3 -I "$REPO/tools/cluster/mask_ids.py" "$MI" venue_abc123 group_xyz
chk "mask_ids.py が ID を残さない" '! grep -q "venue_abc123\|group_xyz" "$MI/r.txt" && grep -q "venue#" "$MI/r.txt"'
chk "pre-commit が公開用で見張りを通す" 'grep -q "privacy_guard.py . --public" "$REPO/tools/hooks/pre-commit"'
chk "写しは workflows を残し、印を置き、最初の push は [skip ci]" 'grep -q "PUBLIC" "$REPO/tools/publish/snapshot.py" && grep -q "skip ci" "$REPO/tools/publish/snapshot.py" && ! grep -q "shutil.move(wf" "$REPO/tools/publish/snapshot.py"'
# 2026-12-15 指示 20261215141000094(ユーザー「送り込みと洗い直しに時間がかかるのは仕方ないことで、改善できないの？」): 確かめ済みの中身は洗い直さない・差だけ送る・過去の回の画は送らない
chk "写しの道具: 前に通った中身と同じなら洗わず、違う物だけ洗う(verified.py)" 'python3 -I "$REPO/tools/publish/verified.py" --selftest > /dev/null'
chk "写しの道具が tree ハッシュで全洗いを飛ばし、違う物だけ --only で洗う" 'grep -q "verified.to_scan" "$REPO/tools/publish/snapshot.py" && grep -q "洗い直しは飛ばす" "$REPO/tools/publish/snapshot.py" && grep -q -- "--only" "$REPO/tools/publish/snapshot.py"'
chk "写しの push は前の写しの上に足す(強制の push で全部送り直さない)" '! grep -q "\"-f\"" "$REPO/tools/publish/snapshot.py" && grep -q "filter=blob:none" "$REPO/tools/publish/snapshot.py"'
PO="$W/po"; mkdir -p "$PO"; printf 'VENUE=venue_%s\n' "$(printf '%032d' 7 | tr 0 e)" > "$PO/bad.env"; echo ok > "$PO/good.md"; echo good.md > "$W/po.list"
chk "見張りの --only は並べたファイルだけ洗う(並べない物は前に通った物)" 'python3 -I "$REPO/tools/selftest/privacy_guard.py" "$PO" --public --only "$W/po.list" > /dev/null'
echo bad.env >> "$W/po.list"
chk "見張りの --only に悪い物を並べると失敗する" '! python3 -I "$REPO/tools/selftest/privacy_guard.py" "$PO" --public --only "$W/po.list" > /dev/null'
# 2026-12-15 [道具] 指示 20261215125900089「品質下げずに軽量化」: 場所ごとの重さが要約に出る(数字の目標を決めて削るため)
WG="$W/wg"; mkdir -p "$WG/tools/world" "$WG/docs/debug/floors/2026-12-15-abcdef1-r9"; cp "$REPO/tools/world/world.env" "$WG/tools/world/"; echo ok > "$WG/docs/debug/floors/2026-12-15-abcdef1-r9/status.txt"
printf '| 01 | 1F | 入口 | 形 0.900 | 色 4.0 | 明るさ +1.0 | 物 ずれ(0,0)・違うマス 0/32 |\n重さ(全 1 か所): 描く回数 平均 50・最大 50 / 三角形(光の描き足し込み) 平均 1.00M・最大 1.00M(01) / 光の描き足し 平均 3\n描く回数の内訳(01 入口、多い順): Seats 30・Building 20\nインスタンシングで1回にまとめた分(描く回数に足していない、実機の数は未測): 平均 7・最大 9\nUnity の数え(ProfilerRecorder、Render 1 回ずつ、1 か所): SetPass 平均 40・最大 40(01) / Draw Calls 平均 60・最大 60 / Batches 平均 55・最大 55\nSetPass の見当(計算、描く形の材質の種類の数): 平均 45・最大 45(01)\nまとめる前の形なら(点光源を光ごとに描き足す): 描く回数 平均 90・最大 90 / 三角形 平均 4.00M・最大 4.00M(01) / まとめた光の描き足し 平均 40\n' > "$WG/docs/debug/floors/2026-12-15-abcdef1-r9/floors_report.txt"
python3 -I "$REPO/tools/world/summary.py" "$WG" --sha abcdef1 --run 9 --results '{"floors":"success"}' --out "$WG/o" > /dev/null 2>&1
chk "要約に場所ごとの重さ(描く回数・三角形)の行が出る" 'grep -q "^重さ(見本と比べた全部の場所): 描く回数 平均 50" "$WG/o/summary.md"'
# 2026-12-15 [道具] 回4: summary.py の「まとめる前」の行で引数の名前 o を上書きし、要約の段が止まった。報告に出る行は全部ここの見本の報告にも入れて通す
chk "要約に光をまとめる前の重さの行が出る(回4 の要約の段の止まり)" 'grep -q "^  まとめる前の形なら(光ごとに描き足す): 描く回数 平均 90" "$WG/o/summary.md"'
chk "要約にインスタンシングでまとめた分の行が出る(指示 20261221092700167、描く回数に足さない分を隠さない)" 'grep -q "^  インスタンシングで1回にまとめた分(描く回数に足していない、実機の数は未測): 平均 7・最大 9" "$WG/o/summary.md"'
chk "要約に SetPass(Unity の数え)の行が出る(指示 20261222120100199、目安 100 回と比べる)" 'grep -q "^  SetPass(Unity の数え): 平均 40・最大 40(01) → 100 以下 済 / Draw Calls 平均 60・最大 60 / Batches 平均 55・最大 55" "$WG/o/summary.md"'
chk "要約に SetPass の見当(材質の種類)の行が出る(r78 で Unity の数えが読めなかった代わり)" 'grep -q "^  SetPass の見当(計算、描く形の材質の種類): 平均 45・最大 45(01) → 100 以下 済" "$WG/o/summary.md"'
chk "要約に軽量化の目標の行と描く回数の内訳が出る(指示 00116)" 'grep -q "^軽量化の目標(docs/weight-goals.md): 描く回数 最大 50 → 100 以下 済" "$WG/o/summary.md" && grep -q "^  描く回数の内訳(01 入口、多い順): Seats 30" "$WG/o/summary.md"'
chk "比べの段(SpaceHotelFloors)が場所ごとの重さを数えて報告に書く" 'grep -q "static Weight Measure(Camera cam)" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelFloors.cs" && grep -q "重さ(全 {ws.Count} か所)" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelFloors.cs"'
SM="$W/sm"; mkdir -p "$SM/tools/world" "$SM/docs/debug/ci/2026-12-15-abcdef1-cluster-windows-r9" "$SM/docs/debug/floors/2026-12-15-abcdef1-r9"; cp "$REPO/tools/world/world.env" "$SM/tools/world/"
printf 'CCK の検査: 通った\n座れる椅子: 3 席\n合計 20.0 MB・1 個\n空: スカイボックス SpaceHotel/G0Sky・まわりの光 Trilight・描く範囲 6000 m を超える形 0 個\n動きの確かめ(Play しない): 席 3(降りられる 2・降りる所なし 0・足元がだめ 1) / ボタン 0(行き先あり 0) / ワープ 0(着く所よし 0) / 動く物 Animator 0(動きあり 0) / 出現場所 1(立てる 1) / だめ 1\n  だめな所(先頭 12): Seat_1F_piano_000(床なし)\n全体: 1 秒 / 結果: ok\n' > "$SM/docs/debug/ci/2026-12-15-abcdef1-cluster-windows-r9/cluster_report.txt"; echo ok > "$SM/docs/debug/ci/2026-12-15-abcdef1-cluster-windows-r9/status.txt"
printf '| 01 | 1F | 入口 | 形 0.900 | 色 4.0 | 明るさ +1.0 | 物 ずれ(0,0)・違うマス 0/32 |\n' > "$SM/docs/debug/floors/2026-12-15-abcdef1-r9/floors_report.txt"; echo ok > "$SM/docs/debug/floors/2026-12-15-abcdef1-r9/status.txt"
python3 -I "$REPO/tools/world/summary.py" "$SM" --sha abcdef1 --run 9 --results '{"check":"success","floors":"success"}' --out "$SM/o" > /dev/null 2>&1
hchk "要約: 60 行まで・BGM の行が無い組み立てを ng にして見る所に出す" '[ "$(wc -l < "$SM/o/summary.md")" -le 60 ] && head -1 "$SM/o/summary.md" | grep -q ": ng$" && grep -q "無い行 ^音: BGM" "$SM/o/summary.md" && grep -q "| 1F | 1 | 0.900 | 4.0 |" "$SM/o/summary.md"'
chk "要約に空(スカイボックス)の行が出る" 'grep -q "^  空: スカイボックス SpaceHotel/G0Sky" "$SM/o/summary.md"'
# 2026-12-20 指示 20261220132600127「clusterでの確認も自動化できないか？」: 上げる前の動きの確かめ(席・ボタン・ワープ・動く物)が報告と要約に出て、だめが増えたら採否で捨てる
chk "上げる前の動きの確かめが SpaceHotelCluster にあり報告に書く" 'grep -q "rep.AppendLine(PlayCheck())" "$REPO/tools/ci/SpaceHotelCluster.cs" && grep -q "public static string PlayCheck()" "$REPO/tools/ci/SpaceHotelCluster.cs"'
chk "要約に動きの確かめとだめな所の行が出る" 'grep -q "^  動きの確かめ(Play しない): 席 3" "$SM/o/summary.md" && grep -q "Seat_1F_piano_000(床なし)" "$SM/o/summary.md" && grep -q "\"play_ng\": 1" "$SM/o/summary.json"'

# 2026-12-20 [予約表] 指示 20261218035500099・00101(相手の回は決めて渡す: runs.log の一番新しい ok は回るたびに変わり、予約表 r1 で取り込みの後の自己テストが落ちた)。直しの採否は数字で Actions が決める。回4(13・23 の形が下がった)を捨てると決められるか
hchk "予約表の採否: 回4 を捨てる(13 窓の外・23 ピアノの形、2F〜7F の平均)" '! python3 -I "$REPO/tools/world/judge.py" "$REPO" "$REPO/docs/debug/pipeline/2026-12-15-e2a9ccf-r4/summary.json" "$REPO/docs/debug/pipeline/2026-12-15-69a0f78-r3/summary.json" > "$CW/jd.txt" && grep -q "^- 13 窓の外" "$CW/jd.txt" && grep -q "^- 23 " "$CW/jd.txt" && grep -q "2F〜7F の形の平均" "$CW/jd.txt"'
QT="$CW/q.txt"; printf '# x\n待ち claude/a windows\n待ち bad;x windows\n' > "$QT"
chk "予約表: 先頭の待ちを回し中にし、形の違う行は ng にする" 'python3 -I "$REPO/tools/world/queue.py" pick "$QT" | grep -q "^branch=claude/a" && python3 -I "$REPO/tools/world/queue.py" mark "$QT" claude/a 済 x && python3 -I "$REPO/tools/world/queue.py" pick "$QT" | grep -q "^found=0" && grep -q "^ng bad;x" "$QT" && grep -q "^済 claude/a" "$QT"'
printf '#x\n待ち claude/b windows export,check,floors # m\n待ち claude/c windows rm # bad\n' > "$QT"
chk "予約表: 段(export など)を読み、知らない段の行は ng にする" 'python3 -I "$REPO/tools/world/queue.py" pick "$QT" | grep -q "^steps=,export,check,floors," && python3 -I "$REPO/tools/world/queue.py" pick "$QT" | grep -q "^found=0" && grep -q "^ng claude/c" "$QT"'
# 2026-12-20 指示 20261220103700111: 取り込みの段を文字の grep だけで見張り、公開用の1回目で止まった。pick.sh を手元の origin で本当に動かす
chk "OmniRoute の決まり(素の serve なし・入口1つ・TLS を切らない)、わざと素の serve を書くと失敗する" 'while [ ! -f "$W/omni_bg.rc" ]; do sleep .2; done; [ "$(cut -d" " -f1,2 "$W/omni_bg.rc")" = "0 1" ]'
chk "中身の見張りがメールアドレスを止め、ふつうの要約は通す" '[ "$(cut -d" " -f3,4 "$W/omni_bg.rc")" = "1 0" ]'
chk "わざと stash を作ると push の前の確かめ(stash_check.sh)が止まる" '[ "$(cut -d" " -f5 "$W/omni_bg.rc")" = 1 ]'
hchk "全部の席が近くの机を向いている(組み立てに入るデータで数える seat_face.py。2026-12-21 指示 00187)、わざと 1 席を逆にすると見つかる" 'while [ ! -f "$W/seat_bg.rc" ]; do sleep .2; done; [ "$(cat "$W/seat_bg.rc")" = "0 1" ]'
chk "予約表: 候補に main を取り込む pick.sh が本当に動く(queue.txt が違う候補・食い違う候補)" 'while [ ! -f "$W/pick_bg.rc" ]; do sleep .2; done; [ "$(cat "$W/pick_bg.rc")" = 0 ] && cp "$W/pick_bg.txt" "$CW/pick.txt" && grep -q "sh tools/world/pick.sh" "$REPO/.github/workflows/world-queue.yml"'
chk "予約表: 実測を自動で書く" 'grep -q "minutes.py . --run" "$REPO/.github/workflows/world-queue.yml" && grep -q "予約表 Actions" "$REPO/.github/workflows/world-queue.yml"'
# 2026-12-20 [予約表]: 回5 windows は場所を空ける rm と Docker を取るのを同時に始め、残り 5.6G で層を広げられず止まった。消し終えてから取る形を見張る
chk "Docker を取る手順は、場所を空けてから取る(別々の nohup にしない)" '! grep -l "nohup sudo rm -rf" "$REPO"/.github/workflows/*.yml | xargs -r grep -l "docker pull" | grep -q .'
chk "CLAUDE.md にコマンドの出力は RTK を通す決まり・根本原因の決まり" 'grep -q "RTK を通す" "$REPO/CLAUDE.md" && grep -q "根本原因" "$REPO/CLAUDE.md"'
hchk "座れる席の数が決めた数(274・1F sofa 22 など)で、seats.js のソファの間隔が見本のクッションと同じ(2026-12-15 輪切りを変えて 22 → 43 席、指示 00072)" 'python3 -I "$REPO/tools/selftest/seat_count.py" "$REPO"'
SC="$W/sc"; mkdir -p "$SC/Assets/SpaceHotel/Data" "$SC/tools/export"; cp "$REPO/tools/export/make_site.py" "$SC/tools/export/"
sed 's/i+=28)/i+=14)/' "$REPO/tools/export/seats.js" > "$SC/tools/export/seats.js"; cp "$REPO/Assets/SpaceHotel/Data/seats.json" "$SC/Assets/SpaceHotel/Data/"
chk "わざと seats.js のソファを 14 枚ごとのままにすると失敗する" '! python3 -I "$REPO/tools/selftest/seat_count.py" "$SC" > /dev/null'
# 2026-12-20 指示 20261220174500145「困るよ勝手にはがさないで」: Sofa 02 を紫と金に塗る時、新しい材質を作って元の絵(布の柄)を外した。元の絵の数より少ない出力で止める
IG=$(mktemp -d); python3 -I -c "
import json,struct,sys
d=sys.argv[1];json.dump({'images':[{},{},{}]},open(d+'/a.gltf','w'))
def glb(p,n):
    j=json.dumps({'images':[{}]*n}).encode();j+=b' '*(-len(j)%4);open(p,'wb').write(b'glTF'+struct.pack('<II',2,20+len(j))+struct.pack('<I',len(j))+b'JSON'+j)
glb(d+'/few.glb',1);glb(d+'/ok.glb',4)" "$IG"
chk "モデルの見張り: 元の絵 3 枚から 4 枚の glb は通る" 'python3 -I "$REPO/tools/models/image_guard.py" "$IG/a.gltf" "$IG/ok.glb" > /dev/null'
chk "わざと元の絵 3 枚から 1 枚に減らした glb を出すと失敗する(r5 の形)" '! python3 -I "$REPO/tools/models/image_guard.py" "$IG/a.gltf" "$IG/few.glb" > /dev/null'
chk "モデルを塗る道具は元の材質を写して絵を残す(新しい材質を作らない)・try-model が見張りを呼ぶ・CLAUDE.md に決まり" '! grep -q "new THREE.MeshStandardMaterial" "$REPO/tools/models/try_model.js" && grep -q "mt.clone()" "$REPO/tools/models/try_model.js" && grep -q "image_guard.py" "$REPO/.github/workflows/try-model.yml" && grep -q "元のテクスチャを本人に聞かずに外さない" "$REPO/CLAUDE.md"'
chk "家具の入れ替えは見本と同じ種類から(設定の swap に shapeMatch・道具が見張る・CLAUDE.md に決まり)" 'python3 -I -c "import json,glob,sys;b=[(f,x.get(\"label\")) for f in glob.glob(sys.argv[1]+\"/tools/models/*.json\") for x in json.load(open(f)).get(\"swap\",[]) if \"→\" not in x.get(\"shapeMatch\",\"\")];print(b);sys.exit(1 if b else 0)" "$REPO" > /dev/null && grep -q "shapeMatch" "$REPO/tools/models/add_model.js" && grep -q "見本のその場所の物の形と同じ種類から選ぶ" "$REPO/CLAUDE.md"'
# 2026-12-20: 行の途中に「// 説明」を差し込み、後ろのコードがコメントに飲まれた(sit.js・SpaceHotelTexImport.cs・add_model.js の3回)
chk "コメントに飲まれたコードが無い(js・cs・sh)" 'python3 -I "$REPO/tools/selftest/comment_swallow.py" "$REPO" > /dev/null'
CS=$(mktemp -d); printf '%s\n' '    imp.maxTextureSize = X;   // 説明 imp.textureCompression = Y; imp.alphaIsTransparency = false;' > "$CS/a.cs"
chk "わざと行の途中のコメントで設定を飲ませると見つかる(TexImport の形)" '! python3 -I "$REPO/tools/selftest/comment_swallow.py" "$REPO" "$CS/a.cs" > /dev/null'
printf '%s\n' '  U=$(git diff --name-only)   # 説明; [ -n "$U" ] || return 1' > "$CS/b.sh"
chk "わざとシェルの行の途中のコメントで判定を飲ませると見つかる(pick.sh の形、指示 20261220223700157)" '! python3 -I "$REPO/tools/selftest/comment_swallow.py" "$REPO" "$CS/b.sh" > /dev/null'
# 2026-12-21 指示 20261221111600169「7階の椅子も大丈夫？むき」: 椅子の向きの確かめを 2F(dining2f.js)だけに足し、7F(armchair7f.js)・2F のソファ(sofa2f.js)を照らしていなかった。
#   配布元のモデルを読んで座る所を出す書き出しの道具は、全部 model_front.js で前向きを求めて、外れたら止める(throw)
chk "モデルを読んで座る所を出す書き出しの道具は全部、前向きを形から確かめて外れたら止める(指示 00169)" '(for f in "$REPO"/tools/export/*.js; do grep -q GLTFLoader "$f" && grep -q "userData.seats" "$f" || continue; grep -q "frontOf(THREE" "$f" && grep -q "throw new Error(.*度" "$f" || { echo "$f"; exit 1; }; done)'
mkdir -p "$W/mf/tools/export" && printf "const L=GLTFLoader;G.userData.seats=[];\n" > "$W/mf/tools/export/x.js"
chk "わざと前向きを確かめない椅子の道具を作ると見つかる" '! (REPO="$W/mf"; for f in "$REPO"/tools/export/*.js; do grep -q GLTFLoader "$f" && grep -q "userData.seats" "$f" || continue; grep -q "frontOf(THREE" "$f" && grep -q "throw new Error(.*度" "$f" || { echo "$f"; exit 1; }; done)'
# 前向きの求め方は、置いているモデルそのもので本物のコード(model_front.js)を動かして確かめる(2026-12-21: Python の別の計算だけで確かめて main に入れ、seats の書き出しで Sofa 02 が決まらず止まった)
chk "前向きの求め方が置いているモデル3つで +z から 30 度以内(model_front.js を本当に動かす)" 'node "$REPO/tools/selftest/model_front_test.mjs" "$REPO" > /dev/null'
mkdir -p "$W/mfb/tools/export" && ln -sfn "$REPO/docs" "$W/mfb/docs" && sed "s/const c = mid(low)/const c = mid(P)/" "$REPO/tools/export/model_front.js" > "$W/mfb/tools/export/model_front.js"
chk "わざと全体の箱の真ん中へ向ける形(前の求め方)にすると Sofa 02 で見つかる" '! node "$REPO/tools/selftest/model_front_test.mjs" "$W/mfb" > /dev/null'
# 2026-12-21 指示 20261221120300170 本人「背を向けたらあかんよ　机に背を向けておくなんておかしいやろ」: 向きの基準を「見本と同じか」から「いちばん近い机のほうを向いているか」に。
#   7F の丸い背の椅子は見本どおり机に背を向けていて、見本と比べる確かめでは見つからなかった。全部の席を座る所の書き出し(seats.js)が机で確かめ、外れたら書かずに止める
chk "席が机のほうを向いているかの確かめ(tables.js の tableCheck)が、背を向けた席を見つけ、向いた席を通す" 'node "$REPO/tools/selftest/table_check_test.mjs" "$REPO" > /dev/null'
chk "座る所の書き出し(seats.js)が全部の席を机で確かめ、外れた席があれば seats.json を書く前に止まる" 'python3 -I "$REPO/tools/selftest/seats_table_guard.py" "$REPO/tools/export/seats.js"'
sed "s/fs.writeFileSync(OUT,JSON.stringify(res));//" "$REPO/tools/export/seats.js" | sed "s/^const res=await pg.evaluate/fs.writeFileSync(OUT,1);const res=await pg.evaluate/" > "$W/seats_bad.js"
chk "わざと確かめの前に seats.json を書く形にすると見つかる" '! python3 -I "$REPO/tools/selftest/seats_table_guard.py" "$W/seats_bad.js"'
mkdir -p "$W/tc/tools/export" && sed "s/deg <= MAXDEG ||/deg <= 180 ||/" "$REPO/tools/export/tables.js" > "$W/tc/tools/export/tables.js"
chk "わざと向きを見ない tableCheck にすると見つかる" '! node "$REPO/tools/selftest/table_check_test.mjs" "$W/tc" > /dev/null'
# 2026-12-21 指示 20261221120300170: 候補に workflow の変更を入れて積み、予約表が ng。push.sh が候補(claude/)への push で main と違う workflow を止める
chk "push.sh が候補への push で main と違う workflow があれば止める" 'grep -q "push しない: 候補に main と違う workflow" "$REPO/tools/selftest/push.sh" && grep -q "\*:claude/\*)" "$REPO/tools/selftest/push.sh"'
# 2026-12-21 本人「RTけーつかってる？」「通さなあかんやろ」・2026-12-22 指示 20261222060700188「RTK フックを .claude/settings.json に入れて」:
#   push.sh が RTK の無い時と、命令ごとに RTK を通す見張り(.claude/settings.json → tools/rtk/hook.sh)が無い・書き換えない時に止める
chk "push.sh が RTK の無い時・命令ごとの RTK の見張りが無い時に止める" 'grep -q "push しない: RTK が入っていない" "$REPO/tools/selftest/push.sh" && grep -q "push しない: 命令ごとに RTK を通す見張り" "$REPO/tools/selftest/push.sh" && ! grep -q "rtk_last" "$REPO/tools/selftest/push.sh"'
# 2026-12-22 指示 20261222081800195 の作業中に見つけた: GitHub の selftest には RTK が無く、この2つが 00188 から毎回落ち、予約表の floors の段が回らなかった。
#   ここで RTK を入れ(公式リリースを sha256 で確かめる、数秒)、~/.local/bin を PATH に足してから確かめる
export PATH="$HOME/.local/bin:$PATH"; command -v rtk > /dev/null 2>&1 || sh "$REPO/tools/rtk/install.sh" > /dev/null 2>&1
chk "命令ごとの見張りが git status を rtk git status に書き換え、RTK が無ければ自分で入れ、入らなければ止める(hook-test.sh で本当に動かす)" 'printf "{\"tool_name\":\"Bash\",\"tool_input\":{\"command\":\"git status\"}}" | sh "$REPO/tools/rtk/hook.sh" | grep -q "rtk git status" && bash "$REPO/tools/rtk/hook-test.sh" > /dev/null 2>&1 && grep -q "tools/rtk/hook.sh" "$REPO/.claude/settings.json"'
RK="$W/rk"; mkdir -p "$RK/tools/selftest" "$RK/tools/rtk" "$RK/.claude"; cp "$REPO/tools/selftest/push.sh" "$REPO/tools/selftest/stash_check.sh" "$RK/tools/selftest/"; cp "$REPO/tools/rtk/hook.sh" "$RK/tools/rtk/"; echo "{}" > "$RK/.claude/settings.json"
chk "わざと見張りの無い settings.json で push.sh を動かすと止まる" '! env -u CI PUSH_NOW="6 1300 2026-12-26T13:00" sh "$RK/tools/selftest/push.sh" origin x > "$W/rk.txt" 2>&1 && grep -q "命令ごとに RTK を通す見張り" "$W/rk.txt"'
PB="$W/pushbin"; mkdir -p "$PB"; printf "#!/bin/sh\nexit 0\n" > "$PB/git"; chmod +x "$PB/git"
chk "わざと RTK の無い道で push.sh を動かすと止まる" '! env -u CI PATH="$PB:/usr/bin:/bin" sh "$REPO/tools/selftest/push.sh" origin x > "$W/pb.txt" 2>&1 && grep -q "RTK が入っていない" "$W/pb.txt"'
# 2026-12-21 本人「それは効率悪いやり方やな？」: 予約表の軽い道(見本の画に効かない直しは撮り直しを省く・変わった階だけ比べる)
chk "予約表の軽い道(route.py)が段と階を正しく選ぶ" 'python3 -I "$REPO/tools/selftest/route_test.py" "$REPO" > /dev/null'
mkdir -p "$W/jn" && echo '{"ok": true, "views": {}, "cluster": {}}' > "$W/jn/s.json"
hchk "見た目に効かない直し(floors=none)は比べの数字なしで採り、ふつうは捨てる(指示 20261221144700178)" 'JUDGE_FLOORS=none python3 -I "$REPO/tools/world/judge.py" "$REPO" "$W/jn/s.json" > /dev/null && ! python3 -I "$REPO/tools/world/judge.py" "$REPO" "$W/jn/s.json" > /dev/null'
chk "最適化の記録: 目標・前・後が数で書いてあり、worklog の最適化の指示に行がある(指示 20261221151900179)" 'python3 -I "$REPO/tools/selftest/opt_check.py" "$REPO" > /dev/null'
mkdir -p "$W/op/docs" && printf "| 指示 | 何を | 目標 | 前 | 後 | 確かめ |\n| 20261222000000999 | 速くする | 速く | 遅い | した | - |\n" > "$W/op/docs/optimizations.md" && : > "$W/op/docs/worklog.md"
chk "わざと数の無い最適化の行を書くと見つかる" '! python3 -I "$REPO/tools/selftest/opt_check.py" "$W/op" > /dev/null'
mkdir -p "$W/pf/tools/selftest" && cp "$REPO/tools/selftest/push.sh" "$W/pf/tools/selftest/" && git -C "$W/pf" init -q && printf "origin x" > "$W/pf/.git/push_failed"
chk "前の push が止まったままなら、ほかの push を止める(指示 20261221172900180 の作業中のミス)" 'env -u CI sh "$W/pf/tools/selftest/push.sh" origin y 2>&1 | grep -q "止まったまま" && [ "$(cat "$W/pf/.git/push_failed")" = "origin x" ]'
# 2026-12-21 指示 20261221151900179: 試しで設定を変える関数(Set…)を GetMethod(…)?.Invoke で呼び、関数が無いのに黙って何もせず、効かない試しを1回回した(r43)
chk "設定を変える関数(Set…)を名前で探して呼ぶ時、見つからなければ黙って飛ばさない(?.Invoke にしない)" '! grep -rnE "GetMethod\(\"Set[^\"]*\"[^;]*\)\?\.Invoke" "$REPO/tools/ci" "$REPO/Assets/SpaceHotel/Editor" > /dev/null'
mkdir -p "$W/si" && printf 'x.GetMethod("SetFoo", F)?.Invoke(null, a);\n' > "$W/si/a.cs"
chk "わざと Set… を ?.Invoke で呼ぶと見つかる" 'grep -rnqE "GetMethod\(\"Set[^\"]*\"[^;]*\)\?\.Invoke" "$W/si"'
# 2026-12-21 指示 20261221185100181: 試しの画を後処理なし・画角 60 で撮って本人に見せ、「床が白っぽい」「こんなんやっけ？」と思わせた(見本や本番の見た目と違う撮り方)
chk "見た目を比べる画を書き出す CI のコード(EncodeToJPG)は後処理(PostProcessLayer)を付けて撮る" '(for f in "$REPO"/tools/ci/*.cs; do if grep -q "EncodeToJPG" "$f" && ! grep -q "PostProcessLayer" "$f"; then exit 1; fi; done)'
mkdir -p "$W/pp" && printf 'tex.EncodeToJPG(90);\n' > "$W/pp/a.cs"
chk "わざと後処理なしで画を書き出すと見つかる" 'grep -q "EncodeToJPG" "$W/pp/a.cs" && ! grep -q "PostProcessLayer" "$W/pp/a.cs"'
chk "上げる回が予約表の組み立て物を使うのは、取り込みで組み立てに効くファイルが変わらず 4 つの成果物がそろい、BGM 入りの時だけ(指示 20261221151900179)" 'U="$REPO/.github/workflows/cluster-upload.yml"; grep -q "diff --name-only \"\$M^2\" \"\$M\" -- Assets tools/ci" "$U" && grep -q "for p in windows mac ios android; do echo \"\$A\" | grep -qx \"cluster-check-\$p-\$NUM\"" "$U" && grep -q "\[ \"\$n\" = 4 \]" "$U" && grep -q "needs.gate.outputs.bundles == .. && (needs.register" "$U" && grep -q "CLUSTER_VENUE_ID: \${{ inputs.venue == .secret. && secrets.CLUSTER_VENUE" "$REPO/.github/workflows/cluster-check.yml" && grep -q "mask_ids.py \"\$D\" \"\$CV\" \"\$CG\"" "$REPO/.github/workflows/cluster-check.yml"'
chk "予約表が軽い道の段・階を使い、採否が変わった階だけ相手と比べる" 'grep -q "steps.r.outputs.steps" "$REPO/.github/workflows/world-queue.yml" && grep -q "floors: .\${{ needs.pick.outputs.floors }}" "$REPO/.github/workflows/world-queue.yml" && grep -q "JUDGE_FLOORS" "$REPO/tools/world/judge.py"'
# 2026-12-21 指示 20261221124000172・00174(決まりの仕組み化・無駄を機械で見つける)
chk "予約表が同じ指示の直しの3回目を「見直し:」無しで回さない(「違う」が2回続いたらやり方を見直す)" 'sh "$REPO/tools/selftest/queue_redo_test.sh" "$REPO" > /dev/null'
# 2026-12-23 指示 20261223071400230: 全階の点検は総点検バッチ(Unity の batchmode)で回し、一覧と全部の行を docs/debug/inspect に置く
chk "総点検バッチ: inspect.yml が SpaceHotelInspect.RunCi を回し、inspect.md と inspect_all.tsv を docs/debug/inspect に置く" 'grep -q "SpaceHotel.SpaceHotelInspect.RunCi" "$REPO/.github/workflows/inspect.yml" && grep -q "inspect_all.tsv" "$REPO/.github/workflows/inspect.yml" && grep -q "docs/debug/inspect/" "$REPO/.github/workflows/inspect.yml" && grep -q "tools/inspect/run.env" "$REPO/.github/workflows/inspect.yml" && grep -q "\*.tsv" "$REPO/tools/ci/unity_diag.sh" && grep -q "public static void RunCi" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelInspect.cs" && grep -q "BIN\[0\] == 0x1f && BIN\[1\] == 0x8b" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelInspect.cs" && grep -q "a.Rebind(); a.Update(0);" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelInspect.cs" && grep -q "static void DoorsUnity" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelInspect.cs" && grep -q "SpaceHotelBuilder.*Gunzip\|BIN = Gunzip" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs"'
# 2026-12-23 指示 20261223071400230 本人「機械的な再発防止しろ」: 見た目・当たり判定・家具の直しは総点検の一覧の行か「本人の写真」が無いと push.sh が止める。わざと違反して止まるか確かめる
chk "直しの commit が総点検の一覧に結びつかない・一覧が古いと push.sh が止める(inspect_gate_test.sh)" 'while [ ! -f "$W/ig_bg.rc" ]; do sleep .2; done; [ "$(cat "$W/ig_bg.rc")" = 0 ] && grep -q "inspect_gate.py" "$REPO/tools/selftest/push.sh" && grep -q "trigger_check.py" "$REPO/tools/selftest/push.sh" || { cat "$W/ig.txt"; false; }'
chk "無駄を見つける道具(waste.py)が長くなった段・やり直し・同じ確かめの2回目を出し、3 つ以上で止める・手で探した回数を数える" 'sh "$REPO/tools/selftest/waste_test.sh" "$REPO" > /dev/null && grep -q "waste.py" "$REPO/.github/workflows/world-queue.yml" && grep -q "STOP" "$REPO/.github/workflows/world-queue.yml"'
printf "#!/bin/sh\nexit 0\n" > "$PB/git"; chmod +x "$PB/git"; : > "$W/allow0.txt"; echo "20261221124000172 2099-01-01T00:00 試し" > "$W/allow1.txt"
chk "push.sh がワールド制作の時間の外で allow.txt に指示が無ければ止める" '! env -u CI PUSH_NOW="1 1300 2026-12-21T13:00" PUSH_ALLOW="$W/allow0.txt" PATH="$PB:/usr/bin:/bin" sh "$REPO/tools/selftest/push.sh" origin x > "$W/tw.txt" 2>&1 && grep -q "ワールド制作の時間" "$W/tw.txt"'
chk "push.sh が allow.txt に期限内の指示があれば時間の確かめを通す(その先の RTK で止まる)" '! env -u CI PUSH_NOW="1 1300 2026-12-21T13:00" PUSH_ALLOW="$W/allow1.txt" PATH="$PB:/usr/bin:/bin" sh "$REPO/tools/selftest/push.sh" origin x > "$W/tw2.txt" 2>&1 && grep -q "RTK が入っていない" "$W/tw2.txt"'
chk "push.sh が土曜の昼は allow.txt 無しで時間の確かめを通す" '! env -u CI PUSH_NOW="6 1300 2026-12-26T13:00" PUSH_ALLOW="$W/allow0.txt" PATH="$PB:/usr/bin:/bin" sh "$REPO/tools/selftest/push.sh" origin x > "$W/tw3.txt" 2>&1 && grep -q "RTK が入っていない" "$W/tw3.txt"'
GS="$W/gs"; mkdir -p "$GS"; git -C "$GS" init -q; mkdir -p "$GS/Assets/SpaceHotel/Shaders"; echo x > "$GS/Assets/SpaceHotel/Shaders/G1.shader"; git -C "$GS" add -A
chk "pre-commit が生成したシェーダーだけを手で変えた commit を止める" '(cd "$GS" && ! sh "$REPO/tools/hooks/pre-commit" > /dev/null 2>&1)'
chk "CLAUDE.md の決まりの行は全部、止める仕組み・人の判断・案内の印を持ち、名指したファイルが在る(指示 20261221124000172)" 'python3 -I "$REPO/tools/selftest/rules_gate_check.py" "$REPO" > /dev/null'
printf -- "- 印の無い決まり\n" > "$W/rg/CLAUDE.md" 2>/dev/null || { mkdir -p "$W/rg"; printf -- "- 印の無い決まり\n" > "$W/rg/CLAUDE.md"; }
chk "わざと印の無い決まりを足すと見つかる" '! python3 -I "$REPO/tools/selftest/rules_gate_check.py" "$W/rg" > /dev/null'
# 2026-12-21: 公開側の仕組み図鑑には型の説明だけ。本人の言葉・チャットの記録・非公開側の中身が入ったら privacy_guard(pre-commit・push.sh の selftest)が止める
mkdir -p "$W/pgc/docs" && cp "$REPO/docs/mechanism-catalog.md" "$W/pgc/docs/" && echo "本人「試し」" >> "$W/pgc/docs/mechanism-catalog.md" && (cd "$W/pgc" && git init -q && git add -A)
chk "公開側の仕組み図鑑に本人の言葉が入ると privacy_guard が止め、今の図鑑は通る" '(while [ ! -f "$W/pgp_bg.rc" ]; do sleep .2; done; [ "$(cat "$W/pgp_bg.rc")" = 0 ]) && ! python3 -I "$REPO/tools/selftest/privacy_guard.py" "$W/pgc" --public > /dev/null'
SW=$(mktemp -d); mkdir -p "$SW/tools/models"; echo '{"swap":[{"label":"x"}]}' > "$SW/tools/models/a.json"
chk "わざと shapeMatch の無い入れ替えを足すと見つかる" '! python3 -I -c "import json,glob,sys;b=[x for f in glob.glob(sys.argv[1]+\"/tools/models/*.json\") for x in json.load(open(f)).get(\"swap\",[]) if \"→\" not in x.get(\"shapeMatch\",\"\")];sys.exit(1 if b else 0)" "$SW"'
cp "$REPO/tools/export/seats.js" "$SC/tools/export/"; python3 -c "import json,sys;d=json.load(open(sys.argv[1]));d['seats']=d['seats']+d['seats'][:21];json.dump(d,open(sys.argv[1],'w'))" "$SC/Assets/SpaceHotel/Data/seats.json"
chk "わざと席を 295 にすると失敗する" '! python3 -I "$REPO/tools/selftest/seat_count.py" "$SC" > /dev/null'

# 2026-12-20 指示 20261220110700114: 候補のブランチで呼ばれた組み立て・比べの結果が、候補の commit ごと main へ rebase されて食い違い、届かなかった。
#   main と食い違う候補の上から push_result.sh を本当に動かし、main に結果だけが入るかを見る
PR="$W/pr"; mkdir -p "$PR"; git init -q --bare "$PR/o.git"; git clone -q "$PR/o.git" "$PR/w" 2>/dev/null
( cd "$PR/w" && git config user.email t@t && git config user.name t && echo a > a.txt && git add a.txt && git commit -qm m && git push -q origin HEAD:main \
  && git checkout -qb cand && echo cand > a.txt && git commit -qam c && git push -q origin cand \
  && git checkout -q main && echo main2 > a.txt && git commit -qam m2 && git push -q origin main && git checkout -q cand \
  && mkdir -p docs/r && echo res > docs/r/x.txt && sh "$REPO/tools/ci/push_result.sh" main "結果" docs/r docs/log.txt "1行" ) > "$PR/out.txt" 2>&1
chk "push_result.sh: main と食い違う候補の上から、main に結果だけを置く" '[ "$(git -C "$PR/o.git" show main:a.txt)" = main2 ] && [ "$(git -C "$PR/o.git" show main:docs/r/x.txt)" = res ] && [ "$(git -C "$PR/o.git" show main:docs/log.txt)" = 1行 ] && [ "$(git -C "$PR/o.git" show cand:a.txt)" = cand ]'
chk "組み立て・比べの結果の push は main の push_result.sh を取って使う(候補に無くても動く)" 'grep -q "git show FETCH_HEAD:tools/ci/push_result.sh" "$REPO/.github/workflows/cluster-check.yml" && grep -q "git show FETCH_HEAD:tools/ci/push_result.sh" "$REPO/.github/workflows/unity-floors.yml"'

chk "予約表: 採った候補の取り込みは、回っている間の書き出しの記録の食い違いで止めない(-X theirs)" 'grep -q "git merge -q --no-ff -X theirs \"origin/\$B\"" "$REPO/.github/workflows/world-queue.yml"'

# 2026-12-20 指示 20261220120500118: 見本の撮り直しを前の撮影と4項目で比べ、変わった場所だけを書く(ref_compare.py を本当に動かす)
RC="$W/rc"; mkdir -p "$RC/docs/ref"
python3 -c "import numpy, PIL" 2>/dev/null || pip install -q numpy pillow > /dev/null 2>&1 || pip install -q --break-system-packages numpy pillow > /dev/null 2>&1
if python3 -c "import numpy, PIL" 2>/dev/null; then
  ( cd "$RC" && git init -q && python3 -c "
from PIL import Image, ImageDraw
for n, x in (('01_a', 100), ('02_b', 100)):
    im = Image.new('RGB', (800, 450), (20, 30, 90)); ImageDraw.Draw(im).rectangle([x, 100, x + 200, 300], fill=(200, 180, 50)); im.save('docs/ref/%s.jpg' % n)" \
    && git add -A && git -c user.name=t -c user.email=t@t commit -qm a && python3 -c "
from PIL import Image, ImageDraw
im = Image.new('RGB', (800, 450), (20, 30, 90)); ImageDraw.Draw(im).rectangle([400, 150, 700, 400], fill=(200, 180, 50)); im.save('docs/ref/02_b.jpg')" \
    && python3 "$REPO/tools/export/ref_compare.py" docs/ref HEAD ) > "$RC/out.txt" 2>&1
  chk "見本の比べ: 変えた1枚だけを変わった場所に出す(ref_compare.py)" 'grep -q "変わった場所 1・同じ 1" "$RC/docs/ref/compare.md" && grep -q "^| 02_b " "$RC/docs/ref/compare.md"'
else chk "見本の比べ: numpy と Pillow が入らなかった(pip)" 'false'; fi

# 2026-12-20 指示 20261220120600121: 見本の雛形(templates/preview)の表が読めて、部品が文法として通る
chk "見本の雛形: rooms・place・views の表が読め、place の部品が parts.js にある" 'node -e "const f=require(\"fs\"),d=\"$REPO/templates/preview/\";const p=f.readFileSync(d+\"parts.js\",\"utf8\");for(const n of [\"rooms\",\"views\"])JSON.parse(f.readFileSync(d+n+\".json\"));for(const x of JSON.parse(f.readFileSync(d+\"place.json\")))if(!new RegExp(\"\\\\b\"+x.part+\":\").test(p))process.exit(1)" && node --check "$REPO/templates/preview/parts.js" && node --check "$REPO/templates/preview/world.js"'

# 2026-12-20 指示 20261220120400116: shoot-ref が撮れずに docs/ref を消したまま push し(ac1c4ec)、比べが4か所だけで「採る」になった
chk "shoot-ref は /tmp に撮り、撮れた時だけ docs/ref を入れ替える" '! grep -q "rm -f docs/ref/\*.jpg && node" "$REPO/.github/workflows/shoot-ref.yml" && grep -q "T/shot" "$REPO/tools/export/shoot_refs.sh" && grep -q "if: success()" "$REPO/.github/workflows/shoot-ref.yml"'
JV="$W/jv"; mkdir -p "$JV/a" "$JV/b"; printf '{"ok": true, "views": {"01": {"floor": "1F", "name": "x", "shape": 0.9, "color": 5, "light": 0, "cells": 0}}}' > "$JV/a/summary.json"
printf '{"ok": true, "views": {"01": {"floor": "1F", "name": "x", "shape": 0.9, "color": 5, "light": 0, "cells": 0}, "02": {"floor": "2F", "name": "y", "shape": 0.9, "color": 5, "light": 0, "cells": 0}}}' > "$JV/b/summary.json"
hchk "採否: 描く回数が増えた回(r13 升目)も、三角形が増えた回(r12 色まとめ)も捨てる・同じ回どうしは採る" '! python3 -I "$REPO/tools/world/judge.py" "$REPO" "$REPO/docs/debug/pipeline/2026-12-20-0d144e2-r13/summary.json" "$REPO/docs/debug/pipeline/2026-12-20-2d1968b-r12/summary.json" > "$JV/w.txt" && grep -q "描く回数 最大 656→1676 に増えた" "$JV/w.txt" && ! python3 -I "$REPO/tools/world/judge.py" "$REPO" "$REPO/docs/debug/pipeline/2026-12-20-2d1968b-r12/summary.json" "$REPO/docs/debug/pipeline/2026-12-20-93f1300-r8/summary.json" > "$JV/w2.txt" && grep -q "三角形 最大 2.23M→2.39M に増えた" "$JV/w2.txt" && python3 -I "$REPO/tools/world/judge.py" "$REPO" "$REPO/docs/debug/pipeline/2026-12-20-2d1968b-r12/summary.json" "$REPO/docs/debug/pipeline/2026-12-20-2d1968b-r12/summary.json" > /dev/null'
RB="$W/rb"; for r in 2026-12-20-2d1968b-r12 2026-12-20-0d144e2-r13; do mkdir -p "$RB/docs/debug/pipeline/$r"; cp "$REPO/docs/debug/pipeline/$r/summary.json" "$RB/docs/debug/pipeline/$r/"; done
printf 'x 結果=ok 見る所=0 → docs/debug/pipeline/2026-12-20-2d1968b-r12\nx 結果=ok 見る所=0 → docs/debug/pipeline/2026-12-20-0d144e2-r13\nx 戻した r13 → docs/debug/pipeline/2026-12-20-0d144e2-r13\n' > "$RB/docs/debug/pipeline/runs.log"
chk "採否: main から戻した回(r13)は比べる相手に選ばない" 'python3 -I "$REPO/tools/world/judge.py" "$RB" "$RB/docs/debug/pipeline/2026-12-20-2d1968b-r12/summary.json" > "$RB/o.txt"; grep -q "比べた相手: なし" "$RB/o.txt" || ! grep -q "0d144e2-r13" "$RB/o.txt"'
# 2026-12-27 [色] 7F の窓の外の案 A(指示 00224)を予約表に6回積んだ(食い違い1・撮り直しの見落としで捨てる2・関門1)。根本の原因: judge.py の撮り直しの探し方を、
#   予約表の ref の段が候補のブランチへ push する流れと同じ形で試さずに2回直した。流れと同じ形(base・main・候補のブランチ)で本当に動かす
chk "採否: 候補のブランチで撮り直した見本の場所は比べず採り、揺れだけの場所は比べる(r115・r116)" 'python3 "$REPO/tools/selftest/judge_refskip.py" "$REPO" > "$W/jr.txt" 2>&1'
cat "$W/jr.txt"
mkdir -p "$W/jr/tools/world" "$W/jr/tools/selftest" && sed 's/os.environ.get("JUDGE_BRANCH", "")/""/' "$REPO/tools/world/judge.py" > "$W/jr/tools/world/judge.py" && cp "$REPO/tools/selftest/judge_refskip.py" "$W/jr/tools/selftest/"
chk "わざと候補のブランチを見ない judge.py(r116 の形)にすると失敗する" '! python3 "$W/jr/tools/selftest/judge_refskip.py" "$W/jr" > "$W/jr2.txt" 2>&1'
chk "予約表が呼ぶ workflow の「前の回を止める組」に ref が入っている(r120 で main の回が候補の回を止めた)" 'python3 -I "$REPO/tools/selftest/queue_concurrency.py" "$REPO" > "$W/qc.txt" 2>&1'
chk "手続きのライラック(lilac_proc.js)は立てた形が通り、90 度倒した形・逆さ・20 度傾けた形で止まる・三角形は 3,933 以下(2026-12-27 本人「90度傾いててへん」)" 'node "$REPO/tools/selftest/lilac_proc_test.js" "$REPO/tools/models/lilac_proc.js" > "$W/lp.txt" 2>&1'
chk "色の言葉(color_check.py の color_word): 彩度が低い色を「青」と言わず「灰色がかった青」「白」「灰」と言う(2026-12-27 本人「これが青？」)" 'python3 -I "$REPO/tools/selftest/color_word_test.py" "$REPO" > "$W/cw.txt" 2>&1'

chk "食卓の試し(table_set.js)が置いた後に向きの確かめを呼び、外れたら撮らずに止める" 'grep -q "lilacCheckMesh(T,o)" "$REPO/tools/models/table_set.js" && grep -q "向きか縦横の比が外れた(撮らずに止める)" "$REPO/tools/models/table_set.js"'

mkdir -p "$W/qc/.github/workflows" && cp "$REPO"/.github/workflows/*.yml "$W/qc/.github/workflows/" && sed -i 's/^concurrency: { group: "shoot-ref-.*/concurrency: { group: shoot-ref, cancel-in-progress: true }/' "$W/qc/.github/workflows/shoot-ref.yml"
chk "わざと shoot-ref の組の名前から ref を外すと失敗する" '! python3 -I "$REPO/tools/selftest/queue_concurrency.py" "$W/qc" > "$W/qc2.txt" 2>&1'


PV="$W/pv"; mkdir -p "$PV/a" "$PV/b"; V='"views": {"01": {"floor": "1F", "name": "x", "shape": 0.9, "color": 5, "light": 0, "cells": 0}}'
printf '{"ok": true, %s, "cluster": {"windows": {"play_ng": 3}}}' "$V" > "$PV/a/summary.json"; printf '{"ok": true, %s, "cluster": {"windows": {"play_ng": 1}}}' "$V" > "$PV/b/summary.json"
chk "採否: 動きの確かめのだめが相手より増えた回は捨てる・同じなら採る" '! python3 -I "$REPO/tools/world/judge.py" "$REPO" "$PV/a/summary.json" "$PV/b/summary.json" > "$PV/o.txt" && grep -q "1 → 3 に増えた" "$PV/o.txt" && python3 -I "$REPO/tools/world/judge.py" "$REPO" "$PV/b/summary.json" "$PV/b/summary.json" > /dev/null'
chk "採否: 比べた場所が相手より少ない回は捨てる" '! python3 -I "$REPO/tools/world/judge.py" "$REPO" "$JV/a/summary.json" "$JV/b/summary.json" > "$JV/o.txt" && grep -q "相手の 2 か所より少ない" "$JV/o.txt"'

# 2026-12-20 指示 20261220134100129「ブラウザでテストしたい」: 宇宙ホテルのブラウザ版に座る・ワープの仕掛けが入り、文法が通り、自動の試しが template-shot で回る
hchk "ブラウザ版の宇宙ホテル: 歩きの中身を出し、座る・ワープの仕掛けと席の表が入る" 'python3 "$REPO/tools/export/make_site.py" "$REPO/docs/handoff/SpaceHotel_handoff.zip" > /dev/null && (cd "$REPO" && python3 tools/export/make_pages_hotel.py "$W/hotel" > /dev/null) && grep -q "window.__W=" "$W/hotel/script.js" && grep -q "if(window.__SIT)" "$W/hotel/script.js" && grep -q "sit.js" "$W/hotel/index.html" && node --check "$W/hotel/sit.js" && [ -s "$W/hotel/seats.json" ] && grep -q "test_hotel_sit.js" "$REPO/.github/workflows/template-shot.yml"'

# 2026-12-20 指示 20261220142800131「通ったら上げて」: 予約表の行の段 upload で、main に入った後に上げる段を呼ぶ。upload.env が変わった時だけ・ブラウザ版も載せ直す
QU="$W/qu.txt"; printf '待ち claude/a windows check,floors,upload # x\n' > "$QU"
chk "予約表: 段 upload を受け付け、main に入った後に cluster-upload とブラウザ版を呼ぶ(upload.env が変わった時だけ上げる)" 'python3 -I "$REPO/tools/world/queue.py" pick "$QU" | grep -q "steps=,check,floors,upload," && grep -q "cluster-upload.yml/dispatches" "$REPO/.github/workflows/world-queue.yml" && grep -q "grep -qx \"tools/cluster/upload.env\"" "$REPO/.github/workflows/world-queue.yml" && grep -q "template-shot.yml/dispatches" "$REPO/.github/workflows/world-queue.yml" && grep -q "workflow_dispatch:" "$REPO/.github/workflows/cluster-upload.yml"'

# 2026-12-22 [ロイヤルBGM] 指示 20261222093300198: 編曲の道具が最初の音より前のペダルで負の時刻を書いて止まった。MIDI を書く所を本当に動かす
chk "BGM の編曲: 最初の音より前のペダルや同じ高さの重なりでも 3 版の MIDI が書けて読める" 'sh "$REPO/tools/selftest/bgm_arrange_test.sh" "$REPO" "$W"'

# 2026-12-22 [ロイヤルBGM] 指示 20261222125200204「耳痛かったわぁ」: 聞かせるページに、元の候補より高い音・大きさ・山が上回る版を載せない
chk "BGM のページ: 元の候補より高い音・大きさ・音割れの版は載らず、全部だめなら止まる" 'sh "$REPO/tools/selftest/bgm_page_gate_test.sh" "$REPO" "$W"'
chk "BGM の高い音の山: 本人が「キーン」と言った元のラウンジは止まり、下げる道具を通すと通る。作曲AIの道具とページは必ず通す" 'sh "$REPO/tools/selftest/bgm_band_test.sh"'

# 2026-12-22 [ロイヤルBGM] 指示 20261222184400209 の作業中のミス: GPU 無しで 3 本まとめて作り、30 分たっても出なかった
chk "作曲AI: GPU 無しでまとめて作ると止まり、1 本ずつ別の機械に分け、本番の前に終わる見込みを出す" 'sh "$REPO/tools/selftest/bgm_ai_guard_test.sh" "$REPO" "$W"'

# 2026-12-20 コーディネーター(ミス1 の仕組みを確かめる): わざと「中身を入れる前に使う変数」(r14 と同じ形)を入れると、mcs は通り Roslyn の段で止まる。dotnet の無い所(手元)は飛ばした旨を出す
RS="$W/rs"; mkdir -p "$RS/tools" "$RS/Assets/SpaceHotel"; cp -r "$REPO/tools/compile-check" "$REPO/tools/ci" "$RS/tools/"; cp -r "$REPO/Assets/SpaceHotel/Editor" "$RS/Assets/SpaceHotel/"
printf 'public static class BadWhy { static bool S(out string w){w="";return true;} public static string F(object to){ if (to != null && S(out var why)) return "ok"; else return (to == null ? "x" : why); } }\n' > "$RS/tools/ci/BadWhy.cs"
sh "$RS/tools/compile-check/check.sh" > "$RS/o.txt" 2>&1; echo "  わざと入れた未代入: $(grep -E "Roslyn|CS0165" "$RS/o.txt" | head -2 | tr '\n' ' ')"
chk "わざと未代入の変数を使うと、Roslyn の段で止まる(dotnet の無い所は飛ばす)" 'if ! command -v mcs >/dev/null 2>&1; then grep -q "mcs が無い(apt install mono-mcs)。C# を変えたので通さない" "$RS/o.txt"; elif command -v dotnet >/dev/null 2>&1; then grep -q "CS0165" "$RS/o.txt" && grep -q "Roslyn(Unity と同じ)で止まった" "$RS/o.txt"; else grep -q "dotnet が無いので飛ばした" "$RS/o.txt"; fi'
# 2026-12-20 指示 20261220141300130「2にしよう」: 座れる席はブラウザ版と Unity が同じ1つの表(seats_on.json)を読み、案2 は 104 席
hchk "座れる席の表を Builder と sit.js が両方読み、全部の席(308、指示 00139「座れない椅子はおかしい」・00154 で 2F のソファ 16 席)" 'grep -q "seats_on.json" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs" && grep -q "Assets/SpaceHotel/Data/seats_on.json" "$REPO/tools/export/make_pages_hotel.py" && [ ! -e "$REPO/templates/hotel/seats_on.json" ] && [ "$(python3 -c "import json;s=json.load(open(\"$REPO/Assets/SpaceHotel/Data/seats.json\"))[\"seats\"];o=json.load(open(\"$REPO/Assets/SpaceHotel/Data/seats_on.json\"));print(len(s) if o[\"all\"] else sum(f\"{q[chr(102)]}F {q[chr(107)]}\" in o[\"on\"] for q in s))")" = 281 ]'

# 2026-12-20 指示 20261220150500133: ブラウザ版の試しは人と同じくマウスで画面の点を押す(座る・ワープの関数を直接呼ばない)
chk "ブラウザ版の試しはマウスで押す(関数を直接呼んで数えない)" 'grep -q "pg.mouse.click" "$REPO/tools/export/test_hotel_sit.js" && ! grep -q "A.sit(i);if(window.__SIT)sat++" "$REPO/tools/export/test_hotel_sit.js"'
# 2026-12-20 指示 20261220150600134: BGM はスクリプトで作る曲(tools/audio/lobby_bgm.py)。前の曲の大きさ(535KB)以下・つなぎ目の段差が普通の隣の音の差より小さい
# 2026-12-21 指示 20261221141200176 本人「曲はおすすめ(ジムノペディ1番)」: BGM はパブリックドメインのピアノの録音(render-bgm・tools/audio/piano_bgm.py)。権利・長さ・つなぎ目を見る
hchk "BGM: ピアノの録音ならパブリックドメイン・つなぎ目で切れない・3 MB 以下(合成音の間は前の決まり)" 'python3 -I "$REPO/tools/selftest/bgm_check.py" "$REPO" > /dev/null'
mkdir -p "$W/bg/Assets/SpaceHotel/Audio" "$W/bg/docs/debug/bgm" && printf x > "$W/bg/Assets/SpaceHotel/Audio/bgm_loop.ogg" && printf '{"source":"x","license":"Public domain","seconds":180,"seam_jump":0.3,"edge_rms":0.2,"bytes":1}' > "$W/bg/docs/debug/bgm/bgm_loop.ogg.json"
chk "わざとつなぎ目で切れる BGM にすると見つかる" '! python3 -I "$REPO/tools/selftest/bgm_check.py" "$W/bg" > /dev/null'
# 2026-12-22 指示 20261222202700211: 作曲AI の曲は ai_model とモデルの MIT がそろう時だけ通す(使えない権利の曲を入れない)
mkdir -p "$W/ba/Assets/SpaceHotel/Audio" "$W/ba/docs/debug/bgm" && printf x > "$W/ba/Assets/SpaceHotel/Audio/bgm_loop.ogg" && printf '{"source":"x","ai_model":"m","license":"CC BY-NC","seconds":87,"seam_jump":0,"edge_rms":0,"bytes":1}' > "$W/ba/docs/debug/bgm/bgm_loop.ogg.json"
chk "わざと作曲AI の曲を使えない権利(CC BY-NC)にすると見つかる" '! python3 -I "$REPO/tools/selftest/bgm_check.py" "$W/ba" > /dev/null' 
# 2026-12-22 指示 20261222081800195 の作業中のミス: 予約表の行を素の git push で送り、main の selftest が落ちた。pre-push が push.sh の印の無い push を止める
chk "予約表の pick で先頭を ng にした回も、待ちが残っていれば次を回す(r108 の後に止まった。指示 20261227115000256)" 'sed -n "/^  pick:/,/^  ref:/p" "$REPO/.github/workflows/world-queue.yml" > "$W/pick.yml" && grep -q "steps.p.outputs.found != .1." "$W/pick.yml" && grep -q "world-queue.yml/dispatches" "$W/pick.yml" && grep -q "queue.py left" "$W/pick.yml"'
# 2026-12-27 指示 20261227161100260: 新しいワールドでは見本の zip を templates/preview から作る(tools/world/pack_preview.sh)。表を直して zip を作り直し忘れると、古い見本で書き出す
if [ "$WID" != space-hotel ]; then chk "新しいワールド: 見本の zip の中身が templates/preview と同じ(直したら tools/world/pack_preview.sh)" 'python3 -I - "$REPO" "$WID" <<"PY"
import os, sys, zipfile
r, i = sys.argv[1], sys.argv[2]; z = zipfile.ZipFile(os.path.join(r, "docs/handoff", i + "_handoff.zip"))
d = os.path.join(r, "templates/preview"); fs = sorted(os.listdir(d))
assert sorted(n.split("/")[-1] for n in z.namelist()) == fs and all(z.read(i + "_handoff/preview/" + f) == open(os.path.join(d, f), "rb").read() for f in fs)
PY'; fi
# 2026-12-27 指示 20261227161100260 の ③: 1枚の説明から見本の表を作る道具。見本の説明は今の雛形と同じ表を作り、誤りの説明は止まる
# 2026-12-27 ミス: chk の中身は eval で回るので、中身に裸の exit があると自己テストごと終わる(試しの部屋で合計の行も出ずに止まった)。exit を使う中身は ( ) で包む
chk "chk・hchk の中身の exit は ( ) の中だけ(裸の exit は自己テストごと止める)" 'python3 -I - "$REPO/tools/selftest/selftest.sh" <<"PY"
import re, sys
P = re.compile(r"^\s*h?chk \"[^\"]*\" \x27(.*)$")
bad = [i for i, l in enumerate(open(sys.argv[1], encoding="utf-8"), 1) if (m := P.match(l)) and re.search(r"(\|\||;|\bthen|&&|\bdo)\s*exit\b", m.group(1)) and not m.group(1).lstrip("! ").startswith("(")]
assert not bad, bad
PY'
# 2026-12-27: chk の中身で mktemp を使うと、自己テストの後片付け($W を消す)に入らず /tmp に残る(2,179 個たまり、自己テストが 60 秒を越えた)。中身の一時フォルダは $W の下に作る
chk "chk・hchk の中身で mktemp を使わない(一時フォルダは \$W の下)" '! grep -n "^[[:space:]]*h\?chk \".*mktemp" "$REPO/tools/selftest/selftest.sh" | grep -v "mktemp を使わない"'
hchk "1枚の説明(templates/world-spec.md)から今の雛形と同じ表を作る(spec_to_preview.py。新しいワールドの枝では雛形がそのワールドの見本なので下の行で見る)" '(D="$W/sp1" && mkdir -p "$D" && cp -r "$REPO/templates/preview/." "$D/" && python3 -I "$REPO/tools/world/spec_to_preview.py" "$REPO/templates/world-spec.md" "$D" > /dev/null && for f in rooms place views; do cmp -s "$D/$f.json" "$REPO/templates/preview/$f.json" || exit 1; done)'
chk "説明の誤り(知らない色・部品・部屋、部屋の外)は止めて全部出す" 'D="$W/sp2" && mkdir -p "$D" && cp "$REPO/templates/preview/parts.js" "$D/" && printf "## 部屋\n| 名前 | 階 | 中心 | 大きさ | 色 | 灯り |\n|---|---|---|---|---|---|\n| 広間 | 1F | 0,0 | 10×10×4 | ピンク | なし |\n## 置く物\n| 部品 | 部屋 | 位置 | 向き |\n|---|---|---|---|\n| 竜 | 広間 | 0,0 | 0 |\n| 机 | 台所 | 0,0 | 0 |\n| 机 | 広間 | 9,0 | 0 |\n" > "$D/s.md" && ! python3 -I "$REPO/tools/world/spec_to_preview.py" "$D/s.md" "$D" > "$D/o.txt" && [ "$(grep -c "^- " "$D/o.txt")" = 4 ]'
if [ "$WID" != space-hotel ] && [ -f "$REPO/docs/world-spec.md" ]; then chk "新しいワールド: 見本の表が説明(docs/world-spec.md)と同じ(直したら tools/world/pack_preview.sh)" '(D="$W/sp3" && mkdir -p "$D" && cp -r "$REPO/templates/preview/." "$D/" && python3 -I "$REPO/tools/world/spec_to_preview.py" "$REPO/docs/world-spec.md" "$D" > /dev/null && for f in rooms place views; do cmp -s "$D/$f.json" "$REPO/templates/preview/$f.json" || exit 1; done)'; fi
# 2026-12-27 ④: 新しいワールドの cluster の ID は鍵をかけて置く。開ける・違う鍵では開けない。新しいワールドの upload.env に宇宙ホテルのワールドを持ち込まない
chk "cluster の ID の鍵(venue_ids.sh): かけて開ける・違う鍵では開けない" 'B=$(TK=a sh "$REPO/tools/cluster/venue_ids.sh" seal v1 g1) && [ "$(TK=a BLOB="$B" sh "$REPO/tools/cluster/venue_ids.sh" open | tr "\n" " ")" = "VENUE=v1 GROUP=g1 " ] && ! TK=b BLOB="$B" sh "$REPO/tools/cluster/venue_ids.sh" open 2>/dev/null'
chk "cluster-upload: 新しいワールドは宇宙ホテルのワールドに上げない(upload.env の VENUE で止める・鍵をかけた ID だけ)" 'grep -q "の upload.env に VENUE・GROUP・REUSE_RUN がある" "$REPO/.github/workflows/cluster-upload.yml" && grep -q "venue_ids.sh open" "$REPO/.github/workflows/cluster-upload.yml" && grep -q "venue_ids.sh seal" "$REPO/.github/workflows/cluster-upload.yml"'
if [ "$WID" != space-hotel ]; then chk "新しいワールド: upload.env に VENUE・GROUP・REUSE_RUN が無い" '! grep -q "^\(VENUE\|GROUP\|REUSE_RUN\)=" "$REPO/tools/cluster/upload.env"'; fi
chk "go.sh は積む前に予約表の写しで pick を回し、拾われない行(見直しの無い3回目など)を積まない" 'grep -q "go しない: 予約表がこの行を拾わない" "$REPO/tools/world/go.sh" && grep -q "queue.py\" pick \"\$QT\"" "$REPO/tools/world/go.sh"'
chk "ボタン1つ(tools/world/go.sh)はメモ無し・段の書き違いで止まり、予約表に積んで push.sh で送る(指示 20261227115000256)" '! sh "$REPO/tools/world/go.sh" "" > /dev/null 2>&1 && sh "$REPO/tools/world/go.sh" "x" "foo" 2>&1 | grep -q "go しない" && grep -q "queue.txt" "$REPO/tools/world/go.sh" && grep -q "tools/selftest/push.sh" "$REPO/tools/world/go.sh" && grep -q "merge-base --is-ancestor HEAD" "$REPO/tools/world/go.sh"'
chk "素の git push は pre-push が止め、push.sh は印を付けて通す" 'env -u CI PUSH_VIA_SH= sh "$REPO/tools/hooks/pre-push" >/dev/null 2>&1; [ $? -ne 0 ] && env -u CI PUSH_VIA_SH=1 sh "$REPO/tools/hooks/pre-push" && grep -q "PUSH_VIA_SH=1 git -C" "$REPO/tools/selftest/push_retry.sh" && grep -q "push_retry.sh" "$REPO/tools/selftest/push.sh"'
# 2026-12-22 指示 20261222081800195 の作業中のミス: シェーダーの道具だけ直して書き出しを回し、動きの記録がずれて 06 の色の差が変わり、まとめ方のせいと読み違えた
chk "書き出しの元が前と同じなら Data は前のまま・元が変われば書き出し直した物(keep_data.sh を本当に動かす)" 'sh "$REPO/tools/selftest/keep_data_test.sh" "$REPO" && grep -q "keep_data.sh" "$REPO/.github/workflows/export-scene.yml"'
chk "道具(push.sh・予約表の待ち wait.sh)が自分の出力を中で rtk に通し、RTK が無ければ止まる(にせの rtk で本当に動かす。指示 20261222081800195)" 'sh "$REPO/tools/selftest/rtk_out_test.sh"'
chk "全部の draw を回す所(foreach (var d in S.draws))で材質を S.mats[d.m] と直に読まない(床の鏡 k=4 は材質の番号が無く r67 が止まった。MatOf を使う)" '! grep -n "foreach (var d in S.draws)" "$REPO"/Assets/SpaceHotel/Editor/*.cs | grep -q "S.mats\[d.m\]"'
chk "材質のシェーダーを差し替える行(.shader =)は同じ行で描く順(renderQueue)を残す(差し替えで既定に戻り、r71 で足し合わせの光が消えた見当。Unity の課題 selecting shader for a material resets custom render queue)" '! grep -n "\.shader = " "$REPO"/Assets/SpaceHotel/Editor/*.cs | grep -v "renderQueue" | grep -q .'
chk "遠くの粗い形(Decimate)は元の形ごとに1つだけ作る(置き場所ごとに作るとインスタンシングが効かず r75 で描く回数 214→352)" '! grep -n "= Decimate(" "$REPO"/Assets/SpaceHotel/Editor/*.cs | grep -v "FarMesh\[" | grep -q .'
# 2026-12-22 指示 20261222120100199: 本人が画で決めた場所の色の差は「見た目よい:指示番号:場所=数」で許す(見せた数まで)。無ければ今までどおり捨てる
LK="$W/lk"; mkdir -p "$LK/a" "$LK/b"; LV='"cluster": {"windows": {"mb": 42.0}}'
printf '{"ok": true, "views": {"06": {"floor": "1F", "name": "x", "shape": 0.9, "color": 6.2, "light": 0, "cells": 0}, "07": {"floor": "1F", "name": "y", "shape": 0.9, "color": 5.5, "light": 0, "cells": 0}}, %s}' "$LV" > "$LK/a/summary.json"
printf '{"ok": true, "views": {"06": {"floor": "1F", "name": "x", "shape": 0.9, "color": 4.8, "light": 0, "cells": 0}, "07": {"floor": "1F", "name": "y", "shape": 0.9, "color": 8.9, "light": 0, "cells": 0}}, %s}' "$LV" > "$LK/b/summary.json"
chk "採否: 本人が画で決めた場所(見た目よい)だけ、見せた数までの色の差を許す" '! python3 -I "$REPO/tools/world/judge.py" "$REPO" "$LK/a/summary.json" "$LK/b/summary.json" > /dev/null && JUDGE_LOOK="20261222120100199:06=6.2" python3 -I "$REPO/tools/world/judge.py" "$REPO" "$LK/a/summary.json" "$LK/b/summary.json" > /dev/null && ! JUDGE_LOOK="20261222120100199:06=5.5" python3 -I "$REPO/tools/world/judge.py" "$REPO" "$LK/a/summary.json" "$LK/b/summary.json" > /dev/null && printf "待ち b android check # 見た目よい:20261222120100199:06=6.2\n" > "$LK/q.txt" && python3 -I "$REPO/tools/world/queue.py" pick "$LK/q.txt" | grep -q "^look=20261222120100199:06=6.2$"'
# 2026-12-22 指示 20261222081900197: iPhone の Claude Duet は ogg を鳴らせない。ogg ごとに聞く用の mp3 と <audio controls> の index.html、作る道具は listen.py を呼ぶ
chk "BGM: ogg ごとに聞く用の mp3 と index.html があり、ogg を作る道具は tools/bgm/listen.py を呼ぶ" 'python3 -I "$REPO/tools/selftest/bgm_listen_check.py" "$REPO" > /dev/null'
mkdir -p "$W/bl/docs/bgm/c" "$W/bl/tools/audio" && printf x > "$W/bl/docs/bgm/c/a.ogg"
chk "わざと ogg だけ置くと見つかる" '! python3 -I "$REPO/tools/selftest/bgm_listen_check.py" "$W/bl" > /dev/null'
printf x > "$W/bl/docs/bgm/c/a.mp3" && printf '<audio controls src="a.mp3"></audio>' > "$W/bl/docs/bgm/c/index.html" && printf 'subprocess.run(["ffmpeg","-c:a","libvorbis","x.ogg"])' > "$W/bl/tools/audio/x.py"
chk "わざと listen.py を呼ばずに ogg を作る道具を置くと見つかる" '! python3 -I "$REPO/tools/selftest/bgm_listen_check.py" "$W/bl" > /dev/null'

# 2026-12-20 指示 20261220150800135: 上げる大きさを目標に入れ、増えた回は捨てる
CM="$W/cm"; mkdir -p "$CM/a" "$CM/b"; V='"views": {"01": {"floor": "1F", "name": "x", "shape": 0.9, "color": 5, "light": 0, "cells": 0}}'
printf '{"ok": true, %s, "cluster": {"windows": {"mb": 45.0}}}' "$V" > "$CM/a/summary.json"; printf '{"ok": true, %s, "cluster": {"windows": {"mb": 42.0}}}' "$V" > "$CM/b/summary.json"
chk "採否: 上げる大きさ(Windows MB)が 2% より増えた回は捨てる・目標 GOAL_MB がある" '! python3 -I "$REPO/tools/world/judge.py" "$REPO" "$CM/a/summary.json" "$CM/b/summary.json" > "$CM/o.txt" && grep -q "Windows 42.0→45.0 MB に増えた" "$CM/o.txt" && grep -q "^GOAL_MB=" "$REPO/tools/world/world.env"'
# 2026-12-20 指示 20261220185500154: 本人が決めた重さの増えは、予約表の行の「増えてよい:指示番号」で許す(上限まで)。行に無ければ今までどおり捨てる
chk "採否: 「増えてよい:指示番号」がある時は大きさの増え 42→45 MB を許して採る・上限 +15% を越えたら捨てる" 'JUDGE_GROW=20261220185500154 python3 -I "$REPO/tools/world/judge.py" "$REPO" "$CM/a/summary.json" "$CM/b/summary.json" > "$CM/g.txt" && grep -q "許した(指示 20261220185500154)" "$CM/g.txt" && sed "s/45.0/50.0/" "$CM/a/summary.json" > "$CM/c.json" && ! JUDGE_GROW=20261220185500154 python3 -I "$REPO/tools/world/judge.py" "$REPO" "$CM/c.json" "$CM/b/summary.json" > /dev/null'
QG=$(mktemp -d); printf '%s\n' '待ち claude/x windows ref,export,check,floors # 2F ソファ 増えてよい:20261220185500154' > "$QG/q.txt"
chk "予約表: 行の「増えてよい:指示番号」を grow に出す" 'python3 -I "$REPO/tools/world/queue.py" pick "$QG/q.txt" | grep -q "^grow=20261220185500154$"'
# 2026-12-20 指示 20261220200900156: make_site.py が見本に写すファイル(os.path.join(R, '...'))を変えても seats.yml が走らず、席の表が古いまま残った。写す物は全部 seats.yml の paths に要る
chk "席の表: make_site.py が見本に写すファイルは全部 seats.yml の paths にある(変えたら席の表を作り直す)" 'python3 - "$REPO" <<"PY"
import re, sys, fnmatch, os
R = sys.argv[1]; ms = open(os.path.join(R, "tools/export/make_site.py"), encoding="utf-8").read()
yml = open(os.path.join(R, ".github/workflows/seats.yml"), encoding="utf-8").read()
pats = re.findall(r"^      - (\S+)", yml.split("paths:")[1].split("workflow_dispatch")[0], re.M)
srcs = re.findall(r"os\.path\.join\(R, .((?:tools|docs)/[^\x27\x22]+).\)", ms)
bad = [f for f in srcs if not any(fnmatch.fnmatch(f, p) or fnmatch.fnmatch(f + "/x", p) for p in pats)]
sys.exit(1 if bad else 0)
PY'
# 2026-12-20 指示 20261220223700157: 見本を開く page.goto が既定の 30 秒・「load」待ちで止まり、予約表 r27 の見本の撮り直しが落ちた(2026-12-14 shoot_extra と同じ形、その時は1つだけ直した)。
#   見本の用意ができた合図は window.__S なので、goto は domcontentloaded と長い timeout にする。道具の全部の goto を見張る
chk "見本を開く page.goto は全部 timeout を書く(既定の 30 秒で止めない)" '! grep -n "\.goto(" "$REPO"/tools/export/*.js "$REPO"/tools/models/*.js | grep -v "timeout"'
# 2026-12-20 指示 20261220223700157: 本人が見て決めた上げる大きさは「大きさ上限:NNMB」で許す
chk "採否: 「大きさ上限」がある時は本人の決めた MB まで許し(42→45 を上限 46 で採る)、越えたら捨てる(上限 44)" 'JUDGE_GROW=20261220223700157 JUDGE_GROW_MB=46 python3 -I "$REPO/tools/world/judge.py" "$REPO" "$CM/a/summary.json" "$CM/b/summary.json" > "$CM/g1.txt" && ! JUDGE_GROW=20261220223700157 JUDGE_GROW_MB=44 python3 -I "$REPO/tools/world/judge.py" "$REPO" "$CM/a/summary.json" "$CM/b/summary.json" > "$CM/g2.txt" && grep -q "上限 44.0 MB" "$CM/g2.txt"'
QM=$(mktemp -d); printf '%s\n' '待ち claude/x windows check,floors # 7F 増えてよい:20261220223700157 大きさ上限:52MB' > "$QM/q.txt"
chk "予約表: 「大きさ上限:NNMB」を growmb に出し、world-queue が JUDGE_GROW_MB に渡す" 'python3 -I "$REPO/tools/world/queue.py" pick "$QM/q.txt" | grep -q "^growmb=52$" && grep -q "JUDGE_GROW_MB=\"\${{ needs.pick.outputs.growmb }}\"" "$REPO/.github/workflows/world-queue.yml"'
# 2026-12-20 指示 20261220223700157: main に入らなかった回(捨てた・試しだけ)が次の採否の比べる相手になっていた
chk "採否の相手: main に入らなかった回は world-queue が runs.log に「戻した → その回」を書く" 'grep -q "戻した (main に入れていない" "$REPO/.github/workflows/world-queue.yml"'
# 2026-12-20 指示 20261220200900156: 減らした形を Unity で測るだけの回。「試しだけ:指示番号」の行は採っても main に入れない
QS=$(mktemp -d); printf '%s\n' '待ち claude/x windows ref,export,check,floors # 7F 椅子減らし 試しだけ:20261220200900156' > "$QS/q.txt"
chk "予約表: 行の「試しだけ:指示番号」を trial に出し、world-queue はその時 main に取り込まない" 'python3 -I "$REPO/tools/world/queue.py" pick "$QS/q.txt" | grep -q "^trial=20261220200900156$" && grep -q "needs.pick.outputs.trial" "$REPO/.github/workflows/world-queue.yml" && grep -q "trial: \${{ steps.p.outputs.trial }}" "$REPO/.github/workflows/world-queue.yml"'

# 2026-12-20 指示 20261220150500133: CCK の仕掛けの値は、列挙の名前と画面の表示名・選べる名前の一覧を報告に出してから原因と言う
chk "上げる前の確かめが、ボタンの送る先の画面の名前と選べる名前を出す" 'grep -q "enumDisplayNames\[tp.enumValueIndex\]" "$REPO/tools/ci/SpaceHotelCluster.cs" && grep -q "選べる名前" "$REPO/tools/ci/SpaceHotelCluster.cs"'

# 2026-12-20 指示 20261220160300140: エレベーターは扉で上へ・下へ(0 番 上へ・1 番 下へ、1F は上へ・7F は下へ)。Unity とブラウザ版で同じ決まり、行き先ボタンは押さない
chk "エレベーターの扉(1F の 1 番は 7F・7F の 0 番は 1F へ直行): Builder.DoorTo と sit.js の doorTo が同じ止まる階・行き先ボタンは既定で置かない・試しは扉を押す" 'grep -q "STOPS = { 0, 1, 2, 6 }" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs" && grep -q "const STOPS = \[0, 1, 2, 6\]" "$REPO/templates/hotel/sit.js" && node -e "const S=[0,1,2,6];const d=(l,f)=>{const i=S.indexOf(f),L=S.length-1;if(i<0)return -1;if(i===0)return l===0?S[1]:S[L];if(i===L)return l===1?S[L-1]:S[0];return l===0?S[i+1]:S[i-1]};const e=[[0,0,1],[1,0,6],[0,1,2],[1,1,0],[0,2,6],[1,2,1],[0,6,0],[1,6,2],[0,3,-1]];for(const[l,f,t]of e)if(d(l,f)!==t)process.exit(1)" && grep -q "LIFTBTN ? L.btns.Length : 0" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs" && grep -q "扉で着かない" "$REPO/tools/export/test_hotel_sit.js"'

chk "見本の撮り直しは 01〜25 と 5F/6F(26〜29)を両方入れ替え、片方撮れなければ何も変えない(shoot_refs.sh を偽の node で動かす。r95 で 26・27 が古いまま)" 'sh "$REPO/tools/selftest/shoot_refs_test.sh" "$REPO"'
chk "予約表の見本の撮り直し(shoot-ref.yml)は shoot_refs.sh を使う" 'grep -q "sh tools/export/shoot_refs.sh" "$REPO/.github/workflows/shoot-ref.yml"'
chk "名前の無い並べた形を周期で決めた名前(to_unity の drift)は、総点検の生き物の組に入れない(r10 L596 で 6F の飾りを生き物と数えた)" 'sh "$REPO/tools/selftest/lifeg_check.sh" "$REPO/tools/export/to_unity.py" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelInspect.cs"'
chk "わざと生き物の組に drift を入れると見つかる" 'sed "s/\"manta\" }/\"manta\", \"drift\" }/" "$REPO/Assets/SpaceHotel/Editor/SpaceHotelInspect.cs" > "$W/insp.cs" && grep -q "\"drift\"" "$W/insp.cs" && ! sh "$REPO/tools/selftest/lifeg_check.sh" "$REPO/tools/export/to_unity.py" "$W/insp.cs"'
chk "動きのキーに上限があり、超えたら書き出しを止める(r95 で 56.8 万→143 万キーを見ずに積んだ)" 'grep -q "if nk > KEYMAX: sys.exit" "$REPO/tools/export/to_unity.py"'
chk "stash を作ってすぐ pop で戻しても push の前に止まる(stash_pop_test.sh、2026-12-27 の5回目)" 'sh "$REPO/tools/selftest/stash_pop_test.sh" "$REPO"'
chk "workflow の取り込んで push の繰り返しは、1回目が断られても bash -e で残りを試す(push_retry_test.sh、2026-12-27 予約表の書き出しが 1 回目で終わった)" 'sh "$REPO/tools/selftest/push_retry_test.sh" "$REPO"'
echo "8. 後片付け"
# 2026-12-13 v33: 見本の座標(15.4,-7.2)を ×1.3・z 反転せずに Unity に置いた。床の箱の撮る点は RefPos を通す
B="$REPO/Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs"
chk "床の映り込みの撮る点は見本の座標を RefPos で変換して置く(×1.3・z 反転)" 'sed -n "/static void BuildMirrorProbe/,/rp.resolution/p" "$B" | grep -q "var cap = RefPos(" && grep -q "RefPos(float x, float y, float z) => new Vector3(x \* HK, y, -z \* HK)" "$B"'
chk "偽の Unity が残っていない" '[ "$(leftovers)" = 0 ]'
rm -f /tmp/keep_unity_run.??????; [ -n "${KEEP_W:-}" ] || rm -rf "$W"
el=$(awk -v a="$t0" -v b="$(date +%s.%N)" 'BEGIN{printf "%.0f", b-a}')
# 2026-12-13: 合格でも 58 秒かかっていて、印が外れず毎回 30 秒待つ不具合を隠していた。いつもは約 17 秒なので 45 秒を超えたら失敗にする
# 2026-12-22 指示 20261222120100199(軽量化 V): vert だけで使う数1つは頂点(ex.y)から読める形にし、frag でも使う数は今のまま(frag には頂点の値が届かない)
UPT=$(mktemp -d); printf '%s' '[{"vs":"uniform float time;uniform float H;uniform float K;varying float vf;void main(){vec3 p=position;p.y=H*K;vf=1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}","fs":"uniform float K;varying float vf;void main(){gl_FragColor=vec4(vf*K);}"}]' > "$UPT/p.json"
python3 tools/export/gen_shaders.py "$UPT/p.json" "$UPT" >/dev/null 2>&1
chk "自作シェーダーの vert だけの数を頂点から読める(_UPV_H と ex.y)・frag でも使う数は材質のまま" 'grep -q "_UPV_H>.5) UPV1_=v.ex.y" "$UPT/G0.shader" && grep -q "#define K K_" "$UPT/G0.shader" && ! grep -q "_UPV_K" "$UPT/G0.shader"'
chk "Builder が V で値を頂点の ex.y に入れ、まとめた材質に _UPV_ を立てる" '[ $(grep -c "UpvVal(m)" Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs) -ge 2 ] && grep -q "SetFloat(\"_UPV_\" + UpvName(m), 1)" Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs'
rm -rf "$UPT"
# 2026-12-22 指示 20261222120100199: 見張りが 243 個に増え、待ちの無いままいつも 44〜47 秒になった(遅い上位は古い Muse の run.sh の試し 2.2 秒×2・privacy_guard 3 回 5.5 秒)。
#   見つけたいのは隠れた 30 秒の待ち(合格でも 58 秒だった 12-13 の形)なので、いつもの約 45 秒 + 15 秒の 60 秒で止める(30 秒の待ちが入れば 75 秒前後で必ず落ちる)
chk "自己テスト全体が 60 秒以内(${el} 秒。長いのは待ちが隠れている印)" '[ "$el" -le 60 ]'
echo "自己テスト: 合格 $PASS・失敗 $FAIL($(awk -v a="$t0" -v b="$(date +%s.%N)" 'BEGIN{printf "%.0f", b-a}') 秒)"
[ "$FAIL" = 0 ]
