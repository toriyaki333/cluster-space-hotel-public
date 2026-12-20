# 見本(three.js)の雛形(2026-12-20 指示 20261220120600121)

次のワールドの見本は、これを写して始める。宇宙ホテルでは見本1版ごとに script.js・index.html(約 480KB)を書き直していた(v3〜v32 で約 4.7MB)。ここでは直す所を小さく分ける。

| ファイル | 中身 | 直す時 |
|---|---|---|
| rooms.json | 部屋の型(位置・大きさ・色・灯り) | 1部屋の行を足す・直す |
| place.json | 置き場の表(部品の名前・位置・向き・引数) | 行を足す・直す |
| parts.js | 部品の型(1部品 = 1関数) | 新しい部品の関数を足す・その関数だけ直す |
| views.json | 撮る視点(VIEWS) | 行を足す |
| world.js・index.html | 組み立てと撮影の約束 | 直さない |

- 撮影: `tools/export/shoot_ref.js` が `button[data-n]` と `window.__S` を使って全部の視点を撮る。前の撮影との4項目の比べは `tools/export/ref_compare.py`(docs/ref/compare.md)
- 直しは予約表で回す(段 ref。Claude は見本をブラウザで見に行かず、compare.md の行だけ読む)
- 見本の zip は `preview/` にこのフォルダの中身を入れて作る(world.env の PREVIEW_ZIP)
- 座る所: 部品の `userData.seat` に置く(書き出しの seats.js に合わせるのは、次のワールドの最初の回で確かめる)

開く場所(Pages): https://toriyaki333.github.io/cluster-space-hotel-public/ (2026-12-20 Source を GitHub Actions にした後)
