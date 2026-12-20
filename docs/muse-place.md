# ミューズくん向け: 「〇〇おいて」で置いて、ブラウザで歩いて試す(2026-12-20 指示 20261220123800125)

git は要らない。GitHub のファイルを1つ書き換えて main に保存するだけ。あとは GitHub Actions が組み立てて、ブラウザで開ける所に載せる(Claude を通さない)。

1. 公開用リポジトリ toriyaki333/cluster-space-hotel-public の `templates/preview/place.json` を開く
2. `[` と `]` の間に1行足す(前の行の最後に `,` を付ける)。例: 椅子を (2, 0, 1) に右向きで置く
   `{"part": "chair", "pos": [2, 0, 1], "rot": 90}`
   - part に使える名前: chair・table・lamp・sofa・spinner(新しい物は `templates/preview/parts.js` に1関数足す)
   - pos は [横, 高さ, 奥](m)。rot は向き(度)。色や大きさは "args": {"c": "#ff8800"} のように足す
3. main に保存(commit)する
4. 2〜3 分待って、ブラウザで開く: https://toriyaki333.github.io/cluster-space-hotel-public/
   - WASD か矢印で歩く、ドラッグで向きを変える、左上のボタンで決まった場所へ。置いた物が見えたら画面を撮る
   - 更新されたかは Actions の template-shot が緑か(赤なら開いても前のまま)
5. 前の撮影との比べ(変わった場所だけ)は `docs/debug/template/compare.md` にも残る

- 載るのは templates/preview の中だけ(ワールドの話だけ)。ほかのリポジトリの物は置かない
- 開けない時は Actions の template-shot の赤い所を見る。Settings → Pages の Source が「GitHub Actions」になっているか

## 宇宙ホテルで座る・エレベーターを試す(2026-12-20 指示 20261220134100129)
1. https://toriyaki333.github.io/cluster-space-hotel-public/hotel/ を開く
2. 椅子かソファをクリックすると座る。もう一度クリックか W/A/S/D で降りる。エレベーター乗り場の扉の右の板(ボタン)をクリックすると、その階へワープする(4 m より遠いと届かない)
3. 座れる席は `Assets/SpaceHotel/Data/seats_on.json` の `on` の並び(今は案2 の 104 席)。ブラウザ版と cluster 版の両方がこの表を読む。全部にする時は `all` を true に
