# 作曲AI の曲(指示 20261222184400209)

| 名前 | 中身 |
|---|---|
| ai_felt | 作曲AI 1:フェルトピアノ(やわらかい生のピアノ)(約 2 分 57 秒・ループ) |
| ai_ambient | 作曲AI 2:アンビエントのピアノ(響きに包まれる)(約 2 分 57 秒・ループ) |
| ai_lounge | 作曲AI 3:ラウンジのピアノトリオ(ブラシとウッドベース)(約 2 分 57 秒・ループ) |

作曲AI: ACE-Step/acestep-v15-xl-turbo-diffusers(ACE-Step 1.5 XL turbo、MIT。文字を読む部品 Qwen3-Embedding-0.6B は Apache 2.0)。GPU なしの GitHub の機械で、1 秒の曲に 3.5 秒。
音色の手本: 月の光の録音 Felted Classics「Clair de Lune (Debussy)」・Toby Darling「Claire de Lune Ambient」(どちらも CC BY 3.0、旋律は渡していない)。

| 名前 | 指示文 | 種 | 作る時間(分) | LUFS | 山 dB | 2 kHz 以上 % | 音割れ |
|---|---|---|---|---|---|---|---|
| ai_felt | solo acoustic grand piano with felt, soft and intimate, slow and calm, gentle impressionist harmony, elegant luxury hotel lobby, warm close-miked live recording, no vocals, no singing, no synthesizer, no electronic sounds, no chiptune, no drum machine | 2091 | 48.5 | -17.9 | -2.7 | 0.011 | 0 |
| ai_ambient | ambient neoclassical solo piano with long natural reverb, slow and floating, peaceful and refined, quiet hotel lounge at night, live acoustic piano recording, no vocals, no singing, no synthesizer, no electronic sounds, no chiptune, no drum machine | 2092 | 49.6 | -21.5 | -2.7 | 0.071 | 0 |
| ai_lounge | slow lounge jazz piano trio, mellow acoustic grand piano, upright bass, soft brushed drums, relaxed and elegant hotel bar, live acoustic recording, no vocals, no singing, no synthesizer, no electronic sounds, no chiptune, no drum machine | 2093 | 49.5 | -17.2 | -3.5 | 0.01 | 0 |
| 元のピアノ候補 | | | | -15.2 | -1.2 | 0.332 | 0 |
