# pickset

pickset は、CDP のオーディエンス条件を SQL にコンパイルするツールです。データの定義を書いた semantic model と、抽出条件を書いたセグメント仕様を、どちらも YAML で渡します。出力は ANSI SQL です。

pickset は「CDP のためのセマンティックレイヤー」を目指しています。クエリを生成する仕組みを、CDP 製品から切り離して提供します。

## なぜ作るのか

Composable CDP では、Reverse ETL の OSS は見つかります。一方、オーディエンスビルダーの OSS は、作者が調べた範囲では見つかりませんでした。pickset は、Agentic CDP への変化の中で、CDP を自分で組みたい人に向けたツールです。

## できることと、できないこと

pickset は Authoring（「誰に届けるか」の条件を作る仕事）専用です。

| できること |
| --- |
| semantic model に、データセット・関係・メトリックを宣言する |
| 会員などの属性で絞る条件を書く |
| 購入回数や合計金額などの集計で絞る条件を書く |
| 条件を `intersect`・`union`・`except` で組み合わせる |
| 入力の誤りを、検査番号と位置を付けて報告する |
| CLI または Python（`pickset.tasks.compile`）から SQL を作る |

| できないこと | 内容 |
| --- | --- |
| Orchestration（範囲外） | 配信のスケジュール、抑制、接触頻度の制御 |
| Delivery（範囲外） | メールや SMS などへの送信 |
| Identity Resolution（範囲外） | 別々のキーを持つ記録を同じ人物にまとめること |
| 効果測定・分析 | 開封率や CV 率の計算 |
| SQL の実行 | `pickset compile` はデータベースに接続しない |
| warehouse ごとの方言 | 0.0.1 では指定できない |

## 目指すところ

次の 3 つを Agent に任せられる枠組みを目指しています。**どれもまだ実装していません。**

- 配信先の決定
- オーディエンスの重なりの分析
- 効果測定

## インストール

Python 3.12 以上と [uv](https://docs.astral.sh/uv/) が必要です。このリポジトリを clone して、直下で次を実行します。

```sh
uv sync
```

## 最小の実行例

### CLI で SQL を作る

デモ用の semantic model とセグメント仕様を使います。

```sh
uv run pickset compile \
  --model demo/semantic_model.yaml \
  --segment 'demo/segments/40代のGOLD会員.yaml'
```

SQL が標準出力に表示されます。セグメント仕様の中身は次のとおりです。

```yaml
version: "0.0.1"
segment:
  name: 40代のGOLD会員
  population: dim_members
  set_expression:
    kind: attribute_subsegment
    where:
      kind: and
      nodes:
        - {kind: predicate, field: AGE_GROUP, op: eq, value: 40代}
        - {kind: predicate, field: MEMBERSHIP_TIER, op: eq, value: GOLD}
```

### デモを起動する

```sh
uv run python demo/server.py
```

ブラウザで http://127.0.0.1:8765/ を開きます。条件を画面で組み立てて、合成データでの件数を確かめられます。画面の説明は [`demo/README.md`](demo/README.md) にあります。デモは本番用ではありません。

## ドキュメント

| 知りたいこと | 読むもの |
| --- | --- |
| セグメントを初めて書く | [はじめてのセグメント](docs/guide/authoring-tutorial.md) |
| semantic model を初めて書く | [はじめての semantic model](docs/guide/modeling-tutorial.md) |
| 問いに合わせたセグメントの書き方 | [セグメントの書き方](docs/guide/authoring.md) |
| テーブルの宣言の仕方 | [semantic model の書き方](docs/guide/modeling.md) |
| 各フィールドと検査の定義 | [`docs/spec/`](docs/spec/) |
| コードとテストの構成 | [`docs/architecture/`](docs/architecture/) |
| 用語の意味 | [`CONTEXT.md`](CONTEXT.md) |

## 開発手順

`uv sync` のあと、次の 4 つがすべて成功することを確かめます。CI も同じコマンドを実行します。

```sh
uv run pytest
uv run ruff check
uv run lint-imports
uv run ty check
```

`docs/guide/` の例は `tests/test_guide_examples.py` が compile して DuckDB で実行します。ガイドを直したら `uv run pytest` を実行してください。

## ライセンス

[MIT License](LICENSE)
