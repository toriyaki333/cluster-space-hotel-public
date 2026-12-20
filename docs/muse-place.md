# ミューズくん向け: 「〇〇おいて」で置いて、ブラウザで歩いて試す(2026-12-20 指示 20261220123800125)

git は要らない。GitHub のファイルを1つ書き換えて main に保存するだけ。あとは GitHub Actions が組み立てて、ブラウザで開ける所に載せる(Claude を通さない)。

1. 公開用リポジトリ toriyaki333/cluster-space-hotel-public の `templates/preview/place.json` を開く
2. `[` と `]` の間に1行足す(前の行の最後に `,` を付ける)。例: 椅子を (2, 0, 1) に右向きで置く
   `{"part": "chair", "pos": [2, 0, 1], "rot": 90}`
   - part に使える名前: chair・table・lamp・sofa・spinner(新しい物は `templates/preview/parts.js` に1関数足す)
   - pos は [横, 高さ, 奥](m)。rot は向き(度)。色や大きさは "args": {"c": "#ff8800"} のように足す
3. main に保存(commit)する
4. 2〜3 分待って、次の2つを取って読む(ブラウザは要らない):
   - `docs/debug/template/compare.md`: 前の撮影と4項目(形・色・明るさ・物)で比べ、変わった場所・新しい場所だけを書いた要約
   - `docs/debug/template/pNN_部品.jpg`: 置いた物の写真(NN は place.json の何行目か。置いた物ごとに、斜め上 2.2 m 離れた所から自動で撮る)
5. 人がブラウザで歩いて見る時: https://toriyaki333.github.io/cluster-space-hotel-public/ (WASD か矢印で歩く、ドラッグで向きを変える、左上のボタンで決まった場所へ)

- 載るのは templates/preview の中だけ(ワールドの話だけ)。ほかのリポジトリの物は置かない
- 開けない時は Actions の template-shot の赤い所を見る。Settings → Pages の Source が「GitHub Actions」になっているか
