# 見本(three.js)→ Unity の書き出し

**決まり(2026-12-13 再発防止)**: 見本がある所は、手で C# に写さない・目分量で足さない。
見本をブラウザで動かし、形・置き場所・材質・模様・光・シェーダーを丸ごと書き出して、Unity の Builder が読む。
v1〜v7 は手で写して「全然違う」を繰り返した。見本を直したら、この書き出しをやり直すだけにする。
「違う」が2回続いたら、直し方ではなくやり方そのものを見直す。

## やり直す手順(Claude の所。Unity は要らない)
```
python3 tools/export/make_site.py docs/handoff/SpaceHotel_handoff.zip   # 見本のコピーを /tmp/sh/site に
mkdir -p /tmp/sh/out/tex && node tools/export/export.js                 # Playwright で動かして /tmp/sh/out へ
python3 tools/export/gen_shaders.py /tmp/sh/out/progs.json Assets/SpaceHotel/Shaders   # GLSL → Unity の .shader(G0〜)
python3 tools/export/to_unity.py /tmp/sh/out/scene.json Assets/SpaceHotel/Data/scene.json.gz
rm -f Assets/SpaceHotel/Data/Tex/*.png && cp /tmp/sh/out/geo.bin Assets/SpaceHotel/Data/ && cp /tmp/sh/out/tex/*.png Assets/SpaceHotel/Data/Tex/   # 同じ中身の画像は to_unity.py が消してある
sh tools/export/dxc_check.sh Assets/SpaceHotel/Shaders/G*.shader     # DXC で G* の文法・型(dxc は GitHub の linux 版)
sh tools/compile-check/check.sh                                        # C# の型
```

## 中身
- `geo.bin`(gzip): 形(重複なし)の頂点・法線・UV・色・番号。`scene.json.gz`: 形を置く行列・材質・模様・光
- 座標: Unity = 見本の z を反転(面の並びも入れ替える)。見本の「横 1.3 倍」は書き出しに入っている
- 材質の対応: MeshStandard → `SpaceHotel/Std`(T=半透明、A=加算)、外の壁(見本の exterior relight)→ `ExtLit`、
  MeshBasic/LineBasic → `Basic`、Points → `Points`、Sprite → `Sprite`、ShaderMaterial → `G番号`(機械で写した物)、床の鏡 → `Mirror`
- 後処理: 見本の ACES(.66)→ sRGB → 色の仕上げ を 1 枚の色の表(LUT)にして PPv2 の External に入れる。bloom は見本の数値から換算
- 動く物(クジラ・エイ・クラゲ・魚・天球儀の回転・エレベーター)は、まだ書き出した瞬間の位置で止まっている。シェーダーの中の動き(オーロラ・水のゆらめき等)は動く
