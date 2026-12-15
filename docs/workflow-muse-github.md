# Claude と Muse を GitHub でつないで回す手順

Unity を持たない Claude(コードを書く)と、Unity を動かせる Muse(確かめる)が、GitHub のリポジトリを通して1回ずつ受け渡す方法。
ゼロから同じ形を作れるように書く。リポジトリだけでは確かめられない所は「Muse が確認」と書いた。

知見(何で失敗し、何が効いたか)は `docs/knowhow.md`。1回ごとの具体的な手順は `docs/muse-debug.md`。

---

## 1. 役割

| だれ | やること | やらないこと |
|---|---|---|
| ユーザー | 何を作るか・どこまで妥協するかを決める。本番アップロードの許可を出す | ― |
| Claude(タスク) | コードとシェーダーを書く。`docs/muse-debug.md` にその回の手順と見積もりを書く。push する。結果を数字で比べ、次の回を決める | Unity を動かす(Unity が無い。クラウドではライセンスのサインインが通らない) |
| Muse(自分の仮想の機械で Unity を動かす AI) | pull する。言われたファイルだけを Unity にコピーして動かす。結果を `docs/debug/日付-vN/` に push する。チャットに数字の要点を貼る | 見た目・配置・色の変更、部品を足す・消す(Claude に戻す)。cluster へのアップロード |

- Muse が自分で直してよいのは、コンパイルエラー(打ち間違い・using の不足・Unity 6 で名前が変わった関数)だけ。直したら `notes.md` に「何を・なぜ」を1行ずつ書く。
- Muse の push を誰がするか(Muse 本人か、Muse を動かしている側か)は、これまでの notes.md では「親側」と書かれている。Muse が確認。

---

## 2. 置き場

| 置き場 | 中身 | 書く人 |
|---|---|---|
| `Assets/SpaceHotel/Editor/` | Builder・Checker・Diag などの C# | Claude |
| `Assets/SpaceHotel/Shaders/` | シェーダー(`G*.shader` は生成物。手で直さない) | Claude(生成は `tools/export/gen_shaders.py`) |
| `Assets/SpaceHotel/Data/` | 見本から書き出した形・材質・模様・光 | Claude(書き出しは `tools/export/`) |
| `tools/compile-check/` | Unity を開かずに C# の型を調べる道具 | Claude |
| `docs/muse-debug.md` | その回に Muse がやること・見積もり | Claude |
| `docs/debug/日付-vN/` | 結果(`check_report.txt`・`build_time.txt`・`console.txt`・`notes.md`・スクショ) | Muse |

---

## 3. ゼロから始める

### 3-1. リポジトリ
1. GitHub にリポジトリを作る(非公開でよい)
2. README.md に「守ること」を書く(下の 5 章)
3. CLAUDE.md に Claude 向けの決まりを書く(短く。経緯は別ファイルへ)

### 3-2. Claude の側
1. claude.ai から GitHub をつなぐ(Claude の GitHub アプリをリポジトリに入れる)。トークンは Claude に渡さない
2. 型の確かめに mono-mcs を入れる(`apt install mono-mcs`。入れる前にユーザーの許可をとる)
3. 見本の書き出しには Node と Playwright の Chromium が要る。Claude のタスク環境に無ければ、Muse の機械で動かす

### 3-3. Muse の側(Muse が確認)
1. Unity 6000.2.6f2・Cluster Creator Kit 3.4.0・Post Processing v2 でプロジェクトを作る(HORTUS DOME-07 と同じ構成。置き場は `書類/SpaceHotel`)
2. Project Settings → Player → Other Settings → Color Space を Linear にする
3. CCK のワールドのひな形のシーン(SpawnPoint があるもの)を開く
4. リポジトリを clone する。GitHub に push するための認証は、Muse の機械の git の設定(資格情報の保存場所)に入れる。リポジトリ・チャット・notes.md には書かない
5. 最初の1回だけ、リポジトリの `Assets/SpaceHotel/` を丸ごとプロジェクトの `Assets/SpaceHotel/` にコピーする

---

## 4. 1回の回し方

### Claude
1. **見積もる**: その回で増える大きさ(MB)と、Unity でかかる時間を段ごとに出す(読み込み・シーンを作る・焼く・撮る)。前回の `build_time.txt` と `check_report.txt` の測った値から出し、測っていない段は「見当」と書く。確認に要らない物(zip など)は入れない
2. **一番速い形にする**: 上書きコピー(フォルダごと消さない)・`SPACEHOTEL_FAST=1`・要る視点だけ(`SPACEHOTEL_VIEWS`)。遅い形にする時は理由を書く
3. **型を確かめる**: `sh tools/compile-check/check.sh`。新しく使う Unity の関数は `tools/compile-check/UnityStubs2.cs` に形だけ写す。mcs はローカル関数(関数の中の関数)が使えないので書かない
4. **手順を書く**: `docs/muse-debug.md` に「vN でやること」を足す。中身は下の4つ
   - 取り込むコミット
   - コピーするファイルの一覧(変わった物だけ)
   - 付ける環境変数と、押すメニュー
   - 結果の置き場(`docs/debug/日付-vN/`)と、チャットに貼る行
5. **push** する(このリポジトリでは main。作業途中で main に入れない物は作業用ブランチへ)

