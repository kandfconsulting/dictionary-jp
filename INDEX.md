# dictionary-jp 索引（2026-12-04 更新）

どこに何があるかだけを書いた一覧です。`python3 tools/build_index.py` で作り直します。手で直さないでください。

## 読み方

| 知りたいこと | 場所 |
|---|---|
| 言葉の定義（悩み・選ぶ条件・ブランド） | categories/<カテゴリ>/dict.json |
| 検索数・経路などの数値 | categories/<カテゴリ>/data/ |
| ブランド1件 | `python3 tools/dictionary.py brand <カテゴリ or 案件>/<id>` |
| 案件の辞書（自社を含む） | `python3 tools/dictionary.py compose <カテゴリ> <案件>` |
| 決めたことの記録 | reviews/ |
| 案件のペルソナ・CEP・施策などの出力物 | lm-cases の INDEX.md |

## 取得データのあるカテゴリ（6／51）

| カテゴリ | 名前 | ブランド数 | 取得データ | 最終取得 |
|---|---|---|---|---|
| compression-leggings | 着圧レギンス | 13 | 検索数・経路・関連語・基本DB | 2026-12 |
| iron-supplement | 鉄分サプリ | 26 | 検索数・経路・関連語・AIO・基本DB・調査デスク | 2026-12 |
| allinone-skincare | オールインワン化粧品 | 33 | 検索数・調査デスク | 2026-11 |
| gpu-server-tax | GPUサーバー投資・即時償却の節税商品 | 1 | 検索数・調査デスク | 2026-11 |
| pet-insurance | ペット保険 | 16 | 検索数・経路・関連語・AIO・検索結果・調査デスク | 2026-11 |
| serum-cream | 美容液・クリーム | 16 | 検索数・調査デスク | 2026-11 |

## 案件（6）

| 案件 | 自社 | カテゴリ | 置いてあるもの | lm-cases の案件 |
|---|---|---|---|---|
| eole-gpu | イオレ | gpu-server-tax | プロセス1の設定・問いの設定 | iore-gpu-server |
| glamorous-pats | グラマラスパッツ | compression-leggings | プロセス1の設定 | glamorous-pats |
| ladire | ドクターリセラ | serum-cream | 自社ブランドのみ | — |
| lepeel-mamatetsu | レピール まめ鉄 | iron-supplement | 自社語・プロセス1の設定・問いの設定 | lepeel-mametetsu |
| ps-hoken | PS保険 | pet-insurance | 調査ページ・問いの設定 | — |
| shiseido-prior | プリオール | allinone-skincare | 問いの設定 | — |

## 定義だけのカテゴリ（45）

取得データはまだありません。大カテゴリごとに並べます。

- **DIY・工具・エクステリア**：高圧洗浄機（pressure-washer）
- **アウトドア・キャンプ**：テント（tent）
- **アプリ**：マッチングアプリ（matching-app）
- **インターネット回線**：光回線（fiber-internet）
- **インテリア・家具**：マットレス（mattress）
- **ウォーターサーバー**：ウォーターサーバー（water-server）
- **カメラ**：防犯カメラ・見守りカメラ（security-camera）
- **キッチン用品**：フライパン（frying-pan）
- **クレジットカード・キャッシュレス決済**：クレジットカード（credit-card）
- **コンタクトレンズ**：コンタクトレンズ（contact-lens）
- **サービス**：AGA治療（aga-clinic）、電力会社（electricity-provider）、食材宅配・ミールキット（meal-kit-delivery）、オンライン英会話（online-english）
- **スポーツ用品**：電動アシスト自転車（e-bike）
- **スマホ・携帯電話・モバイル端末**：スマホ本体（smartphone）
- **テレビゲーム・周辺機器**：ゲームコントローラー（game-controller）
- **ドリンク・お酒**：コーヒー（coffee-beans）
- **パソコン・周辺機器**：ノートパソコン（laptop）
- **ビューティー・ヘルス**：プロテイン（protein-powder）
- **ファッション**：ビジネスリュック・ビジネスバッグ（business-backpack）
- **ベビー・キッズ・マタニティ**：ベビーカー（baby-stroller）
- **ペットフード ・ ペット用品**：ドッグフード（dog-food）
- **ローン・借入**：カードローン・消費者金融（card-loan）、住宅ローン（mortgage）
- **住宅設備・リフォーム**：リフォーム（home-renovation）
- **保険**：自動車保険（auto-insurance）、医療保険（medical-insurance）
- **家電**：エアコン（air-conditioner）、掃除機（vacuum-cleaner）
- **就職・転職**：転職エージェント・転職サイト（job-change-agent）
- **投資・資産運用**：暗号資産（crypto-exchange）、FX口座（fx-account）、NISA口座（nisa-account）
- **旅行・宿泊**：ホテル予約サイト（hotel-booking）
- **本・音楽・動画**：動画配信サービス（video-streaming）
- **格安SIM**：格安SIM（budget-sim）
- **生活雑貨**：スーツケース・キャリーケース（suitcase）
- **脱毛**：医療脱毛（medical-hair-removal）
- **腕時計・アクセサリー**：腕時計（wristwatch）
- **趣味・ホビー**：ギター（guitar）
- **車・バイク**：ドライブレコーダー（dashcam）
- **釣具・釣り用品**：釣り竿（fishing-rod）
- **靴・シューズ**：ランニングシューズ（running-shoes）
- **食品**：冷凍の宅配弁当（frozen-meal-delivery）
