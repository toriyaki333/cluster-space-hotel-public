# 1Fロビー デバッグ結果メモ v2（2026-12-13、コミット da33eed）

## 結果（前回比較）
- Builder/Checker 完走、終了コード0、コンパイルエラー0件。Unity実行時間 1分53秒。
- 歩ける床 5845点中、床が無い点: 前回 3166点 → 今回 0点（直った）。急な面 54点（前回と同じ）。重なり 0組（同じ）。
- 後処理（ブルーム）: スクショに掛けられた（check_report.txt に記録）。
- 見た目: 床はほぼ黒だったのが、青〜灰色のグラデーションで見えるようになった。天井・吹き抜けのふたはまだかなり暗い。光る線と球体ランプは見える。
- スクショ8枚 jpg 化して同フォルダに。元PNGは home/Desktop/宇宙ホテルSS/Unity_1F/。

## 直した所（コンパイルエラーのみ）
- SpaceHotelChecker.cs の Path.Combine 3か所を System.IO.Path.Combine にした（da33eed でも未修正だったため。前回と同じ直し。プロジェクト側コピーのみ）。

## アセット
- Builder は Assets/ThirdParty/ のパスを読んで置く仕組みにまだなっていない（LoadAssetAtPath は生成テクスチャ用のみ）ため、配置はしていない。入れた物は下記と assets.md 表の通り。
- 入れた（CC0、直接ダウンロード、並行取得 合計約16MB）:
  - 空: Poly Haven「Satara Night」星空HDRI 2K → Assets/ThirdParty/PolyHaven-SataraNight/satara_night_2k.hdr
  - 床の素材: ambientCG Marble012 1K JPG（Color/Roughness/NormalGL等）→ Assets/ThirdParty/ambientCG-Marble012/
  - 壁等の素材候補: ambientCG Marble016 1K JPG（暗め）→ Assets/ThirdParty/ambientCG-Marble016/
  - Unityで使わない付属ファイル（.blend/.mtlx/.tres/.usdc/プレビューpng）は削除済み。C#スクリプトは含まれていない。
- 入れられなかった物:
  - クラゲ・ソファ・椅子・食卓・シャンデリア: 候補がUnity Asset Storeのみで、アカウントなしでは落とせないため未導入。CC0代替は今回見つけられなかった（粘らず終了）。
- Asset Store候補（Space Skyboxes 4K Free、Furniture Set Free等）は未取得。使うならUnityアカウントでの取得が要る。

## 環境
- 前回と同じ: Xvfb＋Mesa llvmpipe、-force-glcore、LD_PRELOAD nochown.so、DebugHarness.RunAll、ログ unity-run7.log。
- clusterへのアップロードはしていない。見た目・配置・寸法・色は変更なし。
