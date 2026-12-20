# cluster-space-hotel(Claude 向けの決まり)

## 最初に(2026-12-15 指示 20261215122900083 ユーザー「最高効率でやる仕組みの開発から始めなかったのはミス」)
- **新しいワールド・新しい依頼は、手で回す前に道具(`.github/workflows/world-pipeline.yml`)から始める。** 回すのは `tools/world/run.env` の push 1回、読むのは `docs/debug/pipeline/*/summary.md` 1枚だけ。くり返す作業を手で回していたら止めて、先に流れに入れる。手順は `docs/new-world.md`、工程と目標は `docs/world-pipeline.md`(selftest の pipeline_first が、流れにも「流れの外」にも無いブラウザ・Unity の手順で失敗する)。

- **鉄則: 作業は RTK を通すことと自動化(予約表・Actions)の両方がそろって初めて進める。どちらか欠けたら作業せず止めて報告する**(2026-12-20 指示 20261220110800115 ユーザー「RTK＋自動化がないとダメ。鉄則」)。RTK は `sh tools/rtk/install.sh` で入れ、入らなければ止まる。手で回す段を見つけたら、先に予約表か Actions に入れてから進める。
- **直しは予約表で回す(2026-12-20 指示 20261218035500099「上限を超えても動けるように」・00101「画像比較とかもぜーんぶバッチ化」)。** 直しをブランチに push し、`tools/world/queue.txt` に「待ち ブランチ 向け [段] # メモ」を1行足して main に push するだけ(見本を直したら段に export,check,floors)。main の取り込み・効果の実測(時間・Actions の分)・worklog の行も Actions が書くので、Claude は別に出さない。組み立て・見本との比べ・採否(`tools/world/judge.py`、1F と 2F〜7F を分けて数字で)・main への取り込みは `world-queue.yml` が Claude なしで1件ずつ最後まで回す。Claude が読むのは予約表の行と要約 1 枚だけ。手順は `docs/world-pipeline.md` の 1c。
- **予約表は公開用 `cluster-space-hotel-public` で回す。写す前に `tools/publish/pull_back.py` で公開用の結果を戻す(snapshot.py が戻し忘れで止まる)。workflow の手順は .sh に出し、selftest で本当に動かす(文字の grep だけで見張らない。`tools/selftest/pick_test.sh` の形)**(2026-12-20 指示 20261220103700111: 00110 の取り込みの段が grep だけの見張りで、公開用の1回目で止まった)。
- **コマンドの出力は長さによらず RTK を通す**(2026-12-20 指示 20261220091000104、`rtk ls .`・`rtk grep 語 ファイル`・`rtk git status`)。無ければ `sh tools/rtk/install.sh`(公式リリースを sha256 で確かめて入れる、数秒)。grep は `rtk grep 語 場所` の形で(`-rn` を付けると短くならない)。正確な全文が要る時だけ生の出力。返事は短く、重い作業は一番速い方法とまとめる範囲を先に決め、小分けに回して往復を増やさない。
- **再発防止は根本原因への対策にする。うわべの対策(「確かめる段がなかった」「メモに足した」で止める)はしない。** なぜその段が抜けたかまで掘り、仕組み(selftest・workflow の形)で止める(2026-12-16 ユーザー「うわべだけの対策はしないこと」「これだいじね」)。
- **Claude がワールド制作をしてよいのは 土曜 12:00〜日曜 8:00(日本時間)だけ**(2026-12-18 指示 20261218035200098)。ほかの時間はユーザーがその時に言った時だけ(2026-12-20 09:11「やってみていいよ」で予約表を作った回など)。予約表の Actions は Claude を使わないので時間を問わず回る。

