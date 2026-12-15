# v21 まとめ試し(1回だけ回し、結果を push する)

docs/muse-debug.md の版(v20)は変えていません。見張りは動かさず、この手順を1回だけ手で回してください。

1. main の最新から `Assets/SpaceHotel/Editor/SpaceHotelDiag.cs` だけを取り出し、Unity のプロジェクトの同じ場所に上書きコピー(何も消さない)。`SpaceHotelBuilder.cs`・`Mirror.shader` は v19 でコピー済みのまま
2. デスクトップ/宇宙ホテルSS/run_diag.txt をこの中身にする:
```
SPACEHOTEL_FAST=1
SPACEHOTEL_FALLOFF=1
SPACEHOTEL_CELL=8
SPACEHOTEL_DIAG=MZIJKOT
SPACEHOTEL_VIEWS=04
SPACEHOTEL_REF_DIR=<リポジトリ>/docs/ref
SPACEHOTEL_T_PULL=<取り込みにかかった秒>
BUILD=0
```
3. HOME を付けて Unity を1回だけ `-batchmode -quit -executeMethod SpaceHotel.SpaceHotelTrigger.RunNow` で起こす(xvfb・`-force-glcore` はいつもどおり)
4. 終わったら `diag_report.txt`・`console.txt`・`notes.md` と 04 の画像を `docs/debug/2026-12-13-v21/` に置き、`docs/debug/last_version.txt` に v21 と書いて、1回のコミットで main に push する(push の許可は人が出す)
5. `diag_report.txt` の最後の「見本に近い順」の表をチャットにも貼る。Unity が閉じて残り0個かを確かめて、ここで止まる

撮る物(04 を7枚、どれも太陽なし。見本は建物の中に太陽を当てないため):
- M 床を見本と同じ平らな映り込み / Z そのまま / I 大理石を消す(床は鏡だけ) / J 鏡を消す(床は大理石だけ) / K 鏡の色を白(鏡が写っているかの確かめ) / O 平らな映り込みで大理石を消す / T 映り込みの強さ 1・3・6(左・中・右)
- 見積もり(見当): 約2分半〜3分(起動とコンパイル 24・シーンを開く 6・平らな映り込み 2回で 7・1枚 19×7=133。v20 の実測から)。5回に分けて回すと約4分半なので、1回にまとめた
- Unity が2つ以上になったら、すぐ全部閉じて知らせる
