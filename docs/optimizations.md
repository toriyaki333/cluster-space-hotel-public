# 最適化の記録(目標・前・後の数)

「最適化」の指示は、この表に1行ずつ書く。目標・前は数(分・秒・MB)で、後は回して測った数か「測り中(何で測るか)」。
自己テスト(tools/selftest/opt_check.py)が、数の無い行と、worklog に「最適化」と書いた指示の行が無い時に落ちる。
(2026-12-21 指示 20261221151900179: 00178 で目標も実測も無いまま「最適化した」と報告し、「マジで最適化した？それともなんとなくした？」と指摘された)

| 指示 | 何を | 目標 | 前 | 後 | 確かめ |
|---|---|---|---|---|---|
| 20261221144700178 | Library を残す・比べを省く | なし(目標を決めていなかった) | 上げる回 23 分 | 00179 でやり直し | docs/debug/ci/2026-12-21-3f59f04-cluster-upload-r5 |
| 20261221151900179 | 上げる行は確かめの段で 4 つ向けを組み立て、上げる回は使い回す | 上げる回 12 分以下 | 上げる回 23 分(r5) | 測り中(次の上げる回の cluster-upload の時間) | docs/debug/ci/2026-12-21-3f59f04-cluster-upload-r5 |
| 20261221151900179 | Android の組み立てで Library を残して使う | Android の job 6 分以下 | Android の job 11 分(像 136 秒・起動と読み込み 約158 秒・作る 114 秒・組み立て 235 秒) | 測り中(cluster-check Android の回1・回2 の times.txt) | docs/debug/ci の cluster-android |
| 20261221151900179 | 確かめ〜上げの全体と Actions 分 | 全体 25 分以下・Actions 26 分以下 | 全体 34 分・Actions 52 分 | 測り中(次の上げる行) | docs/debug/pipeline |
| 20261221151900179 | cluster-check で消す所を大きい 4 つだけにする(取るのは消した後のまま) | Docker の待ち 140 秒以下 | Docker を待った 259 秒(android r1) | 測り中(cluster-check android 回2 の times.txt) | docs/debug/ci/2026-12-21-3819a09-cluster-android-r1 |