## 再発防止(2026-12-13 ユーザー「最初からそうしない」「クレジットが無駄」)
- 見本(docs/handoff の three.js)がある所は、**手で C# に写さない・目分量で足さない**。見本をブラウザで動かして丸ごと書き出し、Builder が読む(手順 `tools/export/README.md`)。
- v1〜v7 は手で写して「全然違う」を7回繰り返した。**「違う」が2回続いたら、直し方ではなくやり方そのものを見直す。**
- **試しを回す前に、増える大きさ(MB)と Unity でかかる時間を見積もる。確認に要らない物(zip 等)は入れない**(v8 で約70MB・20分以上返らず。ユーザー「最初にやるべき」)。
- **Muse への手順は一番速い形を既定にする**: 上書きコピー(フォルダごと消さない)・`SPACEHOTEL_FAST=1`(前回の物が無ければ自動で焼く)。遅い形にする時は理由を書く(v9 で「FASTなし・消してコピー」と遅い方を頼んだ)。
- ミスの時: すぐ止める→はっきり言う→なぜ→再発防止をここに書く→やり直す。言い訳を先にしない。始める前に一番速い方法を照合する。
- **1つずつ外して測る試しは、外したつもりの物が本当に効いているかを先に確かめ、効いていなければ止める**(v11 で後処理が最初から効いておらず、「後処理は原因でない」と誤って読めた)。
- **試しの前に `docs/knowhow.md` の「0. 試しの前の確かめ」を通す**(ネットで先に調べる・見本の画の版・光と材質の数・実測か見当か)。版と数は短い試しが自動で確かめて、違えば止まる。
- **見本のシェーダー差し替え(onBeforeCompile)は書き出しに写らない。`docs/ref-patches.txt` に Unity での扱いを書く**(v14 で見本が建物の中から太陽を外しているのを見落とし、床に白い筋。selftest が一覧に無い差し替えで失敗する)。
- 見本に無い物を新しく作る時も、先に見本(three.js)側で作ってから書き出す。Unity 側だけで形を足さない。

