# 1Fロビー デバッグ結果メモ v9（2026-12-13、main 86fc7ab、FASTなし・全8視点）

## お手本との違い（最初に、はっきり）
**まだ全然違う所があります。** 天球儀・魚群・文字帯・布・シャンデリア・案内板は入って骨格はお手本に寄りましたが、同じ画ではありません。
- 全体が青一色に寄りすぎで、お手本の金色・暖色の光が弱い。暗い所が黒くつぶれている。
- 床の映り込みが大きな青い塊になって目立ち、お手本の細かい映り込みとは全然違う。
- 18廊下は扉のアップで真っ暗。お手本のアーチ型トンネル・丸窓の並び・金色の壁灯の画とは全然違う。
- 動く物（クジラ・エイ・クラゲ・魚・天球儀の回転・エレベーター）は止まっている（muse-debug.md記載どおり）。
- シェーダーエラー: `Shader error in 'SpaceHotel/Points': invalid subscript 'xy' at Assets/SpaceHotel/Shaders/Points.shader(28) (on glcore)`。直さずClaudeに戻します。ピンク色の物はスクショでは確認できませんでした。

## 実行
- docs/muse-debug.md「v9」のとおり、`Assets/SpaceHotel/` を丸ごとコピー（Data・Editor・Shaders全部。既存と同一の物はそのまま、変わったBuilder/Checker/SpaceHotelTexImport.cs/scene.json.gzを入れ替え、消えたTex画像15枚と.metaを削除して70枚に）。
- FASTなし・NOCHECKなし・全8視点で Builder→Checker 実行。終了コード0、コンパイルエラー0件。こちらでの修正なし。見た目・配置・寸法・色の変更なし。
- **Unity実測 14分15.3秒**。内訳は check_report.txt の「かかった時間」のとおり: シーンを作る合計109.8秒（床の映り込みを焼く76.8秒が最大）、チェックのスクショ661.5秒が全体の大半。
- コピーの前後でUnityが読み込みに使った時間: 初回Asset Pipeline Refresh 66.2秒（ログのInitialRefreshV2）。コピー作業自体（差分の取得・入れ替え）は約1分。
- Project Settings → Player → Color Space: **Linearではありません**（m_ActiveColorSpace: 0 = Gamma）。変えずに報告します。
- check_report.txt: 床が無い0点・急な面27点。通り道 入口→廊下は「塞いでいる物あり → t4_0_0_0_stdT」。重なりは「Props が見つからない」。
- console.txt: ライセンス関係のエラー行、MToon fallback警告、Pointsシェーダーエラー。コンパイルエラー・例外なし。

## 時間の課題
- 全体14分15秒のうち、スクショ撮影661.5秒（約11分）が大半。ソフトウェア描画（GPUなし）の影響が大きいと思われますが、課題として共有します。
- 次回FASTが使える版では、映り込みを焼く76.8秒と読み込み66.2秒が減る見込みです。
- clusterアップロードなし。pushは未実施（親側）。
