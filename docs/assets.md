# アセットの候補(2026-12-13 Claude 調べ)

方針: 形や絵を作るのが大変な物(空・家具・素材・クラゲ)はアセットを使い、光の当たり方は Builder の設定で直す(ユーザー「ぜんぶや」)。
値段・利用条件・Built-in 対応は、Asset Store のページで入れる前に確かめる(Claude は名前とページしか見ていない。「無料」と書いたのは名前に Free とある物だけ)。

## 入れる時の決まり(cluster のため)
- Built-in レンダーパイプライン用を選ぶ(URP / HDRP 専用の素材はピンクになる)
- C# スクリプトが入っていたら消す(cluster では自作の C# が動かない)。動きは Animator / アニメーションだけ
- 入れ先は `Assets/ThirdParty/<パック名>/`
- 入れたら下の表の「入れた物」に、使うプレハブ・素材のパスを書く(Builder がそのパスを読んで置く)
- ワールドの容量の上限は未確認。大きい 8K の空などは避け、4K まで

## 候補
| 何に | 名前 | ページ | メモ |
|---|---|---|---|
| 窓の外の宇宙 | Space Skyboxes 4K Free | https://assetstore.unity.com/packages/2d/textures-materials/sky/space-skyboxes-4k-free-354458 | 名前に Free。第1候補 |
| 窓の外の宇宙 | Nebula Skyboxes | https://assetstore.unity.com/packages/2d/textures-materials/sky/nebula-skyboxes-219924 | 青紫の星雲があれば。値段未確認 |
| クラゲ | Jellyfish Animated | https://assetstore.unity.com/packages/3d/characters/animals/fish/jellyfish-animated-192279 | 動きがアニメーションか要確認 |
| クラゲ | Jellyfish Aurelia | https://marketplace.unity.com/packages/3d/characters/animals/fish/jellyfish-aurelia-103073 | 値段未確認 |
| クラゲ | 3D Jellyfish | https://assetstore.unity.com/packages/3d/characters/3d-jellyfish-107267 | 値段未確認 |
| 家具(ソファ・机) | Furniture Set Free | https://assetstore.unity.com/packages/3d/props/furniture/furniture-set-free-242389 | 名前に Free |
| 家具(ロビー) | Furniture Lobby LP | https://assetstore.unity.com/packages/3d/props/furniture/furniture-lobby-lp-217781 | 値段未確認 |
| 家具(ホテル) | Hotel Furniture Pack | https://assetstore.unity.com/packages/3d/props/furniture/hotel-furniture-pack-251351 | 値段未確認 |
| ソファ・椅子 | Chair and Sofa Set | https://assetstore.unity.com/packages/3d/props/furniture/chair-and-sofa-set-263004 | 値段未確認 |
| ソファ・椅子 | Luxury Chair Pack 1 | https://assetstore.unity.com/packages/3d/props/furniture/luxury-chair-pack-1-342582 | 値段未確認 |
| 床・壁の素材 | ambientCG(大理石・布・金属) | https://ambientcg.com/ | CC0(自由に使える)。Marble / Fabric / Metal で探す |
| シャンデリア | (まだ調べていない) | | |

色は深い青・金・紫に塗り直す前提(ピンク・オレンジ・緑の部品は、素材の色を変えて使う)。

## 入れた物(Muse が書く)
| 何に | パス |
|---|---|
| 空 | Assets/ThirdParty/PolyHaven-SataraNight/satara_night_2k.hdr（Poly Haven Satara Night、CC0、2K HDRI。Space Skyboxes 4K Free はマイアセット追加済みだが、Linux環境にUnityアカウントのサインイン／ライセンスが無く未Import） |
| クラゲ | 未導入（Asset Storeのみ、アカウントなしでは取得不可） |
| ソファ | 未導入（Furniture Set Free はマイアセット追加済みだが、Linux環境にUnityアカウントのサインイン／ライセンスが無く未Import） |
| 椅子 | 未導入（Furniture Set Free はマイアセット追加済みだが、Linux環境にUnityアカウントのサインイン／ライセンスが無く未Import） |
| 食卓 | 未導入（Furniture Set Free はマイアセット追加済みだが、Linux環境にUnityアカウントのサインイン／ライセンスが無く未Import） |
| 床の素材 | Assets/ThirdParty/ambientCG-Marble012/Marble012_1K-JPG_Color.jpg 他（ambientCG Marble012、CC0、1K）。壁等候補: Assets/ThirdParty/ambientCG-Marble016/（Marble016、CC0、1K） |
