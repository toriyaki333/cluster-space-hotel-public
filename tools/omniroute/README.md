# OmniRoute の下請け(指示 20261222062500190)

小さい要約・下書きを、OmniRoute 経由で Google 公式の Gemini API(無料枠)に投げる。私的な物は送らない。

- **入口**: `python3 tools/omniroute/ask_remote.py 入力.jsonl`(Claude のセッションから、claude/ のブランチで)。依頼をまとめて鍵をかけ `req/<番号>.enc` として push.sh で push → Actions の omniroute-ask が動き、返事を同じブランチの `ans/<番号>.md`(表と出ようとした先)・`.enc`(鍵つきの返事)に置く
  - git で運ぶ理由: この連携では Actions を API で起こせず(403)、成果物も取り出せない(取り出し先が断られる)
  - push.sh を通るので、自己テスト(約40秒)とワールド制作の時間の確かめ(tools/world/allow.txt)がかかる
  - Actions の中の入口は `ask.py`。モデル `config.env` の OMNI_MODEL に固定・同時に1件・60秒で時間切れ・失敗したら20秒待って1回だけ(400/401/403/404 は待たない)
- **起こし方**: `start.sh` だけ(素の `omniroute serve` は `check.py` が selftest で止める)
  1. 外に出られない箱(ネットワーク名前空間)を作り、名前の問い合わせ(`dnslog.py`)・出口の包み(`sniff.py`)・node の通信(`net-guard.mjs`)を全部記録
  2. 中継を開ける前に一度起こし、出ようとした先を数える → `known-hosts.txt` にも許した先にも無い先があれば本番を起こさない
  3. 中継(`relay.py`)だけを開ける。送ってよいのは `generativelanguage.googleapis.com` の OpenAI 互換の口の、決まったモデルの文の生成とモデルの一覧だけ。TLS の確かめは切らない
  4. OmniRoute に openai 型のつなぎを1つだけ作り(baseUrl = 中継)、DB で proxy_enabled=0・つなぎ先1つ・aihorde なしを確かめる
- **入れない物**: Playwright とブラウザ経由の無料プロバイダ、TLS の確かめを切る設定、auto / auto/fast
- **鍵**: Secret は2つ。`GEMINI_API_KEY`(Google AI Studio のキー)と `OMNI_INPUT_KEY`(依頼を開ける鍵。値はリポジトリの外の input-key.txt)。返事は `answer_pub.pem` で鍵をかけ、開ける鍵はリポジトリの外
- **分かったこと(3.8.55)**: gemini 型は接続ごとの baseUrl を文の生成で使わず、直に googleapis へ出ようとした(箱の見張りで分かった)。node の見張りだけでは aihorde.net への通信がすり抜けた(箱で止まる)
