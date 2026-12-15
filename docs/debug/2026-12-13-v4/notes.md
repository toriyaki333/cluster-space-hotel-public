# 1Fロビー デバッグ結果メモ v4（2026-12-13、main f919945）

## 結果（v3比較）
- Builder/Checker 完走、終了コード0、コンパイルエラー0件。Unity実行時間 2分20秒。
- 歩ける床 5845点中、床が無い点 0点（v3と同じ）。急な面 54点（同じ）。重なり 0組（同じ）。
- こちらでの修正なし。見た目・配置・寸法・色の変更なし。

## 見た目（v3との違い）
- 窓の外: 地平線の明かりの帯（街明かり風）は無くなった。惑星らしい大きな暗い影がうっすら見えるが、星はまだあまり見えない。全体に暗い。
- 水槽: クラゲらしい青い触手がうっすら見える（Animatorのクラゲ5匹が入った分）。暗くて目立たない。
- 天井の星: 入口の画では天井が暗く、星はまだ目立って見えない。光の輪はv3同様はっきり見える。
- 家具: アセット未Importのため新しい家具は入っていない。

## My Assets の Import について
- Furniture Set Free と Space Skyboxes 4K Free はマイアセットに追加済みだが、このLinux環境のUnityにはアカウントのサインイン／ライセンス有効化が無く（ログ: Access token is unavailable、entitlement 0件）、Package Manager の My Assets から Download/Import できなかった。既存キャッシュ（.unitypackage）も無かった。
- パスワード等は扱っていない。Importするには、サインイン済みのMacのUnityで Package Manager → My Assets から入れるか、この環境でライセンス有効化が必要。

## 環境
- 前回と同じ: Xvfb＋Mesa llvmpipe、-force-glcore、LD_PRELOAD nochown.so、DebugHarness.RunAll、ログ unity-run9.log。
- clusterへのアップロードなし。pushは未実施（親側）。
