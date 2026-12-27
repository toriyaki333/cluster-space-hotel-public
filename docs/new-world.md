# 次のワールドで最初に読む手順(2026-12-15 [道具] 指示 20261215122500078・00083)

決まり: **手で回す前に道具から始める。** くり返す作業を手で回していたら止めて、先に流れ(予約表 `world-queue.yml`)に入れる(CLAUDE.md「最初に」)。
Claude が入るのは「直しを積む(予約表に1行)」と「要約を読む」の2回だけにする。工程ごとの目標は `docs/world-pipeline.md`。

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

## 3. 本番(Unity・cluster)の1回り = 予約表(2026-12-27 に今の道に書き直し。12-20 から実際に回っているのはこちら)
1. **ボタン1つ:** 直しを `claude/何か` のブランチで commit し、`sh tools/world/go.sh "指示の番号と何を見るか" [段] [向け]`(既定は ref,export,check,floors と4つ向け)。中で次の2つをする: 候補のブランチを push し、`tools/world/queue.txt` に「待ち ブランチ 向け 段 # 指示の番号と何を見るか」を1行足して main に push(`sh tools/selftest/push.sh`)。段は `export,check,floors`(見本を直したら先頭に `ref`)
2. ここから先は Claude なしで `world-queue.yml` が最後まで回す: 書き出し → 組み立て(Unity・CCK の検査) → 見本との比べ(4項目) → 採否(`tools/world/judge.py`) → 採るなら main に取り込み・自己テスト → 予約表の行・worklog・実測(時間・Actions の分) → 見本の書き出し・組み立てが変わったら仕上げの総点検(`inspect.yml`)も続けて回す
3. 読むのは予約表の行と `docs/debug/pipeline/` の一番新しい `summary.md`、総点検は `docs/debug/inspect/` の一番新しい `inspect.md` だけ(どちらも 60 行まで)
4. 待つ間は何もしない(GitHub の機械の時間はクレジットを使わない。公開リポジトリは Actions の分も使わない)
- `tools/world/run.env` と `world-pipeline.yml` は、予約表を通さずに1回だけ回したい時の別の道(公開側ではまだ回していない)

## 4. 上げる・現地調査
- ユーザーの「上げて」の後に、候補で `tools/cluster/upload.env` を `UPLOAD=1` と指示の行にし、予約表の行の段に `upload` を足して積む(採ると `cluster-upload.yml` を自動で呼ぶ。確かめの段で4つ向けを組み立て、上げる段はそれを使い回す)。公開はユーザーが cluster で押す
- 現地調査の直しは 3 の1回りに戻る。上げ直しは同じワールド(VENUE・GROUP)に

## 5. 道具で足りない所が出たら
- 同じ手を2回手で回したら、3回目の前に流れに段を足す(新しいブラウザ・Unity の手順は、流れから呼ぶか、`tools/selftest/pipeline_first.py` の「流れの外」に理由を書く。どちらも無いと selftest が失敗する)
- 要約に無い数字を毎回見ているなら、`tools/world/summary.py` に足す(60 行まで)
