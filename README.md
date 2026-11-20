# カテゴリ辞書（LM即答・お客さまの関心レポート）

カテゴリごとの「分類の決まり」を育てて保存する場所。スキル lm-quick-answers・lm-answer-page がここを読み書きする。

## 構造

```
categories/<カテゴリ>/
  dict.json        定義：起点語・除外語・ブランド・分類・項目名とテーマ（page）。人の判断＝自社の資産
  candidates.json  未確認の候補（集計のたびに足す）。確認後に dict.json へ移す
  reviews/         確認シートの記録（日付・決めた人・決めたこと）
  metrics.json     育ち具合（分類できなかった割合など）の推移
  data/            ListeningMindから取ったデータ（検索数 cache_YYYY-MM.json、AIの答えなど）
projects/<案件>/
  brand.json       自社ブランド・URL・自社商品（カテゴリ辞書から分けて、別ブランドでも辞書を使い回す）
  config.json      ページの答えの文・注記・公開先
tools/             lmq.py（集計）、build_page.py・template.html（ページ）、run_page.py（組み立て）
work/              作業用（コミットしない）
```

## 決まり

- **data/ はこのリポジトリの外に出さない。** ListeningMindの利用規約により、取得データは自社・クライアント業務と自社のAIでの保存にだけ使える。第三者への提供・再配布・公開はしない（このリポジトリは非公開のまま）。
- **dict.json には LM の数値を入れない。** 定義だけにしておけば、定義は自社の資産として扱える。
- 定義を変えたら、reviews/ に「いつ・誰が・何を決めたか」を残す。
- ページを作る：`python3 tools/run_page.py <案件>` → `work/<案件>/index.html`
- 辞書の道具：`python3 tools/dictionary.py`（find／new／compose／add／from-lmq／metric／status）。作業の決まりは CLAUDE.md

## 育て方

1. 集計のたびに、辞書に当てはまらなかった語・口コミで見つかった新しい話題・辞書にないブランドを candidates.json に足す。
2. 月1回の検索数の更新にあわせて、新しい候補だけを確認シートで判定する。
3. 判定を dict.json に反映し、reviews/ に記録、metrics.json に分類できなかった割合を足す。
