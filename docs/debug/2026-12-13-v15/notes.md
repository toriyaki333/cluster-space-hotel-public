# v15 短い試し

**全然違います。** 05旧そのままは見本 RGB[26,35,70]・明るさ中央値19・暗45%・暖3.2%・光1.1% に対し RGB[21,31,77]・中央値10・暗57%・暖1.1%・光0.9% で、暗く暖色が弱いままです。04そのままは中央値12（見本14）・暗53%（見本51%）と近いですが、青45%（見本43%）・光1.5%（見本2.4%）でまだ違います。

- main 12142057 から変わった3つだけ上書きコピー（何も消していない）: `SpaceHotelBuilder.cs`・`SpaceHotelDiag.cs`・`SpaceHotelTrigger.cs`（＋`Data/source_version.txt`・`tools/muse/run.sh` を取得）
- この機械には git の取り込み・push の経路が無いため、run.sh そのものではなく同じ中身を手で回しました: 取り込みは call-read-tool でまとめて1回（9.3秒。diag_report の「取り込み(git pull)」にその値を入れています）、Unity は batchmode・`-executeMethod SpaceHotel.SpaceHotelTrigger.RunNow`・BUILD=1（Builder が変わったため run.sh の決まりどおり）・SPACEHOTEL_DIAG=A。仮想画面（xvfb）と `-force-glcore` はこの機械用です
- 数字（diag_report.txt・build_time.txt・console.txt・notes.md）を先にまとめて1回 push、画像2枚はあとからブラウザで1回置きます
- エラー: コンパイル・シェーダー・例外なし。音声デバイス（ALSA/FMOD）関係のみ（console.txt）
- clusterアップロードなし。見た目変更なし。Unityは終了しています（開いたままにはしていません）

## 段ごとの時刻（JST）

- 確認（docs/muse-debug.md の版比べ）: 17:39頃
- 取り込み・コピー: 約9.3秒（見積もり 取り込み3〜8秒を少し超過）
- Unity 1回目: 17:40:15〜17:40:16（仮想画面なしで即終了。run_diag.txt は残ったのでそのまま再実行）
- Unity 2回目: 17:40:22〜17:42:05（実測102.6秒。起動・コンパイル23.8秒／シーンを作る34.8秒／撮る2枚37.4秒）
- push の前までの合計: 106.6秒（目標47.5秒・全体目標60秒を超過。主因は撮る1枚22.4秒・15.0秒で目標2.5秒の約6〜9倍、次いでシーンを作る34.8秒）

見積もりは取り込み〜数字のpushで約1.5〜2分（muse-debug.md の見込み）で、実測は push 前まで106.6秒でした。
