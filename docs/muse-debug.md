> **Muse は使わない(2026-12-13 ユーザー「もうミューズつかいたくない」)。** v28 からの試しは GameCI: `tools/ci/diag.env` を直して main に push、結果は `docs/debug/ci/`(`docs/ci-unity.md`)。下は記録として残す。

# Muse へのお願い(今の版)

**版: v28**

## いつ回すか(2026-12-13 から)
- 回した版を `docs/debug/last_version.txt` に1行で書いて、結果と一緒に push してください
- このファイルの「版」が `docs/debug/last_version.txt` と違う時だけ、下の手順を1回回します(同じなら何もしない)
- v25 は取り消しました(自作の式を直す版だったため)。v25 は回さないでください
- v28 は C# が2つ変わり、シーンを1回作り直します(BUILD=1)。v19 の前に作ったシーンを使い回していたため(太陽が残っていた)

## 回す手順(v28)
変わったファイル(この2つだけ上書きコピー。何も消さない):
- `Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs`(作ったシーンに Builder の印を残す)
- `Assets/SpaceHotel/Editor/SpaceHotelDiag.cs`(撮る前の確かめで太陽 0 を正しいとする・シーンの印を確かめる・試し「U」に大理石の Standard・球・映り込みの設定の書き出しを足す)

git が使えない時は、デスクトップ/宇宙ホテルSS/run_diag.txt にこの中身を置いてから、HOME を付けて Unity を1回だけ `-batchmode -quit -executeMethod SpaceHotel.SpaceHotelTrigger.RunNow` で起こしてください:
```
SPACEHOTEL_FAST=1
SPACEHOTEL_FALLOFF=1
SPACEHOTEL_CELL=8
SPACEHOTEL_DIAG=U
SPACEHOTEL_SET=sun=0;std=Floor_Mirror;stdT=t95_0_0_0_stdT;ball=1;probe=1
SPACEHOTEL_VIEWS=04
SPACEHOTEL_REF_DIR=<リポジトリ>/docs/ref
SPACEHOTEL_T_PULL=<取り込みにかかった秒>
BUILD=1
```
- 調べた所: https://creator.cluster.mu/2022/03/22/misaka-1/ (cluster 公式: 床は Standard 黒・光沢1、箱は Box Projection・床から 1.5m)、https://docs.unity3d.com/6000.2/Documentation/Manual/class-ReflectionProbe.html (箱は Box Size の中だけに効く・Custom は自分の cubemap)、https://discussions.unity.com/t/reflection-probe-not-working/901255 (箱が効かない: 箱に合わせる設定が既定の画質に入っていなかった、で解決)、https://discussions.unity.com/t/reflection-probe-black-in-build/718274 (書き出した物だけで黒い: シェーダーの削り過ぎ。エディターでは当たらない)、https://docs.unity.com/en-us/engine/6000.7/manual/materials-and-shaders/built-in/shader-built-in-birp/shader-standard-shader/standard-shader-change-properties/material-parameter-rendering-mode (Transparent は透けても反射が残る)
- 値の出どころ: std=Floor_Mirror(Standard・黒・光沢 1・金属感 0)← https://creator.cluster.mu/2022/03/22/misaka-1/
- 値の出どころ: stdT=t95_0_0_0_stdT(Standard・Transparent・模様と色 0x7e8296・不透明度 0.74 は元の材質のまま・金属感 0・光沢 0.9)← index.html 300行 marbleTop(roughness .1 → 光沢 0.9)と https://docs.unity.com/en-us/engine/6000.7/manual/materials-and-shaders/built-in/shader-built-in-birp/shader-standard-shader/standard-shader-change-properties/material-parameter-rendering-mode
- 何を確かめるか: v27 で Standard の鏡だけにしても床は [0,0,0]、箱の中身には色がある。
  - 球(金属感1・光沢1)が光れば箱は物に届いていて、床だけの問題。球も黒ければ、箱が描く時に全部の物に届いていない
  - 「映り込みの設定」の行(画質・Tier の箱に合わせる/混ぜる・描き方・床の受け方・基準・まとめ描き)と「既定の映り込みの中身」で、資料にある原因を数字で確かめる
