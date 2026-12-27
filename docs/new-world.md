# 次のワールドで最初に読む手順(2026-12-15 [道具] 指示 20261215122500078・00083)

決まり: **手で回す前に道具から始める。** くり返す作業を手で回していたら止めて、先に流れ(予約表 `world-queue.yml`)に入れる(CLAUDE.md「最初に」)。
Claude が入るのは「直しを積む(予約表に1行)」と「要約を読む」の2回だけにする。工程ごとの目標は `docs/world-pipeline.md`。

## 0. 始める前(人がやる所)
1. 新しいリポジトリを作る(このリポジトリを写す。Claude は新しいリポジトリを作らない)
2. GitHub の Settings → Secrets and variables → Actions に `UNITY_EMAIL`・`UNITY_PASSWORD`(Unity Personal)と、上げる時だけ `CLUSTER_ACCESS_TOKEN` を入れる(チャットに貼らない)
3. Claude Duet のプロジェクトにそのリポジトリを登録する

## 1. 始める(道具1回、2026-12-27 に今の道に書き直し)
- `sh tools/world/new_world.sh <名前> "<題名>" push` だけ。同じリポジトリに枝 `world/<名前>` を作り、宇宙ホテルの中身(Data・Audio・見本の画・記録)を外し、
  見本は雛形(templates/preview)と1枚の説明(docs/world-spec.md、templates/world-spec.md の写し)から作り、world.env をそのワールドの物にする
- 宇宙ホテルだけの見張りは WORLD_ID で飛ぶ(自己テストの hchk・総点検の関門)。組み立て(Builder)は Data/world_id.txt を見て、宇宙ホテルだけの作りを作らない
- main で道具を直したら `sh tools/world/sync_world.sh world/<名前> push` で枝に入れる(ワールドの中身は枝のまま。待ちの行があれば予約表も動かす)

## 2. 見本を作る・直す = 1枚の説明(docs/world-spec.md)
- 部屋・置く物・視点の3つの表を書く(書き方は templates/world-spec.md)。`sh tools/world/pack_preview.sh` が表(rooms・place・views)と見本の zip を作り直す。
  説明の誤り(知らない色・部品・部屋、部屋の外の位置)は全部並べて止まる。新しい部品だけ templates/preview/parts.js に1関数足す
- 直しは候補の枝に commit して `GO_BASE=world/<名前> sh tools/world/go.sh "メモ" ref,export,check windows`。撮り直し・書き出し・組み立て・採否・取り込みは予約表が回す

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
