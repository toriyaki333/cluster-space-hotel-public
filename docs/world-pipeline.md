# ワールド制作の流れと、Claude が入る回数の目標(2026-12-15 [道具])

指示: 20261215122500078(手で回していた処理を道具に)・00079(最高効率・クレジットはほんの少し)・00080(一番最初からの工程すべて)・00081(動く見本を作って直す所も)・00082(削減の見込みのレポート)・00083(仕組みから始めなかったミス)。
新しいワールドの手順は `docs/new-world.md`。

## 1. 道具(何が自動で回るか)
- `.github/workflows/world-pipeline.yml`: `tools/world/run.env` を main に push 1回(か Actions の Run workflow)で、STEPS の段を順に最後まで回す。
  - ref = 見本を撮る(shoot-ref)/ export = 見本を書き出す(export-scene)/ bgm = 見本の音(render-bgm)/ check = 向けごとの組み立てと CCK の検査(cluster-check)/ floors = 見本との4項目の比べ(unity-floors)
  - 中身は今までの手順をそのまま呼ぶだけ(workflow_call)。check と floors は Unity の組が別なので同時に走る
- `tools/world/summary.py`: 最後に `docs/debug/pipeline/日付-コミット-r回/summary.md`(60 行まで)を置く。中身は 段ごとの ok/ng・向けごとの大きさと前の回との差・CCK・席・階ごとの形/色/明るさの平均と前の回との差・色が悪くなった場所・見本と一番違う5か所・「Claude が見る所」(ng と欠けた行だけ)。
- `tools/world/world.env`: ワールドごとの設定(見本の zip・Assets の置き場・必ずある行)。
- `tools/world/baseline.py`: 今までの実績を工程ごとに数える(このページの「今回」の列)。
- 上げる(cluster-upload)は流れに入れない。ユーザーの「上げて」の後に `tools/cluster/upload.env` を push する時だけ動く決まりのまま(selftest の cluster_upload_guard)。
- 決まり: CLAUDE.md の「最初に」。selftest の pipeline_first が、ブラウザか Unity を使う手順で、流れにも「流れの外」(理由付き)にも無い物があると失敗する。

## 1b. 直しをこの流れで回す(2026-12-15 指示 20261215124200085「魚やエレベーターも中断しませんか？」「効率よい方がいいでしょ」)
- 直し(Assets/ や見本)は各スレッドが main に入れるだけにして、Unity は回さない(unity-diag・cluster-check を別に回さない。Unity の2台をこの流れが両方使うため)
- 直しがそろったら `tools/world/run.env` の「# 回:」を変えて1回 push する。直しが2つのスレッドから来ても Unity は1回り(1つずつ回すより Unity の回数とクレジットが減る)
- 段は変えた物で選ぶ: 見本を変えた=`export,check,floors`(見た目の比べが要る時は `ref` も)、Assets/ だけ=`check,floors`、cluster での確かめだけ=`check`
- 読むのは `docs/debug/pipeline/*-r回/summary.md` の1枚だけ。直したのに入ったか分からない物(魚が動く・星が見える など)は、Builder の報告(cluster_report.txt)に1行出し、`tools/world/world.env` の REQUIRE_LINES にその行を足す。無ければ要約が ng になる
- 上げる(cluster-upload)は流れの外のまま。要約が ok で、ユーザーの「上げて」の後だけ