- 箱の位置(床から 1.5m)は今回は入れません。焼き直しは v10 の実測で 87 秒かかり、箱が床に届いていない今は位置を変えても黒のままのため。届くと分かった次の版で入れます(SET の probey=1.5 で C# を変えずに回せます)
- 自己テスト: 合格 49・失敗 0(18 秒)
- 見積もり(見当): 80〜95 秒(C# が変わるのでコンパイル約 28・シーンを作る約 34(v15〜v17 の実測。箱は焼き直さない)・1枚 17〜20)。60 秒を超えるのは古いシーンの作り直しが1回だけ入るため。次の版からは約 45 秒に戻ります
- エラーが出たら、直さずにそのまま push して、赤い行をチャットに貼ってください(コードは Claude が直します)
- Unity が2つ以上になったら、すぐ全部閉じて知らせてください
- 結果の push(必ず): main の docs/debug/2026-12-13-v28/ に diag_report.txt・notes.md・04 の画像1枚、docs/debug/last_version.txt に v28。push の後、チャットに「全体」と「床の左・中・右」の数字と、report の「球」「映り込みの設定」「床:」「箱の中身」「既定の映り込みの中身」「シーンを作った時の Builder」「設定」の行を貼ってください

---

# 以前の説明(v15 まで。今は上を使います)

## 最初の説明: 1F ロビーを動かして結果を置く

Claude が書いた `Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs`(組み立て)と `SpaceHotelChecker.cs`(スクショ・チェック)を、Unity で動かしてください。
Claude の所には Unity が無いので、コンパイルが通るかも含めて、まだ一度も動かしていません(未確認)。

## 手順
1. HortusDome07 と同じ構成で `書類/SpaceHotel` を作る(Unity 6000.2.6f2・Cluster Creator Kit 3.4.0・Post Processing v2)
2. このリポジトリの `Assets/SpaceHotel/` を、そのプロジェクトの `Assets/SpaceHotel/` にコピーする
3. CCK のワールドのひな形のシーン(SpawnPoint があるもの)を開く
4. メニュー「宇宙ホテル → シーンを作る」
5. メニュー「宇宙ホテル → スクショとチェック」
   → `デスクトップ/宇宙ホテルSS/Unity_1F/` にスクショ8枚と `check_report.txt` ができる

## 結果の置き場
`docs/debug/YYYY-MM-DD/` に次を置いてコミットしてください。
- `check_report.txt`(そのまま)
- スクショ8枚(1枚 1MB を超えるなら jpg にして小さくしてよい)
- `console.txt`: Unity のコンソールに出た赤(エラー)と黄(警告)の文を全部書き写す
- `notes.md`: 直した所・気になった所(見本とちがう所など)を箇条書き

## Muse が自分で直してよいもの
- コンパイルエラー(名前の打ち間違い・using の不足・Unity 6 で名前が変わった関数など)
- 直したら `notes.md` に「何を・なぜ」を1行ずつ書く

## 直さずに Claude に戻すもの
- 見た目・配置・寸法・色の変更
- 部品を足す・消す

## 守ること
- cluster へのアップロードはしない(テスト用も、ユーザーの確認をとってから)
- アップロード先は新しいワールド。既存ワールドを上書きしない
- アクセストークンをファイル・チャットに書かない(Unity の画面に直接入力)
- 色は深い青・金・紫。まぶしい光を作らない。ピンク・オレンジ・緑は使わない
- 画質を下げるなど見た目の妥協は、先に相談
- 確かめた範囲だけを「確認済み」と書く

## v8(2026-12-13)から作り方が変わりました
- 見本をそのまま書き出した物(`Assets/SpaceHotel/Data/`、約40MB)と、写したシェーダー(`Assets/SpaceHotel/Shaders/`)を読んで組み立てます。**`Assets/SpaceHotel/` を丸ごとコピー**してください(Editor だけでは動きません)
- 前の版が作った `Assets/SpaceHotel/Generated/` は使いません(消してよい)。新しく `Built/`(毎回作り直す)と `Cache/`(床の映り込み)ができます
- 初回は `SPACEHOTEL_FAST` を付けずに実行(床の映り込みを焼くため)。数分かかります
- Project Settings → Player → Color Space が Linear か確認し、notes.md に書いてください
- シェーダーのエラー(ピンク色の物)が出たら、Console の文をそのまま console.txt へ。シェーダーは直さず Claude に戻してください
- 動く物(クジラ・エイ・クラゲ・魚・天球儀の回転・エレベーター)は、まだ止まっています

## 速く確かめる時(2026-12-13 追加)
Unity を動かす前に、環境変数を付けると速くなる(付けなければ今までどおり全部)。
| 変数 | 何が変わるか |
|---|---|
| `SPACEHOTEL_FAST=1` | 絵(星・川・空・惑星・ホテル棟)を描き直さず、床の映り込みも焼き直さない。前回の物を使う |
| `SPACEHOTEL_VIEWS=01,09` | 頭の番号が合う視点だけ撮る(Claude が「撮る視点」を書いた時はそれに合わせる) |
| `SPACEHOTEL_NOCHECK=1` | 床・重なりの確認を飛ばす(床や家具の位置を変えていない時だけ) |
- 絵の描き方そのもの(StarTexture など)を直したコミットの時は `SPACEHOTEL_FAST` を付けない

## v9(2026-12-13)で速くした所
### やること(86fc7ab)
1. このリポジトリを 86fc7ab 以降に取り込む
2. このリポジトリの `Assets/SpaceHotel/` を、Unity のプロジェクトの `Assets/SpaceHotel/` に上書きでコピーする(**フォルダごと消さない**。消すと全部の画像とシェーダーを読み直して遅くなるため)。そのあと Unity 側の `Data/Tex/` の t3・t4・t5・t6・t10・t11・t12・t13・t14・t17・t18・t19・t20・t22・t38.png の15枚だけ消す
3. `SPACEHOTEL_FAST=1` を付ける(床の映り込みを前回の物で使い回す。前回の物が無ければ自動で焼く)。`SPACEHOTEL_VIEWS` は付けない(全8視点)
4. メニュー「宇宙ホテル → シーンを作る」→「宇宙ホテル → スクショとチェック」
5. 結果を `docs/debug/2026-12-13-v9/` に置く(置く物は上の「結果の置き場」と同じ)
### 変えた所
- 同じ中身の模様の画像15枚を1枚にまとめた(85枚→70枚、画素は約1.8億→約0.8億)。`Assets/SpaceHotel/Data/Tex/` の消えた画像は、Unity 側でも消してよい
- 画像を最初の読み込みから正しい設定で読むようにした(`SpaceHotelTexImport.cs`)。前は2回読み直していた
- **どこで時間を使ったか**が `check_report.txt` の最後(「かかった時間」)と `build_time.txt` に出ます。check_report.txt をそのまま置けば、Claude が読みます
- コピーの前後で、Unity が読み込みに使った時間(だいたいでよい)も notes.md に1行書いてください

## v10(2026-12-13)でやること
### やること(main の最新)
1. このリポジトリの main の最新を取り込む
2. 変わった3つだけを、Unity のプロジェクトの同じ場所に上書きでコピーする(**フォルダごと消さない**。画像・ほかのシェーダーは v9 のまま)
   - `Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs`
   - `Assets/SpaceHotel/Editor/SpaceHotelChecker.cs`
   - `Assets/SpaceHotel/Shaders/Points.shader`
3. Project Settings → Player → Other Settings → Color Space を **Linear** にする。読み直しが終わるまで待ち、かかった時間を notes.md に1行書く
4. `SPACEHOTEL_FAST=1` を付ける。`SPACEHOTEL_VIEWS` は付けない(全8視点)
5. メニュー「宇宙ホテル → シーンを作る」→「宇宙ホテル → スクショとチェック」
6. 結果を `docs/debug/2026-12-13-v10/` に置く(check_report.txt・build_time.txt・console.txt・notes.md・スクショ8枚)
### 変えた所
- スクショは見本と同じ 1600×900・MSAA なし。1枚ずつの時間が check_report.txt に出る
- Points.shader の28行目のエラー(invalid subscript 'xy')を直した
- 色空間が Gamma なら、シーンを作るは Linear に変えて止まる(3 を先にやれば止まらない)
- 床の映り込みは Linear で1回だけ焼き直す(FAST=1 でも。古い MirrorProbe.exr は自動で消える)
- 通り道の確認は「当たり判定あり=通れない」と「見た目だけ(通り抜ける)」を分けて書く
- 重なりの確認は「見ていない」と理由を書く(v8 から家具を材質ごとに1つにまとめたので、家具1つずつの物が無い)
- 動く物(4番)は次の回。今回は入っていない
### 見積もり
- 増える大きさ: 約0.05MB(コード3つ)。床の映り込みの画像は名前が変わって入れ替わる(大きさはほぼ同じ)
- Unity の時間: 色空間の切り替え 1〜3分・シーンを作る 約2分(映り込みを1回焼き直す)・スクショ 2〜6分。合わせて約5〜10分(v9 は14分15秒)

## v11(2026-12-13)短い試し:暗さの原因を1つずつ外して測る
### やること(main の最新)
1. main の最新を取り込む
2. `Assets/SpaceHotel/Editor/SpaceHotelDiag.cs`(新しい1つ)だけを、Unity のプロジェクトの同じ場所にコピーする。ほかは v10 のまま(何も消さない)
3. Unity に v10 のシーンが開いたままなら、作り直さない。閉じていたら `SPACEHOTEL_FAST=1` で「宇宙ホテル → シーンを作る」(v10 で測った値から約34秒。床の映り込みは前回の物を使う)
4. メニュー「宇宙ホテル → 短い試し」
5. デスクトップ/宇宙ホテルSS/Unity_1F_diag/ の中身(diag_report.txt と jpg 5枚)を `docs/debug/2026-12-13-v11/` に置き、1回のコミットで push。notes.md には段ごとの始めと終わりの時刻(2〜5)と、エラーがあれば Console の文
### 何をするか
- 05 を 800×450 で5枚: そのまま/後処理なし/にじみなし/光なし/映り込みなし。明るさの数字は Unity が diag_report.txt に書くので、画像の変換は要らない
- 05・06・18 のカメラの前にある物の一覧、画像と形の大きさ(軽量化を測った値で決めるため)も同じファイルに書く
- シーンは変えない(外した物は撮ったあと元に戻す)
### 見積もり
- 増える大きさ: コード約0.01MB。結果は約0.3MB(jpg 5枚とテキスト)
- 時間: 取り込み・コピー 1〜2分(見当)/スクリプトの読み込み 0.5〜1.5分(見当)/シーンを作る 0分(開いたまま)か約0.6分/短い試し 約3.5分(05 は v10 で1枚59.5秒、小さくして約43秒×5枚)/結果を置く 1〜2分(見当)。合わせて約6〜9分

## v12(2026-12-13)光の弱まり方を見本の式に
### やること(main の最新)
1. main の最新を取り込む
2. 変わった6つだけを、Unity のプロジェクトの同じ場所に上書きでコピーする(何も消さない)
   - `Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs`・`SpaceHotelDiag.cs`
   - `Assets/SpaceHotel/Shaders/SpaceHotelStd.cginc`・`Std.shader`・`StdT.shader`・`StdA.shader`
3. 環境変数 `SPACEHOTEL_FAST=1`・`SPACEHOTEL_FALLOFF=1`・`SPACEHOTEL_CELL=8` を付ける
4. メニュー「宇宙ホテル → 作って短い試し」(作るのと試しを同じ Unity で続けてやる。v11 は作り直さずに開いたシーンで後処理が効いていなかったため)
5. デスクトップ/宇宙ホテルSS/Unity_1F_diag/ の中身と build_time.txt を `docs/debug/2026-12-13-v12/` に置き、1回で push。notes.md に段ごとの始めと終わりの時刻
6. **diag_report.txt の「05_1F売店」から下の行を、そのままチャットにも貼る**(push を待たずに比べられるように)
### 何が変わるか
- `SPACEHOTEL_FALLOFF=1`: 点光源の弱まり方を見本と同じ「距離の decay 乗」にする(シェーダーで Unity の弱まり方を外して掛け直す)
- `SPACEHOTEL_CELL=8`: 光を受ける物を 8m の升目ごとに分ける。光の計算は同じで、光ごとの描き直しが減る(撮る時間を減らすため)
- 短い試しは 05 を5枚: そのまま/後処理なし/にじみなし/光なし/旧の弱まり方。後処理が効いていなければ撮らずに止まる
### 見積もり
- 増える大きさ: コード約0.02MB。結果は約0.3MB
- 時間: 取り込み・コピー 1〜2分(見当)/シェーダー3つの読み直し 0.5〜2分(見当)/シーンを作る 約0.6分(v10 で床を焼く以外が34秒、升目に分ける分は見当で +0〜0.3分)/短い試し 約1.7分(v11 で1枚約20秒×5枚)/結果を置く 1分(見当)。合わせて約4〜7分

## v13(2026-12-13)画面のふちの暗さを見本の式に・見本と同じ位置で比べる
### やること(main の最新)
1. main の最新を取り込む
2. 変わった1つだけを上書きでコピー(何も消さない): `Assets/SpaceHotel/Editor/SpaceHotelDiag.cs`
3. 環境変数 `SPACEHOTEL_FAST=1`・`SPACEHOTEL_FALLOFF=1`・`SPACEHOTEL_CELL=8`(v12 と同じ)
4. メニュー「宇宙ホテル → 作って短い試し」
5. デスクトップ/宇宙ホテルSS/Unity_1F_diag/ の中身と build_time.txt を `docs/debug/2026-12-13-v13/` に置き、1回で push。notes.md に段ごとの始めと終わりの時刻
6. **diag_report.txt の「撮る物:」から下の行を、そのままチャットにも貼る**
### 何が分かるか
- v12 の画を計算で解いた結果: 色の表(ACES・露出 .66/0.6・仕上げ)は見本の式どおり(画面の真ん中で差 2/255)。暗さの主因は Unity の周辺減光(Vignette .35)で、ふちでは見本の約1/10まで暗くしていた(見本は .68 まで)
- 見本の 05 の画は旧い位置(8.6,1.7,-12.4)で撮られていた。その位置(05旧)と、位置の変わらない 04 受付で撮る
- 05旧: そのまま/後処理なし/周辺減光なし/見本の周辺減光(V・W は PPv2 のマスクの読み方の2通り)/発光×2。04: そのまま/後処理なし/見本の周辺減光
### 見積もり
- 増える大きさ: コード約0.01MB。結果は jpg 9枚で約0.5MB
- 時間: 取り込み・コピー 約0.5分(v12 実測14秒)/Unity の起動・コンパイル・シーンを作る 約1.3分(v12 実測 182秒−短い試し102秒。今回はシェーダーの読み直しなし)/短い試し 9枚で3〜4分(v12 実測1枚20〜27秒)/結果を置く 約1分(見当)。合わせて約6〜7分

## v14(2026-12-13)見本の太陽・見本どおりの周辺減光・Unity を開いたまま試す
### やること(main の最新。上から順に、全部ここに書いてある)
1. main の最新を取り込む
2. 上書きでコピー(何も消さない):
   - `Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs`・`SpaceHotelDiag.cs`・`SpaceHotelTrigger.cs`(新しい)
   - `Assets/SpaceHotel/Data/source_version.txt`(新しい)
3. 見本の撮り直しを**裏で**始める(Unity と同時に進める。待たない):
   ```
   python3 tools/export/make_site.py docs/handoff/SpaceHotel_handoff.zip
   node tools/export/shoot_ref.js docs/debug/2026-12-13-v14/ref 800 450 &
   ```
   (最初に `ref/version.txt` を書くので、Unity の確かめはすぐ通る。全部の場所を 800×450 の jpg で撮る)
4. 環境変数: `SPACEHOTEL_FAST=1`・`SPACEHOTEL_FALLOFF=1`・`SPACEHOTEL_CELL=8`・`SPACEHOTEL_REF_DIR=<取り込んだ所>/docs/debug/2026-12-13-v14/ref`
5. メニュー「宇宙ホテル → 作って短い試し」(Builder が変わったので今回は作る。作ったシーンは保存される)
6. **先に数字だけ push**: Unity_1F_diag/diag_report.txt と build_time.txt を `docs/debug/2026-12-13-v14/` に置いて push。diag_report.txt の「撮る前の確かめ:」から下をチャットにも貼る
7. 画像(Unity の jpg と ref/ の jpg)はあとから2回目の push。notes.md に段ごとの始めと終わりの時刻と、shoot_ref.js の「合計」の秒
8. **Unity は閉じずに開いたままにする**(次から、起動・コンパイル 約47秒を省く)
### 次の回から(v15〜)の始め方
- Unity が開いたままなら、`デスクトップ/宇宙ホテルSS/run_diag.txt` を置くだけで1秒以内に始まる。中身は1行に1つ `名前=値`(例 `SPACEHOTEL_DIAG=AS`、作り直す時は `BUILD=1`)。取り込んだ C# は自動で読み直す
- 終わると `run_diag_done.txt` ができる。それを待って diag_report.txt を push
### 何が分かるか
- 撮る前の確かめ(数秒): 見本の画の版・光の数(点25・スポット1・太陽1)・模様70枚・材質1285種がそろっているか。違えば撮らずに止まる
- v13 の結果: 見本の周辺減光は V の読み方が合った(平均の色が計算どおり)。それでも 05旧 の明るさの中央値は 9(見本 19)、暖色 1.0%(見本 3.2%)。発光×2 は光る所だけ増えて暖色は減った
- 05旧: そのまま(太陽あり・V の周辺減光)/太陽なし/明るさ×1.5/明るさ×2。04: そのまま。5枚。足りない明るさが何倍かを1回で決める
- 光を受けない不透明の物も 8m の升目に分けた(頂点の28%が、どこを向いても全部描かれていた)。1枚の時間が減るかを見る
### 見積もり
- 増える大きさ: コード約0.02MB。結果は Unity の jpg 3枚 約0.2MB・見本の jpg 約20枚 約1.5MB(見当)
- 時間(今回): 取り込み・コピー 約0.5分(v12 実測14秒)/Unity の起動・コンパイル 約0.8分(v12 実測からの計算 約47秒)/シーンを作る 約0.6分(v12 実測33秒)/撮る 5枚で1.2〜2.0分(v13 実測 1枚14〜24秒。升目で減る分は見当で0〜3割)/数字の push 約0.5分(見当)。合わせて約3.5〜4.4分。今回はコンパイルと作る段があるので1分には収まらない
- 見本の撮り直し: 1〜3分(見当。Unity と同時なので待ち時間は増えない見込み。ただし同じ機械の CPU を取り合うので、両方が1〜3割遅くなるかもしれない、見当)
- 次の回から: run_diag.txt から撮り終わりまで 2枚で約30〜50秒(v13 実測の1枚14〜24秒から)+ 数字の push 約10秒(見当)。1分以内に収まるかは、1枚の時間しだい

## v15(2026-12-13)Unity を開いたままにして、合図ファイルで回す・段ごとの秒を毎回出す
Unity は開いたままにします。開いたままにする仕組みと、合図ファイルを見張る仕組みはリポジトリにあります(Muse は置いて回すだけ)。
### 09:05 から: Unity を開いたままにする形はやめました(Unity が11個にふくらんだため)。keep_unity.sh は使いません
1. keep_unity.sh を止め、同じプロジェクトの Unity を全部閉じる
2. main の最新を取り込み、`Assets/SpaceHotel/Editor/` の .cs を全部プロジェクトに上書きコピー(何も消さない)
### 毎回やること(これだけ)
```
UNITY_BIN=<Unity> UNITY_PROJECT=<プロジェクト> sh tools/muse/run.sh v15 A
```
- Unity を1回だけ起こし、04 の1か所を撮って閉じます(保存したシーンを開くので、作る段は省く)。数字を先に push、画像はあと
- 同じプロジェクトの Unity が残っていると、起こさずに止まります
- 最後に出る「時間」から「全体」までの行を、そのまま貼ってください
- 見本の撮り直しはしない。cluster へのアップロードもしない
### 何が分かるか
- 段ごとの秒(取り込み・コピー・Unity の起動とコンパイル・シーンを開く・確かめ・1枚ごとの「描く」と「読み出し」・何も描かない画・push)と、描く物の名前・CPU の数
- 1枚の秒のうち、何も描かない画(後処理と読み出しだけ)の分と、形と光を描く分の割合
### 見積もり
- 目標: 取り込み〜数字の push で合計60秒
- 今の見込み(見当): 最初の1回は Unity を開く 約47秒(v12 実測)とシーンを作る 約33秒(v12 実測)が足される。2回目から: 取り込み・コピー 3〜8秒 / Unity の起動 0秒 / コンパイル 0秒(C# が変わらない回)〜20〜40秒(変わった回) / シーンを開く 0秒(開いたまま) / 確かめ 1〜3秒 / 2枚 28〜48秒(v13 実測 1枚14〜24秒) / push 5〜10秒。合わせて、C# が変わらない回で約40〜70秒(見当)。60秒に入るかは1枚の秒しだいです。どの段を削るかは、この回の秒で決めます
- 増える大きさ: コード約0.01MB、結果 jpg 2枚 約0.15MB
