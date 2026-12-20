# GitHub Actions の分(ぶん)の記録

2026-12-15 [道具]: GitHub から「Actions の月 2,000 分のうち 1,809 分(90%)使用」のメール(ユーザー、メイン経由)。超えると課金の見込み。
`tools/world/minutes.py` がこの行を読み、push の前に見込みと残りを比べ、残り - 20 分を超える push を止める(push.sh)。
基準の値は、ユーザーが GitHub の Billing の画面かメールで見た値に書き換える(この連携は Billing の API を読めない、403)。月の切り替えの日は不明(Billing の画面で見る)。

基準: 2026-12-15T03:49:00Z 使用 1809 分 / 2000 分(GitHub のメール。時刻はメインに届いた時)

## 1回の分の見当(2026-12-15 までのこのリポジトリの回の、job ごとに切り上げた合計。多めの側)
| 名前 | 分 |
|---|---|
| selftest | 2 |
| export-scene | 6 |
| render-bgm | 2 |
| shoot-ref | 16 |
| unity-diag | 12 |
| unity-floors | 17 |
| cluster-check | 40 |
| cluster-upload | 45 |
| seats | 4 |
| walk-heights | 3 |
| shoot-extra | 6 |
| light-contrib | 6 |
| shoot-bar-parts | 33 |
| shoot-floor-parts | 4 |
| world-pipeline | 3 |
| world-queue | 31 |
| 段:ref | 16 |
| 段:export | 6 |
| 段:bgm | 2 |
| 段:check | 11 |
| 段:floors | 17 |

- 段:check は向け1つの分(4つ向けなら ×4)。cluster-check の単体の 40 は4つ向けの時
- runner は全部 ubuntu-latest。GitHub の資料 https://docs.github.com/en/enterprise-cloud@latest/billing/concepts/product-billing/github-actions では、無料分は月の決まった額で、Linux 2-core は1分 $0.006・Windows $0.010・mac $0.062(Windows・mac の runner は使わない)

2026-12-20 10:28 JST: 見当では残り 82 分の時に、GitHub が job を始めなくなった(spending limit)。見当はこのリポジトリの回しか数えない(ほかのリポジトリの分と、GitHub 側の数え方は見えない)ので、見当で「まだ回せる」と言わない。予約表は見当で止めず、GitHub が止めたら月・木 12:00 の拾い直しで続く