## 1c. 予約表(Claude の利用枠が尽きても進む形、2026-12-20 指示 20261218035500099・00100・00101)
- Claude: 直しをブランチに push → `tools/world/queue.txt` に「待ち ブランチ 向け [段] # メモ」を足して main に push。ここで手を離す(段は ref,export,bgm,check,floors から、無ければ check,floors)
- 自動(2026-12-20 指示 20261220092200110「あったら全部自動化したまえ」): 候補へ main を取り込んでから組む(食い違いの時だけ手で直す)・見本の撮り直し・書き出し・音も候補のブランチで回す・かかった時間・Actions の分・月の残りの見当を judge.txt・予約表の行・worklog に書く
- `.github/workflows/world-queue.yml`(Claude なし): 先頭の待ちを回し中に → 候補のブランチで cluster-check と unity-floors(同時)→ 要約 → `tools/world/judge.py` が採否 → 採るなら main に取り込み、mcs と selftest が通れば push、通らなければ戻す → 予約表を「済」か「ng」に → 待ちが残れば自分を呼び直して次へ
- 採否の決まり(judge.py の頭に出どころ): 要約が ok、一番新しい ok の回と比べて、場所1つの形の下がり 0.015 まで・色の差の増え 0.5 まで、1F と 2F〜7F それぞれの平均で形 0.005・色 0.2 まで。回4 を流すと 13・23 を見つけて捨てる(selftest)
- 止まっても続く: 月・木 12:00 JST に拾い直す。Actions の分が尽きると GitHub が止める(支払い方法が無ければ課金はされない)。月の分が戻ればそこから続く
- 公開リポジトリなら Actions の標準の機械は分が数えられない(無料、資料 https://docs.github.com/en/enterprise-cloud@latest/billing/concepts/product-billing/github-actions)。予約表を公開用リポジトリで回すには、そこに Unity の Secrets と、写しの道具の向きの見直しが要る(まだ)
- 公開用で回す(2026-12-20 指示 20261220103700111、非公開側の Actions が 10:28 に月の上限で止まったため): 予約表は公開用 `cluster-space-hotel-public` の world-queue で回す。Claude は (1) `python3 tools/publish/snapshot.py <空のフォルダ> --push <公開用の URL>` で main の写しを送り、(2) 候補を main と取り込んだ作業場から `snapshot.py <空のフォルダ> --push <URL> --branch <候補のブランチ>` で候補の写しを送り(親は公開用の main)、(3) 公開用で world-queue を呼ぶ(workflow_dispatch)。写しは privacy_guard --public が通った物だけ。上げる(cluster-upload)は公開用では止まり、cluster のトークンは公開用に置かない

## 2. 数字の目標(00079「足りないなら数字で決めて届くまで削る」)
| 目標 | 今回の実績 | 目標 | 確かめ方 |
|---|---|---|---|
| G1 上げ直し1回(直す→4つ向け→比べ→上げる用意)で Claude が入る回数 | 26 回(12-15 07:34〜10:53 の確かめ〜上げる、worklog の行) | 2 回(run.env の push・要約を読む) | 実際の回の worklog の行 |
| G2 1回に読む行数 | 最大 356 行(floors_report 77 行・cluster_report 4 向けで 34 行・export_log 48 行・1F の試しの diag_report 197 行。画像も開いていた) | 60 行以下(summary.md 1枚、画像は ng の時だけ) | summary.md の行数(selftest が 60 行を見張る) |
| G3 上げ直し1回のクレジット | [額](同じ期間の credit-log [額]→[額]、ミス 5 つ込み) | [額] 以下(見当) | 回の前と後の credit-log |
| G4 見本1版の直しで Claude が書く量 | 1版ごとに見本の全体(script.js 約 234KB・index.html 約 245KB)を書き直し、v3〜v32 で 34 ファイル・約 4.7MB | 直す所の差分だけ(数 KB)+ STEPS=ref の push 1回 | 版ごとのコミットの差分の大きさ |

G1〜G3 は宇宙ホテルで流れを1回通した時に測って、ここに書き足す。Unity の段の初回は回3 で回す(2026-12-15 12:41 ユーザー「やっぱりいますぐやろうか」、12:40 の「次の上げ直しで」は取り消し)。

回3(2026-12-15、69a0f78、書き出し・4つ向けの組み立て・見本比べ、上げなし)で測った物:
- G1: 2 回(run.env の push と要約を読む)。ほかに、終わったかを見に行った回が 5 回(終わりを知らせる道が無いため。見当では、1回ずつ待つのをまとめればさらに減る)
- G2: 要約 summary.md 27 行(60 行以下)。ほかの報告と画像は開いていない
- G3: 回3 だけの額は分けられない(同じ時間に公開前の準備と軽量化の作業もしていた)。プランの週% と5時間% は回3 の前後で同じ
- かかった時間: 58 分(03:43〜04:41 UTC)。GitHub の Actions 分は job の合計 64 分(Android 17.3・iOS 9.9・Mac 8.9・Windows 8.5・見本比べ 7.1・書き出し 5 ほか)
- 2026-12-15 回2(4f3901f): 段なしで、流れの形(呼ぶ5つの手順)・要約・記録の push が GitHub で通った。Unity の段はまだ(Unity の組が2つとも使われていたため)。
届かなければ、届くまで削る(どこで Claude が入ったかを worklog から数え、その段を道具に入れる)。

## 3. 全工程の表(一番最初から)
数え方: worklog の1行 = Claude が入った1回。行は言葉で工程に分けた(`tools/world/baseline.py`、上から最初に当たった工程。分け方は大まか)。
[額] は Claude Duet のクレジット額で、リポジトリの外の記録(/mnt/project-files/space-hotel/)に置いた(2026-12-15 指示 20261215125900090、公開してよいのはワールドの話だけ)。数え方は外の credit-log の 12-14 03:00 → 12-15 12:19 の増えを、その間の 130 行で割った 1行あたり [額] をかけた見当。12-13 以前と見本作り(claude.ai・Muse 側)の額は記録が無い。

| No. | 工程 | 今回の実績(回・見当の額) | 道具を使った時の目標(1回あたり) | 道具にする所 / 残る所 |
|---|---|---|---|---|
| 1 | 用意(リポジトリ・Actions・GameCI のライセンス・CCK・トークン) | 17 回・[額] | 2 回(雛形を写して world.env を埋める・初回の流れを回す) | 道具: 手順と workflow はこのリポジトリを写す。残る: GitHub の Secrets(UNITY_EMAIL・UNITY_PASSWORD・CLUSTER_ACCESS_TOKEN)はユーザーが入れる |
| 2 | 動く見本(three.js)を作る | 34 版(v3〜v32、全体の書き直し。額は記録なし) | 1版 2 回(差分で直して STEPS=ref を push・要約を読む) | 道具: 見本を撮って変わった画を要約に出す(ref)。まだ: 部品・部屋の型を別ファイルにする雛形(下の 4) |
| 3 | 見本を直す | 上と同じ | 同上 | 同上 |
| 4 | 見本の受け取り・書き出し | 40 回・[額] | 0 回(流れの export に入る) | 道具: export・bgm。残る: 見本の新しい作り(シェーダーの差し替え等)を読み解く所は初回だけ |
| 5 | 最初のシーン作り(Builder) | 1 回(大半は 12-13 以前で記録外) | 0〜数回(Builder は scene.json を読む作りで、ワールドが変わっても使い回せる見込み) | 残る: 見本に無い cluster だけの物(座る・ワープ等) |
| 6 | 見た目合わせ(試し・比べ) | 130 回・[額] | 1回り 2 回(直して run.env を push・要約を読む) | 道具: floors の4項目の表と前の回との差。残る: どの値にするかの判断 |
| 7 | 4つ向けの確かめ・組み立て | 7 回・[額] | 0 回(流れの check に入る) | 道具: 大きさ・CCK・必ずある行(world.env の REQUIRE_LINES) |
| 8 | 上げる | 8 回・[額] | 1 回(「上げて」の後に upload.env を push。結果は報告1つ) | 人: 「上げて」と公開はユーザー |
| 9 | 現地調査→直す→上げ直し | 5 回・[額](始まったばかり) | 1件 3 回(直す+run.env・要約・upload.env) | 人: cluster で歩いて見る |
| - | ミス・再発防止の記録 | 50 回・[額] | 減る見込み(手でつなぐ所のミスは流れの決まった形で起きにくい。見当) | 決まりは CLAUDE.md・selftest のまま |

## 4. 見本(three.js)を作る・直す所の作り(00081)
宇宙ホテルの見本は、相談メモ(`docs/space-hotel-claude-consultation-2026-12-13.md`)と `docs/handoff/SpaceHotel_handoff.zip` によると、claude.ai・Muse 側で `preview/index.html`・`preview/script.js` の2つの大きなファイルを版ごとに書き直して作った(history に v3〜v32)。ここが一番書く量が多い。
- 部品(椅子・机・照明)・部屋の型・置き場の表を別ファイルに分け、直しはその1ファイルの差分だけにする(全体を書き直さない)
- 置き場・色・数は表(JSON)にし、同じ部品は表の行を足すだけにする
- 決まった視点(VIEWS)は見本の中の表に置き、STEPS=ref で全部撮って、変わった画だけ要約に出す(今ある)
- 見本の画と、参考の写真やスケッチとの数字の比べは、Unity との比べ(floors)と同じ4項目にする(まだ。次の道具)
- まだの所: 部品・部屋の型の雛形(見本の空の型)は作っていない。次のワールドの見本を始める前に作る

## 5. 削減の見込み(00082、見込みは見込み)
- 上げ直し1回: Claude が入る回数 26 回 → 2 回(約 1/13)、読む行数 最大 356 行 → 60 行以下(約 1/6)、額 [額] → [額] 以下(約 1/20)。根拠: 12-15 07:34〜10:53 の worklog 26 行と credit-log の差。この回にはミス 5 つが入っていて、ミスなしの回と比べると差は小さくなる
- 宇宙ホテルを最初からやり直すと: 用意・書き出し・組み立て・上げるの 72 回(17+40+7+8)は数回に、見た目合わせの 130 回は 1回り 2 回 × 回る数(回る数は判断しだいで、道具では減らない)
- 見本作り: 1版の書く量が全体(約 480KB)→差分(数 KB)で、書く量は 1/50 以下の見当
- 機械の時間(GitHub Actions): 非公開リポジトリは月 2,000 分まで無料(docs/ci-unity.md)。流れ1回の見当は 書き出し 約 5 分+Windows の組み立て 約 5〜35 分+比べ 約 10 分。4つ向けにすると約 35 分ふえる(見当)
