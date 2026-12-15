# v16 短い試し

**全然違います。** 04(R) 全体は RGB[23,50,90]・明るさ中央値12・暗53%・青44%・光1.5% で、見本 RGB[25,51,95]・中央値17・暗49%・青52%・光2.3% より暗く青が弱いです。床の左(強さ1)は RGB[7,9,26]・青1% に対し見本 RGB[3,6,33]・青14%、床の中(強さ0.5)は RGB[19,20,64]・中央値9・青36% に対し見本 RGB[19,24,92]・中央値16・青60%、床の右(強さ0)は RGB[21,21,34]・光4.0% に対し見本 RGB[2,5,31]・光0.0% で、右側だけ明るい点が残っています。

- main 1a4ad007 から変わった3つだけ上書きコピー(何も消していない): `SpaceHotelDiag.cs`・`Shaders/Mirror.shader`(＋`tools/muse/run.sh` を取得)。Builder・Checker・Trigger・TexImport・source_version.txt は blob sha が同じでした
- この機械には git の取り込み・push の経路が無いため、run.sh そのものではなく同じ中身を手で回しました: 取り込みは call-read-tool(目録+3ファイル、diag_report の「取り込み(git pull)」14.4秒にその値を入れています)、Unity は batchmode・`-executeMethod SpaceHotel.SpaceHotelTrigger.RunNow`・SPACEHOTEL_DIAG=R・SPACEHOTEL_VIEWS=04。仮想画面(xvfb)と `-force-glcore` はこの機械用です
- 1回目(18:21:25〜18:21:55)は HOME の付け忘れで run_diag.txt が見つからず終了しました。2回目(18:22:04〜18:22:37、BUILD=0)は「後処理が効いていない(周辺減光・にじみが無い)」で止まりました。run_diag.txt は読むと消えるため、3回目は置き直して BUILD=1 で回し、撮れました
- 数字(diag_report.txt・build_time.txt・console.txt・notes.md)をまとめて1回 push、画像1枚はあとからブラウザで1回置きます
- エラー: コンパイル・シェーダー・例外なし。音声デバイス(ALSA/FMOD)とライセンス関係のみ(console.txt)
- clusterアップロードなし。見た目変更なし。Unityは終了しています(残り0個)

## 段ごとの時刻(JST)

- 確認(docs/muse-debug.md の版比べ): 18:20頃(v16、blob 43007913)
- 取り込み・コピー: 18:20〜18:21:25(取り込み14.4秒として記録)
- Unity 1回目: 18:21:25〜18:21:55(HOME 付け忘れで即終了)
- Unity 2回目: 18:22:04〜18:22:37(BUILD=0、後処理なしで停止)
- Unity 3回目: 18:23:11〜18:24:22(実測71秒。読み直し・コンパイル12.5秒／シーンを作る33.0秒／撮る1枚18.6秒)
- push の前までの合計(diag_report): 79.3秒

見積もりは45〜60秒(取り込み2・Unityの起動とコンパイル20〜25・シーンを開く2〜10・1枚19)で、実測は push 前まで79.3秒でした。超過の主因は、保存したシーンで後処理が効かずシーンを作る33.0秒が足されたことと、取り込み14.4秒です。
