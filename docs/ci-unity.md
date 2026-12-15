# GitHub の Unity で短い試しを回す(GameCI、2026-12-13〜)

Muse の機械と、回すたびの許可なしで、Muse と同じ短い試し(`SpaceHotelTrigger.RunNow`)を GitHub Actions で回す。
2026-12-13 から試しはこれだけで回す(ユーザー「もうミューズつかいたくない」)。版のメモは `tools/ci/diag.env` の頭(版・調べた所・値の出どころ)。

## 仕組み
- 手順: `.github/workflows/unity-diag.yml`。自己テスト(mcs・selftest)が通ってから Unity の段
- Unity: GameCI の Docker `unityci/editor:ubuntu-6000.2.6f2-base-4`(約5.2GB)。`unity-editor` は中で xvfb を使う
- 描く物: Mesa の llvmpipe(GPU なし)。Muse の機械も llvmpipe(Mesa 25.2.8・Ubuntu 24.04)なので、同じ Ubuntu の Mesa を入れて合わせる
- プロジェクト: `tools/ci/project`(Packages と ProjectVersion)+ リポジトリの `Assets/SpaceHotel` + `tools/ci/SpaceHotelCi.cs`。Library は Actions の cache で次の回に残す
- 撮る物: `tools/ci/diag.env`(既定は Muse の run.sh と同じ 04 の1か所)。手で回す時は Actions の画面の入力でその回だけ変えられる
- ライセンス: Secrets の `UNITY_EMAIL`・`UNITY_PASSWORD` で Unity の licensing client から Personal を取り、終わったら返す。取れない時だけ `UNITY_LICENSE`(.ulf の中身)
- 結果: `docs/debug/ci/日付-コミット-r回/` に push(diag_report・画像・times・ci_project・unity_tail)。成果物(unity.log 入り)は7日で消える
- 守り: ユーザー名・パスワードはログから消してから置く。消し残しはファイルごと捨てる(selftest の 7g で確かめる)。同時に2回は回さない(席を2つ使わない)

## Muse との違い(色を比べる前に見る)
- CPU: GitHub の非公開リポジトリは 2 個(Muse は 4 個)。描く時間は長くなる見込み(見当)
- プロジェクトの設定: CI は新しいプロジェクトの既定(画質の段・MSAA・影)。`ci_project.txt` に出るので、Muse の設定と比べる
- CCK は入れていない(Builder・Diag は使っていない)。SpawnPoint が無いという警告は出る
- 床の映り込み(FAST=1 の焼いた物)は CI では毎回焼く(Library の cache に入れていない)

## 料金(2026-12-13 に調べた)
- GameCI: 無料(MIT)。Unity Personal: 無料(売上の上限あり)
- GitHub Free の非公開リポジトリ: Actions は月 2,000 分・保存 500MB まで無料。超えると止まるか課金(予算の設定しだい)
- 1回の見当: 初回 10〜18 分、2回目から 7〜10 分(実測で直す)

## Claude が結果を読む
`gh api repos/toriyaki333/cluster-space-hotel/contents/docs/debug/ci?ref=<ブランチ>` で一覧、各ファイルは `contents/<パス>`。

## 階ごとの比べ(unity-floors、2026-12-13 7階までのスレッド)
- 手順: `.github/workflows/unity-floors.yml`(ブランチ `claude/project-thread-234rox` への push と、Actions の画面の Run workflow。撮る階を入力で絞れる)
- 中身は unity-diag と同じ段で、Unity の入口だけ `SpaceHotel.SpaceHotelFloors.RunCi`(`unity_diag.sh` の `CI_METHOD`・`CI_RESULT`・`CI_REPORT`。既定は今までの短い試しのまま)
- 撮る物: 見本の VIEWS 25 か所と、見本に場所が無い 5F・6F の 4 か所(見本の画は `tools/export/shoot_extra.js` と `.github/workflows/shoot-extra.yml` が `docs/ref/extra/` に撮る)
- 結果: `docs/debug/floors/日付-コミット-r回/`(`floors_report.txt` と、左に見本・右に Unity の jpg)。数字の読み方は `Assets/SpaceHotel/Editor/SpaceHotelFloors.cs` の頭
- unity-diag と同じ concurrency の組なので、色のスレッドの回と同時には回らない(順番に待つ)
