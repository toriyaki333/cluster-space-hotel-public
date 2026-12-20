# cluster-space-hotel

cluster の「宇宙に浮かぶホテル」ワールドの制作用リポジトリ。

## まず読む
- [クレジットを限界まで減らす作り方](docs/saving.md) … 流れの図・Claude が入る回数と時間・どうやったら減らせるか
- [ブラウザ版で座る・エレベーターを試す](docs/muse-place.md)(https://toriyaki333.github.io/cluster-space-hotel-public/hotel/)
- [予約表の使い方](docs/world-pipeline.md)

## 環境(HORTUS DOME-07 と同じ)
- Unity 6000.2.6f2
- Cluster Creator Kit 3.4.0
- Post Processing v2

## 進め方
1. 参考画像 → Claude が試作 → 確認・修正 → Unity で再現
2. `SpaceHotelBuilder.cs`(メニュー「宇宙ホテル → シーンを作る」)がシーンを自動で組み立てる
3. 決めた視点のスクショを撮り、歩ける床と物の重なりを自動でチェックする
4. 結果を見てから、PCだけのテスト用アップロードに進むか相談する

## 守ること
- cluster への本番アップロードは、確認をとってから
- アップロード先は新しいワールド。既存ワールドを上書きしない
- アクセストークンはチャットやリポジトリに書かず、Unity の画面に直接入力する
- 深い青・金・紫でなじませ、まぶしい光を作らない。ピンク・オレンジ・緑は使わない
- 画質を下げるなど見た目の妥協は、先に相談する
- 確かめた範囲だけを「確認済み」と言う

## 置き場
- `Assets/SpaceHotel/Editor/SpaceHotelBuilder.cs` … メニュー「宇宙ホテル → シーンを作る」(1F ロビー)
- `Assets/SpaceHotel/Editor/SpaceHotelChecker.cs` … メニュー「宇宙ホテル → スクショとチェック」
- `docs/muse-debug.md` … Muse に動かしてもらう手順と、結果の置き場(`docs/debug/日付/`)
- `docs/handoff/` … three.js の見本の引き継ぎ(zip)
- `Assets/SpaceHotel/Editor/` … Builder スクリプト
- `docs/` … 間取り・客室の決まり
- 参考画像は Claude の共有フォルダ `cluster/space-hotel-ref/` に置いたまま(リポジトリには入れない)

## 決まっていること(2026-12-13 時点)
- 7階建て。1F〜7F の吹き抜け、天球儀は 4F〜5F の高さに浮かべる
- コンセプト: 宇宙の駅のホテル。イメージは海
- 客室: 高級感、丸い窓から宇宙が見える(豪華客船の船室の案)