## いつも守ること
- **無料枠が使える時だけ動く。各手(push・Unity の回)の前と後に get_project_settings の usage_credit を読み、リポジトリの外の `/mnt/project-files/space-hotel/credit-log.md`(CREDIT_LOG)に1行足す(2026-12-15 指示 20261215125900090: 公開してよいのはワールドの話だけ。額・プランの使用率・呼び名・claude.ai の URL・cluster の ID はリポジトリに書かない。selftest の privacy_guard が見つけると失敗する)。行には同じ時に読んだ usage のプランの週の使用率を「週N%」で書く(5時間枠が出ていればそれも)。**止める合図は「額が増えず、プランの週% (か5時間枠)が上がった」時だけ**: その場で止め、行に「止める」と書いてメインに報告して待つ。額が増えないだけでは止めない(GitHub の Unity は額を使わず、額の反映も遅い)。プランの使用率が読めない時は、手を動かしているのに額が10分増えなければ止める。`python3 tools/selftest/credit_log.py . --sum` は直近24時間の増えと、いつ空くかの見込みを出すだけ。**[額] などの線で先に止めない**(2026-12-15 [2F〜7F] 直近24時間 [額] で額も増え週%・5時間% も同じなのに止めた。指示 20261214070100059 に合わない早すぎる止め。selftest 7p が線で先に止める書き方を見つけると失敗する)**(2026-12-14 指示 20261214062000053。額が [額] のまま何時間も増えないのに進め、プランの5時間枠を使い切った。2026-12-14 06:55 [色] は額が2分増えないだけで止めたが、06:56 [額]・07:01 [額] と増えていて間違いだった(指示 20261214070100059)。selftest 7p が記録の形・週% の書き忘れ・止め忘れで失敗し、週% が同じなら通る)。
- **公開するのは `tools/publish/snapshot.py` で作る写し(今のファイルを1つの commit、cluster の ID は sha256 の頭に置き換え、privacy_guard --public が通った物)だけ。このリポジトリ自体は非公開のまま**(2026-12-15 指示 20261215125900090: 履歴を書き換えても古い commit は番号で開け、297 回の回のページから飛べると GitHub の資料にある。公開の切り替えはユーザーが押す)
- **公開用の写しは、確かめ済みの中身(sha256 が同じ)を洗い直さない・前の写しとの差だけ送る・過去の回の画は送らない**(`tools/publish/verified.py`、記録はリポジトリの外。見張りが変われば全部洗う)。**待ちを報告する前に、済んだ確かめのやり直しと重ねられる待ちを探して先に入れる**(2026-12-15 指示 20261215141000094 ユーザー「改善できないの？」「言われなくてもやるべき」: 毎回 293 MB を強制の push で送り直し、全部を洗い直していた。selftest の「写しの道具」の行が失敗する)
- **いつ何をしたかを `docs/worklog.md` に1行足す**: push・CI の結果・判断のたびに「- YYYY-MM-DD HH:MM [スレッド名] 何をした・結果・コミット」(日本時間)。時刻は `TZ=Asia/Tokyo date +%H:%M` で読んでから書く(2026-12-15 [道具] 見当で 20 分以上ずれた時刻を書いた)。追記だけ、足す前に main を取り込み直す(2026-12-13 ユーザー「いつ何したかのログはとっててね」。Assets/・tools/ を変えて行が無いと selftest 7h が失敗)。
- **見た目の設定(霧・にじみなど)を決めたら `docs/look-decisions.md` に1行足す: 階ごと(1F / 2F〜7F)の比べの結果と選んだ方、「決め:」。階で向きが逆なら、全体の平均で決めず、見本のコードでその設定が階ごとかを調べ、その行番号(script.js 123 行 など)を書く**(2026-12-14 指示 20261214070400060: 霧を 29 か所の平均 1 つで全体なしに決めたミス。1F は霧ありが近く 2F〜7F は霧なしが近かった。見本は script.js 1687 行でカメラの高さ 11 未満だけ霧。selftest 7q が失敗する)。
- **ミスに気づいたら、聞かれていなくても同じ報告に5行(ミス・なぜ・記録した所・仕組み・やり直し)を入れ、worklog の行にも「なぜ」「記録」「仕組み」「やり直し」を書く**(2026-12-14 指示 20261214070500061 ユーザー「聞いてなくてもこたえて」。selftest 7r が 07:05 からのミスの行で失敗する)。
- **見本(three.js)の座標・長さを Unity に置く時は x・z を 1.3 倍し z を反転する(Builder の RefPos・Diag の Place)。生の値を書かない**(2026-12-13 v33 で 04 の (15.4,-7.2) をそのまま置き、「04 のカメラの床」と書いた。selftest が床の箱の撮る点で見張る)。
- **見本との比べは4項目(形・色・明るさ・物)がそろって初めて「比べた」と書く。報告には各項目の式も書く**(形=輪郭の相関、色=4×3 マスの平均RGBの差、明るさ=平均の明るさの差、物=輪郭が一番合うずれと輪郭の量が2倍以上違うマスの数。式は `SpaceHotelFloors.cs` の頭)。2026-12-13 ユーザー「比べるのは何 ひかりかただけ？」「うっかりやん」: 形と明暗の相関だけで比べていた。selftest 7i が表の列の欠けで失敗する。
- **シーンに物を足す時は、他のスレッドのコードが同じ型を「1つだけ」探していないか grep で確かめる**(2026-12-13 [2F〜7F] 場所ごとの後処理を足し、色のスレッドの Diag が違う後処理を拾って v35 の1回目 3078fb9 が止まった。selftest 7j が PostProcessVolume の1つだけ取る探し方で失敗する)。
- **手元の変更を退けて main を取り込む時は `git pull --rebase --autostash` を使う。`git stash` と `git stash pop` を分けて使わない**(2026-12-14 [色] 07:3x: 手元に変更が無いのに `git stash; git pull; git stash pop` とし、残しておくべき古い stash「WIP on next: 170a2c5」を出して SpaceHotelDiag.cs が食い違った。すぐ元に戻し、stash は残っている)。
- **main の取り込み(merge)は `&&` でつなぎ、失敗したら食い違いを直してから commit する**(2026-12-13 [2F〜7F] 取り込みの失敗を見ずに続け、worklog に食い違いの印を入れたまま commit した 4288caf。selftest 7h が印で失敗する)。。**clone したら `git config core.hooksPath tools/hooks`**(tools/hooks/pre-commit が食い違いの印の残った commit を止める。2026-12-14 08:2x [2F〜7F] 取り込みの後ろを `;` でつないで印を commit した 008a9c5、push.sh の selftest で止まった)
- **進み具合は `docs/progress.md` から数える。記憶で「済」「半分」と言わない。表を直してから答える**(2026-12-13 見本は7階なのに「建物は済・半分」と答えた。selftest 7e が階の数と全体の割合を照らす)。
- **見た目の試し(新しい版)を出す前に、cluster の公式資料(docs.cluster.mu・Creator Kit)とネットで同じ機能の作り方を調べ、調べた URL を docs/muse-debug.md の版か docs/muse-batch-vNN.md の「調べた所:」の行に書く**(2026-12-13 v19〜v23 で床の反射を自己流で試した。v24 から selftest が URL の無い版で失敗する)。
- **試しに入れる値(金属感・光沢・強さなど)は当てずっぽうで決めない。版のメモに「値の出どころ:」の行を書き、値ごとに URL・資料名か見本 index.html の行番号を付ける**(2026-12-13 v27 で床の金属感を 0・0.5・1 の当てずっぽう3通りで撮ろうとした。v27 から selftest 7f が出どころの無い値で失敗する)。
- **公式のやり方が見つかったら、まずその形そのままで1回確かめる。自作の式・仕組みを使う版は、版のメモに「公式の形で試した版: vNN(結果)」の行を書く**(2026-12-13 v24 で、cluster 公式の作り方を見つけたのに自作の鏡の式を直した。v26 から selftest が、自作の .shader を変えるのにその行が無い版で失敗する)。
- **試しは GameCI(GitHub の Unity)だけで回す。Muse は使わない。** `tools/ci/diag.env` に「# 版: vNN」「# 調べた所:」「# 値の出どころ:」と撮る物を書き、main に push すると回り、結果は `docs/debug/ci/` に届く(2026-12-13 ユーザー「もうミューズつかいたくない」。selftest 7 が diag.env の版と Muse 向けの新しい版を見張る)。
- **Unity で撮る画の的(RenderTexture)は 16bit 小数(ARGBHalf)にし、読んだ線形の値を sRGB に直す。ARGB32 にしない**(2026-12-14 色のスレッドの v45 で、ARGB32 では後処理の前に明るさが 1 で切れ、にじみがほとんど効かないと分かった。[2F〜7F] の r12〜r18 も ARGB32 で、にじみの強さ 17 は切れを補った値だった。selftest 7m が SpaceHotelFloors の的で見張る)。
- **`tools/ci/diag.env` の SPACEHOTEL_SET は撮る物 U の時だけ効く。SET を書いたら SPACEHOTEL_DIAG に U を入れる**(2026-12-13 v40 r27 adf9284 で SET=hdrcheck=1・DIAG=A にし、確かめが走らず1回むだにした。selftest 7k が失敗する)。
- **Diag に新しい書き出す物(拡張子)を足したら、`tools/ci/unity_diag.sh` と `.github/workflows/unity-diag.yml` の両方が `docs/debug/ci/` まで写すかを確かめる**(2026-12-13 v43 r31 01cbcfc で HDR を書き出したが unity_diag.sh が .jpg しか写さず、1回むだにした。selftest 7l が失敗する)。
- **GitHub の Unity の試し(`tools/ci/*.env`)は本番(Builder の既定)と同じ見た目の設定で回す。SUN・FALLOFF などを 1 にする時は「# 本番と違う設定:」の行に理由を書く**(2026-12-14 [色] v51: diag.env の FALLOFF=1 で、本番に無い自作の弱まり方を v12 から測り続けていた。その形では近くの光がほとんど効かず、1F の色の差は 10.2、本番の形なら 6.3。selftest 7n が失敗する。2026-12-14 v67: CELL=8 も v12 から diag.env に残っていた。v51 で FALLOFF だけ外し、ほかの切り替えを Builder の既定と照らさなかった。7n は CELL も見る)。
- **GitHub の試し(workflow)は、ほかの試しも書くフォルダを丸ごと消さない。撮る物は /tmp に出し、うまくいった時だけ上書きして push する**(2026-12-14 [2F〜7F] shoot-extra.yml が docs/ref/extra を rm -rf して失敗のまま push し、light_contrib・walk_heights・5F/6F の見本が消えた b85a1ad。selftest 7o が失敗する)。
- **workflow の段で作業場のファイル(Assets/ など)を書き換えたら、後の `git pull --rebase` に `--autostash` を付ける**(2026-12-14 [2F〜7F] r40: unity-floors.yml に書き出し直しの段を足し、Assets/ が変わったままで結果の push の pull が4回とも止まった。selftest 7s が失敗する)
- **workflow の「取り込んで push」の繰り返しは、食い違ったら `git rebase --abort` で戻し、push できなければ `exit 1` で失敗にする。追記だけの記録(runs.log・worklog・credit-log)は `.gitattributes` の merge=union で両方残す**(2026-12-15 [色] r59: 2F〜7F の r58 と同時に runs.log に足して食い違い、rebase が途中で止まり、結果が push されずに消えたのに unity-diag は成功になった。selftest 7t が失敗する)
- **数え上げる見積もり(面積・個数・MB)は、面積や数の上位の物を名前付きで一緒に書き出し、見本の建物の大きさ(index.html 152行 AR・TOP)の桁と照らしてから伝える。空・地球のような桁外れの物は外し、外した物も書く**(2026-12-15 [色] v69: 光の焼き込みの見積もりで空(半径 3000)と地球まで数え、面積 1 億 m2 超・167 MB の数を出した。selftest 7u が失敗する)
- **場所ごとの設定(箱・範囲の後処理など)は、範囲に入る撮る場所を全部並べ(箱あり・なしで数字が変わる所)、場所ごとの4項目の数字を見てから決め・すすめる。`docs/look-decisions.md` の行に「範囲内の場所: r06 4.42 から 27.35・…」と書く**(2026-12-15 [色] v71: バーだけにじみを強くする箱の強さ 9 を r07・r08 の2か所だけで決めて「おすすめ」として出し、範囲に入る r06・r16・12 を見ていなかった。試すと 1F 12 か所の色の差の平均 5.04 から 7.46。selftest 7v が失敗する)
- **Assets/SpaceHotel に新しいフォルダ(Audio など)を足したら、GitHub の Unity のプロジェクトに写るかを確かめ、結果の報告(cluster_report の「音:」の行など)で入ったのを見てから「入れた」と言う**(2026-12-15 [色]: unity_diag.sh が Editor・Shaders・Data だけを写していて、BGM の Audio が写らず回4・回5 に曲が入らなかった。回5 の報告「音: なし」で気づいた。unity_diag.sh はフォルダを全部写すようにし、selftest 7g が見張る)
- **status の ✓ と「入れた・入った・置いた」は、確かめた結果(入った物の数・名前、報告の行)が出てから付ける。worklog のその行に「確かめ: 結果の場所か数」を書き、まだなら「未確かめ」と書く**(2026-12-15 [色]: Builder に BGM を足しただけで status に「✓ 曲を Unity に入れた」と書き、メインが「曲入り」と伝えた。実は GitHub の Unity に写っておらず回5 の「音: なし」で分かった。selftest 7x が失敗する)
- **workflow で動かす Python が numpy など標準に無い物を使う時は、同じ workflow で pip で入れて import を確かめ、`python3 -I` で呼ばない(-I は pip が入れた物を見ない)**(2026-12-15 [色] render-bgm: bgm_loop.py を手元(numpy あり)でだけ試して1回目が止まり、2回目は -I で呼んで入れた numpy が見えず止まった。selftest 7w が失敗する)
- **外のサービスに上げる・送る道(CCK の上げるなど)を書く時は、その道具の画面が押す前に確かめる前提(CCK 3.4.0 なら UploadVenueView.cs の IsVenueUploadSettingValid)を先に全部読み、コードで満たしてから回す**(2026-12-15 [色] cluster-upload r3: 前提を読まず、サムネイルの無いワールドに上げて cluster に「venue thumbnail is required」で断られた。見張りがサムネイルを付ける関数まで禁じていた。selftest の cluster_upload_guard が、サムネイルを確かめずに上げる書き方で失敗する)
- **cluster で見える物は、cluster の決まり(カメラの描く範囲 WorldRuntimeSetting の far 既定 1000 m など)で描かれるかを確かめる。試しを見本のカメラ(far 6000)で撮っただけで「見えている」と言わない**(2026-12-15 [色] 指示 20261215121400073/074: 既定の 1000 m のまま上げ、空(半径 3000、星・太陽)と planet2(約 1309 m)が cluster で消えた。SpaceHotelCluster.cs で WorldRuntimeSetting を置き near .05・far 6000 にする。selftest の cluster_camera_guard が見本の far より近いと失敗する)
- **空(星・太陽など、向きだけで色が決まる遠い物)は形で置かず、スカイボックス(RenderSettings.skybox)で描く。cluster の far 既定 1000 m を超える形を置かない**(2026-12-15 [道具] 指示 20261215120000086 ユーザー「スカイボックスにすべきものをオブジェクトにしてしまったのはミスだね」: 半径 3000 の空を形で置き、星・太陽が消えた。Builder.SkyToSkybox と gen_shaders.py の G{n}Sky で自動で置き換え、cluster_report の「空:」の行で数を出す。selftest の sky_guard が失敗する)
- **重さの数(物・描く回数・三角形)を伝える時は、見本の数(scene.json の draws)か Unity の数(Builder がまとめた後、cluster_report の「物の数」)かを書き分ける。「まとめる処理が無い」などは Builder の BuildMeshes を読んでから書く**(2026-12-15 [道具] 13:03: 見本の 22,871 を Unity の描く物の数として伝え、StaticBatching の名前だけ grep して「まとめる処理はまだ無し」と書いた。Builder は材質ごとに形をまとめていた)
- **「資料では」「公式には」と書く前に、そのページを読み、その文があるのを確かめる。自分の見当は「見当」と書く**(2026-12-15 [道具] 12:50: Actions 分の見積もりで「GitHub の資料では job ごとに分を切り上げて足す」と書いたが、資料にその文は無く、切り上げは私の見当だった)
- **GitHub の回の取り消し(cancel)は、この連携では権限がない(403)。並んでいる回を止める案は「ユーザーが Actions の画面で Cancel workflow を押す」と書き、Claude が止める形で出さない**(2026-12-15 [道具] 12:44: 確かめずに「止めて先に回す」を Claude の手として出した)
- **流れの要約(tools/world/summary.py)や報告の行を変えたら、selftest の見本の報告にその行を足し、手元で summary.py を通してから push する**(2026-12-15 [道具] 回4: 「まとめる前」の行を足した時に引数の名前 o を上書きし、手元で回さずに push して要約の段が止まった。selftest の「まとめる前の重さの行」が見張る)
- **見本の形の刻み(輪切りの数・間隔)を変えたら、その番号で数える所(seats.js のソファの席など)も同じ長さになるよう直し、seats の回で席の数を確かめる**(2026-12-15 [2F〜7F] 指示 20261215121400072: ソファの輪切りを 8 cm → 4 cm にし、seats.js が 14 枚ごとのまま数えて 1F sofa 22 → 43 席になった 75f6c14。selftest の seat_count.py が席の合計 274・種類ごとの数・ソファの間隔で失敗する。わざと数を変える時は seat_count.py の EXPECT を直し理由を worklog に書く)
- **「人がいなくても回る」と言う前に、結果が Claude に届く道に人の許可が要らないかを確かめる**(Muse の push は GitHub の連携で毎回許可が出る)。
- **ミスの報告の「仕組み」の行には、足した CLAUDE.md の決まりか selftest と、そのコミットを書く。まだなら「未」と書き、push してから「済」と言う。**
- **push は `sh tools/selftest/push.sh` で行う(自己テストとコンパイルの確かめが通らないと push しない)。`selftest.sh | tail` のようにパイプでつながない(失敗が隠れる)**(2026-12-14 [2F〜7F] `selftest.sh | tail -1 && git commit` で落ちたまま 22caaeb を push し、GitHub の selftest で r13 の Unity が止まった)。
- **push の前に `sh tools/selftest/selftest.sh` を通す**(GitHub の selftest でも毎回動き、落ちると Unity の段は回らない)。
- push の前に `sh tools/compile-check/check.sh`(mono-mcs)。新しい Unity の関数は `tools/compile-check/UnityStubs2.cs` に写す。**型は Unity の本当の名前空間に置く(ScriptReference で確かめる。v23 で ReflectionProbeBlendInfo を違う所に置き、mcs は通ったが Muse の所で止まった)**。mcs はローカル関数が使えない。
- 生成したシェーダー(`Assets/SpaceHotel/Shaders/G*.shader`)は手で直さない。`tools/export/gen_shaders.py` を直して作り直す。
- Unity での確認は GameCI(`docs/ci-unity.md`)。`docs/muse-debug.md` と `docs/debug/日付-vN/` は v28 までの記録。
- 守ること(本番アップロードは確認後・新ワールド・トークンを書かない・妥協は先に相談・確かめた範囲だけ「確認済み」)は README。
- GitHub の Unity(GameCI)で試しを回す仕組みは `docs/ci-unity.md`(Muse の流れとは別。`tools/ci/` を変えたら selftest の 7g も直す)。
- 知見は `docs/knowhow.md`、Muse との回し方は `docs/workflow-muse-github.md`。