### Muse
1. main の最新を pull する
2. `docs/muse-debug.md` の「vN」に書かれたファイルだけを、Unity のプロジェクトの同じ場所に上書きでコピーする(何も消さない。消すと全部の画像とシェーダーを読み直す。v9 で 66.2秒)
3. 書かれた環境変数を付けて Unity を動かし、書かれたメニューを押す
4. 結果を `docs/debug/日付-vN/` に置き、1回のコミットで push する
   - `check_report.txt`・`build_time.txt`(または `diag_report.txt`)をそのまま
   - スクショ(1枚 1MB を超えるなら jpg にしてよい)
   - `console.txt`: Unity のコンソールの赤(エラー)と黄(警告)を全部書き写す
   - `notes.md`: 段ごとの始めと終わりの時刻、見本と違う所、直した所
5. チャットに、数字の行(例: `diag_report.txt` の視点ごとの行)をそのまま貼る。push を待たずに比べられるように

### 1分以内で回す形(2026-12-13 の v18 で、取り込み〜数字 52.1秒・実測)
- **Muse は見張るだけ**: `docs/muse-debug.md` の「版」と `docs/debug/last_version.txt` を比べ、違う時だけ1回回す。回したら last_version.txt に版を書いて、結果と一緒に push する(v16 で、見張りが版の変化にしか反応せず回らなかった事がある)
- **Muse の機械に git が無い時**: ファイルを取り出す道具で、変わったファイルだけを上書きコピーする。`tools/muse/run.sh` は使わず、`デスクトップ/宇宙ホテルSS/run_diag.txt` に muse-debug.md に書いた中身を置き、Unity を1回だけ `-batchmode -quit -executeMethod SpaceHotel.SpaceHotelTrigger.RunNow` で起こす
- **Unity は1回ごとに閉じる(既定)**: Muse は回すたびに Unity を閉じる。開いたままにする形(keep_unity.sh)も試したが、Unity が11個まで増えたのでやめた。今は「1回に Unity 1つ+保存したシーンを開く」で速くしている。keep_unity.sh は `KEEP_UNITY_FORCE=1` が無いと動かない。Unity が2つ以上になったら、すぐ全部閉じて知らせる
- **シーンは作り直さない(BUILD=0)**: 保存したシーンを開くだけ(v18 で 5.5秒、作り直すと約33秒)。後処理の設定が空なら、Unity の中で自動で作り直す
- **渡す前に selftest**: `sh tools/selftest/selftest.sh` の結果の行(合格 N・失敗 0)を muse-debug.md に書く。GitHub でも push のたびに動く
- **時間の内訳(v18・実測)**: 取り込み 2.1秒/Unity の起動とコンパイル 24.7秒/シーンを開く 5.5秒/1枚撮る 17.9秒。残りで大きいのは起動とコンパイルと1枚
- **Muse の push は1回ごとに許可が要る**: Muse は GitHub の連携から push するので、push のたびに人に許可の画面が出る(シェルの工夫では消せない)。結果は必ず push で docs/debug/ に届ける(Claude が読む道はこれだけ)。許可を減らしたい時は、何通りかを1回の Unity でまとめて撮る(SPACEHOTEL_DIAG に頭の文字を並べる。最後に「見本に近い順」の表が出る。例: docs/muse-batch-v21.md)。「人がいなくても回る」と言う前に、結果が Claude に届く道に人の許可が要らないかを確かめる
- **C# を変えない版にする(v24 から)**: 起動とコンパイルは C# が変わった回だけ約28秒、変わらない回は約13秒(v16 の3回目・v22 の実測から見当)。試しの中身は `SPACEHOTEL_SET`(run_diag.txt の1行。例 `sun=0;mat=Mirror:_Dbg=2;planar=1`)に書き、`SPACEHOTEL_DIAG=U` で撮る。コピーは .shader だけか、何もなし。C# を変える時は、その回で何を足すかを先に全部まとめる
- 1回の結果ごとに、版・変えた事・秒・見本との色の数・次の手を、短くチャットに書く

### Claude(結果が来たら)
1. 数字で見本と比べる(平均の色・明るさの 10/50/90%・暗い画素・暖色・青の割合。`docs/knowhow.md` 2-4)
2. 外した物が効いていたかを先に確かめる。効いていなければ、その回の読みは使わない
3. 「違う」が2回続いたら、直し方ではなくやり方そのものを見直す
4. 次の回を決め、1 に戻る

---

## 5. 守ること(README と同じ)

- cluster への本番アップロードは、ユーザーの確認をとってから。PC だけのテスト用も先に相談する
- アップロード先は新しいワールド。既存のワールドを上書きしない
- **トークンや秘密の値はどこにも書かない**
  - cluster のアクセストークン: Unity の画面に直接入力する
  - GitHub の認証: Claude は claude.ai の GitHub 連携、Muse は自分の機械の git の設定に置く
  - チャット・リポジトリ・notes.md・console.txt には書かない(console.txt に出たら、その行は伏せて書き写す)
- 画質を下げるなど見た目の妥協は、先に相談する
- 確かめた範囲だけを「確認済み」と言う。Claude の所で通ったのは型だけで、動きは Muse の結果を見るまで未確認

---

## 6. ほかのワールドで使う時に変える所

- プロジェクトの置き場とメニュー名(`宇宙ホテル → …`)
- 環境変数の頭(`SPACEHOTEL_`)
- 視点の一覧と、見本側のスクショ(同じ視点・同じ解像度で撮っておく)
- それ以外(役割・1回の回し方・守ること)はそのまま使える
