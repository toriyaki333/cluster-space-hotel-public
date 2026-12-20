# 次のワールドで最初に読む手順(2026-12-15 [道具] 指示 20261215122500078・00083)

決まり: **手で回す前に道具から始める。** くり返す作業を手で回していたら止めて、先に `world-pipeline.yml` に入れる(CLAUDE.md「最初に」)。
Claude が入るのは「直して run.env を push」と「summary.md を読む」の2回だけにする。工程ごとの目標は `docs/world-pipeline.md`。

## 0. 始める前(人がやる所)
1. 新しいリポジトリを作る(このリポジトリを写す。Claude は新しいリポジトリを作らない)
2. GitHub の Settings → Secrets and variables → Actions に `UNITY_EMAIL`・`UNITY_PASSWORD`(Unity Personal)と、上げる時だけ `CLUSTER_ACCESS_TOKEN` を入れる(チャットに貼らない)
3. Claude Duet のプロジェクトにそのリポジトリを登録する

## 1. 雛形を写す(Claude 1回)
- 写す物: `.github/workflows/`・`tools/`(ci・cluster・export・selftest・world・hooks・compile-check)・`CLAUDE.md`・`docs/new-world.md`・`docs/world-pipeline.md`
- 写さない物: `Assets/SpaceHotel/Data`(書き出しが作る)・`docs/debug`・`docs/ref`(撮影が作る)・宇宙ホテルの記録(worklog・credit-log は空から)
- `tools/world/world.env` を書き換える(WORLD_TITLE・PREVIEW_ZIP・ASSETS_DIR・REQUIRE_LINES)
- 名前の置き換え: workflow・tools・C# に宇宙ホテルの名前(SpaceHotel・SPACEHOTEL・Assets/SpaceHotel)が残っている(2026-12-15 に数えて tools と workflow で 56 ファイル、Assets の C# で 6 ファイル)。置き換えは1回の一括置換でやり、selftest とコンパイルの確かめを通す
- `git config core.hooksPath tools/hooks`

## 2. 動く見本(three.js)を作る・直す
- 見本は `templates/preview/` の雛形を写して始める(部品 parts.js・部屋 rooms.json・置き場 place.json・視点 views.json。2026-12-20 指示 20261220120600121)。
- 見本は部品・部屋の型・置き場の表を別ファイルに分けて作る。直しは1ファイルの差分だけ(全体を書き直さない。宇宙ホテルは版ごとに約 480KB を書き直していた)
- 決まった視点(VIEWS)を見本の中の表に置く
- 直したら見本の zip を置き、`tools/world/run.env` を `STEPS=ref` にして push → 要約の「見本の画: 変わった N 枚」で、変わった所だけ見る

## 3. 本番(Unity・cluster)の1回り
1. `tools/world/run.env` を `STEPS=export,check,floors`(初回は bgm も、4つ向けは PLATFORMS=windows,mac,ios,android)にして push。回の行に指示の番号と何を見るかを書く
2. 待つ間は何もしない(GitHub の機械の時間はクレジットを使わない)。push の前と後に、リポジトリの外の credit-log(/mnt/project-files/space-hotel/credit-log.md)へ1行
3. `docs/debug/pipeline/` の一番新しい `summary.md` だけを読む。「Claude が見る所: なし」なら次へ。ng の時だけ、書いてあるフォルダを開く
4. 直す時は、直しと run.env の回の行を同じ commit にして push(1回で回る)

## 4. 上げる・現地調査
- ユーザーの「上げて」の後に `tools/cluster/upload.env` を `UPLOAD=1` と指示の行にして push(公開前=自分だけ入れる。公開はユーザーが cluster で押す)
- 現地調査の直しは 3 の1回りに戻る。上げ直しは同じワールド(VENUE・GROUP)に

## 5. 道具で足りない所が出たら
- 同じ手を2回手で回したら、3回目の前に流れに段を足す(新しいブラウザ・Unity の手順は、流れから呼ぶか、`tools/selftest/pipeline_first.py` の「流れの外」に理由を書く。どちらも無いと selftest が失敗する)
- 要約に無い数字を毎回見ているなら、`tools/world/summary.py` に足す(60 行まで)
